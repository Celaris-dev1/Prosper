import { test } from 'node:test';
import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
import { generateKeyPairSync } from 'node:crypto';
import { Core, HttpError } from '../src/core.js';
import { parseAlert, extractPlain } from '../src/bank.js';
import { readToken } from '../src/crypto.js';

const pem = generateKeyPairSync('rsa', { modulusLength: 2048 }).privateKey.export({ type: 'pkcs8', format: 'pem' });
function make(extra = {}) {
  const d = new DatabaseSync(':memory:'), sent = [];
  const env = { LICENSE_PRIVATE_KEY: pem, BANK_ALERT_SENDERS: 'grey.co', OWNER_EMAIL: 'me@x.io', ADMIN_SECRET: 's3', ...extra };
  const core = new Core({ env, now: () => 1_800_000_000, db: { all: (q, ...p) => d.prepare(q).all(...p), run: (q, ...p) => { d.prepare(q).run(...p); } },
    mail: { send: async (m) => { sent.push(m); } } });
  return { core, sent, env };
}
const alertFor = (cents, ok = true) => {
  const raw = `From: Grey <alerts@grey.co>\r\nSubject: Money received\r\nMessage-ID: <m${cents}@grey.co>\r\n` +
    (ok ? 'Authentication-Results: mx.google.com; dkim=pass header.i=@grey.co\r\n' : '') + `Content-Type: text/plain\r\n\r\nYou received $${(cents / 100).toFixed(2)} from John.`;
  return parseAlert(raw, extractPlain(raw), 'x', { BANK_ALERT_SENDERS: 'grey.co' });
};

test('bank transfer -> pin -> activate -> seats -> verify', async () => {
  const { core, sent } = make();
  const o = await core.createOrder({ tier: 'prosper', term: 'month', email: 'a@b.co' }, 'bank');
  assert.ok(o.amount_cents > 2500 && o.amount_cents < 2600);
  assert.equal(core.processAlert(alertFor(o.amount_cents, false)).status, 'ignored'); // forged: no dkim
  const r = core.processAlert(alertFor(o.amount_cents));
  assert.equal(r.status, 'paid');
  assert.equal(core.processAlert(alertFor(o.amount_cents)).status, 'duplicate');
  await core.flushOutbox();
  assert.ok(sent.some((m) => m.to === 'a@b.co' && m.text.includes(r.pin)));
  const a = await core.activate({ pin: r.pin, machine_id: 'm1' });
  assert.equal(a.tier, 'pro');
  const claims = await readToken(a.token, pem);
  assert.equal(claims.machine_id, 'm1');
  assert.equal(claims.jti.length, 20);
  await assert.rejects(core.activate({ pin: r.pin, machine_id: 'm2' }), (e) => e instanceof HttpError && e.status === 403);
  assert.equal((await core.verify({ token: a.token })).valid, true);
  core.deactivate({ pin: r.pin, machine_id: 'm1' });
  assert.equal((await core.verify({ token: a.token })).valid, false);
});

test('unmatched deposit is queued for owner, not paid', async () => {
  const { core } = make();
  assert.equal(core.processAlert(alertFor(9999)).status, 'unmatched');
});

test('renewal extends the same pin; revoke blocks', async () => {
  const { core } = make();
  const o = await core.createOrder({ tier: 'prosper', term: 'month', email: 'a@b.co' }, 'bank');
  const pin = core.processAlert(alertFor(o.amount_cents)).pin;
  const before = core.pinRec(pin).paid_until;
  const o2 = await core.createOrder({ tier: 'prosper', term: 'year', email: 'a@b.co', renew_pin: pin }, 'bank');
  core.confirmOrder(o2.id);
  assert.equal(core.pinRec(pin).paid_until, before + 365 * 86400);
  core.db.run('UPDATE pins SET revoked=1 WHERE pin=?', pin);
  await assert.rejects(core.activate({ pin, machine_id: 'z' }), /revoked/);
});

test('launch offer: cap, one per email, 60 days, then closed', async () => {
  const { core } = make({ LAUNCH_CODE: 'LAUNCH', LAUNCH_CAP: '2' });
  assert.deepEqual([core.launchInfo().cap, core.launchInfo().left], [2, 2]);
  await assert.rejects(async () => core.claimLaunch({ code: 'nope', email: 'a@b.co' }), (e) => e.status === 400);
  const r = core.claimLaunch({ code: 'launch', email: 'a@b.co' });
  assert.equal(core.pinRec(r.pin).paid_until, 1_800_000_000 + 60 * 86400);
  await assert.rejects(async () => core.claimLaunch({ code: 'LAUNCH', email: 'A@b.co' }), (e) => e.status === 409);
  core.claimLaunch({ code: 'LAUNCH', email: 'c@d.co' });
  await assert.rejects(async () => core.claimLaunch({ code: 'LAUNCH', email: 'e@f.co' }), (e) => e.status === 410);
  assert.equal(core.launchInfo().left, 0);
});
