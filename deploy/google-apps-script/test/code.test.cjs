const test = require('node:test'), assert = require('node:assert'), crypto = require('crypto');
const { makeEnv } = require('./gas_mock.cjs');
const fmt = (o) => (o.amount_cents / 100).toFixed(2);

test('order amount is unique and just above the plan price', () => {
  const g = makeEnv(); const seen = new Set();
  for (let i = 0; i < 30; i++) { const r = g.call('bank_order', { tier: 'solo', email: 'a@b.co' }); const c = Math.round(r.amount_usd * 100); assert.ok(c > 4900 && c < 5000 && !seen.has(c)); seen.add(c); }
});

test('a trusted alert pays the order, issues a PIN, mails customer and owner', () => {
  const g = makeEnv();
  const o = g.call('bank_order', { tier: 'team', email: 'ada@example.com', term: 'year' });
  assert.ok(Number(o.amount_usd) > 2490 && Number(o.amount_usd) < 2500);
  g.post([g.alert({ amount: o.amount_usd })]);
  const res = g.ctx.pollInbox();
  assert.strictEqual(res[0].status, 'paid');
  assert.strictEqual(g.call('bank_status', { id: o.id }).status, 'paid');
  assert.ok(g.sent.some((m) => m.to === 'ada@example.com' && m.text.includes(res[0].pin)));
  assert.ok(g.sent.some((m) => m.to === 'owner@example.com' && /sale/.test(m.subject)));
});

test('the same alert twice pays once; a forged alert pays nothing', () => {
  const g = makeEnv(); const o = g.call('bank_order', { tier: 'solo', email: 'a@b.co' });
  const a = g.alert({ amount: o.amount_usd });
  g.post([g.alert({ amount: o.amount_usd, dkim: '', mid: '<f1>' }), g.alert({ amount: o.amount_usd, dkim: 'evil.com', mid: '<f2>' }),
          g.alert({ amount: o.amount_usd, from: 'x <no-reply@grey.co.evil.com>', mid: '<f3>' })]);
  assert.deepStrictEqual(Array.from(g.ctx.pollInbox().map((r) => r.status)), ['ignored', 'ignored', 'ignored']);
  assert.strictEqual(g.call('bank_status', { id: o.id }).status, 'pending');
  g.post([a, a]);
  assert.deepStrictEqual(Array.from(g.ctx.pollInbox().map((r) => r.status)), ['paid', 'duplicate']);
  assert.strictEqual(g.call('admin_orders', { secret: 'adminsecret' }).orders.length, 1);
});

test('balance lines and non-credit mails are not payments; unmatched deposits tell the owner', () => {
  const g = makeEnv(); const o = g.call('bank_order', { tier: 'solo', email: 'a@b.co' });
  g.post([g.alert({ amount: '1.00', subject: 'Statement', extra: `Your balance is $${o.amount_usd}`, mid: '<b1>' })]);
  assert.strictEqual(g.ctx.pollInbox()[0].status, 'unmatched');                // received $1.00 matches nothing, the balance line is skipped
  assert.ok(g.sent.some((m) => /matches no order/.test(m.subject)));
  assert.strictEqual(g.call('bank_status', { id: o.id }).status, 'pending');
});

test('owner confirm and renewal extend the same PIN; reminders go out once', () => {
  const g = makeEnv(); const o = g.call('bank_order', { tier: 'solo', email: 'a@b.co' });
  const pin = g.call('admin_confirm', { secret: 'adminsecret', id: o.id }); assert.strictEqual(pin.status, 'paid');
  const rec = g.call('admin_orders', { secret: 'adminsecret' }).orders[0];
  const first = g.ctx.rows_('pins')[0].paid_until;
  const r = g.call('bank_order', { tier: 'solo', email: 'a@b.co', renew_pin: rec.pin });
  g.post([g.alert({ amount: r.amount_usd, mid: '<r1>' })]); g.ctx.pollInbox();
  const after = g.ctx.rows_('pins'); assert.strictEqual(after.length, 1);
  assert.ok(Math.abs(after[0].paid_until - (first + 30 * 86400)) < 5);
  g.clock.now += 57 * 86400 * 1000;                                               // renewed term is ~60 days: now inside the 5-day reminder window
  g.sent.length = 0; assert.strictEqual(g.ctx.sendRenewalReminders_(), 1); assert.strictEqual(g.ctx.sendRenewalReminders_(), 0);
});

test('activation: token carries the right claims, seats are enforced, verify checks signature and term', () => {
  const g = makeEnv(); const o = g.call('bank_order', { tier: 'team', email: 'a@b.co' });
  const pin = g.call('admin_confirm', { secret: 'adminsecret', id: o.id }).pin || g.ctx.rows_('pins')[0].pin;
  const a = g.call('activate', { pin, machine_id: 'm1', customer_name: 'Ada' });
  assert.strictEqual(a.http_status, 200); assert.strictEqual(a.tier, 'pro'); assert.strictEqual(a.plan, 'team');
  const [h, b, s] = a.token.split('.');
  assert.ok(crypto.verify('RSA-SHA256', Buffer.from(h + '.' + b), g.publicKey, Buffer.from(s, 'base64url')), 'RS256 signature verifies with the public key');
  const claims = JSON.parse(Buffer.from(b, 'base64url')); assert.strictEqual(claims.seats, 5); assert.strictEqual(claims.machine_id, 'm1');
  assert.strictEqual(g.call('verify', { token: a.token }).valid, true);
  assert.strictEqual(g.call('verify', { token: a.token.slice(0, -4) + 'AAAA' }).valid, false);                 // tampered signature
  assert.strictEqual(g.call('verify', { token: h + '.' + Buffer.from(JSON.stringify({ ...claims, tier: 'studio' })).toString('base64url') + '.' + s }).valid, false);
  assert.strictEqual(g.call('activate', { pin: 'NOPE-NOPE-NOPE', machine_id: 'm' }).http_status, 404);
  for (const m of ['m2', 'm3', 'm4', 'm5']) assert.strictEqual(g.call('activate', { pin, machine_id: m }).http_status, 200);
  assert.strictEqual(g.call('activate', { pin, machine_id: 'm6' }).http_status, 403);                          // 5 seats full
  assert.strictEqual(g.call('deactivate', { pin, machine_id: 'm2' }).freed, true);
  assert.strictEqual(g.call('activate', { pin, machine_id: 'm6' }).http_status, 200);
  g.clock.now += 40 * 86400 * 1000;                                                                         // past 30 days + 3 days' grace
  assert.strictEqual(g.call('verify', { token: a.token }).valid, false);
  assert.strictEqual(g.call('activate', { pin, machine_id: 'm1' }).http_status, 403);
});

test('revoked PIN: verify says revoked, activate refuses', () => {
  const g = makeEnv(); const o = g.call('bank_order', { tier: 'solo', email: 'a@b.co' });
  g.call('admin_confirm', { secret: 'adminsecret', id: o.id }); const pin = g.ctx.rows_('pins')[0].pin;
  const a = g.call('activate', { pin, machine_id: 'm1' });
  g.call('admin_revoke', { secret: 'adminsecret', pin });
  assert.deepStrictEqual({ ...g.call('verify', { token: a.token }) }, { valid: false, revoked: true, reason: 'revoked', http_status: 200 });
  assert.strictEqual(g.call('activate', { pin, machine_id: 'm1' }).http_status, 403);
});

test('admin calls fail closed; GET works for status; bad input is refused', () => {
  const g = makeEnv({ ADMIN_SECRET: '' });
  g.props.ADMIN_SECRET = '';
  assert.strictEqual(g.call('admin_orders', { secret: '' }).http_status, 503);
  g.props.ADMIN_SECRET = 's3'; assert.strictEqual(g.call('admin_orders', { secret: 'bad' }).http_status, 401);
  assert.strictEqual(g.call('bank_order', { tier: 'nope', email: 'a@b.co' }).http_status, 400);
  assert.strictEqual(g.call('bank_order', { tier: 'solo', email: 'bad' }).http_status, 400);
  assert.strictEqual(g.call('bank_order', { tier: 'solo', email: 'a@b.co', renew_pin: 'AAAA-BBBB-CCCC' }).http_status, 400);
  assert.strictEqual(g.call('health', {}, 'GET').signing, true);
  assert.ok(g.ctx.doGet({ parameter: {} }).html.includes('Buy Prosper'));
});

test('amount parsing', () => {
  const g = makeEnv();
  assert.deepStrictEqual(Array.from(g.ctx.amountsIn_('You received $1,249.37 today')), [124937]);
  assert.deepStrictEqual(Array.from(g.ctx.amountsIn_('Amount: 49.05 USD')), [4905]);
  assert.deepStrictEqual(Array.from(g.ctx.amountsIn_('USD 49.5\nBalance: $900.00\nFee $2.00')), [4950]);
});
