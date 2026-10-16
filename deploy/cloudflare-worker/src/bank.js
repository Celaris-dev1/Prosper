// Reading the bank's "money received" emails. Pure functions: raw message in, a verdict out.
// Same rules as core/bank_transfer.py and the Apps Script version: the sender domain must be the bank's AND Gmail must have recorded a
// dkim=pass (or dmarc=pass) for that domain, so a typed-up "You received $49.37" email proves nothing.

const AMOUNT_RE = /(?:USD|US\$|\$)\s?([0-9]{1,3}(?:,[0-9]{3})+(?:\.[0-9]{1,2})?|[0-9]+(?:\.[0-9]{1,2})?)|([0-9]{1,3}(?:,[0-9]{3})*\.[0-9]{2})\s?(?:USD)\b/gi;
const NOT_THE_PAYMENT = /balance|fee|limit|available|charge/i;

export function toCents(s) {
  const n = Math.round(parseFloat(String(s).replace(/,/g, '')) * 100);
  return Number.isNaN(n) ? null : n;
}

export function amountsIn(text) {
  const out = [];
  for (const line of String(text).split(/\r?\n/)) {
    if (NOT_THE_PAYMENT.test(line)) continue;
    AMOUNT_RE.lastIndex = 0;
    let m;
    while ((m = AMOUNT_RE.exec(line)) !== null) {
      const c = toCents(m[1] || m[2]);
      if (c !== null && !out.includes(c)) out.push(c);
    }
  }
  return out;
}

export function allowedSenders(env) {
  return String(env.BANK_ALERT_SENDERS || 'grey.co').split(',').map((s) => s.trim().toLowerCase().replace(/^@/, '')).filter(Boolean);
}

export function domainOk(domain, allowed) {
  domain = String(domain).toLowerCase().replace(/^\.|\.$/g, '');
  return allowed.some((a) => domain === a || domain.endsWith('.' + a));
}

export function headerBlock(raw) {
  const i = raw.search(/\r?\n\r?\n/);
  return (i < 0 ? raw : raw.slice(0, i)).replace(/\r?\n[ \t]+/g, ' ');
}

function authenticated(headers, allowed) {
  const re = /^Authentication-Results:\s*(.*)$/gim;
  let m;
  while ((m = re.exec(headers)) !== null) {
    const h = m[1].toLowerCase();
    let x;
    const dk = /dkim=pass[^;]*?header\.(?:d|i)=@?([a-z0-9.\-]+)/g;
    while ((x = dk.exec(h)) !== null) if (domainOk(x[1], allowed)) return true;
    const dm = /dmarc=pass[^;]*?header\.from=([a-z0-9.\-]+)/g;
    while ((x = dm.exec(h)) !== null) if (domainOk(x[1], allowed)) return true;
  }
  return false;
}

/** raw = the whole message source; plain = its readable text. */
export function parseAlert(raw, plain, fallbackId, env) {
  const headers = headerBlock(raw);
  const allowed = allowedSenders(env);
  const from = (/^From:\s*(.*)$/im.exec(headers) || [, ''])[1];
  const addr = ((/<([^>]+)>/.exec(from) || [, from])[1] || '').trim().toLowerCase();
  const subject = (/^Subject:\s*(.*)$/im.exec(headers) || [, ''])[1];
  const mid = ((/^Message-ID:\s*(.*)$/im.exec(headers) || [, ''])[1] || '').trim() || fallbackId;
  const text = subject + '\n' + plain;
  const words = String(env.BANK_CREDIT_WORDS || 'received,credited,deposit,incoming,payment from').split(',').map((w) => w.trim().toLowerCase()).filter(Boolean);
  const lower = text.toLowerCase();
  const out = { message_id: mid, sender: addr, subject, amounts: amountsIn(text), credit: words.some((w) => lower.includes(w)), trusted: false, reason: '' };
  if (!domainOk(addr.split('@').pop(), allowed)) out.reason = `sender ${addr || '?'} is not an allowed bank sender`;
  else if (String(env.BANK_REQUIRE_DKIM ?? '1') !== '0' && !authenticated(headers, allowed)) out.reason = "no dkim=pass / dmarc=pass recorded for the bank's domain (possible forgery)";
  else out.trusted = true;
  return out;
}

// ── turning a raw message into readable text (quoted-printable, base64, multipart, html) ──
function decodeBytes(bytes, charset) {
  try { return new TextDecoder((charset || 'utf-8').toLowerCase()).decode(bytes); } catch { return new TextDecoder('utf-8').decode(bytes); }
}
function qpBytes(s) {
  s = s.replace(/=\r?\n/g, '');
  const out = [];
  for (let i = 0; i < s.length; i++) {
    if (s[i] === '=' && /^[0-9A-Fa-f]{2}$/.test(s.slice(i + 1, i + 3))) { out.push(parseInt(s.slice(i + 1, i + 3), 16)); i += 2; }
    else out.push(s.charCodeAt(i) & 0xff);
  }
  return Uint8Array.from(out);
}
function b64Bytes(s) {
  try { return Uint8Array.from(atob(s.replace(/\s+/g, '')), (c) => c.charCodeAt(0)); } catch { return new Uint8Array(); }
}
function headerValue(block, name) {
  const m = new RegExp(`^${name}:\\s*(.*)$`, 'im').exec(block);
  return m ? m[1] : '';
}
function htmlToText(html) {
  return html.replace(/<(style|script)[\s\S]*?<\/\1>/gi, ' ').replace(/<br\s*\/?>|<\/(p|div|tr|li|h\d)>/gi, '\n').replace(/<[^>]+>/g, ' ')
    .replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&#36;|&dollar;/g, '$').replace(/[ \t]+/g, ' ');
}

export function extractPlain(raw) {
  const split = raw.search(/\r?\n\r?\n/);
  const head = headerBlock(raw);
  const body = split < 0 ? '' : raw.slice(split).replace(/^\r?\n\r?\n/, '');
  const ctype = headerValue(head, 'Content-Type') || 'text/plain';
  const cte = headerValue(head, 'Content-Transfer-Encoding').trim().toLowerCase();
  const charset = (/charset="?([^";\s]+)/i.exec(ctype) || [, 'utf-8'])[1];
  const mb = /boundary="?([^";\s]+)"?/i.exec(ctype);
  if (/^multipart\//i.test(ctype) && mb) {
    const parts = body.split('--' + mb[1]).slice(1).filter((p) => !/^--/.test(p.trim()));
    const texts = parts.map((p) => extractPlain(p.replace(/^\r?\n/, '')));
    const plains = parts.map((p, i) => ({ type: headerValue(headerBlock(p.replace(/^\r?\n/, '')), 'Content-Type'), text: texts[i] }));
    const plain = plains.find((x) => /text\/plain/i.test(x.type) && x.text.trim());
    return (plain || plains.find((x) => x.text.trim()) || { text: '' }).text;
  }
  let bytes;
  if (cte === 'base64') bytes = b64Bytes(body);
  else if (cte === 'quoted-printable') bytes = qpBytes(body);
  else bytes = Uint8Array.from(body, (c) => c.charCodeAt(0) & 0xff);
  const text = decodeBytes(bytes, charset);
  return /text\/html/i.test(ctype) ? htmlToText(text) : text;
}
