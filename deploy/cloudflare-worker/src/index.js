// Prosper licensing on Cloudflare Workers. One Durable Object ("Ledger") owns the SQLite database and runs every request in order.
import { DurableObject } from 'cloudflare:workers';
import { Core, HttpError } from './core.js';
import { Mailer } from './mail.js';
import { Inbox } from './imap.js';
import { buyPage } from './page.js';

const json = (data, status = 200) => new Response(JSON.stringify(data), { status, headers: { 'content-type': 'application/json', 'access-control-allow-origin': '*' } });
const html = (s, status = 200) => new Response(s, { status, headers: { 'content-type': 'text/html; charset=utf-8' } });

export class Ledger extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    const sql = ctx.storage.sql;
    this.core = new Core({ env, mail: new Mailer(env), imap: new Inbox(env),
      db: { all: (q, ...p) => sql.exec(q, ...p).toArray(), run: (q, ...p) => { sql.exec(q, ...p); } } });
  }

  async handle(req) {
    const url = new URL(req.url), path = url.pathname.replace(/\/+$/, '') || '/', m = req.method, c = this.core, origin = this.env.PUBLIC_ORIGIN || url.origin;
    const body = async () => { try { return await req.json(); } catch { return {}; } };
    try {
      if (m === 'OPTIONS') return new Response(null, { status: 204, headers: { 'access-control-allow-origin': '*', 'access-control-allow-headers': 'content-type' } });
      if (path === '/health') return json({ ok: true });
      if ((path === '/' || path === '/buy') && m === 'GET') return html(buyPage());
      if (path === '/info') return json(c.info());
      if (path === '/launch/info') return json(c.launchInfo());
      if (path === '/launch/claim' && m === 'POST') { const r = c.claimLaunch(await body()); await c.flushOutbox(); return json(r); }
      if (path === '/activate' && m === 'POST') return json(await c.activate(await body()));
      if (path === '/verify' && m === 'POST') return json(await c.verify(await body()));
      if (path === '/deactivate' && m === 'POST') return json(c.deactivate(await body()));
      if (path === '/orders' && m === 'POST') { const o = await c.createOrder(await body(), 'bank'); return json({ order: c.publicOrder(o), account: c.account() }); }
      if (path === '/orders/card' && m === 'POST') {
        const o = await c.createOrder(await body(), 'paystack');
        return json({ order: c.publicOrder(o), url: await c.startPaystack(o, origin) });
      }
      const one = /^\/orders\/([a-z0-9]+)$/.exec(path);
      if (one && m === 'GET') {
        let o = c.order(one[1]); if (!o) throw new HttpError(404, 'Order not found');
        if (o.method === 'paystack' && o.status === 'pending') { const r = await c.verifyPaystack(o.id); o = r.order || o; }
        await c.flushOutbox();
        return json(c.publicOrder(o));
      }
      if (path === '/paystack/return') {
        const r = await c.verifyPaystack(url.searchParams.get('reference') || url.searchParams.get('trxref') || '');
        await c.flushOutbox();
        return html(`<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1"><title>Prosper</title><body style="font:16px system-ui;padding:24px;max-width:480px;margin:auto">` +
          (r.status === 'paid' ? '<h2>Paid</h2><p>Thank you. Your PIN has been emailed to you.</p>' : '<h2>Payment not confirmed yet</h2><p>If you were charged, your PIN is emailed as soon as Paystack confirms. Nothing more to do.</p>') +
          `<p><a href="/buy">Back</a></p></body>`);
      }
      if (path.startsWith('/admin/') && m === 'POST') {
        const b = await body(); c.needAdmin(b);
        if (path === '/admin/orders') return json({ orders: c.db.all("SELECT id,tier,term,email,amount_cents,status,method,created_at FROM orders WHERE status='pending' ORDER BY created_at DESC"), unmatched: c.db.all('SELECT * FROM unmatched ORDER BY at DESC LIMIT 20') });
        if (path === '/admin/confirm') { const o = c.confirmOrder(b.order_id); await c.flushOutbox(); return json({ order: c.publicOrder(o), pin: o.pin }); }
        if (path === '/admin/revoke') { const rec = c.pinRec(String(b.pin || '').toUpperCase()); if (!rec) throw new HttpError(404, 'PIN not found'); rec.revoked = true; c.db.run('UPDATE pins SET revoked=1 WHERE pin=?', rec.pin); return json({ revoked: true }); }
        if (path === '/admin/import_pin') { // migrate an existing PIN record
          const t = c.now(), pin = String(b.pin || '').toUpperCase(); if (!pin) throw new HttpError(400, 'pin required');
          c.db.run('INSERT OR REPLACE INTO pins (pin,jti,tier,seats,email,order_id,amount_cents,created_at,paid_until,revoked,machines,reminded_for) VALUES (?,?,?,?,?,?,?,?,?,0,?,0)',
            pin, '', String(b.tier || 'prosper'), Number(b.seats || 1), String(b.email || ''), 'import', 0, t, Number(b.paid_until || t + 30 * 86400), JSON.stringify(b.machines || []));
          return json({ imported: pin });
        }
        if (path === '/admin/poll') return json(await c.poll(origin));
      }
      throw new HttpError(404, 'Not found');
    } catch (e) {
      if (e instanceof HttpError) return json({ detail: e.detail }, e.status);
      return json({ detail: 'Server error' }, 500);
    }
  }
  async tick() { return this.core.poll(''); }
}

// Release downloads: files in /data/home/dl on the same machine, served by a local file server (Range requests work, so phones can resume).
async function download(req, env) {
  const name = new URL(req.url).pathname.slice(4);
  if (!/^[A-Za-z0-9._-]+\.(zip|sha256)$/.test(name) || !['GET', 'HEAD'].includes(req.method)) return json({ detail: 'Not found' }, 404);
  const headers = {};
  for (const h of ['range', 'if-range', 'if-none-match', 'if-modified-since']) if (req.headers.get(h)) headers[h] = req.headers.get(h);
  const src = (env.FILES_URL || 'http://127.0.0.1:3001') + '/' + name;
  const tryFetch = () => fetch(src, { method: req.method, headers, signal: AbortSignal.timeout(15000) }).catch(() => null);
  let r = await tryFetch();
  if ((!r || r.status >= 500 || r.status === 404 && !r.headers.get('content-type')) && env.INSTABOX_KEY && env.INSTABOX_MACHINE) { // box suspended: start it, then retry
    await fetch(`https://api.instabox.sh/v1/machines/${env.INSTABOX_MACHINE}/start`, { method: 'POST',
      headers: { authorization: `Bearer ${env.INSTABOX_KEY}`, 'idempotency-key': 'dl' + Math.floor(Date.now() / 20000), 'content-type': 'application/json' }, body: '{}' }).catch(() => null);
    for (let i = 0; i < 5 && (!r || r.status >= 500); i++) { await new Promise((ok) => setTimeout(ok, 5000)); r = await tryFetch(); }
  }
  if (!r || r.status >= 500) return json({ detail: 'Download server is starting, try again in a minute.' }, 503);
  const out = new Headers();
  for (const h of ['content-type', 'content-length', 'content-range', 'accept-ranges', 'etag', 'last-modified']) if (r.headers.get(h)) out.set(h, r.headers.get(h));
  out.set('content-disposition', `attachment; filename="${name}"`);
  out.set('cache-control', 'public, max-age=300');
  return new Response(r.body, { status: r.status, headers: out });
}

export default {
  fetch: (req, env) => (new URL(req.url).pathname.startsWith('/dl/') ? download(req, env) : env.LEDGER.get(env.LEDGER.idFromName('main')).handle(req)),
  scheduled: (_e, env, ctx) => { ctx.waitUntil(env.LEDGER.get(env.LEDGER.idFromName('main')).tick()); },
};
