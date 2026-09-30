// Limit-order market with escrow. Buy orders lock credits, sell orders lock items, so a trade
// can never overdraw anyone. Price-time priority; the trade prints at the resting order's price
// and the buyer is refunded any difference. All of it runs in one transaction.
const { tx } = require('./db');

class GameError extends Error { constructor(status, message) { super(message); this.status = status; } }

const addCredits = (db, uid, n) => db.prepare('UPDATE wallets SET credits = credits + ? WHERE user_id = ?').run(n, uid);
// Adjust an item count. UPDATE first: an upsert would insert the (negative) delta as the row and trip the CHECK.
function addItem(db, uid, item, n) {
  const r = db.prepare('UPDATE inventory SET qty = qty + ? WHERE user_id = ? AND item = ?').run(n, uid, item);
  if (r.changes === 0) {
    if (n < 0) throw new GameError(400, 'not enough items');
    db.prepare('INSERT INTO inventory (user_id, item, qty) VALUES (?, ?, ?)').run(uid, item, n);
  }
}

function placeOrder(db, uid, { side, item, qty, price }) {
  if (!['buy', 'sell'].includes(side)) throw new GameError(400, 'side must be buy or sell');
  return tx(db, () => {
    if (side === 'buy') {
      const w = db.prepare('SELECT credits FROM wallets WHERE user_id = ?').get(uid);
      if (!w || w.credits < qty * price) throw new GameError(400, 'not enough credits');
      addCredits(db, uid, -qty * price);
    } else {
      const inv = db.prepare('SELECT qty FROM inventory WHERE user_id = ? AND item = ?').get(uid, item);
      if (!inv || inv.qty < qty) throw new GameError(400, 'not enough items');
      addItem(db, uid, item, -qty);
    }
    const id = Number(db.prepare(
      "INSERT INTO orders (user_id, side, item, qty, remaining, price, status, created_at) VALUES (?, ?, ?, ?, ?, ?, 'open', ?)")
      .run(uid, side, item, qty, qty, price, Date.now()).lastInsertRowid);

    const book = side === 'buy'
      ? db.prepare("SELECT * FROM orders WHERE item = ? AND side = 'sell' AND status = 'open' AND price <= ? AND user_id != ? ORDER BY price ASC, id ASC")
      : db.prepare("SELECT * FROM orders WHERE item = ? AND side = 'buy' AND status = 'open' AND price >= ? AND user_id != ? ORDER BY price DESC, id ASC");
    let left = qty;
    for (const rest of book.all(item, price, uid)) {
      if (left === 0) break;
      const fill = Math.min(left, rest.remaining);
      const at = rest.price;
      const buyer = side === 'buy' ? uid : rest.user_id;
      const seller = side === 'buy' ? rest.user_id : uid;
      addItem(db, buyer, item, fill);
      addCredits(db, seller, fill * at);
      if (side === 'buy') addCredits(db, uid, fill * (price - at)); // escrowed at the limit price; a resting buy prints at its own price
      db.prepare('INSERT INTO trades (item, qty, price, buyer_id, seller_id, created_at) VALUES (?, ?, ?, ?, ?, ?)')
        .run(item, fill, at, buyer, seller, Date.now());
      const rr = rest.remaining - fill;
      db.prepare('UPDATE orders SET remaining = ?, status = ? WHERE id = ?').run(rr, rr === 0 ? 'filled' : 'open', rest.id);
      left -= fill;
    }
    db.prepare('UPDATE orders SET remaining = ?, status = ? WHERE id = ?').run(left, left === 0 ? 'filled' : 'open', id);
    return db.prepare('SELECT * FROM orders WHERE id = ?').get(id);
  });
}

function cancelOrder(db, uid, id) {
  return tx(db, () => {
    const o = db.prepare('SELECT * FROM orders WHERE id = ?').get(id);
    if (!o || o.user_id !== uid) throw new GameError(404, 'order not found');
    if (o.status !== 'open') throw new GameError(409, 'order is not open');
    if (o.side === 'buy') addCredits(db, uid, o.remaining * o.price);
    else addItem(db, uid, o.item, o.remaining);
    db.prepare("UPDATE orders SET status = 'cancelled' WHERE id = ?").run(id);
    return db.prepare('SELECT * FROM orders WHERE id = ?').get(id);
  });
}

function stats(db, item) {
  const last = db.prepare('SELECT price FROM trades WHERE item = ? ORDER BY id DESC LIMIT 1').get(item);
  const vol = db.prepare('SELECT COALESCE(SUM(qty), 0) AS v FROM trades WHERE item = ? AND created_at > ?').get(item, Date.now() - 864e5);
  const bid = db.prepare("SELECT MAX(price) AS p FROM orders WHERE item = ? AND side = 'buy' AND status = 'open'").get(item);
  const ask = db.prepare("SELECT MIN(price) AS p FROM orders WHERE item = ? AND side = 'sell' AND status = 'open'").get(item);
  return { item, last: last ? last.price : null, volume24h: vol.v, bestBid: bid.p, bestAsk: ask.p };
}

module.exports = { placeOrder, cancelOrder, stats, GameError, addCredits, addItem };
