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

// ── Paystack ────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
function paystackEnv(extra = {}) {
  const g = makeEnv({ PAYSTACK_SECRET_KEY: 'sk_test_x', PAYSTACK_NGN_PER_USD: '1500', ...extra }); delete g.props.rateFeed;
  const calls = []; const paid = {};                                   // reference -> what Paystack would report
  g.env.fetch = (url, opts) => {
    if (url.includes('open.er-api.com')) return extra.rateFeed ? extra.rateFeed(url) : { code: 200, body: { result: 'success', rates: { NGN: 1500 } } };
    calls.push({ url, opts });
    if (url.endsWith('/transaction/initialize')) { const p = JSON.parse(opts.payload); return { code: 200, body: { status: true, data: { authorization_url: 'https://checkout.paystack.com/' + p.reference, reference: p.reference } } }; }
    const m = url.match(/verify\/(.+)$/); const ref = m && decodeURIComponent(m[1]);
    return { code: 200, body: paid[ref] ? { status: true, data: paid[ref] } : { status: true, data: { status: 'abandoned', reference: ref } } };
  };
  return { g, calls, paid };
}

test('paystack: order is priced in naira, initialised with the right payload, and not tied to bank-transfer cents', () => {
  const { g, calls } = paystackEnv({ PAYSTACK_MARKUP_PCT: '2' });
  const r = g.call('paystack_order', { tier: 'solo', email: 'ada@example.com' });
  assert.strictEqual(r.http_status, 200); assert.strictEqual(r.currency, 'NGN'); assert.strictEqual(r.amount_minor, Math.round(4900 * 1500 * 1.02));
  const init = calls[0]; const p = JSON.parse(init.opts.payload);
  assert.ok(init.opts.headers.Authorization.startsWith('Bearer sk_test_')); assert.strictEqual(p.reference, r.id); assert.strictEqual(p.amount, r.amount_minor); assert.strictEqual(p.currency, 'NGN');
  assert.strictEqual(p.callback_url, 'https://script.google.com/macros/s/X/exec'); assert.strictEqual(r.authorization_url, 'https://checkout.paystack.com/' + r.id);
  const b = g.call('bank_order', { tier: 'solo', email: 'b@b.co' }); assert.ok(b.amount_usd !== '49.00');       // the card order does not use up a bank-transfer amount
});

test('paystack: a verified payment issues the PIN once; wrong amount, currency, status or reference never does', () => {
  const { g, paid } = paystackEnv(); const r = g.call('paystack_order', { tier: 'team', email: 'ada@example.com' });
  assert.strictEqual(g.call('bank_status', { id: r.id }).status, 'pending');                                       // abandoned at Paystack
  paid[r.id] = { status: 'success', reference: r.id, currency: 'NGN', amount: r.amount_minor - 1, id: 9 };
  assert.strictEqual(g.call('bank_status', { id: r.id }).status, 'pending'); assert.ok(g.sent.some((m) => /does not match/.test(m.subject)));
  paid[r.id] = { status: 'success', reference: r.id, currency: 'USD', amount: r.amount_minor, id: 9 };
  assert.strictEqual(g.call('bank_status', { id: r.id }).status, 'pending');
  paid[r.id] = { status: 'success', reference: 'other', currency: 'NGN', amount: r.amount_minor, id: 9 };
  assert.strictEqual(g.call('bank_status', { id: r.id }).status, 'pending');
  paid[r.id] = { status: 'failed', reference: r.id, currency: 'NGN', amount: r.amount_minor, id: 9 };
  assert.strictEqual(g.call('bank_status', { id: r.id }).status, 'pending'); assert.strictEqual(g.ctx.rows_('pins').length, 0);
  paid[r.id] = { status: 'success', reference: r.id, currency: 'NGN', amount: r.amount_minor, id: 9 };
  assert.strictEqual(g.call('bank_status', { id: r.id }).status, 'paid'); assert.strictEqual(g.call('bank_status', { id: r.id }).status, 'paid');
  const pins = g.ctx.rows_('pins'); assert.strictEqual(pins.length, 1); assert.strictEqual(pins[0].tier, 'team'); assert.strictEqual(pins[0].seats, 5);
  assert.ok(g.sent.some((m) => m.to === 'ada@example.com' && m.text.includes(pins[0].pin))); assert.ok(g.sent.some((m) => m.to === 'owner@example.com' && /sale/.test(m.subject)));
});

test('paystack: the return page and the minute trigger both confirm a payment the customer walked away from', () => {
  const { g, paid } = paystackEnv(); const a = g.call('paystack_order', { tier: 'solo', email: 'a@b.co' }); const b = g.call('paystack_order', { tier: 'solo', email: 'c@d.co' });
  paid[a.id] = { status: 'success', reference: a.id, currency: 'NGN', amount: a.amount_minor, id: 1 };
  assert.ok(g.ctx.doGet({ parameter: { reference: a.id } }).html.includes('Thank you'));                              // customer came back
  paid[b.id] = { status: 'success', reference: b.id, currency: 'NGN', amount: b.amount_minor, id: 2 };
  g.threads.length = 0; g.ctx.pollInbox();                                                                           // customer closed the tab: the trigger finds it
  assert.strictEqual(g.ctx.rows_('pins').length, 2);
  assert.ok(g.ctx.doGet({ parameter: { reference: 'nope' } }).html.includes('Order not found'));
});

test('paystack: not set up, bad currency and renewals', () => {
  const g = makeEnv(); assert.strictEqual(g.call('paystack_order', { tier: 'solo', email: 'a@b.co' }).http_status, 503);
  const n = paystackEnv({ PAYSTACK_NGN_PER_USD: '', rateFeed: () => ({ code: 500, body: {} }) }); assert.strictEqual(n.g.call('paystack_order', { tier: 'solo', email: 'a@b.co' }).http_status, 503);
  const u = paystackEnv({ PAYSTACK_CURRENCY: 'USD' }); const r = u.g.call('paystack_order', { tier: 'solo', email: 'a@b.co' }); assert.strictEqual(r.amount_minor, 4900);
  const { g: g2, paid } = paystackEnv(); const o = g2.call('paystack_order', { tier: 'solo', email: 'a@b.co' });
  paid[o.id] = { status: 'success', reference: o.id, currency: 'NGN', amount: o.amount_minor, id: 1 }; g2.call('bank_status', { id: o.id });
  const pin = g2.ctx.rows_('pins')[0].pin, first = g2.ctx.rows_('pins')[0].paid_until;
  const rn = g2.call('paystack_order', { tier: 'solo', email: 'a@b.co', renew_pin: pin });
  paid[rn.id] = { status: 'success', reference: rn.id, currency: 'NGN', amount: rn.amount_minor, id: 2 }; g2.call('bank_status', { id: rn.id });
  assert.strictEqual(g2.ctx.rows_('pins').length, 1); assert.ok(Math.abs(g2.ctx.rows_('pins')[0].paid_until - (first + 30 * 86400)) < 5);
  assert.strictEqual(g2.call('bank_info', {}, 'GET').card, true);
});

test('paystack: dollar prices convert at the live rate, which is cached, sanity-checked and falls back', () => {
  let hits = 0;
  const live = paystackEnv({ PAYSTACK_NGN_PER_USD: '', rateFeed: () => (hits++, { code: 200, body: { rates: { NGN: 1612.5 } } }) });
  const r = live.g.call('paystack_order', { tier: 'solo', email: 'a@b.co' }); assert.strictEqual(r.amount_minor, Math.round(4900 * 1612.5)); assert.strictEqual(r.amount_usd, '49.00');
  live.g.call('paystack_order', { tier: 'team', email: 'b@b.co' }); assert.strictEqual(hits, 1, 'the rate is cached');
  assert.strictEqual(live.g.call('bank_info', {}, 'GET').ngn_per_usd, 1612.5);
  const bad = paystackEnv({ PAYSTACK_NGN_PER_USD: '', PAYSTACK_NGN_FALLBACK: '1400', rateFeed: () => ({ code: 200, body: { rates: { NGN: 1 } } }) });          // a broken feed must not price at 1 naira
  assert.strictEqual(bad.g.call('paystack_order', { tier: 'solo', email: 'a@b.co' }).amount_minor, 4900 * 1400);
  const fixed = paystackEnv({ PAYSTACK_NGN_PER_USD: '1500', rateFeed: () => { throw new Error('must not be called'); } }); assert.strictEqual(fixed.g.call('paystack_order', { tier: 'solo', email: 'a@b.co' }).amount_minor, 4900 * 1500);
});

// ── bootstrap installer ─────────────────────────────────────────────────────────────────────────────────────────────────────────────────
test('bootstrap downloads the pinned files and writes them, with the manifest, through the Apps Script API', () => {
  const fs = require('fs'), vm = require('vm'), path = require('path');
  const calls = [];
  const ctx = {
    JSON, Logger: { log: (m) => calls.push(['log', m]) },
    ScriptApp: { getScriptId: () => 'SCRIPT123', getOAuthToken: () => 'tok' },
    UrlFetchApp: { fetch: (url, o) => { calls.push([url, o]); return { getResponseCode: () => 200, getContentText: () => 'content of ' + url.split('/').pop() }; } },
  };
  vm.createContext(ctx); vm.runInContext(fs.readFileSync(path.join(__dirname, '..', 'bootstrap', 'Bootstrap.gs'), 'utf8'), ctx);
  ctx.install();
  const put = calls.find((c) => c[0].includes('script.googleapis.com'));
  assert.strictEqual(put[0], 'https://script.googleapis.com/v1/projects/SCRIPT123/content'); assert.strictEqual(put[1].method, 'put'); assert.strictEqual(put[1].headers.Authorization, 'Bearer tok');
  const files = JSON.parse(put[1].payload).files;
  assert.deepStrictEqual(files.map((f) => f.name), ['1_Core', '2_Orders', '3_Bank', '4_Fulfil', '5_Paystack', '6_Web', '7_Page', 'appsscript']);
  assert.strictEqual(files[7].type, 'JSON'); assert.ok(files.slice(0, 7).every((f) => f.type === 'SERVER_JS'));
  const fetched = calls.map((c) => c[0]).filter((u) => u.includes('raw.githubusercontent.com'));
  assert.strictEqual(fetched.length, 8); assert.ok(fetched.every((u) => /\/[0-9a-f]{40}\/prosper-licensing\//.test(u)), 'every download is pinned to a full commit hash');
  assert.ok(calls.some((c) => c[0] === 'log' && /^DONE/.test(c[1])));
  // the file names the bootstrap installs are exactly the files in this folder
  const local = fs.readdirSync(path.join(__dirname, '..')).filter((f) => f.endsWith('.gs')).map((f) => f.slice(0, -3)).sort();
  assert.deepStrictEqual(files.slice(0, 7).map((f) => f.name).sort(), local);
});
