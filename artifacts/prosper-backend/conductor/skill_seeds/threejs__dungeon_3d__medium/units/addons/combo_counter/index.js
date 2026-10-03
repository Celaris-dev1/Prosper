// Kill combo: chain kills inside `window` seconds; every kill after the first pays `bonus` x (combo - 1) extra score.

/** The combo rule on its own. kill() returns the bonus score for that kill. */
export class Combo {
  constructor(window = 3, bonus = 20) { this.window = window; this.bonus = bonus; this.count = 0; this.left = 0; this.best = 0; this.total = 0; }
  kill() { this.count = this.left > 0 ? this.count + 1 : 1; this.left = this.window; this.best = Math.max(this.best, this.count); const b = this.count > 1 ? this.bonus * (this.count - 1) : 0; this.total += b; return b; }
  tick(dt) { if (this.left > 0) { this.left = Math.max(0, this.left - dt); if (this.left === 0) this.count = 0; } }
  reset() { this.count = this.left = this.best = this.total = 0; }
}

export const addon = {
  id: 'combo_counter',
  needs: ['uiRoot', 'addScore', 'isPlaying'],
  install(host, opts) {
    const c = new Combo(opts.window || 3, opts.bonus || 20), root = host.cap('uiRoot');
    const el = typeof document !== 'undefined' ? document.createElement('div') : { style: {}, textContent: '', remove() {} };
    el.style.cssText = 'position:absolute;top:104px;left:50%;transform:translateX(-50%);font:900 26px monospace;color:#ffd23f;text-shadow:0 2px 6px #000;pointer-events:none;z-index:20;text-align:center;opacity:0';
    if (root && root.appendChild) root.appendChild(el);
    host.on('start', () => c.reset());
    host.on('kill', () => { const b = c.kill(); if (b) host.cap('addScore')(b); });
    return {
      update(dt) {
        if (host.cap('isPlaying')()) c.tick(dt);
        el.style.opacity = c.count > 1 ? '1' : '0';
        el.textContent = c.count > 1 ? `x${c.count} COMBO  ${'█'.repeat(Math.ceil((c.left / c.window) * 8))}` : '';
      },
      destroy() { el.remove(); },
      report: () => ({ combo: c.count, best: c.best, bonusScore: c.total, left: +c.left.toFixed(2) }),
      selfTest: async () => {
        const k = new Combo(3, 20), a = k.kill(), b = k.kill(), d = k.kill(); k.tick(2.9); const still = k.count; k.tick(0.2); const gone = k.count; const e = k.kill();
        return { ok: a === 0 && b === 20 && d === 40 && still === 3 && gone === 0 && e === 0 && k.best === 3 && k.total === 60, detail: `bonuses ${a},${b},${d}` };
      },
    };
  },
};
