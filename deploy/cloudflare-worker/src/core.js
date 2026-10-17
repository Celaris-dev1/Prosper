// The licensing logic: orders, PINs, activation, bank-alert matching, Paystack. A port of deploy/google-apps-script/*.gs.
//
// Storage is SQLite inside a Durable Object. Its API is synchronous, so every check-then-write below runs with nothing able to
// interleave (the job the Apps Script LockService did). Network work (mail, Paystack, IMAP) happens before or after those sections,
// never in the middle; mail goes through an outbox table so a failed send is retried by the next scheduled run.

import { b64url, makeToken, readToken, sha256hex } from './crypto.js';
import { parseAlert, extractPlain, allowedSenders } from './bank.js';

export class HttpError extends Error {
  constructor(status, detail) { super(detail); this.status = status; this.detail = detail; }
}

export const TERMS = { month: [30, 1], year: [365, 10] }; // days, months paid (a year costs ten months)
export const GRACE_DAYS = 3;
export const TOKEN_DAYS = 366;
export const REMIND_DAYS = 5;
const TIERS = ['free', 'pro', 'studio'];
const DEFAULT_PLANS = { prosper: { usd: 25, seats: 1, tier: 'pro' } };
const LEGACY_TIERS = { solo: 'pro', team: 'pro', studio: 'studio', agency: 'studio', enterprise: 'studio', starter: 'free', basic: 'free', personal: 'pro' };

const SCHEMA = [
  `CREATE TABLE IF NOT EXISTS orders (id TEXT PRIMARY KEY, tier TEXT, term TEXT, email TEXT, amount_cents INTEGER, renew_pin TEXT, status TEXT,
     created_at REAL, expires_at REAL, pin TEXT, paid_at REAL, paid_via TEXT, method TEXT, currency TEXT, expected_minor INTEGER)`,
  `CREATE TABLE IF NOT EXISTS pins (pin TEXT PRIMARY KEY, jti TEXT, tier TEXT, seats INTEGER, email TEXT, order_id TEXT, amount_cents INTEGER,
     created_at REAL, paid_until REAL, revoked INTEGER DEFAULT 0, machines TEXT DEFAULT '[]', reminded_for REAL DEFAULT 0)`,
  `CREATE INDEX IF NOT EXISTS pins_jti ON pins (jti)`,
  `CREATE TABLE IF NOT EXISTS seen (message_id TEXT PRIMARY KEY, at REAL)`,
  `CREATE TABLE IF NOT EXISTS unmatched (message_id TEXT PRIMARY KEY, subject TEXT, amounts TEXT, at REAL)`,
  `CREATE TABLE IF NOT EXISTS outbox (id INTEGER PRIMARY KEY AUTOINCREMENT, to_addr TEXT, subject TEXT, text TEXT, html TEXT, tries INTEGER DEFAULT 0, created_at REAL)`,
  `CREATE TABLE IF NOT EXISTS kv (k TEXT PRIMARY KEY, v TEXT)`,
];

function esc(s) { return String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])); }

/**
 * deps: { db: {all(sql,...p), run(sql,...p)}, env, now(): seconds, fetch, mail?: {send(msg)}, imap?: factory returning an inbox reader }
 */
export class Core {
  constructor(deps) {
    this.db = deps.db; this.env = deps.env || {}; this.now = deps.now || (() => Date.now() / 1000);
    // a bare globalThis.fetch called as this.fetch(...) is an illegal invocation in Workers, so wrap it
    this.fetch = deps.fetch || ((...a) => globalThis.fetch(...a)); this.mailer = deps.mail || null; this.imap = deps.imap || null;
    this.polling = false;
    for (const q of SCHEMA) this.db.run(q);
  }

  // ── configuration ──
  prop(k, d = '') { const v = this.env[k]; return v === undefined || v === null || v === '' ? d : String(v); }
  plans() {
    try { return this.env.PLANS_JSON ? JSON.parse(this.env.PLANS_JSON) : DEFAULT_PLANS; } catch { return DEFAULT_PLANS; }
  }
  tierOf(plan) {
    let t = String(plan || 'free').toLowerCase();
    const p = this.plans()[t];
    t = (p && p.tier) || LEGACY_TIERS[t] || t;
    return TIERS.includes(t) ? t : 'free';
  }
  seatsOf(plan) { const p = this.plans()[String(plan).toLowerCase()]; return (p && p.seats) || 1; }

  // ── small storage helpers ──
  order(id) { return this.db.all('SELECT * FROM orders WHERE id=?', String(id || ''))[0] || null; }
  pinRec(pin) { const r = this.db.all('SELECT * FROM pins WHERE pin=?', pin)[0]; return r ? this.#pinOut(r) : null; }
  #pinOut(r) { return { ...r, revoked: !!r.revoked, machines: JSON.parse(r.machines || '[]') }; }
  #savePin(rec) {
    this.db.run('UPDATE pins SET tier=?, seats=?, paid_until=?, revoked=?, machines=?, reminded_for=? WHERE pin=?',
      rec.tier, rec.seats, rec.paid_until, rec.revoked ? 1 : 0, JSON.stringify(rec.machines || []), rec.reminded_for || 0, rec.pin);
  }
  #saveOrder(o) {
    this.db.run('UPDATE orders SET status=?, pin=?, paid_at=?, paid_via=? WHERE id=?', o.status, o.pin || '', o.paid_at || 0, o.paid_via || '', o.id);
  }
  queueMail(to, subject, text, html) {
    this.db.run('INSERT INTO outbox (to_addr, subject, text, html, created_at) VALUES (?,?,?,?,?)', to, subject, text, html || '', this.now());
  }
  notifyOwner(subject, body) {
    const to = this.prop('OWNER_EMAIL') || this.prop('GMAIL_USER');
    if (to) this.queueMail(to, subject, body);
  }

  // ── PINs ──
  newPin() {
    const chars = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
    for (let n = 0; n < 100; n++) {
      const bytes = crypto.getRandomValues(new Uint8Array(12));
      let raw = '';
      for (const b of bytes) raw += chars[b % chars.length];
      const pin = `${raw.slice(0, 4)}-${raw.slice(4, 8)}-${raw.slice(8)}`;
      if (!this.db.all('SELECT 1 FROM pins WHERE pin=?', pin).length) return pin;
    }
    throw new Error('PIN space exhausted');
  }

  // ── orders ──
  expireOrders(t) { this.db.run("UPDATE orders SET status='expired' WHERE status='pending' AND expires_at < ?", t); }

  async ngnPerUsd() {
    const fixed = Number(this.prop('PAYSTACK_NGN_PER_USD'));
    if (fixed > 0) return fixed;
    const hit = this.db.all("SELECT v FROM kv WHERE k='ngn_rate'")[0];
    if (hit) { const [rate, at] = hit.v.split(':').map(Number); if (rate > 0 && this.now() - at < 10800) return rate; }
    try {
      const r = await this.fetch('https://open.er-api.com/v6/latest/USD');
      const rate = Number(((await r.json()).rates || {}).NGN);
      if (r.status === 200 && rate > 100 && rate < 100000) { // a broken feed must never price a plan at 1 naira
        this.db.run("INSERT OR REPLACE INTO kv (k, v) VALUES ('ngn_rate', ?)", `${rate}:${this.now()}`);
        return rate;
      }
    } catch { /* fall through */ }
    return Number(this.prop('PAYSTACK_NGN_FALLBACK')) || 0;
  }

  async createOrder(b, method) {
    method = method === 'paystack' ? 'paystack' : 'bank';
    const tier = String(b.tier || '').toLowerCase(), term = String(b.term || 'month').toLowerCase();
    const plan = this.plans()[tier];
    if (!plan) throw new HttpError(400, `Unknown plan "${tier}". Valid: ${Object.keys(this.plans()).join(', ')}`);
    if (!TERMS[term]) throw new HttpError(400, `Unknown term "${term}". Valid: month, year`);
    const email = String(b.email || '').trim();
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) throw new HttpError(400, 'A valid email address is required: the PIN is sent there.');
    const renewPin = String(b.renew_pin || '').trim().toUpperCase();
    if (renewPin && !this.pinRec(renewPin)) throw new HttpError(400, 'That PIN was not found, so it cannot be renewed.');
    const base = plan.usd * TERMS[term][1] * 100;
    let cur = 'USD', minor = null;
    if (method === 'paystack') {
      cur = this.prop('PAYSTACK_CURRENCY', 'NGN').toUpperCase();
      if (cur === 'NGN') {
        const rate = await this.ngnPerUsd();
        if (!(rate > 0)) throw new HttpError(503, 'Card payment is not available right now: the dollar rate could not be read. Try again shortly.');
        minor = Math.round(base * rate * (1 + Number(this.prop('PAYSTACK_MARKUP_PCT', '0')) / 100));
      } else if (cur === 'USD') minor = base;
      else throw new HttpError(503, 'PAYSTACK_CURRENCY must be NGN or USD.');
    }
    const t = this.now();
    this.expireOrders(t);
    let amount = base;
    if (method === 'bank') { // the cents identify the payment: no two open orders share an amount
      const taken = new Set(this.db.all("SELECT amount_cents FROM orders WHERE status='pending' AND method!='paystack'").map((r) => r.amount_cents));
      const free = [];
      for (let c = 1; c < 100; c++) if (!taken.has(base + c)) free.push(base + c);
      if (!free.length) throw new HttpError(400, 'Too many open orders for this plan right now. Try again in a few hours.');
      amount = free[crypto.getRandomValues(new Uint32Array(1))[0] % free.length];
    }
    const id = 'o' + [...crypto.getRandomValues(new Uint8Array(8))].map((x) => x.toString(16).padStart(2, '0')).join('').slice(0, 15);
    const o = { id, tier, term, email, amount_cents: amount, renew_pin: renewPin, status: 'pending', created_at: t,
      expires_at: t + Number(this.prop('BANK_ORDER_HOURS', '48')) * 3600, pin: '', paid_at: 0, paid_via: '', method, currency: cur,
      expected_minor: minor === null ? amount : minor };
    this.db.run(`INSERT INTO orders (id,tier,term,email,amount_cents,renew_pin,status,created_at,expires_at,pin,paid_at,paid_via,method,currency,expected_minor)
      VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)`, o.id, o.tier, o.term, o.email, o.amount_cents, o.renew_pin, o.status, o.created_at, o.expires_at, o.pin,
      o.paid_at, o.paid_via, o.method, o.currency, o.expected_minor);
    return o;
  }
  publicOrder(o) {
    return { id: o.id, status: o.status, tier: o.tier, term: o.term, amount_usd: (o.amount_cents / 100).toFixed(2), expires_at: o.expires_at, method: o.method || 'bank' };
  }
  account() {
    return { account_holder: this.prop('BANK_ACCOUNT_HOLDER'), account_number: this.prop('BANK_ACCOUNT_NUMBER'), account_type: this.prop('BANK_ACCOUNT_TYPE', 'Checking'),
      ach_routing: this.prop('BANK_ROUTING'), bank_name: this.prop('BANK_NAME'), currency: 'USD' };
  }

  // ── fulfilment (synchronous: nothing can interleave) ──
  fulfil(o, via) {
    const days = TERMS[o.term][0], t = this.now();
    let pin, isNew;
    if (o.renew_pin) {
      const rec = this.pinRec(o.renew_pin);
      pin = o.renew_pin; isNew = false;
      rec.paid_until = Math.max(t, rec.paid_until || 0) + days * 86400;
      rec.tier = this.tierPlan(o.tier); rec.seats = this.seatsOf(o.tier); rec.reminded_for = 0;
      this.#savePin(rec);
    } else {
      pin = this.newPin(); isNew = true;
      // jti is filled in by the caller's async step (sha256 is async); see ensureJti()
      this.db.run(`INSERT INTO pins (pin, jti, tier, seats, email, order_id, amount_cents, created_at, paid_until, revoked, machines, reminded_for)
        VALUES (?,?,?,?,?,?,?,?,?,0,'[]',0)`, pin, '', this.tierPlan(o.tier), this.seatsOf(o.tier), o.email, o.id, o.amount_cents, t, t + days * 86400);
    }
    o.status = 'paid'; o.pin = pin; o.paid_at = t; o.paid_via = via;
    this.#saveOrder(o);
    if (isNew) this.sendPin(o.email, pin, o.tier, this.seatsOf(o.tier), days);
    else this.queueMail(o.email, 'Your Prosper licence is renewed', `Thank you. Your licence ${pin} is paid for another ${days} days.`);
    this.notifyOwner(`Prosper sale: ${o.tier} ${o.term} $${(o.amount_cents / 100).toFixed(2)}`,
      `A ${isNew ? 'new customer' : 'renewal'} paid (${via}).\n\nCustomer: ${o.email}\nPlan: ${o.tier} (${o.term})\nAmount: $${(o.amount_cents / 100).toFixed(2)}\nPIN: ${pin}\nOrder: ${o.id}`);
    return o;
  }
  tierPlan(plan) { return String(plan).toLowerCase(); } // the plan name is stored; the licence tier is derived when a token is made
  sendPin(to, pin, tier, seats, days) {
    const text = `Thank you for buying Prosper ${tier}.\n\nYour activation PIN: ${pin}\n\nOpen Prosper, go to Settings > Activate License and enter it. ` +
      `It works on ${seats} machine(s) and is paid for ${days} days. You will get a reminder before it ends.\n\nQuestions? Email prosper@omucloud.co.\n`;
    const html = `<div style="font:15px/1.5 system-ui,sans-serif"><p>Thank you for buying <b>Prosper ${esc(tier)}</b>.</p><p>Your activation PIN:</p>` +
      `<p style="font:600 22px/1 ui-monospace,monospace;letter-spacing:.06em">${esc(pin)}</p><p>Open Prosper, go to <b>Settings &gt; Activate License</b> and enter it. ` +
      `It works on ${seats} machine(s) and is paid for ${days} days. You will get a reminder before it ends.</p><p>Questions? Email <a href="mailto:prosper@omucloud.co">prosper@omucloud.co</a>.</p></div>`;
    this.queueMail(to, `Your Prosper ${tier.charAt(0).toUpperCase() + tier.slice(1)} License PIN`, text, html);
  }
  async ensureJti() { // fills the token id of any PIN that does not have one yet
    for (const r of this.db.all("SELECT pin FROM pins WHERE jti='' OR jti IS NULL")) {
      this.db.run('UPDATE pins SET jti=? WHERE pin=?', (await sha256hex(r.pin)).slice(0, 20), r.pin);
    }
  }

  // ── bank alerts ──
  processAlert(a) {
    const t = this.now();
    if (this.db.all('SELECT 1 FROM seen WHERE message_id=?', a.message_id).length) return { status: 'duplicate' };
    if (!a.trusted) return { status: 'ignored', reason: a.reason }; // not remembered: a forged mail must not burn a real message's id
    this.db.run('INSERT INTO seen (message_id, at) VALUES (?,?)', a.message_id, t);
    if (!a.credit || !a.amounts.length) return { status: 'ignored', reason: 'not an incoming-money alert' };
    this.expireOrders(t);
    const pending = new Map(this.db.all("SELECT * FROM orders WHERE status='pending' AND method!='paystack'").map((o) => [o.amount_cents, o]));
    const hits = a.amounts.filter((x) => pending.has(x));
    if (hits.length === 1) { const o = this.fulfil(pending.get(hits[0]), 'email:' + a.message_id); return { status: 'paid', order: o.id, pin: o.pin }; }
    this.db.run('INSERT INTO unmatched (message_id, subject, amounts, at) VALUES (?,?,?,?)', a.message_id, a.subject, JSON.stringify(a.amounts), t);
    this.notifyOwner('Prosper: bank deposit that matches no order',
      `Amounts seen: ${a.amounts.map((x) => '$' + (x / 100).toFixed(2)).join(', ')}\nSubject: ${a.subject}\n\nNobody opened an order for this amount, the order expired, or fees changed the amount in transit.\n` +
      'If it is a real sale, approve it with the admin_confirm call (admin_orders lists open orders).');
    return { status: 'unmatched' };
  }

  // ── activation (what a Prosper install calls) ──
  async activate(b) {
    const pin = String(b.pin || '').trim().toUpperCase(), machine = String(b.machine_id || '').trim();
    if (!pin || !machine) throw new HttpError(400, 'pin and machine_id are required');
    await this.ensureJti();
    const rec = this.pinRec(pin);
    if (!rec) throw new HttpError(404, 'PIN not found');
    if (rec.revoked) throw new HttpError(403, 'This PIN was revoked. Contact support.');
    const t = this.now();
    if (this.termOver(rec, t)) throw new HttpError(403, "This licence's paid term has ended. Renew it, then try again.");
    const machines = rec.machines;
    let added = false;
    if (!machines.includes(machine)) {
      if (machines.length >= (rec.seats || 1)) throw new HttpError(403, `All ${rec.seats || 1} seat(s) of this licence are in use. Deactivate one machine first.`);
      machines.push(machine); rec.machines = machines; this.#savePin(rec); added = true;
    }
    const iat = Math.floor(t);
    const claims = { customer: b.customer_name || rec.email, tier: this.tierOf(rec.tier), plan: rec.tier, seats: rec.seats || 1, machine_id: machine,
      jti: (await sha256hex(pin)).slice(0, 20), iat, exp: iat + TOKEN_DAYS * 86400 };
    try {
      return { token: await makeToken(claims, this.env.LICENSE_PRIVATE_KEY), tier: claims.tier, plan: claims.plan, customer: claims.customer, expires: claims.exp };
    } catch (e) { // do not keep a seat the customer never received a licence for
      if (added) { rec.machines = rec.machines.filter((m) => m !== machine); this.#savePin(rec); }
      throw new HttpError(503, 'The licence service is not fully set up (signing key).');
    }
  }
  termOver(rec, t) { return !!rec.paid_until && t > rec.paid_until + GRACE_DAYS * 86400; }
  async verify(b) {
    await this.ensureJti();
    const claims = await readToken(b.token, this.env.LICENSE_PRIVATE_KEY).catch(() => null);
    if (!claims) return { valid: false, revoked: false, reason: 'token invalid' };
    if (claims.exp && claims.exp < this.now()) return { valid: false, revoked: false, reason: 'token expired' };
    const r = this.db.all('SELECT * FROM pins WHERE jti=?', claims.jti)[0];
    if (!r) return { valid: false, revoked: false, reason: 'unknown licence' };
    const rec = this.#pinOut(r);
    if (rec.revoked) return { valid: false, revoked: true, reason: 'revoked' };
    if (this.termOver(rec, this.now())) return { valid: false, revoked: false, reason: 'paid term ended' };
    if (claims.machine_id && !rec.machines.includes(claims.machine_id)) return { valid: false, revoked: false, reason: 'this machine was deactivated' };
    return { valid: true, revoked: false, reason: '' };
  }
  deactivate(b) {
    const pin = String(b.pin || '').trim().toUpperCase(), machine = String(b.machine_id || '').trim();
    const rec = this.pinRec(pin);
    if (!rec) return { freed: false };
    rec.machines = rec.machines.filter((m) => m !== machine);
    this.#savePin(rec);
    return { freed: true };
  }

  // ── Paystack ──
  async paystack(path, payload) {
    const key = this.prop('PAYSTACK_SECRET_KEY');
    if (!key) throw new HttpError(503, 'Card payment is not set up yet.');
    const opts = { method: payload ? 'POST' : 'GET', headers: { Authorization: `Bearer ${key}`, ...(payload ? { 'content-type': 'application/json' } : {}) } };
    if (payload) opts.body = JSON.stringify(payload);
    const r = await this.fetch('https://api.paystack.co' + path, opts);
    let body = {}; try { body = await r.json(); } catch { /* not JSON */ }
    return { code: r.status, body };
  }
  async startPaystack(o, origin) {
    const res = await this.paystack('/transaction/initialize', { email: o.email, amount: o.expected_minor, currency: o.currency, reference: o.id,
      callback_url: origin + '/paystack/return', metadata: { order_id: o.id, tier: o.tier, term: o.term } });
    if (!res.body.status || !res.body.data) throw new HttpError(502, 'Paystack: ' + (res.body.message || 'could not start the payment'));
    return res.body.data.authorization_url;
  }
  /** Ask Paystack whether this reference was paid; pay the order only if amount, currency and reference all match. */
  async verifyPaystack(ref) {
    let o = this.order(ref);
    if (!o || o.method !== 'paystack') return { status: 'unknown' };
    if (o.status === 'paid') return { status: 'paid', order: o };
    if (o.status !== 'pending') return { status: o.status, order: o };
    const res = await this.paystack('/transaction/verify/' + encodeURIComponent(o.id));
    const d = res.body && res.body.data;
    if (!res.body.status || !d || d.status !== 'success') return { status: 'pending', order: o };
    if (d.reference !== o.id || String(d.currency).toUpperCase() !== o.currency || Number(d.amount) < o.expected_minor) {
      this.notifyOwner('Prosper: a Paystack payment does not match its order',
        `Order ${o.id} expected ${o.expected_minor} ${o.currency} but Paystack reports ${d.amount} ${d.currency}. Check it in the Paystack dashboard; approve with admin_confirm if it is fine.`);
      return { status: 'mismatch', order: o };
    }
    o = this.order(o.id); // re-read: another request may have paid it while we waited on Paystack
    if (o.status === 'paid') return { status: 'paid', order: o };
    return { status: 'paid', order: this.fulfil(o, 'paystack:' + (d.id || o.id)) };
  }
  async checkPaystackPending() {
    if (!this.prop('PAYSTACK_SECRET_KEY')) return 0;
    let n = 0;
    const rows = this.db.all("SELECT id FROM orders WHERE method='paystack' AND status='pending' AND expires_at > ? ORDER BY created_at DESC LIMIT 20", this.now());
    for (const r of rows) { try { if ((await this.verifyPaystack(r.id)).status === 'paid') n++; } catch { /* next run retries */ } }
    return n;
  }

  // ── background work ──
  async flushOutbox() {
    if (!this.mailer) return 0;
    let sent = 0;
    for (const m of this.db.all('SELECT * FROM outbox ORDER BY id LIMIT 20')) {
      try {
        await this.mailer.send({ to: m.to_addr, subject: m.subject, text: m.text, html: m.html || undefined });
        this.db.run('DELETE FROM outbox WHERE id=?', m.id); sent++;
      } catch {
        if (m.tries + 1 >= 30) this.db.run('DELETE FROM outbox WHERE id=?', m.id);
        else this.db.run('UPDATE outbox SET tries=tries+1 WHERE id=?', m.id);
      }
    }
    return sent;
  }
  queueRenewalReminders(origin) {
    const t = this.now();
    let n = 0;
    for (const r of this.db.all('SELECT * FROM pins WHERE revoked=0 AND paid_until > ? AND paid_until - ? <= ?', t, t, REMIND_DAYS * 86400)) {
      if (r.reminded_for === r.paid_until) continue;
      this.queueMail(r.email, 'Your Prosper licence ends soon',
        `Your Prosper licence ${r.pin} is paid until ${new Date(r.paid_until * 1000).toDateString()}.\n\nTo renew, open ${origin}/buy and enter your PIN under "Renewing?".\n`);
      this.db.run('UPDATE pins SET reminded_for=? WHERE pin=?', r.paid_until, r.pin); n++;
    }
    return n;
  }
  /** One pass: read the bank's mail, match payments, check card payments, send queued mail. */
  async poll(origin = '') {
    if (this.polling) return { skipped: true };
    this.polling = true;
    const results = [];
    try {
      if (this.imap && this.prop('GMAIL_USER') && this.prop('GMAIL_APP_PASSWORD')) {
        try {
          for (const raw of await this.imap.recent(allowedSenders(this.env))) {
            try { results.push(this.processAlert(parseAlert(raw.source, extractPlain(raw.source), raw.id, this.env))); } catch (e) { results.push({ status: 'error', reason: String(e) }); }
          }
        } catch (e) { results.push({ status: 'imap_error', reason: String(e) }); }
      }
      try { await this.checkPaystackPending(); } catch { /* retried next run */ }
      this.queueRenewalReminders(origin);
      await this.flushOutbox();
    } finally { this.polling = false; }
    return { results };
  }

  // ── admin ──
  needAdmin(b) {
    const secret = this.prop('ADMIN_SECRET');
    if (!secret) throw new HttpError(503, 'ADMIN_SECRET is not set; admin calls are disabled.');
    const given = String(b.secret || '');
    let diff = given.length ^ secret.length;
    for (let i = 0; i < Math.min(given.length, secret.length); i++) diff |= given.charCodeAt(i) ^ secret.charCodeAt(i);
    if (diff !== 0) throw new HttpError(401, 'Unauthorized');
  }
  confirmOrder(id) {
    const o = this.order(id);
    if (!o) throw new HttpError(404, 'Order not found');
    if (o.status === 'paid') return o;
    return this.fulfil(o, 'owner');
  }
  // ── launch offer: one shared code, first LAUNCH_CAP claims, each PIN runs LAUNCH_DAYS from its own claim ──
  launchInfo() {
    const cap = Number(this.prop('LAUNCH_CAP', '100')), on = !!this.prop('LAUNCH_CODE');
    const used = this.db.all("SELECT COUNT(*) n FROM pins WHERE order_id='launch'")[0].n;
    return { cap: on ? cap : 0, left: on ? Math.max(0, cap - used) : 0, days: Number(this.prop('LAUNCH_DAYS', '60')) };
  }
  claimLaunch(b) {
    const code = String(b.code || '').trim().toUpperCase(), email = String(b.email || '').trim().toLowerCase();
    if (!this.prop('LAUNCH_CODE') || code !== this.prop('LAUNCH_CODE').toUpperCase()) throw new HttpError(400, 'That code is not valid.');
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) throw new HttpError(400, 'Enter a valid email.');
    const { left, days } = this.launchInfo();
    if (left <= 0) throw new HttpError(410, 'The launch offer is full. All spots have been claimed.');
    if (this.db.all("SELECT 1 FROM pins WHERE order_id='launch' AND lower(email)=?", email).length) throw new HttpError(409, 'This email has already claimed the launch offer.');
    const t = this.now(), pin = this.newPin(), plan = Object.keys(this.plans())[0];
    this.db.run(`INSERT INTO pins (pin, jti, tier, seats, email, order_id, amount_cents, created_at, paid_until, revoked, machines, reminded_for)
      VALUES (?,?,?,?,?,'launch',0,?,?,0,'[]',0)`, pin, '', this.tierPlan(plan), this.seatsOf(plan), email, t, t + days * 86400);
    const text = `Welcome to the Prosper launch offer.\n\nYour activation PIN: ${pin}\n\nOpen Prosper, go to Settings > Activate License and enter it. ` +
      `It works on 1 machine and is free for ${days} days from today. Nothing is charged automatically.\n\nQuestions? Email prosper@omucloud.co.\n`;
    this.queueMail(email, 'Your Prosper launch PIN', text);
    this.notifyOwner('Prosper launch claim', `${email} claimed ${pin}. ${left - 1} spots left.`);
    return { pin, days, left: left - 1 };
  }
  info() {
    const acct = this.account(), plans = {};
    for (const [k, p] of Object.entries(this.plans())) plans[k] = { month_usd: p.usd, year_usd: p.usd * TERMS.year[1] };
    return { configured: !!(acct.account_number && acct.ach_routing), account: acct, plans, card: !!this.prop('PAYSTACK_SECRET_KEY'),
      card_currency: this.prop('PAYSTACK_CURRENCY', 'NGN').toUpperCase() };
  }
}
export { b64url };
