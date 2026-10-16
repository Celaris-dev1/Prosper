// Minimal IMAP reader for Gmail (imap.gmail.com:993): returns recent messages from the bank's domain(s).
import { connect } from 'cloudflare:sockets';

const enc = new TextEncoder(), dec = new TextDecoder('latin1');

export class Inbox {
  constructor(env, open = (h, p) => connect({ hostname: h, port: p }, { secureTransport: 'on', allowHalfOpen: false })) {
    this.env = env; this.open = open;
  }
  /** -> [{id, source}] for messages from `senders` in the last few days (Gmail search syntax). */
  async recent(senders) {
    const user = this.env.GMAIL_USER, pass = String(this.env.GMAIL_APP_PASSWORD || '').replace(/\s+/g, '');
    const sock = this.open(this.env.IMAP_HOST || 'imap.gmail.com', Number(this.env.IMAP_PORT || 993));
    const w = sock.writable.getWriter(), r = sock.readable.getReader();
    let buf = new Uint8Array(0);
    const fill = async () => {
      const { value, done } = await r.read();
      if (done) throw new Error('IMAP connection closed');
      const n = new Uint8Array(buf.length + value.length); n.set(buf); n.set(value, buf.length); buf = n;
    };
    const line = async () => { // one CRLF line (latin1 so bytes survive)
      for (;;) {
        for (let i = 0; i + 1 < buf.length; i++) if (buf[i] === 13 && buf[i + 1] === 10) { const s = dec.decode(buf.slice(0, i)); buf = buf.slice(i + 2); return s; }
        await fill();
      }
    };
    const bytes = async (n) => { while (buf.length < n) await fill(); const s = dec.decode(buf.slice(0, n)); buf = buf.slice(n); return s; };
    let tag = 0;
    const run = async (c) => { // -> {lines, literals} until the tagged reply
      const t = 'a' + ++tag;
      await w.write(enc.encode(`${t} ${c}\r\n`));
      const out = { lines: [], literals: [] };
      for (;;) {
        const l = await line();
        const lit = /\{(\d+)\}$/.exec(l);
        if (lit && l.startsWith('*')) { out.literals.push(await bytes(Number(lit[1]))); out.lines.push(l); continue; }
        if (l.startsWith(t + ' ')) { if (!/^\S+ OK/.test(l)) throw new Error('IMAP: ' + l.slice(0, 160)); return out; }
        out.lines.push(l);
      }
    };
    const msgs = [];
    try {
      await line(); // greeting
      const q = (s) => '"' + s.replace(/["\\]/g, '') + '"';
      await run(`LOGIN ${q(user)} ${q(pass)}`);
      await run('SELECT INBOX');
      const from = senders.map((s) => `from:${s}`).join(' OR ');
      const days = Number(this.env.BANK_LOOKBACK_DAYS || 4);
      const s = await run(`UID SEARCH X-GM-RAW ${q(`{${from}} newer_than:${days}d`)}`);
      const uids = ((s.lines.find((l) => l.startsWith('* SEARCH')) || '').split(' ').slice(2)).filter(Boolean).slice(-40);
      for (const uid of uids) {
        const f = await run(`UID FETCH ${uid} BODY.PEEK[]`);
        if (f.literals[0]) msgs.push({ id: `imap-${uid}`, source: f.literals[0] });
      }
      await w.write(enc.encode(`a${++tag} LOGOUT\r\n`));
    } finally { try { await sock.close(); } catch { /* ignore */ } }
    return msgs;
  }
}
