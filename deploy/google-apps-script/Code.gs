/**
 * Prosper licensing on Google Apps Script: sell by bank transfer, issue PINs, activate licences. Free, no server, no card.
 *
 * What it does (the same job as core/bank_transfer.py + core/activation_server.py, inside your own Google account):
 *   1. A customer opens the Web App link, picks a plan and gets an exact amount to send to your bank account (plan price + 1..99 cents).
 *   2. Your bank (Grey) emails you "money received". Every minute this script reads those emails from YOUR Gmail inbox, checks the mail is
 *      genuinely from the bank (sender domain + a DKIM pass that Gmail recorded), and matches the amount to an open order.
 *   3. It emails the customer their PIN and emails YOU that a sale happened.
 *   4. Prosper installs call this Web App to activate a PIN (signed licence token, RS256) and to re-check it every 72 hours.
 *
 * SET UP: see README.md in this folder. Everything secret lives in Project Settings > Script properties, never in this file.
 *
 * Script properties:
 *   LICENSE_PRIVATE_KEY   PKCS#8 PEM ("-----BEGIN PRIVATE KEY-----"), the key whose public half is core/license_public_key.pem
 *   ADMIN_SECRET          long random string for the admin calls (setup() makes one if empty)
 *   BANK_ACCOUNT_HOLDER, BANK_ACCOUNT_NUMBER, BANK_ROUTING, BANK_ACCOUNT_TYPE, BANK_NAME   shown to customers
 *   OWNER_EMAIL           where sale emails go (default: the account that runs the script)
 *   BANK_ALERT_SENDERS    comma list of sender domains (default grey.co)
 *   BANK_CREDIT_WORDS     words marking an incoming-money alert (default received,credited,deposit,incoming,payment from)
 *   BANK_REQUIRE_DKIM     "0" only while testing (default on)
 *   BANK_ORDER_HOURS      how long an order stays open (default 48)
 *   PAYSTACK_SECRET_KEY   sk_test_... / sk_live_...: turns on "Pay by card" (Paystack)
 *   PAYSTACK_CURRENCY     NGN (default) or USD (only if Paystack enabled USD for your business)
 *   PAYSTACK_NGN_PER_USD  empty or "auto" (default): the live dollar-to-naira rate is fetched (cached for a few hours); a number fixes the rate instead
 *   PAYSTACK_NGN_FALLBACK naira per dollar to use only when the live rate cannot be fetched
 *   PAYSTACK_MARKUP_PCT   optional percent added to cover Paystack's fee and rate drift (default 0)
 *   SHEET_ID              the spreadsheet that holds the data (setup() creates it)
 */

var PRICES_USD = { solo: 49, team: 249, studio: 749, agency: 1999 };
var SEATS = { solo: 1, team: 5, studio: 20, agency: 100, enterprise: 999 };
var PLAN_TIERS = { solo: 'pro', team: 'pro', studio: 'studio', agency: 'studio', enterprise: 'studio', starter: 'free', basic: 'free', personal: 'pro' };
var TIERS = ['free', 'pro', 'studio'];
var TERMS = { month: [30, 1], year: [365, 10] };   // days, months paid (a year costs ten months)
var GRACE_DAYS = 3;
var TOKEN_DAYS = 366;
var REMIND_DAYS = 5;

// Sheet layout. Every cell is stored as text (so an id like 12e45 is never turned into a number); TYPES says how to read a column back.
var SCHEMA = {
  orders: ['id', 'tier', 'term', 'email', 'amount_cents', 'renew_pin', 'status', 'created_at', 'expires_at', 'pin', 'paid_at', 'paid_via', 'method', 'currency', 'expected_minor'],
  pins: ['pin', 'tier', 'seats', 'email', 'order_id', 'amount_cents', 'created_at', 'paid_until', 'revoked', 'machines', 'reminded_for'],
  seen: ['message_id', 'at'],
  unmatched: ['message_id', 'subject', 'amounts', 'at']
};
var TYPES = {
  amount_cents: 'n', expected_minor: 'n', seats: 'n', created_at: 'n', expires_at: 'n', paid_at: 'n', paid_until: 'n', reminded_for: 'n', at: 'n',
  revoked: 'b', machines: 'j', amounts: 'j'
};

// ── configuration ─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
function prop_(k, d) {
  var v = PropertiesService.getScriptProperties().getProperty(k);
  return (v === null || v === undefined || v === '') ? (d === undefined ? '' : d) : v;
}
function nowSec_() { return Date.now() / 1000; }

// ── storage (a Google Sheet) ──────────────────────────────────────────────────────────────────────────────────────────────────────────────
function book_() {
  var id = prop_('SHEET_ID');
  if (!id) throw new Error('Run setup() once: it creates the spreadsheet.');
  return SpreadsheetApp.openById(id);
}
function sheet_(name) {
  var ss = book_();
  var sh = ss.getSheetByName(name);
  if (!sh) {
    sh = ss.insertSheet(name);
    var cols = SCHEMA[name];
    sh.getRange(1, 1, sh.getMaxRows(), cols.length).setNumberFormat('@');   // plain text everywhere
    sh.getRange(1, 1, 1, cols.length).setValues([cols]);
  }
  return sh;
}
function fromCell_(col, v) {
  var t = TYPES[col] || 's';
  if (t === 'n') return v === '' || v === null ? 0 : Number(v);
  if (t === 'b') return v === true || String(v).toLowerCase() === 'true';
  if (t === 'j') { try { return v === '' ? [] : JSON.parse(v); } catch (e) { return []; } }
  return v === null || v === undefined ? '' : String(v);
}
function toCell_(col, v) {
  var t = TYPES[col] || 's';
  if (t === 'j') return JSON.stringify(v === undefined ? [] : v);
  if (v === null || v === undefined) return '';
  return String(v);
}
function rows_(name) {
  var sh = sheet_(name), cols = SCHEMA[name], last = sh.getLastRow();
  if (last < 2) return [];
  var vals = sh.getRange(2, 1, last - 1, cols.length).getValues();
  return vals.map(function (r, i) {
    var o = { _row: i + 2 };
    cols.forEach(function (c, j) { o[c] = fromCell_(c, r[j]); });
    return o;
  });
}
function append_(name, obj) {
  var cols = SCHEMA[name];
  sheet_(name).appendRow(cols.map(function (c) { return toCell_(c, obj[c]); }));
}
function save_(name, obj) {
  var cols = SCHEMA[name];
  sheet_(name).getRange(obj._row, 1, 1, cols.length).setValues([cols.map(function (c) { return toCell_(c, obj[c]); })]);
}
function locked_(fn) {
  var lock = LockService.getScriptLock();
  lock.waitLock(25000);
  try { return fn(); } finally { lock.releaseLock(); }
}

// ── tiers, PINs, tokens ───────────────────────────────────────────────────────────────────────────────────────────────────────────────────
function normaliseTier_(t) {
  t = String(t || 'free').toLowerCase();
  t = PLAN_TIERS[t] || t;
  return TIERS.indexOf(t) >= 0 ? t : 'free';
}
function newPin_() {
  var chars = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789', existing = {};
  rows_('pins').forEach(function (p) { existing[p.pin] = true; });
  for (var n = 0; n < 100; n++) {
    var raw = '';
    for (var i = 0; i < 12; i++) raw += chars.charAt(Math.floor(Math.random() * chars.length));
    var pin = raw.slice(0, 4) + '-' + raw.slice(4, 8) + '-' + raw.slice(8);
    if (!existing[pin]) return pin;
  }
  throw new Error('PIN space exhausted');
}
function jti_(pin) {
  var bytes = Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, pin);
  return bytes.map(function (b) { return ('0' + (b & 0xff).toString(16)).slice(-2); }).join('').slice(0, 20);
}
function b64url_(bytesOrString) {
  var s = typeof bytesOrString === 'string' ? Utilities.base64EncodeWebSafe(bytesOrString, Utilities.Charset.UTF_8) : Utilities.base64EncodeWebSafe(bytesOrString);
  return s.replace(/=+$/, '');
}
function signRs256_(signingInput) {
  var key = prop_('LICENSE_PRIVATE_KEY');
  if (!key) throw new Error('LICENSE_PRIVATE_KEY is not set');
  return b64url_(Utilities.computeRsaSha256Signature(signingInput, key.replace(/\\n/g, '\n')));
}
function makeToken_(claims) {
  var head = b64url_(JSON.stringify({ alg: 'RS256', typ: 'JWT' }));
  var body = b64url_(JSON.stringify(claims));
  var input = head + '.' + body;
  return input + '.' + signRs256_(input);
}
// RSA PKCS#1 v1.5 signatures are deterministic, so "is this token one I signed?" = "does re-signing give the same signature?".
function readToken_(token) {
  var parts = String(token || '').split('.');
  if (parts.length !== 3) return null;
  try {
    if (signRs256_(parts[0] + '.' + parts[1]) !== parts[2]) return null;
    var json = Utilities.newBlob(Utilities.base64DecodeWebSafe(parts[1])).getDataAsString();
    return JSON.parse(json);
  } catch (e) { return null; }
}
function termOver_(rec, t) { return !!rec.paid_until && t > rec.paid_until + GRACE_DAYS * 86400; }

// ── orders ────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
function expireOrders_(t) {
  rows_('orders').forEach(function (o) {
    if (o.status === 'pending' && o.expires_at < t) { o.status = 'expired'; save_('orders', o); }
  });
}
function createOrder_(tier, email, term, renewPin, method) {
  method = method === 'paystack' ? 'paystack' : 'bank';
  tier = String(tier || '').toLowerCase(); term = String(term || 'month').toLowerCase();
  if (!PRICES_USD[tier]) throw httpErr_(400, 'Unknown plan "' + tier + '". Valid: ' + Object.keys(PRICES_USD).join(', '));
  if (!TERMS[term]) throw httpErr_(400, 'Unknown term "' + term + '". Valid: month, year');
  email = String(email || '').trim();
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) throw httpErr_(400, 'A valid email address is required: the PIN is sent there.');
  renewPin = String(renewPin || '').trim().toUpperCase();
  if (renewPin && !rows_('pins').filter(function (p) { return p.pin === renewPin; }).length) throw httpErr_(400, 'That PIN was not found, so it cannot be renewed.');
  return locked_(function () {
    var t = nowSec_();
    expireOrders_(t);
    var taken = {};
    rows_('orders').forEach(function (o) { if (o.status === 'pending' && o.method !== 'paystack') taken[o.amount_cents] = true; });
    var base = PRICES_USD[tier] * TERMS[term][1] * 100, free = [];
    var cur = 'USD', minor;
    if (method === 'paystack') {
      // a card payment is matched by its Paystack reference, so the price is exact (no identifying cents)
      cur = prop_('PAYSTACK_CURRENCY', 'NGN').toUpperCase();
      if (cur === 'NGN') {
        var rate = ngnPerUsd_();
        if (!(rate > 0)) throw httpErr_(503, 'Card payment is not available right now: the dollar rate could not be read. Try again shortly.');
        minor = Math.round(base * rate * (1 + Number(prop_('PAYSTACK_MARKUP_PCT', '0')) / 100));
      } else if (cur === 'USD') minor = base;
      else throw httpErr_(503, 'PAYSTACK_CURRENCY must be NGN or USD.');
      free = [base];
    } else {
      for (var c = 1; c < 100; c++) if (!taken[base + c]) free.push(base + c);
      minor = null;
    }
    if (!free.length) throw httpErr_(400, 'Too many open orders for this plan right now. Try again in a few hours.');
    var amount = free[Math.floor(Math.random() * free.length)];
    var o = { id: 'o' + Utilities.getUuid().replace(/-/g, '').slice(0, 15), tier: tier, term: term, email: email, amount_cents: amount,
              renew_pin: renewPin, status: 'pending', created_at: t, expires_at: t + Number(prop_('BANK_ORDER_HOURS', '48')) * 3600, pin: '', paid_at: 0, paid_via: '',
              method: method, currency: cur, expected_minor: minor === null ? amount : minor };
    append_('orders', o);
    return o;
  });
}
function orderById_(id) { return rows_('orders').filter(function (o) { return o.id === id; })[0] || null; }
function publicOrder_(o) {
  return { id: o.id, status: o.status, tier: o.tier, term: o.term, amount_usd: (o.amount_cents / 100).toFixed(2), expires_at: o.expires_at, method: o.method || 'bank' };
}
function account_() {
  return { account_holder: prop_('BANK_ACCOUNT_HOLDER'), account_number: prop_('BANK_ACCOUNT_NUMBER'), account_type: prop_('BANK_ACCOUNT_TYPE', 'Checking'),
           ach_routing: prop_('BANK_ROUTING'), bank_name: prop_('BANK_NAME'), currency: 'USD' };
}

// ── bank alerts ───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
var AMOUNT_RE_ = /(?:USD|US\$|\$)\s?([0-9]{1,3}(?:,[0-9]{3})+(?:\.[0-9]{1,2})?|[0-9]+(?:\.[0-9]{1,2})?)|([0-9]{1,3}(?:,[0-9]{3})*\.[0-9]{2})\s?(?:USD)\b/ig;
var NOT_THE_PAYMENT_ = /balance|fee|limit|available|charge/i;
function toCents_(s) { var n = Math.round(parseFloat(String(s).replace(/,/g, '')) * 100); return isNaN(n) ? null : n; }
function amountsIn_(text) {
  var out = [];
  String(text).split(/\r?\n/).forEach(function (line) {
    if (NOT_THE_PAYMENT_.test(line)) return;
    var m; AMOUNT_RE_.lastIndex = 0;
    while ((m = AMOUNT_RE_.exec(line)) !== null) {
      var c = toCents_(m[1] || m[2]);
      if (c !== null && out.indexOf(c) < 0) out.push(c);
    }
  });
  return out;
}
function allowedSenders_() {
  return prop_('BANK_ALERT_SENDERS', 'grey.co').split(',').map(function (s) { return s.trim().toLowerCase().replace(/^@/, ''); }).filter(Boolean);
}
function domainOk_(domain, allowed) {
  domain = String(domain).toLowerCase().replace(/^\.|\.$/g, '');
  return allowed.some(function (a) { return domain === a || domain.slice(-(a.length + 1)) === '.' + a; });
}
function headerBlock_(raw) {
  var i = raw.search(/\r?\n\r?\n/);
  return (i < 0 ? raw : raw.slice(0, i)).replace(/\r?\n[ \t]+/g, ' ');   // unfold continuation lines
}
function authenticated_(headers, allowed) {
  var m, re = /^Authentication-Results:\s*(.*)$/igm;
  while ((m = re.exec(headers)) !== null) {
    var h = m[1].toLowerCase(), x;
    var dk = /dkim=pass[^;]*?header\.(?:d|i)=@?([a-z0-9.\-]+)/g;
    while ((x = dk.exec(h)) !== null) if (domainOk_(x[1], allowed)) return true;
    var dm = /dmarc=pass[^;]*?header\.from=([a-z0-9.\-]+)/g;
    while ((x = dm.exec(h)) !== null) if (domainOk_(x[1], allowed)) return true;
  }
  return false;
}
/** raw = the whole message source; plain = its readable text. Returns what the alert says and whether it can be trusted. */
function parseAlert_(raw, plain, fallbackId) {
  var headers = headerBlock_(raw), allowed = allowedSenders_();
  var from = (/^From:\s*(.*)$/im.exec(headers) || [, ''])[1];
  var addr = ((/<([^>]+)>/.exec(from) || [, from])[1] || '').trim().toLowerCase();
  var subject = (/^Subject:\s*(.*)$/im.exec(headers) || [, ''])[1];
  var mid = ((/^Message-ID:\s*(.*)$/im.exec(headers) || [, ''])[1] || '').trim() || fallbackId;
  var text = subject + '\n' + plain;
  var words = prop_('BANK_CREDIT_WORDS', 'received,credited,deposit,incoming,payment from').split(',').map(function (w) { return w.trim().toLowerCase(); }).filter(Boolean);
  var lower = text.toLowerCase();
  var out = { message_id: mid, sender: addr, subject: subject, amounts: amountsIn_(text), credit: words.some(function (w) { return lower.indexOf(w) >= 0; }), trusted: false, reason: '' };
  if (!domainOk_(addr.split('@').pop(), allowed)) out.reason = 'sender ' + (addr || '?') + ' is not an allowed bank sender';
  else if (prop_('BANK_REQUIRE_DKIM', '1') !== '0' && !authenticated_(headers, allowed)) out.reason = "no dkim=pass / dmarc=pass recorded for the bank's domain (possible forgery)";
  else out.trusted = true;
  return out;
}

// ── mail ──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
function esc_(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
function mail_(to, subject, text, html) {
  try { MailApp.sendEmail(to, subject, text, { name: 'Prosper', htmlBody: html || undefined }); return true; }
  catch (e) { Logger.log('mail failed to ' + to + ': ' + e); return false; }
}
function notifyOwner_(subject, body) {
  var to = prop_('OWNER_EMAIL') || Session.getEffectiveUser().getEmail();
  mail_(to, subject, body);
}
function sendPin_(to, pin, tier, seats, days) {
  var text = 'Thank you for buying Prosper ' + tier + '.\n\nYour activation PIN: ' + pin + '\n\nOpen Prosper, go to Settings > Activate License and enter it. ' +
             'It works on ' + seats + ' machine(s) and is paid for ' + days + ' days. You will get a reminder before it ends.\n';
  var html = '<div style="font:15px/1.5 system-ui,sans-serif"><p>Thank you for buying <b>Prosper ' + esc_(tier) + '</b>.</p><p>Your activation PIN:</p>' +
             '<p style="font:600 22px/1 ui-monospace,monospace;letter-spacing:.06em">' + esc_(pin) + '</p><p>Open Prosper, go to <b>Settings &gt; Activate License</b> and enter it. ' +
             'It works on ' + seats + ' machine(s) and is paid for ' + days + ' days. You will get a reminder before it ends.</p></div>';
  return mail_(to, 'Your Prosper ' + tier.charAt(0).toUpperCase() + tier.slice(1) + ' License PIN', text, html);
}

// ── fulfilment ────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
function fulfil_(o, via) {
  var days = TERMS[o.term][0], t = nowSec_(), pin, isNew;
  if (o.renew_pin) {
    var rec = rows_('pins').filter(function (p) { return p.pin === o.renew_pin; })[0];
    pin = o.renew_pin; isNew = false;
    rec.paid_until = Math.max(t, rec.paid_until || 0) + days * 86400;
    rec.tier = o.tier; rec.seats = SEATS[o.tier] || 1; rec.reminded_for = 0;
    save_('pins', rec);
  } else {
    pin = newPin_(); isNew = true;
    append_('pins', { pin: pin, tier: o.tier, seats: SEATS[o.tier] || 1, email: o.email, order_id: o.id, amount_cents: o.amount_cents, created_at: t,
                      paid_until: t + days * 86400, revoked: false, machines: [], reminded_for: 0 });
  }
  o.status = 'paid'; o.pin = pin; o.paid_at = t; o.paid_via = via;
  save_('orders', o);
  if (isNew) sendPin_(o.email, pin, o.tier, SEATS[o.tier] || 1, days);
  else mail_(o.email, 'Your Prosper licence is renewed', 'Thank you. Your licence ' + pin + ' is paid for another ' + days + ' days.');
  notifyOwner_('Prosper sale: ' + o.tier + ' ' + o.term + ' $' + (o.amount_cents / 100).toFixed(2),
    'A ' + (isNew ? 'new customer' : 'renewal') + ' paid by bank transfer (' + via + ').\n\nCustomer: ' + o.email + '\nPlan: ' + o.tier + ' (' + o.term + ')\nAmount: $' +
    (o.amount_cents / 100).toFixed(2) + '\nPIN: ' + pin + '\nOrder: ' + o.id);
  return o;
}
/** One parsed alert -> {status: paid|duplicate|ignored|unmatched}. Safe to call twice with the same alert. */
function processAlert_(a) {
  var result = locked_(function () {
    var t = nowSec_();
    if (rows_('seen').some(function (s) { return s.message_id === a.message_id; })) return { status: 'duplicate' };
    append_('seen', { message_id: a.message_id, at: t });
    if (!a.trusted) { Logger.log('bank alert ignored: ' + a.reason + ' (' + a.subject + ')'); return { status: 'ignored', reason: a.reason }; }
    if (!a.credit || !a.amounts.length) return { status: 'ignored', reason: 'not an incoming-money alert' };
    expireOrders_(t);
    var pending = {};
    rows_('orders').forEach(function (o) { if (o.status === 'pending' && o.method !== 'paystack') pending[o.amount_cents] = o; });
    var hits = a.amounts.filter(function (x) { return pending[x]; });
    if (hits.length === 1) { var o = fulfil_(pending[hits[0]], 'email:' + a.message_id); return { status: 'paid', order: o.id, pin: o.pin }; }
    append_('unmatched', { message_id: a.message_id, subject: a.subject, amounts: a.amounts, at: t });
    return { status: 'unmatched' };
  });
  if (result.status === 'unmatched') {
    notifyOwner_('Prosper: bank deposit that matches no order',
      'Amounts seen: ' + a.amounts.map(function (x) { return '$' + (x / 100).toFixed(2); }).join(', ') + '\nSubject: ' + a.subject +
      '\n\nNobody opened an order for this amount, the order expired, or fees changed the amount in transit.\nIf it is a real sale, approve it from the admin page (the "orders" sheet lists open orders).');
  }
  return result;
}
/** The time trigger: one pass over the inbox. Gmail's own search keeps this cheap (only the bank's recent mail). */
function pollInbox() {
  var out = [], senders = allowedSenders_();
  senders.forEach(function (s) {
    GmailApp.search('from:' + s + ' newer_than:3d', 0, 50).forEach(function (th) {
      th.getMessages().forEach(function (m) {
        try { out.push(processAlert_(parseAlert_(m.getRawContent(), m.getPlainBody(), m.getId()))); }
        catch (e) { Logger.log('alert failed: ' + e); }
      });
    });
  });
  try { checkPaystackPending_(); } catch (e) { Logger.log('paystack check failed: ' + e); }
  try { sendRenewalReminders_(); } catch (e) { Logger.log('reminders failed: ' + e); }
  return out;
}
function sendRenewalReminders_() {
  var t = nowSec_(), sent = 0;
  rows_('pins').forEach(function (p) {
    if (p.revoked || !p.paid_until || p.paid_until < t || p.paid_until - t > REMIND_DAYS * 86400 || p.reminded_for === p.paid_until) return;
    var url = ScriptApp.getService().getUrl();
    if (mail_(p.email, 'Your Prosper licence ends soon',
      'Your Prosper licence ' + p.pin + ' is paid until ' + new Date(p.paid_until * 1000).toDateString() + '.\n\nTo renew, open ' + url + ' and choose "Renew", then enter your PIN.\n')) {
      p.reminded_for = p.paid_until; save_('pins', p); sent++;
    }
  });
  return sent;
}
function confirmOrder_(id) {
  return locked_(function () {
    var o = orderById_(id);
    if (!o) throw httpErr_(404, 'Order not found');
    if (o.status === 'paid') return o;
    return fulfil_(o, 'owner');
  });
}

// ── activation service (what a Prosper install calls) ──────────────────────────────────────────────────────────────────────────────────────
function activate_(b) {
  var pin = String(b.pin || '').trim().toUpperCase(), machine = String(b.machine_id || '').trim();
  if (!pin || !machine) throw httpErr_(400, 'pin and machine_id are required');
  return locked_(function () {
    var rec = rows_('pins').filter(function (p) { return p.pin === pin; })[0];
    if (!rec) throw httpErr_(404, 'PIN not found');
    if (rec.revoked) throw httpErr_(403, 'This PIN was revoked. Contact support.');
    var t = nowSec_();
    if (termOver_(rec, t)) throw httpErr_(403, "This licence's paid term has ended. Renew it, then try again.");
    var machines = rec.machines || [];
    if (machines.indexOf(machine) < 0) {
      if (machines.length >= (rec.seats || 1)) throw httpErr_(403, 'All ' + (rec.seats || 1) + ' seat(s) of this licence are in use. Deactivate one machine first.');
      machines.push(machine); rec.machines = machines; save_('pins', rec);
    }
    var iat = Math.floor(t);
    var claims = { customer: b.customer_name || rec.email, tier: normaliseTier_(rec.tier), plan: rec.tier, seats: rec.seats || 1, machine_id: machine, jti: jti_(pin), iat: iat, exp: iat + TOKEN_DAYS * 86400 };
    return { token: makeToken_(claims), tier: claims.tier, plan: claims.plan, customer: claims.customer, expires: claims.exp };
  });
}
function verify_(b) {
  var claims = readToken_(b.token);
  if (!claims) return { valid: false, revoked: false, reason: 'token invalid' };
  if (claims.exp && claims.exp < nowSec_()) return { valid: false, revoked: false, reason: 'token expired' };
  var rec = rows_('pins').filter(function (p) { return jti_(p.pin) === claims.jti; })[0];
  if (!rec) return { valid: false, revoked: false, reason: 'unknown licence' };
  if (rec.revoked) return { valid: false, revoked: true, reason: 'revoked' };
  if (termOver_(rec, nowSec_())) return { valid: false, revoked: false, reason: 'paid term ended' };
  if (claims.machine_id && (rec.machines || []).indexOf(claims.machine_id) < 0) return { valid: false, revoked: false, reason: 'this machine was deactivated' };
  return { valid: true, revoked: false, reason: '' };
}
function deactivate_(b) {
  return locked_(function () {
    var pin = String(b.pin || '').trim().toUpperCase(), machine = String(b.machine_id || '').trim();
    var rec = rows_('pins').filter(function (p) { return p.pin === pin; })[0];
    if (!rec) return { freed: false };
    rec.machines = (rec.machines || []).filter(function (m) { return m !== machine; });
    save_('pins', rec);
    return { freed: true };
  });
}

// ── Paystack (card payments; the payment is confirmed with Paystack's API, never trusted from the browser) ────────────────────────────────
function paystackFetch_(path, payload) {
  var key = prop_('PAYSTACK_SECRET_KEY');
  if (!key) throw httpErr_(503, 'Card payment is not set up yet.');
  var opts = { method: payload ? 'post' : 'get', headers: { Authorization: 'Bearer ' + key }, muteHttpExceptions: true };
  if (payload) { opts.contentType = 'application/json'; opts.payload = JSON.stringify(payload); }
  var r = UrlFetchApp.fetch('https://api.paystack.co' + path, opts), body;
  try { body = JSON.parse(r.getContentText()); } catch (e) { body = {}; }
  return { code: r.getResponseCode(), body: body };
}
/** Naira per dollar. A number in PAYSTACK_NGN_PER_USD fixes it; otherwise the live rate (open.er-api.com, free, no key) cached for 3 hours, else PAYSTACK_NGN_FALLBACK. */
function ngnPerUsd_() {
  var fixed = Number(prop_('PAYSTACK_NGN_PER_USD'));
  if (fixed > 0) return fixed;
  var cache = CacheService.getScriptCache(), hit = Number(cache.get('ngn_rate'));
  if (hit > 0) return hit;
  try {
    var r = UrlFetchApp.fetch('https://open.er-api.com/v6/latest/USD', { muteHttpExceptions: true });
    var rate = Number((JSON.parse(r.getContentText()).rates || {}).NGN);
    if (r.getResponseCode() === 200 && rate > 100 && rate < 100000) {   // a sanity band: a broken feed must never price a plan at 1 naira
      cache.put('ngn_rate', String(rate), 10800);
      return rate;
    }
  } catch (e) { Logger.log('rate fetch failed: ' + e); }
  return Number(prop_('PAYSTACK_NGN_FALLBACK')) || 0;
}
function startPaystack_(o) {
  var res = paystackFetch_('/transaction/initialize', { email: o.email, amount: o.expected_minor, currency: o.currency, reference: o.id,
    callback_url: ScriptApp.getService().getUrl(), metadata: { order_id: o.id, tier: o.tier, term: o.term } });
  if (!res.body.status || !res.body.data) throw httpErr_(502, 'Paystack: ' + (res.body.message || 'could not start the payment'));
  return res.body.data.authorization_url;
}
/** Ask Paystack whether this reference was paid, and pay the order only if amount, currency and reference all match. */
function verifyPaystack_(ref) {
  var o = orderById_(String(ref || ''));
  if (!o || o.method !== 'paystack') return { status: 'unknown' };
  if (o.status === 'paid') return { status: 'paid', order: o };
  if (o.status !== 'pending') return { status: o.status, order: o };
  var res = paystackFetch_('/transaction/verify/' + encodeURIComponent(o.id));
  var d = res.body && res.body.data;
  if (!res.body.status || !d || d.status !== 'success') return { status: 'pending', order: o };
  if (d.reference !== o.id || String(d.currency).toUpperCase() !== o.currency || Number(d.amount) < o.expected_minor) {
    Logger.log('paystack payment does not match order ' + o.id + ': ' + JSON.stringify({ ref: d.reference, cur: d.currency, amount: d.amount }));
    notifyOwner_('Prosper: a Paystack payment does not match its order', 'Order ' + o.id + ' expected ' + o.expected_minor + ' ' + o.currency + ' but Paystack reports ' + d.amount + ' ' + d.currency + '. Check it in the Paystack dashboard; approve by hand if it is fine.');
    return { status: 'mismatch', order: o };
  }
  return locked_(function () {
    var fresh = orderById_(o.id);
    if (fresh.status === 'paid') return { status: 'paid', order: fresh };
    return { status: 'paid', order: fulfil_(fresh, 'paystack:' + (d.id || o.id)) };
  });
}
function checkPaystackPending_() {
  if (!prop_('PAYSTACK_SECRET_KEY')) return 0;
  var t = nowSec_(), n = 0;
  rows_('orders').filter(function (o) { return o.method === 'paystack' && o.status === 'pending' && o.expires_at > t; }).slice(-20).forEach(function (o) {
    try { if (verifyPaystack_(o.id).status === 'paid') n++; } catch (e) { Logger.log('paystack check failed: ' + e); }
  });
  return n;
}
function paystackReturnPage_(ref) {
  var r; try { r = verifyPaystack_(ref); } catch (e) { r = { status: 'error' }; }
  var msg = { paid: 'Payment received. Your PIN is on its way to your email (check spam too).', pending: 'Waiting for Paystack to confirm your payment. This page refreshes by itself.',
              mismatch: 'We could not match this payment to your order. Contact support with your reference.', unknown: 'Order not found.', error: 'Could not check the payment. Refresh in a moment.', expired: 'This order expired.' }[r.status] || 'Order status: ' + r.status;
  return '<!doctype html><html><head><meta charset="utf-8"><title>Prosper payment</title>' + (r.status === 'pending' ? '<meta http-equiv="refresh" content="8">' : '') +
    '<meta name="viewport" content="width=device-width,initial-scale=1"><style>body{font:17px/1.5 system-ui,sans-serif;background:#0f1115;color:#ebe9e4;padding:24px 16px}main{max-width:480px;margin:10vh auto}h1{font-size:1.4rem}</style></head><body><main><h1>' +
    (r.status === 'paid' ? 'Thank you' : 'Prosper payment') + '</h1><p>' + esc_(msg) + '</p><p style="color:#9aa0aa;font-size:.9rem">Reference: ' + esc_(ref) + '</p></main></body></html>';
}

// ── admin ─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
function needAdmin_(b) {
  var secret = prop_('ADMIN_SECRET');
  if (!secret) throw httpErr_(503, 'ADMIN_SECRET is not set; admin calls are disabled.');
  var given = String(b.secret || ''), diff = given.length ^ secret.length;
  for (var i = 0; i < Math.min(given.length, secret.length); i++) diff |= given.charCodeAt(i) ^ secret.charCodeAt(i);   // constant-time-ish compare
  if (diff !== 0) throw httpErr_(401, 'Unauthorized');
}

// ── web app ───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
function httpErr_(status, detail) { var e = new Error(detail); e.http = status; e.detail = detail; return e; }
function json_(status, data) {
  var body = {}; for (var k in data) body[k] = data[k];
  body.http_status = status;                       // a Web App always answers 200: the real status travels in the body (core/activation_client.py reads it)
  return ContentService.createTextOutput(JSON.stringify(body)).setMimeType(ContentService.MimeType.JSON);
}
function route_(action, b) {
  switch (action) {
    case 'health': return { ok: true, signing: !!prop_('LICENSE_PRIVATE_KEY') };
    case 'activate': return activate_(b);
    case 'verify': return verify_(b);
    case 'deactivate': return deactivate_(b);
    case 'bank_info': {
      var acct = account_(), plans = {};
      Object.keys(PRICES_USD).forEach(function (t) { plans[t] = { month_usd: PRICES_USD[t], year_usd: PRICES_USD[t] * TERMS.year[1] }; });
      return { configured: !!(acct.account_number && acct.ach_routing), account: acct, plans: plans, card: !!prop_('PAYSTACK_SECRET_KEY'), card_currency: prop_('PAYSTACK_CURRENCY', 'NGN').toUpperCase(),
               ngn_per_usd: prop_('PAYSTACK_SECRET_KEY') && prop_('PAYSTACK_CURRENCY', 'NGN').toUpperCase() === 'NGN' ? (ngnPerUsd_() || null) : null };
    }
    case 'bank_order': {
      if (!account_().account_number) throw httpErr_(503, 'Bank transfer is not set up yet.');
      var o = createOrder_(b.tier, b.email, b.term, b.renew_pin);
      return Object.assign(publicOrder_(o), { pay_to: account_(), note: 'Send exactly $' + (o.amount_cents / 100).toFixed(2) + ' USD. Do not round the amount.' });
    }
    case 'paystack_order': {
      var po = createOrder_(b.tier, b.email, b.term, b.renew_pin, 'paystack');
      return Object.assign(publicOrder_(po), { currency: po.currency, amount_minor: po.expected_minor, authorization_url: startPaystack_(po) });
    }
    case 'bank_status': {
      var s = orderById_(String(b.id || ''));
      if (!s) throw httpErr_(404, 'Order not found');
      if (s.status === 'pending' && s.method === 'paystack') verifyPaystack_(s.id);
      else if (s.status === 'pending') pollSoon_();     // the customer is waiting: look at the inbox now instead of at the next trigger
      return publicOrder_(orderById_(s.id));
    }
    case 'admin_orders': needAdmin_(b); return { orders: rows_('orders'), unmatched: rows_('unmatched') };
    case 'admin_confirm': needAdmin_(b); return publicOrder_(confirmOrder_(String(b.id || '')));
    case 'admin_revoke': needAdmin_(b); return locked_(function () {
      var rec = rows_('pins').filter(function (p) { return p.pin === String(b.pin || '').toUpperCase(); })[0];
      if (!rec) throw httpErr_(404, 'PIN not found');
      rec.revoked = true; save_('pins', rec); return { revoked: rec.pin };
    });
    case 'admin_poll': needAdmin_(b); return { results: pollInbox() };
    default: throw httpErr_(404, 'Unknown action "' + action + '"');
  }
}
function pollSoon_() {
  var cache = CacheService.getScriptCache();
  if (cache.get('polled')) return;
  cache.put('polled', '1', 20);                    // at most once every 20 seconds, however many customers are waiting
  try { pollInbox(); } catch (e) { Logger.log('poll failed: ' + e); }
}
function handle_(e, method) {
  var body = {};
  try { if (method === 'POST' && e.postData && e.postData.contents) body = JSON.parse(e.postData.contents); } catch (x) { return json_(400, { detail: 'Body is not JSON' }); }
  var p = e.parameter || {};
  for (var k in p) if (body[k] === undefined) body[k] = p[k];
  var action = body.action || (e.pathInfo ? String(e.pathInfo).replace(/^\/+/, '') : '');
  try { return json_(200, route_(action, body)); }
  catch (err) {
    if (err && err.http) return json_(err.http, { detail: err.detail });
    Logger.log('error in ' + action + ': ' + (err && err.stack || err));
    return json_(500, { detail: 'Server error' });
  }
}
function doGet(e) {
  var p = (e && e.parameter) || {};
  if (p.action) return handle_(e, 'GET');
  if (p.reference || p.trxref) return HtmlService.createHtmlOutput(paystackReturnPage_(p.reference || p.trxref)).setTitle('Prosper payment').addMetaTag('viewport', 'width=device-width, initial-scale=1');
  return HtmlService.createHtmlOutput(buyPage_()).setTitle('Buy Prosper').addMetaTag('viewport', 'width=device-width, initial-scale=1');
}
function doPost(e) { return handle_(e, 'POST'); }

// google.script.run entry points for the buy page (they return plain objects)
function apiInfo() { return route_('bank_info', {}); }
function apiOrder(tier, email, term, renewPin) { return route_('bank_order', { tier: tier, email: email, term: term, renew_pin: renewPin }); }
function apiPaystack(tier, email, term, renewPin) { return route_('paystack_order', { tier: tier, email: email, term: term, renew_pin: renewPin }); }
function apiStatus(id) { return route_('bank_status', { id: id }); }

// ── one-time setup (run from the editor) ───────────────────────────────────────────────────────────────────────────────────────────────────
function setup() {
  var props = PropertiesService.getScriptProperties();
  if (!props.getProperty('SHEET_ID')) props.setProperty('SHEET_ID', SpreadsheetApp.create('Prosper licences').getId());
  if (!props.getProperty('ADMIN_SECRET')) {
    var s = ''; for (var i = 0; i < 4; i++) s += Utilities.getUuid().replace(/-/g, '');
    props.setProperty('ADMIN_SECRET', s);
  }
  Object.keys(SCHEMA).forEach(sheet_);
  var url = ScriptApp.getService().getUrl();
  Logger.log('Setup done. Spreadsheet: ' + SpreadsheetApp.openById(props.getProperty('SHEET_ID')).getUrl());
  Logger.log('Web app URL (after you deploy): ' + url);
  Logger.log('ADMIN_SECRET is stored in Script properties (Project Settings). Not printed here.');
}
function installTrigger() {
  ScriptApp.getProjectTriggers().forEach(function (t) { if (t.getHandlerFunction() === 'pollInbox') ScriptApp.deleteTrigger(t); });
  ScriptApp.newTrigger('pollInbox').timeBased().everyMinutes(1).create();
  Logger.log('Inbox check will run every minute.');
}

// ── the buy page ────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
function buyPage_() {
  return '<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Buy Prosper</title>' +
  '<style>' +
  ':root{--bg:#0f1115;--card:#171a21;--fg:#e9e7e2;--mute:#9aa0aa;--line:#2a2f3a;--acc:#7cc4a4;--warn:#e8b45c}' +
  '@media (prefers-color-scheme:light){:root{--bg:#f6f5f1;--card:#fff;--fg:#1b1d22;--mute:#5d6470;--line:#dcd9d0;--acc:#1f7a57;--warn:#9a6a10}}' +
  '*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 system-ui,-apple-system,Segoe UI,sans-serif;padding:20px 16px}' +
  'main{max-width:520px;margin:0 auto;display:grid;gap:16px}h1{font-size:1.5rem;margin:0}p{margin:0;color:var(--mute)}' +
  '.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px;display:grid;gap:12px}' +
  'label{display:grid;gap:4px;font-size:.85rem;color:var(--mute)}select,input,button{font:inherit;padding:10px 12px;border-radius:8px;border:1px solid var(--line);background:var(--bg);color:var(--fg)}' +
  'button{background:var(--acc);color:#0b1210;border:0;font-weight:600;cursor:pointer}button:disabled{opacity:.5}' +
  '.row{display:flex;justify-content:space-between;gap:12px;align-items:baseline;border-bottom:1px solid var(--line);padding:6px 0}.row:last-child{border:0}' +
  '.row b{font-variant-numeric:tabular-nums;word-break:break-all;text-align:right}.amt{font-size:2rem;font-weight:700;font-variant-numeric:tabular-nums}' +
  '.st{padding:10px 12px;border-radius:8px;border:1px solid var(--line)}.ok{color:var(--acc)}.wait{color:var(--warn)}[hidden]{display:none!important}' +
  '</style></head><body><main>' +
  '<header><h1>Buy Prosper</h1><p>Pay by bank transfer (USD). Your activation PIN is emailed as soon as the money arrives.</p></header>' +
  '<form id="f" class="card"><label>Plan<select id="tier"></select></label><label>Term<select id="term"><option value="month">1 month</option><option value="year">1 year (2 months free)</option></select></label>' +
  '<label>Email for your PIN<input id="email" type="email" autocomplete="email" required></label>' +
  '<label id="mwrap" hidden>How do you want to pay?<select id="method"><option value="card">Card (Paystack)</option><option value="bank">Bank transfer (USD)</option></select></label>' +
  '<label>Renewing? Existing PIN (optional)<input id="renew" autocapitalize="characters" placeholder="XXXX-XXXX-XXXX"></label><button id="go" type="submit">Continue</button>' +
  '<p id="rate" hidden></p>' +
  '<p id="err" class="wait" hidden></p></form>' +
  '<section id="pay" class="card" hidden><p>Send exactly</p><div class="amt" id="amt"></div><p>The cents identify your payment. Do not round.</p><div id="acct"></div>' +
  '<div class="st wait" id="st">Waiting for your payment. This page updates by itself.</div></section>' +
  '</main><script>' +
  'var $=function(i){return document.getElementById(i)},run=google.script.run;' +
  'function fail(m){$("err").textContent=m;$("err").hidden=false;$("go").disabled=false}' +
  'run.withSuccessHandler(function(i){var s=$("tier");Object.keys(i.plans).forEach(function(t){var o=document.createElement("option");o.value=t;' +
  'o.textContent=t.charAt(0).toUpperCase()+t.slice(1)+" - $"+i.plans[t].month_usd+"/month";s.appendChild(o)});if(i.card){$("mwrap").hidden=false;if(i.card_currency==="NGN"&&i.ngn_per_usd){$("rate").hidden=false;$("rate").textContent="Prices are in dollars. Your card is charged the naira equivalent at the current rate (about N"+Math.round(i.ngn_per_usd)+" per $1); your bank converts it to your currency."}}if(!i.configured&&!i.card)fail("Payments are not set up yet.");if(!i.configured&&i.card){$("method").value="card";$("method").querySelector("option[value=bank]").remove()}}).withFailureHandler(function(e){fail(e.message)}).apiInfo();' +
  '$("f").onsubmit=function(ev){ev.preventDefault();$("go").disabled=true;$("err").hidden=true;' +
  'var card=!$("mwrap").hidden&&$("method").value==="card";if(card){run.withSuccessHandler(function(o){window.top.location.href=o.authorization_url}).withFailureHandler(function(e){fail(e.message)}).apiPaystack($("tier").value,$("email").value,$("term").value,$("renew").value);return}' +
  'run.withSuccessHandler(show).withFailureHandler(function(e){fail(e.message)}).apiOrder($("tier").value,$("email").value,$("term").value,$("renew").value)};' +
  'function show(o){$("f").hidden=true;$("pay").hidden=false;$("amt").textContent="$"+o.amount_usd+" USD";var a=o.pay_to,rows=[["Account holder",a.account_holder],["Account number",a.account_number],' +
  '["Account type",a.account_type],["ACH routing",a.ach_routing],["Bank",a.bank_name]];$("acct").innerHTML=rows.map(function(r){return \'<div class="row"><span>\'+r[0]+\'</span><b>\'+' +
  'String(r[1]).replace(/[&<>]/g,"")+"</b></div>"}).join("");var t=setInterval(function(){run.withSuccessHandler(function(s){' +
  'if(s.status==="paid"){clearInterval(t);$("st").className="st ok";$("st").textContent="Payment received. Check your email for your PIN (and spam)."}' +
  'else if(s.status==="expired"){clearInterval(t);$("st").textContent="This order expired. Start a new one."}}).apiStatus(o.id)},15000)}' +
  '</script></body></html>';
}
