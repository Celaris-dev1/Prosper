// The route table is the contract. Every endpoint is declared once here with its body fields;
// the server registers handlers and validates bodies from it, and `npm run schema` writes the
// same table out as schema/api.json for the Godot client and the tests. Nothing else may add a route.
const auth = require('./auth');
const { placeOrder, cancelOrder, stats, GameError, addCredits, addItem } = require('./market');
const { tx } = require('./db');

// Field types: 'string' | 'int' | 'number', a trailing '?' means optional. `min`/`max` bound ints and lengths.
const ITEM = /^[a-z0-9_]{1,32}$/;
const need = (cond, msg) => { if (!cond) throw new GameError(400, msg); };

const ROUTES = [
  { method: 'POST', path: '/api/auth/register', auth: false, doc: 'Create an account and receive a token.',
    body: { username: 'string', password: 'string' }, response: { token: 'string', user: 'User' },
    handler({ db, body, ctx }) {
      need(/^[A-Za-z0-9_]{3,20}$/.test(body.username), 'username: 3-20 letters, digits or underscore');
      need(body.password.length >= 8 && body.password.length <= 100, 'password: 8-100 characters');
      const id = tx(db, () => {
        if (db.prepare('SELECT 1 FROM users WHERE username = ?').get(body.username)) throw new GameError(409, 'username taken');
        const uid = Number(db.prepare('INSERT INTO users (username, pw, created_at) VALUES (?, ?, ?)')
          .run(body.username, auth.hashPassword(body.password), Date.now()).lastInsertRowid);
        db.prepare('INSERT INTO wallets (user_id, credits) VALUES (?, ?)').run(uid, ctx.starter.credits);
        for (const [item, n] of Object.entries(ctx.starter.items)) addItem(db, uid, item, n);
        return uid;
      });
      const user = { id: id, username: body.username, role: 'player' };
      return { status: 201, data: { token: auth.sign({ uid: id, name: user.username, role: 'player' }, ctx.secret), user } };
    } },
  { method: 'POST', path: '/api/auth/login', auth: false, doc: 'Exchange credentials for a token.',
    body: { username: 'string', password: 'string' }, response: { token: 'string', user: 'User' },
    handler({ db, body, ctx }) {
      const u = db.prepare('SELECT * FROM users WHERE username = ?').get(body.username);
      if (!u || !auth.checkPassword(body.password, u.pw)) throw new GameError(401, 'wrong username or password');
      return { data: { token: auth.sign({ uid: u.id, name: u.username, role: u.role }, ctx.secret),
                       user: { id: u.id, username: u.username, role: u.role } } };
    } },
  { method: 'GET', path: '/api/me', auth: true, doc: 'The signed-in player: profile, wallet, inventory and guild.',
    response: { user: 'User', credits: 'int', inventory: 'Item[]', guild: 'Guild?' },
    handler({ db, user }) {
      const u = db.prepare('SELECT id, username, role FROM users WHERE id = ?').get(user.uid);
      if (!u) throw new GameError(401, 'unknown user');
      const w = db.prepare('SELECT credits FROM wallets WHERE user_id = ?').get(user.uid);
      const inv = db.prepare('SELECT item, qty FROM inventory WHERE user_id = ? AND qty > 0 ORDER BY item').all(user.uid);
      const g = db.prepare('SELECT g.id, g.name, m.role FROM guild_members m JOIN guilds g ON g.id = m.guild_id WHERE m.user_id = ?').get(user.uid);
      return { data: { user: u, credits: w.credits, inventory: inv, guild: g || null } };
    } },

  { method: 'GET', path: '/api/market/orders', auth: true, doc: 'Open orders for an item, best price first.',
    query: { item: 'string', side: 'string?' }, response: { orders: 'Order[]' },
    handler({ db, query }) {
      need(ITEM.test(query.item || ''), 'item is required');
      const side = query.side === 'sell' ? 'sell' : query.side === 'buy' ? 'buy' : null;
      const rows = db.prepare(`SELECT id, side, item, remaining, price FROM orders WHERE item = ? AND status = 'open'
        ${side ? 'AND side = ?' : ''} ORDER BY price ${side === 'buy' ? 'DESC' : 'ASC'}, id ASC LIMIT 100`).all(...(side ? [query.item, side] : [query.item]));
      return { data: { orders: rows } };
    } },
  { method: 'GET', path: '/api/market/mine', auth: true, doc: 'Your own orders, newest first.', response: { orders: 'Order[]' },
    handler({ db, user }) {
      return { data: { orders: db.prepare('SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC LIMIT 100').all(user.uid) } };
    } },
  { method: 'POST', path: '/api/market/orders', auth: true, doc: 'Place a limit order. Buys escrow credits, sells escrow items; it matches immediately when it crosses.',
    body: { side: 'string', item: 'string', qty: 'int', price: 'int' }, response: { order: 'Order' },
    handler({ db, body, user, ctx }) {
      need(ITEM.test(body.item), 'item: lowercase letters, digits, underscore');
      need(body.qty >= 1 && body.qty <= 1e6 && body.price >= 1 && body.price <= 1e9, 'qty and price out of range');
      const order = placeOrder(db, user.uid, body);
      ctx.events.emit('market', { item: body.item });
      return { status: 201, data: { order } };
    } },
  { method: 'POST', path: '/api/market/orders/:id/cancel', auth: true, doc: 'Cancel an open order and get the escrow back.',
    response: { order: 'Order' },
    handler({ db, params, user }) { return { data: { order: cancelOrder(db, user.uid, Number(params.id)) } }; } },
  { method: 'GET', path: '/api/market/stats', auth: true, doc: 'Last price, 24h volume, best bid and ask.',
    query: { item: 'string' }, response: { item: 'string', last: 'int?', volume24h: 'int', bestBid: 'int?', bestAsk: 'int?' },
    handler({ db, query }) { need(ITEM.test(query.item || ''), 'item is required'); return { data: stats(db, query.item) }; } },
  { method: 'GET', path: '/api/market/history', auth: true, doc: 'Recent trades for an item.',
    query: { item: 'string' }, response: { trades: 'Trade[]' },
    handler({ db, query }) {
      need(ITEM.test(query.item || ''), 'item is required');
      return { data: { trades: db.prepare('SELECT qty, price, created_at FROM trades WHERE item = ? ORDER BY id DESC LIMIT 100').all(query.item) } };
    } },

  { method: 'POST', path: '/api/leaderboard/:board', auth: true, doc: 'Submit a score. Only a personal best is kept. Scores are capped server-side.',
    body: { score: 'int' }, response: { board: 'string', best: 'int', rank: 'int' },
    handler({ db, params, body, user, ctx }) {
      need(ITEM.test(params.board), 'board name: lowercase letters, digits, underscore');
      need(body.score >= 0 && body.score <= ctx.maxScore, `score must be 0-${ctx.maxScore}`);
      db.prepare(`INSERT INTO scores (board, user_id, score, updated_at) VALUES (?, ?, ?, ?)
        ON CONFLICT (board, user_id) DO UPDATE SET score = MAX(score, excluded.score), updated_at = excluded.updated_at`)
        .run(params.board, user.uid, body.score, Date.now());
      const best = db.prepare('SELECT score FROM scores WHERE board = ? AND user_id = ?').get(params.board, user.uid).score;
      const rank = db.prepare('SELECT COUNT(*) + 1 AS r FROM scores WHERE board = ? AND score > ?').get(params.board, best).r;
      return { data: { board: params.board, best, rank } };
    } },
  { method: 'GET', path: '/api/leaderboard/:board', auth: false, doc: 'Top 50 scores on a board.', response: { board: 'string', top: 'Score[]' },
    handler({ db, params }) {
      need(ITEM.test(params.board), 'bad board name');
      return { data: { board: params.board, top: db.prepare(
        'SELECT u.username, s.score FROM scores s JOIN users u ON u.id = s.user_id WHERE s.board = ? ORDER BY s.score DESC, s.updated_at ASC LIMIT 50').all(params.board) } };
    } },

  { method: 'GET', path: '/api/guilds', auth: true, doc: 'All guilds with member counts.', response: { guilds: 'Guild[]' },
    handler({ db }) {
      return { data: { guilds: db.prepare(`SELECT g.id, g.name, COUNT(m.user_id) AS members FROM guilds g
        LEFT JOIN guild_members m ON m.guild_id = g.id GROUP BY g.id ORDER BY members DESC, g.name LIMIT 100`).all() } };
    } },
  { method: 'POST', path: '/api/guilds', auth: true, doc: 'Found a guild and become its owner.', body: { name: 'string' }, response: { guild: 'Guild' },
    handler({ db, body, user }) {
      need(/^[A-Za-z0-9 _-]{3,24}$/.test(body.name), 'guild name: 3-24 letters, digits, space, - or _');
      const g = tx(db, () => {
        if (db.prepare('SELECT 1 FROM guild_members WHERE user_id = ?').get(user.uid)) throw new GameError(409, 'leave your guild first');
        if (db.prepare('SELECT 1 FROM guilds WHERE name = ?').get(body.name)) throw new GameError(409, 'guild name taken');
        const id = Number(db.prepare('INSERT INTO guilds (name, owner_id, created_at) VALUES (?, ?, ?)').run(body.name, user.uid, Date.now()).lastInsertRowid);
        db.prepare("INSERT INTO guild_members (guild_id, user_id, role) VALUES (?, ?, 'owner')").run(id, user.uid);
        return { id, name: body.name, members: 1 };
      });
      return { status: 201, data: { guild: g } };
    } },
  { method: 'POST', path: '/api/guilds/:id/join', auth: true, doc: 'Join a guild.', response: { guild: 'Guild' },
    handler({ db, params, user }) {
      return tx(db, () => {
        const g = db.prepare('SELECT id, name FROM guilds WHERE id = ?').get(Number(params.id));
        if (!g) throw new GameError(404, 'guild not found');
        if (db.prepare('SELECT 1 FROM guild_members WHERE user_id = ?').get(user.uid)) throw new GameError(409, 'already in a guild');
        db.prepare("INSERT INTO guild_members (guild_id, user_id, role) VALUES (?, ?, 'member')").run(g.id, user.uid);
        return { data: { guild: g } };
      });
    } },
  { method: 'POST', path: '/api/guilds/leave', auth: true, doc: 'Leave your guild. An owner passes ownership to the longest-standing member, or the guild is deleted when empty.',
    response: { left: 'bool' },
    handler({ db, user }) {
      return tx(db, () => {
        const m = db.prepare('SELECT guild_id, role FROM guild_members WHERE user_id = ?').get(user.uid);
        if (!m) throw new GameError(409, 'not in a guild');
        db.prepare('DELETE FROM guild_members WHERE user_id = ?').run(user.uid);
        const next = db.prepare('SELECT user_id FROM guild_members WHERE guild_id = ? ORDER BY rowid LIMIT 1').get(m.guild_id);
        if (!next) db.prepare('DELETE FROM guilds WHERE id = ?').run(m.guild_id);
        else if (m.role === 'owner') {
          db.prepare("UPDATE guild_members SET role = 'owner' WHERE user_id = ?").run(next.user_id);
          db.prepare('UPDATE guilds SET owner_id = ? WHERE id = ?').run(next.user_id, m.guild_id);
        }
        return { data: { left: true } };
      });
    } },

  { method: 'GET', path: '/api/health', auth: false, doc: 'Liveness probe.', response: { ok: 'bool', time: 'int' },
    handler() { return { data: { ok: true, time: Date.now() } }; } },
];

module.exports = { ROUTES, GameError };
