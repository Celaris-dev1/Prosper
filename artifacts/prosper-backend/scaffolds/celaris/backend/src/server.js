const http = require('node:http');
const path = require('node:path');
const crypto = require('node:crypto');
const { EventEmitter } = require('node:events');
const express = require('express');
const db_ = require('./db');
const auth = require('./auth');
const { ROUTES, GameError } = require('./routes');
const realtime = require('./realtime');

function checkFields(spec, obj, where) {
  const out = {};
  for (const k of Object.keys(obj)) if (!(k in spec)) throw new GameError(400, `${where}: unknown field '${k}'`);
  for (const [k, t] of Object.entries(spec)) {
    const optional = t.endsWith('?'), type = t.replace('?', '');
    let v = obj[k];
    if (v === undefined || v === '') { if (optional) continue; throw new GameError(400, `${where}: '${k}' is required`); }
    if (type === 'int' || type === 'number') {
      if (typeof v === 'string' && where === 'query') v = Number(v);
      if (typeof v !== 'number' || !Number.isFinite(v) || (type === 'int' && !Number.isInteger(v))) throw new GameError(400, `${where}: '${k}' must be ${type === 'int' ? 'an integer' : 'a number'}`);
    } else if (typeof v !== 'string' || v.length > 200) throw new GameError(400, `${where}: '${k}' must be a string of at most 200 characters`);
    out[k] = v;
  }
  return out;
}

function createApp(opts = {}) {
  const secret = opts.secret || process.env.JWT_SECRET || crypto.randomBytes(32).toString('hex');
  const db = db_.open(opts.dbPath || process.env.DB_PATH || ':memory:');
  const events = new EventEmitter();
  const ctx = { secret, db, events, maxScore: opts.maxScore || 1e9,
    starter: opts.starter || { credits: 1000, items: { ore: 50 } } };
  const app = express();
  app.disable('x-powered-by');
  app.use(express.json({ limit: '100kb' }));
  const origin = opts.allowOrigin || process.env.ALLOW_ORIGIN;
  app.use((req, res, next) => {
    if (origin) { res.set({ 'Access-Control-Allow-Origin': origin, 'Access-Control-Allow-Headers': 'Authorization, Content-Type', 'Access-Control-Allow-Methods': 'GET, POST, OPTIONS' }); }
    if (req.method === 'OPTIONS') return res.sendStatus(204);
    next();
  });

  const hits = new Map(); // crude per-IP limiter for the auth routes
  const limit = (req, res, next) => {
    const now = Date.now(), list = (hits.get(req.ip) || []).filter((t) => now - t < 60000);
    if (list.length >= (opts.authPerMinute || 30)) return res.status(429).json({ error: { message: 'too many attempts, wait a minute' } });
    list.push(now); hits.set(req.ip, list); next();
  };

  for (const r of ROUTES) {
    const mw = [];
    if (r.path.startsWith('/api/auth/')) mw.push(limit);
    app[r.method.toLowerCase()](r.path, ...mw, (req, res) => {
      try {
        let user = null;
        if (r.auth) {
          const h = req.headers.authorization || '';
          user = auth.verify(h.startsWith('Bearer ') ? h.slice(7) : '', secret);
          if (!user) return res.status(401).json({ error: { message: 'sign in first', code: 'AUTH_REQUIRED' } });
        }
        const body = r.body ? checkFields(r.body, req.body || {}, 'body') : {};
        const query = r.query ? checkFields(r.query, req.query || {}, 'query') : {};
        const out = r.handler({ db, body, query, params: req.params, user, ctx });
        res.status(out.status || 200).json(out.data);
      } catch (e) {
        if (e instanceof GameError) return res.status(e.status).json({ error: { message: e.message } });
        console.error(e);
        res.status(500).json({ error: { message: 'server error' } });
      }
    });
  }
  const staticDir = opts.staticDir || process.env.STATIC_DIR;
  if (staticDir) app.use(express.static(path.resolve(staticDir), { setHeaders: (res) => res.set({
    // Godot's web export needs these for threads; harmless otherwise
    'Cross-Origin-Opener-Policy': 'same-origin', 'Cross-Origin-Embedder-Policy': 'require-corp' }) }));
  app.use('/api', (req, res) => res.status(404).json({ error: { message: 'no such endpoint' } }));
  app.use((err, req, res, next) => res.status(400).json({ error: { message: 'bad request' } }));

  const server = http.createServer(app);
  const rt = realtime.attach(server, ctx);
  return {
    app, server, ctx, db, rooms: rt.rooms,
    listen: (port = 0) => new Promise((ok) => server.listen(port, '0.0.0.0', () => ok(server.address().port))),
    close: () => new Promise((ok) => { rt.wss.close(); for (const c of rt.wss.clients) c.terminate(); server.close(() => { db.close(); ok(); }); }),
  };
}

if (require.main === module) {
  const app = createApp();
  app.listen(Number(process.env.PORT) || 3000).then((p) => console.log(`backend listening on :${p}`));
}
module.exports = { createApp };
