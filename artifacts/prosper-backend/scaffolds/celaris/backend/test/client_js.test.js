const { test, before, after } = require('node:test');
const assert = require('node:assert/strict');
const { createApp } = require('../src/server');

let app, base;
before(async () => { app = createApp({ secret: 's', authPerMinute: 1000 }); base = `http://127.0.0.1:${await app.listen(0)}`; });
after(async () => { await app.close(); });

test('the generated JS client can play a whole session against the backend', async () => {
  const { ApiClient, RealtimeClient, ApiError } = await import('../../clients/js/api.js');
  const api = new ApiClient(base);
  const name = 'js_' + Math.random().toString(36).slice(2, 8);
  await api.postAuthRegister({ username: name, password: 'password123' });
  assert.ok(api.token, 'register stores the token');
  const me = await api.getMe();
  assert.equal(me.credits, 1000);
  const order = await api.postMarketOrders({ side: 'sell', item: 'ore', qty: 5, price: 7 });
  assert.equal(order.order.status, 'open');
  const book = await api.getMarketOrders({ item: 'ore', side: 'sell' });
  assert.equal(book.orders.length >= 1, true);
  await api.postMarketOrdersCancel(order.order.id);
  await api.postLeaderboard('arena', { score: 10 });
  assert.equal((await api.getLeaderboard('arena')).top[0].username, name);
  await assert.rejects(() => api.postMarketOrders({ side: 'buy', item: 'ore', qty: 1e3, price: 1e6 }), ApiError);

  const rt = new RealtimeClient(base);
  const got = [];
  rt.on('state', (d) => got.push(d)).on('presence', (d) => got.push(d));
  const user = await rt.connect(api.token);
  assert.equal(user.username, name);
  rt.joinRoom('arena1');
  rt.input(1, 0);
  const t0 = Date.now();
  while (!got.some((m) => m.players && m.tick) && Date.now() - t0 < 3000) await new Promise((r) => setTimeout(r, 30));
  assert.ok(got.some((m) => m.tick), 'received state ticks');
  rt.close();
});
