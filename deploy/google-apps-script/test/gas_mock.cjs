// A small fake of the Google services the .gs files use, so its logic can be tested without Google. Time is controllable (clock.now).
const vm = require('vm'), fs = require('fs'), path = require('path'), crypto = require('crypto');

function makeEnv(props = {}) {
  const env = { fetch: () => ({ code: 500, body: {} }), fetched: [] };
  const sheets = {}, sent = [], logs = [], cache = {};
  const clock = { now: Date.now() };
  const properties = { ...props };
  function sheetObj(name) {
    const s = sheets[name];
    return {
      getMaxRows: () => 1000,
      getLastRow: () => s.rows.length,
      getRange(r, c, nr, nc) {
        return {
          setNumberFormat() { return this; },
          setValues(v) { v.forEach((row, i) => { s.rows[r - 1 + i] = row.slice(0, nc || row.length); }); },
          getValues() { const out = []; for (let i = 0; i < nr; i++) out.push((s.rows[r - 1 + i] || []).slice(c - 1, c - 1 + nc).map(String)); return out; },
        };
      },
      appendRow(arr) { s.rows.push(arr.map(String)); },
    };
  }
  const book = {
    getSheetByName: (n) => (sheets[n] ? sheetObj(n) : null),
    insertSheet: (n) => { sheets[n] = { rows: [] }; return sheetObj(n); },
    getUrl: () => 'https://sheet.test/x',
    getId: () => 'sheet1',
  };
  const threads = [];
  const ctx = {
    console, Math, JSON, Date: class extends Date { static now() { return clock.now; } }, Object, Array, String, Number, Error, RegExp, isNaN, parseFloat,
    PropertiesService: { getScriptProperties: () => ({ getProperty: (k) => (k in properties ? properties[k] : null), setProperty: (k, v) => { properties[k] = v; } }) },
    SpreadsheetApp: { openById: () => book, create: () => book },
    LockService: { getScriptLock: () => ({ waitLock() {}, releaseLock() {} }) },
    CacheService: { getScriptCache: () => ({ get: (k) => cache[k] || null, put: (k, v) => { cache[k] = v; } }) },
    Logger: { log: (m) => logs.push(m) },
    Session: { getEffectiveUser: () => ({ getEmail: () => 'owner@example.com' }) },
    MailApp: { sendEmail: (to, subject, text) => sent.push({ to, subject, text }) },
    ScriptApp: { getService: () => ({ getUrl: () => 'https://script.google.com/macros/s/X/exec' }), getProjectTriggers: () => [], newTrigger: () => ({ timeBased: () => ({ everyMinutes: () => ({ create() {} }) }) }) },
    ContentService: { MimeType: { JSON: 'json' }, createTextOutput: (t) => ({ text: t, setMimeType() { return this; } }) },
    HtmlService: { createHtmlOutput: (h) => ({ html: h, setTitle() { return this; }, addMetaTag() { return this; } }) },
    GmailApp: { search: () => threads },
    UrlFetchApp: { fetch: (url, opts) => { const r = env.fetch(url, opts); return { getResponseCode: () => r.code, getContentText: () => JSON.stringify(r.body) }; } },
    Utilities: {
      Charset: { UTF_8: 'utf8' }, DigestAlgorithm: { SHA_256: 'sha256' },
      getUuid: () => crypto.randomUUID(),
      computeDigest: (alg, s) => [...crypto.createHash('sha256').update(s).digest()].map((b) => (b > 127 ? b - 256 : b)),
      computeRsaSha256Signature: (input, pem) => [...crypto.sign('RSA-SHA256', Buffer.from(input), pem)].map((b) => (b > 127 ? b - 256 : b)),
      base64EncodeWebSafe: (x) => (typeof x === 'string' ? Buffer.from(x) : Buffer.from(x.map((b) => b & 255))).toString('base64url'),
      base64DecodeWebSafe: (s) => [...Buffer.from(s, 'base64url')].map((b) => (b > 127 ? b - 256 : b)),
      newBlob: (bytes) => ({ getDataAsString: () => Buffer.from(bytes.map((b) => b & 255)).toString() }),
    },
  };
  vm.createContext(ctx);
  // every .gs file shares one global scope in Apps Script, so load them all, in name order, into one context
  fs.readdirSync(path.join(__dirname, '..')).filter((f) => f.endsWith('.gs')).sort().forEach((f) => vm.runInContext(fs.readFileSync(path.join(__dirname, '..', f), 'utf8'), ctx, { filename: f }));
  const { publicKey, privateKey } = crypto.generateKeyPairSync('rsa', { modulusLength: 2048 });
  properties.LICENSE_PRIVATE_KEY = privateKey.export({ type: 'pkcs8', format: 'pem' });
  properties.SHEET_ID = 'sheet1';
  if (!('ADMIN_SECRET' in properties)) properties.ADMIN_SECRET = 'adminsecret';
  properties.BANK_ACCOUNT_NUMBER = properties.BANK_ACCOUNT_NUMBER || '123'; properties.BANK_ROUTING = properties.BANK_ROUTING || '456';
  const call = (action, body = {}, method = 'POST') => {
    const e = { parameter: {}, postData: { contents: JSON.stringify({ action, ...body }) } };
    const out = (method === 'POST' ? ctx.doPost : ctx.doGet)(method === 'POST' ? e : { parameter: { action, ...body } });
    return JSON.parse(out.text);
  };
  const alert = ({ amount, from = 'Grey <no-reply@grey.co>', dkim = 'grey.co', subject = 'You received money', mid = '<m1@grey.co>', extra = '' }) => {
    const auth = dkim ? `Authentication-Results: mx.google.com;\r\n dkim=pass header.i=@${dkim} header.s=x; spf=pass\r\n` : '';
    const raw = `From: ${from}\r\nTo: owner@example.com\r\nSubject: ${subject}\r\nMessage-ID: ${mid}\r\n${auth}Content-Type: text/plain\r\n\r\nYou have received $${amount} from Ada Lovelace.\r\n${extra}\r\n`;
    return { getRawContent: () => raw, getPlainBody: () => raw.split(/\r?\n\r?\n/)[1], getId: () => 'id-' + mid };
  };
  env.fetch = env.fetch || null;
  return { env, ctx, props: properties, sent, logs, threads, clock, call, alert, publicKey: publicKey.export({ type: 'spki', format: 'pem' }), sheets, post: (m) => (threads.length = 0, threads.push({ getMessages: () => m })) };
}
module.exports = { makeEnv };
