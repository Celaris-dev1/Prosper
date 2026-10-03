// Speedrun timer: per-level time against a personal best stored in the browser.

/** Times per level against the stored best. `store` is { get(key), set(key, value) } so tests do not need a browser. */
export class Splits {
  constructor(store, key) { this.store = store; this.key = key; this.best = {}; this.t = 0; this.index = 0; this.last = null; try { this.best = JSON.parse(store.get(key) || '{}') || {}; } catch { this.best = {}; } }
  start(i) { this.index = i; this.t = 0; }
  tick(dt) { this.t += dt; }
  /** Level cleared in `seconds`: returns { seconds, best, delta, record }; delta is seconds relative to the previous best (null on a first run). */
  clear(i, seconds) {
    const prev = this.best[i], record = prev === undefined || seconds < prev;
    const res = { seconds, best: record ? seconds : prev, delta: prev === undefined ? null : seconds - prev, record };
    if (record) { this.best[i] = seconds; try { this.store.set(this.key, JSON.stringify(this.best)); } catch { /* private mode */ } }
    this.last = res; return res;
  }
}
export const fmt = (s) => { const m = Math.floor(s / 60), r = s - m * 60; return `${m}:${r < 10 ? '0' : ''}${r.toFixed(2)}`; };
const browserStore = () => ({ get: (k) => { try { return localStorage.getItem(k); } catch { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch { /* ignore */ } } });

export const addon = {
  id: 'speedrun_timer',
  needs: ['uiRoot', 'levelIndex', 'isPlaying', 'toast'],
  install(host, opts) {
    const root = host.cap('uiRoot'), splits = new Splits(opts.store || browserStore(), opts.key || 'prosper.platformer3d.best');
    const el = typeof document !== 'undefined' ? document.createElement('div') : { style: {}, textContent: '', remove() {} };
    el.style.cssText = 'position:absolute;top:62px;right:16px;font:700 18px monospace;color:#fff;text-shadow:0 2px 4px #000;pointer-events:none;z-index:20;text-align:right';
    if (root && root.appendChild) root.appendChild(el);
    const paint = () => { const b = splits.best[splits.index]; el.textContent = fmt(splits.t) + (b !== undefined ? '  best ' + fmt(b) : ''); };
    host.on('start', () => { splits.start(host.cap('levelIndex')()); });
    host.on('levelstart', (i) => splits.start(i));
    host.on('levelclear', (i, seconds) => {
      const r = splits.clear(i, seconds != null ? seconds : splits.t);
      host.cap('toast')(`${fmt(r.seconds)}${r.delta === null ? '' : (r.delta <= 0 ? '  ' : '  +') + r.delta.toFixed(2) + 's'}${r.record ? '  NEW BEST' : ''}`);
    });
    paint();
    return {
      update(dt) { if (host.cap('isPlaying')()) splits.tick(dt); paint(); },
      destroy() { el.remove(); },
      report: () => ({ time: +splits.t.toFixed(2), level: splits.index, best: { ...splits.best }, last: splits.last }),
      selfTest: async () => {
        const mem = {}, store = { get: (k) => mem[k] ?? null, set: (k, v) => { mem[k] = v; } }, s = new Splits(store, 'k');
        const a = s.clear(0, 30), b = s.clear(0, 35), c = s.clear(0, 28.5), again = new Splits(store, 'k');
        return { ok: a.record && a.delta === null && !b.record && Math.abs(b.delta - 5) < 1e-9 && c.record && Math.abs(c.delta + 1.5) < 1e-9 && again.best[0] === 28.5 && fmt(75.5) === '1:15.50', detail: JSON.stringify(c) };
      },
    };
  },
};
