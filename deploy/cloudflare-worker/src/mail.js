// SMTP over implicit TLS (smtp.gmail.com:465) with a Gmail app password.
import { connect } from 'cloudflare:sockets';

const enc = new TextEncoder(), dec = new TextDecoder();
const b64 = (s) => btoa(String.fromCharCode(...enc.encode(s)));
const head = (s) => (/^[\x20-\x7e]*$/.test(s) ? s : `=?UTF-8?B?${b64(s)}?=`);

export function buildMessage({ from, to, subject, text, html }) {
  const id = crypto.randomUUID();
  const dom = from.split('@')[1];
  const h = [`From: Prosper <${from}>`, `To: ${to}`, `Subject: ${head(subject)}`, `Date: ${new Date().toUTCString()}`, `Message-ID: <${id}@${dom}>`, 'MIME-Version: 1.0'];
  const qp = (s) => b64(s).replace(/.{76}/g, '$&\r\n');
  if (!html) return [...h, 'Content-Type: text/plain; charset=utf-8', 'Content-Transfer-Encoding: base64', '', qp(text)].join('\r\n');
  const bd = 'b' + id.replace(/-/g, '');
  return [...h, `Content-Type: multipart/alternative; boundary="${bd}"`, '',
    `--${bd}`, 'Content-Type: text/plain; charset=utf-8', 'Content-Transfer-Encoding: base64', '', qp(text),
    `--${bd}`, 'Content-Type: text/html; charset=utf-8', 'Content-Transfer-Encoding: base64', '', qp(html), `--${bd}--`, ''].join('\r\n');
}

export class Mailer {
  constructor(env, open = (h, p) => connect({ hostname: h, port: p }, { secureTransport: 'on', allowHalfOpen: false })) {
    this.env = env; this.open = open;
  }
  async send({ to, subject, text, html }) {
    const user = this.env.GMAIL_USER, pass = String(this.env.GMAIL_APP_PASSWORD || '').replace(/\s+/g, '');
    if (!user || !pass) throw new Error('GMAIL_USER / GMAIL_APP_PASSWORD not set');
    const sock = this.open(this.env.SMTP_HOST || 'smtp.gmail.com', Number(this.env.SMTP_PORT || 465));
    const w = sock.writable.getWriter(), r = sock.readable.getReader();
    let buf = '';
    const reply = async () => { // one full (possibly multi-line) SMTP reply
      for (;;) {
        const lines = buf.split('\r\n');
        for (let i = 0; i < lines.length - 1; i++) {
          if (/^\d{3} /.test(lines[i])) { const out = lines.slice(0, i + 1).join('\r\n'); buf = lines.slice(i + 1).join('\r\n'); return out; }
        }
        const { value, done } = await r.read();
        if (done) throw new Error('SMTP connection closed');
        buf += dec.decode(value);
      }
    };
    const cmd = async (line, ok) => {
      if (line !== null) await w.write(enc.encode(line + '\r\n'));
      const rep = await reply();
      if (!rep.startsWith(ok)) throw new Error('SMTP: ' + rep.slice(0, 200));
    };
    try {
      await cmd(null, '220');
      await cmd('EHLO prosper.local', '250');
      await cmd('AUTH PLAIN ' + b64(`\0${user}\0${pass}`), '235');
      await cmd(`MAIL FROM:<${user}>`, '250');
      await cmd(`RCPT TO:<${to}>`, '250');
      await cmd('DATA', '354');
      const body = buildMessage({ from: user, to, subject, text, html }).replace(/^\./gm, '..');
      await cmd(body + '\r\n.', '250');
      await w.write(enc.encode('QUIT\r\n'));
    } finally { try { await sock.close(); } catch { /* already closed */ } }
  }
}
