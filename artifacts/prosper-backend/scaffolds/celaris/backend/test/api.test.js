const { test, before, after } = require('node:test');
const assert = require('node:assert/strict');
const WebSocket = require('ws');
const { createApp } = require('../src/server');
const { build } = require('../src/schema');

let app, base, port;
before(async () => { app = createApp({ secret: 'test-secret', authPerMinute: 1000 }); port = await app.listen(0); base = `http://127.0.0.1:${port}`; });
after(async () => { await app.close(); });

async function call(method, path, { token, body } = {}) {
  const r = await fetch(base + path, { method, headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: 'Bearer ' + token } : {}) },
    body: body ? JSON.stringify(body) : undefined });
  return { status: r.status, data: await r.json() };
}
let n = 0;
async function signup(name = 'p' + (++n) + '_' + Math.random().toString(36).slice(2, 6)) {
  const r = await call('POST', '/api/auth/register', { body: { username: name, password: 'password123' } });
  assert.equal(r.status, 201);
  return { token: r.data.token, id: r.data.user.id, name };
}

test('register, login, me: starter wallet and items', async () => {
  const a = await signup('alice_1');
  const dup = await call('POST', '/api/auth/register', { body: { username: 'ALICE_1', password: 'password123' } });
  assert.equal(dup.status, 409);
  const bad = await call('POST', '/api/auth/login', { body: { username: 'alice_1', password: 'nope-nope-nope' } });
  assert.equal(bad.status, 401);
  const ok = await call('POST', '/api/auth/login', { body: { username: 'alice_1', password: 'password123' } });
  assert.equal(ok.status, 200);
  const me = await call('GET', '/api/me', { token: ok.data.token });
  assert.equal(me.data.credits, 1000);
  assert.deepEqual(me.data.inventory, [{ item: 'ore', qty: 50 }]);
  assert.equal((await call('GET', '/api/me')).status, 401);
  assert.equal((await call('GET', '/api/me', { token: a.token + 'x' })).status, 401);
});

test('validation: unknown fields, missing fields, wrong types are 400', async () => {
  assert.equal((await call('POST', '/api/auth/register', { body: { username: 'ab', password: 'password123' } })).status, 400);
  assert.equal((await call('POST', '/api/auth/register', { body: { username: 'okname', password: 'password123', admin: true } })).status, 400);
  const u = await signup();
  assert.equal((await call('POST', '/api/market/orders', { token: u.token, body: { side: 'buy', item: 'ore', qty: 'x', price: 1 } })).status, 400);
  assert.equal((await call('POST', '/api/market/orders', { token: u.token, body: { side: 'buy', item: 'ore', qty: 1.5, price: 1 } })).status, 400);
  assert.equal((await call('POST', '/api/market/orders', { token: u.token, body: { side: 'buy', item: 'Ore!', qty: 1, price: 1 } })).status, 400);
});

test('market: escrow, matching at the resting price, refund, cancel', async () => {
  const seller = await signup(), buyer = await signup();
  const sell = await call('POST', '/api/market/orders', { token: seller.token, body: { side: 'sell', item: 'ore', qty: 10, price: 5 } });
  assert.equal(sell.data.order.status, 'open');
  let me = await call('GET', '/api/me', { token: seller.token });
  assert.equal(me.data.inventory.find((i) => i.item === 'ore').qty, 40, 'sell escrows items');
  // buyer bids 8 for 4: fills 4 at the resting 5, refunds the 3/unit difference
  const buy = await call('POST', '/api/market/orders', { token: buyer.token, body: { side: 'buy', item: 'ore', qty: 4, price: 8 } });
  assert.equal(buy.data.order.status, 'filled');
  me = await call('GET', '/api/me', { token: buyer.token });
  assert.equal(me.data.credits, 1000 - 4 * 5);
  assert.equal(me.data.inventory.find((i) => i.item === 'ore').qty, 54);
  me = await call('GET', '/api/me', { token: seller.token });
  assert.equal(me.data.credits, 1000 + 20);
  const st = await call('GET', '/api/market/stats?item=ore', { token: buyer.token });
  assert.equal(st.data.last, 5);
  const book = await call('GET', '/api/market/orders?item=ore&side=sell', { token: buyer.token });
  assert.equal(book.data.orders[0].remaining, 6);
  // cancel returns the rest of the escrow; only the owner may cancel
  assert.equal((await call('POST', `/api/market/orders/${sell.data.order.id}/cancel`, { token: buyer.token })).status, 404);
  const c = await call('POST', `/api/market/orders/${sell.data.order.id}/cancel`, { token: seller.token });
  assert.equal(c.data.order.status, 'cancelled');
  me = await call('GET', '/api/me', { token: seller.token });
  assert.equal(me.data.inventory.find((i) => i.item === 'ore').qty, 46);
  assert.equal((await call('POST', `/api/market/orders/${sell.data.order.id}/cancel`, { token: seller.token })).status, 409);
});

test('market: cannot overspend, oversell or trade with yourself; credits and items are conserved', async () => {
  const a = await signup(), b = await signup();
  assert.equal((await call('POST', '/api/market/orders', { token: a.token, body: { side: 'buy', item: 'ore', qty: 100, price: 100 } })).status, 400);
  assert.equal((await call('POST', '/api/market/orders', { token: a.token, body: { side: 'sell', item: 'ore', qty: 51, price: 1 } })).status, 400);
  await call('POST', '/api/market/orders', { token: a.token, body: { side: 'sell', item: 'gem', qty: 1, price: 1 } }); // no gems: rejected
  await call('POST', '/api/market/orders', { token: a.token, body: { side: 'sell', item: 'ore', qty: 5, price: 3 } });
  const self = await call('POST', '/api/market/orders', { token: a.token, body: { side: 'buy', item: 'ore', qty: 5, price: 3 } });
  assert.equal(self.data.order.status, 'open', 'no self-trade');
  // partial fill across two resting orders, best price first
  await call('POST', '/api/market/orders', { token: b.token, body: { side: 'sell', item: 'ore', qty: 3, price: 2 } });
  const tot = app.db.prepare('SELECT SUM(credits) AS c FROM wallets').get().c;
  const items = app.db.prepare("SELECT SUM(qty) AS q FROM inventory WHERE item = 'ore'").get().q;
  const esc = app.db.prepare("SELECT COALESCE(SUM(remaining * price), 0) AS c FROM orders WHERE side = 'buy' AND status = 'open'").get().c;
  const escItems = app.db.prepare("SELECT COALESCE(SUM(remaining), 0) AS q FROM orders WHERE side = 'sell' AND status = 'open'").get().q;
  const users = app.db.prepare('SELECT COUNT(*) AS n FROM users').get().n;
  assert.equal(tot + esc, users * 1000, 'credits conserved (wallets + buy escrow)');
  assert.equal(items + escItems, users * 50, 'ore conserved (inventory + sell escrow)');
});

test('leaderboard keeps the personal best and ranks', async () => {
  const a = await signup(), b = await signup();
  await call('POST', '/api/leaderboard/arena', { token: a.token, body: { score: 100 } });
  await call('POST', '/api/leaderboard/arena', { token: a.token, body: { score: 40 } });
  const rb = await call('POST', '/api/leaderboard/arena', { token: b.token, body: { score: 250 } });
  assert.equal(rb.data.rank, 1);
  const ra = await call('POST', '/api/leaderboard/arena', { token: a.token, body: { score: 1 } });
  assert.equal(ra.data.best, 100); assert.equal(ra.data.rank, 2);
  const top = await call('GET', '/api/leaderboard/arena');
  assert.equal(top.status, 200); assert.equal(top.data.top[0].score, 250);
  assert.equal((await call('POST', '/api/leaderboard/arena', { token: a.token, body: { score: -1 } })).status, 400);
});

test('guilds: found, join, leave, ownership passes on, one guild per player', async () => {
  const a = await signup(), b = await signup(), c = await signup();
  const g = await call('POST', '/api/guilds', { token: a.token, body: { name: 'Red Fleet' } });
  assert.equal(g.status, 201);
  assert.equal((await call('POST', '/api/guilds', { token: a.token, body: { name: 'Other' } })).status, 409);
  assert.equal((await call('POST', '/api/guilds', { token: b.token, body: { name: 'red fleet' } })).status, 409);
  assert.equal((await call('POST', `/api/guilds/${g.data.guild.id}/join`, { token: b.token })).status, 200);
  assert.equal((await call('POST', `/api/guilds/${g.data.guild.id}/join`, { token: b.token })).status, 409);
  assert.equal((await call('POST', '/api/guilds/leave', { token: a.token })).status, 200);
  const me = await call('GET', '/api/me', { token: b.token });
  assert.equal(me.data.guild.role, 'owner');
  assert.equal((await call('POST', '/api/guilds/leave', { token: b.token })).status, 200);
  assert.equal((await call('GET', '/api/guilds', { token: c.token })).data.guilds.find((x) => x.name === 'Red Fleet'), undefined);
});

test('the checked-in schema matches the route table', () => {
  const file = require('node:fs').readFileSync(require('node:path').join(__dirname, '../../schema/api.json'), 'utf8');
  assert.deepEqual(JSON.parse(file), build());
});

function ws(token) {
  return new Promise((resolve) => {
    const s = new WebSocket(`ws://127.0.0.1:${port}/ws`); const inbox = [];
    s.on('message', (m) => inbox.push(JSON.parse(m.toString())));
    s.on('open', () => { if (token) s.send(JSON.stringify({ type: 'auth', data: { token } })); resolve({ s, inbox,
      send: (type, data) => s.send(JSON.stringify({ type, data })),
      wait: async (pred, ms = 3000) => { const t0 = Date.now(); while (Date.now() - t0 < ms) { const f = inbox.find(pred); if (f) return f; await new Promise((r) => setTimeout(r, 20)); } throw new Error('timeout waiting for message; got ' + JSON.stringify(inbox.slice(-3))); } }); });
  });
}

test('websocket: auth is required, bad token closes, chat broadcasts', async () => {
  const a = await signup(), b = await signup();
  const anon = await ws(); anon.send('chat', { text: 'hi' });
  await anon.wait((m) => m.type === 'error');
  anon.s.close();
  const bad = await ws(); bad.send('auth', { token: 'nope' });
  await new Promise((r) => bad.s.on('close', r));
  const wa = await ws(a.token), wb = await ws(b.token);
  await wa.wait((m) => m.type === 'hello');
  wa.send('chat', { text: 'hello fleet' });
  const got = await wb.wait((m) => m.type === 'chat');
  assert.equal(got.data.text, 'hello fleet'); assert.equal(got.data.from, a.name);
  wa.s.close(); wb.s.close();
});

test('rooms: server owns positions, clients send only intent, movement is clamped', async () => {
  const a = await signup(), b = await signup();
  const wa = await ws(a.token), wb = await ws(b.token);
  await wa.wait((m) => m.type === 'hello'); await wb.wait((m) => m.type === 'hello');
  wa.send('join_room', { room: 'arena1' }); wb.send('join_room', { room: 'arena1' });
  const pres = await wa.wait((m) => m.type === 'presence' && m.data.players.length === 2);
  assert.deepEqual(pres.data.players.sort(), [a.name, b.name].sort());
  const before = (await wb.wait((m) => m.type === 'state')).data.players.find((p) => p.name === a.name);
  wa.send('input', { dx: 100, dz: 0 }); // oversized input is normalised to length 1
  await new Promise((r) => setTimeout(r, 600));
  const after = [...wb.inbox].reverse().find((m) => m.type === 'state').data.players.find((p) => p.name === a.name);
  const moved = after.x - before.x;
  assert.ok(moved > 1 && moved < 9 * 0.9, `moved ${moved} in ~0.6s at speed 9`);
  // the arena's pillars and walls stop movement on the server too
  wa.send('input', { dx: 0, dz: -1 });
  await new Promise((r) => setTimeout(r, 2500));
  const far = [...wb.inbox].reverse().find((m) => m.type === 'state').data.players.find((p) => p.name === a.name);
  assert.ok(far.z > -29, `stayed inside the wall (z=${far.z})`);
  wa.send('input', { dx: 'x', dz: null }); // garbage is treated as no input
  wa.send('join_room', { room: 'BAD ROOM!' });
  await wa.wait((m) => m.type === 'error' && /room/.test(m.data.message));
  wb.s.close();
  await wa.wait((m) => m.type === 'presence' && m.data.players.length === 1);
  wa.s.close();
});


test('relay rooms: poses are validated, rate-limited, fanned out to the room; events are relayed to the others', async () => {
  const a = await signup(), b = await signup();
  const wa = await ws(a.token), wb = await ws(b.token);
  await wa.wait((m) => m.type === 'hello'); await wb.wait((m) => m.type === 'hello');
  wa.send('join_room', { room: 'coop1' }); wb.send('join_room', { room: 'coop1' });
  await wa.wait((m) => m.type === 'presence' && m.data.players.length === 2);
  wa.send('pose', { x: 3.14159, y: 1, z: -2, ry: 4, anim: 'run', extra: 'hp=3' });
  const got = await wb.wait((m) => m.type === 'poses' && m.data.players.some((p) => p.name === a.name));
  const pa = got.data.players.find((p) => p.name === a.name);
  assert.equal(pa.x, 3.14); assert.equal(pa.anim, 'run'); assert.equal(pa.extra, 'hp=3');
  assert.ok(pa.ry >= -Math.PI && pa.ry <= Math.PI, 'heading is wrapped');
  // garbage is rejected, not stored (poses closer than 40 ms are dropped silently, so wait between them)
  await new Promise((r) => setTimeout(r, 60));
  wa.send('pose', { x: 'a', y: 1, z: 1, ry: 0 }); await wa.wait((m) => m.type === 'error' && /pose/.test(m.data.message));
  await new Promise((r) => setTimeout(r, 60));
  wa.send('pose', { x: 99999, y: 0, z: 0, ry: 0 }); await wa.wait((m) => m.type === 'error' && /pose/.test(m.data.message));
  const stillThere = [...wb.inbox].reverse().find((m) => m.type === 'poses').data.players.find((p) => p.name === a.name);
  assert.ok(Math.abs(stillThere.x) < 100, 'an out-of-range pose did not replace the stored one');
  // an event reaches the other player but not the sender; a bad kind is an error
  wa.send('event', { kind: 'shot', payload: 'x=1' });
  const ev = await wb.wait((m) => m.type === 'event' && m.data.kind === 'shot');
  assert.equal(ev.data.from, a.name);
  assert.ok(!wa.inbox.some((m) => m.type === 'event'), 'sender does not get its own event');
  wa.send('event', { kind: 'BAD KIND!' }); await wa.wait((m) => m.type === 'error' && /event/.test(m.data.message));
  // a flood of events is capped at 10/s
  for (let i = 0; i < 40; i++) wa.send('event', { kind: 'spam' });
  await new Promise((r) => setTimeout(r, 400));
  assert.ok(wb.inbox.filter((m) => m.type === 'event' && m.data.kind === 'spam').length <= 10);
  wa.s.close(); wb.s.close();
});

test('arena input rooms never receive pose traffic', async () => {
  const a = await signup();
  const wa = await ws(a.token);
  await wa.wait((m) => m.type === 'hello');
  wa.send('join_room', { room: 'arena2' });
  await new Promise((r) => setTimeout(r, 300));
  assert.ok(!wa.inbox.some((m) => m.type === 'poses'));
  wa.s.close();
});
