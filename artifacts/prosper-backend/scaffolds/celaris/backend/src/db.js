// One SQLite file, opened with Node's built-in node:sqlite (no native build step).
const { DatabaseSync } = require('node:sqlite');

const SCHEMA = `
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY, username TEXT NOT NULL UNIQUE COLLATE NOCASE, pw TEXT NOT NULL,
  role TEXT NOT NULL DEFAULT 'player', created_at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS wallets (user_id INTEGER PRIMARY KEY REFERENCES users(id), credits INTEGER NOT NULL DEFAULT 0 CHECK (credits >= 0));
CREATE TABLE IF NOT EXISTS inventory (
  user_id INTEGER NOT NULL REFERENCES users(id), item TEXT NOT NULL, qty INTEGER NOT NULL CHECK (qty >= 0),
  PRIMARY KEY (user_id, item));
CREATE TABLE IF NOT EXISTS orders (
  id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), side TEXT NOT NULL CHECK (side IN ('buy','sell')),
  item TEXT NOT NULL, qty INTEGER NOT NULL, remaining INTEGER NOT NULL, price INTEGER NOT NULL,
  status TEXT NOT NULL DEFAULT 'open', created_at INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS orders_book ON orders (item, side, status, price);
CREATE TABLE IF NOT EXISTS trades (
  id INTEGER PRIMARY KEY, item TEXT NOT NULL, qty INTEGER NOT NULL, price INTEGER NOT NULL,
  buyer_id INTEGER NOT NULL, seller_id INTEGER NOT NULL, created_at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS scores (
  board TEXT NOT NULL, user_id INTEGER NOT NULL REFERENCES users(id), score INTEGER NOT NULL, updated_at INTEGER NOT NULL,
  PRIMARY KEY (board, user_id));
CREATE TABLE IF NOT EXISTS guilds (
  id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE COLLATE NOCASE, owner_id INTEGER NOT NULL, created_at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS guild_members (
  guild_id INTEGER NOT NULL REFERENCES guilds(id), user_id INTEGER NOT NULL UNIQUE REFERENCES users(id),
  role TEXT NOT NULL DEFAULT 'member', PRIMARY KEY (guild_id, user_id));
CREATE TABLE IF NOT EXISTS chat_log (
  id INTEGER PRIMARY KEY, channel TEXT NOT NULL, user_id INTEGER NOT NULL, text TEXT NOT NULL, created_at INTEGER NOT NULL);
`;

function open(path = ':memory:') {
  const db = new DatabaseSync(path);
  db.exec('PRAGMA foreign_keys = ON;');
  if (path !== ':memory:') db.exec('PRAGMA journal_mode = WAL;');
  db.exec(SCHEMA);
  return db;
}

// Run fn inside one transaction; any throw rolls everything back.
function tx(db, fn) {
  db.exec('BEGIN IMMEDIATE');
  try { const out = fn(); db.exec('COMMIT'); return out; }
  catch (e) { db.exec('ROLLBACK'); throw e; }
}

module.exports = { open, tx };
