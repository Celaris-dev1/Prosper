// Market events: a price shock at one station for a while, announced when it starts and when it ends.

export const EVENTS = [
  { id: 'strike', station: 'ferrous', good: 'ore', shock: 0.45, text: 'MINE STRIKE at Ferrous Hub: ore is scarce' },
  { id: 'festival', station: 'verdant', good: 'lux', shock: 0.5, text: 'FESTIVAL at Verdant Orbital: luxuries are in demand' },
  { id: 'blockade', station: 'foundry', good: 'parts', shock: 0.5, text: 'BLOCKADE at Helix Foundry: parts are short' },
  { id: 'glut', station: 'nova', good: 'tech', shock: -0.35, text: 'TECH GLUT at Nova Port: prices have collapsed' },
  { id: 'harvest', station: 'verdant', good: 'food', shock: -0.3, text: 'BIG HARVEST at Verdant Orbital: food is cheap' },
];
const mulberry = (a) => () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };

/** Picks the next event (never the same one twice in a row) and when it happens. Pure. */
export class Scheduler {
  constructor(seed = 9, { firstAt = 120, gapMin = 150, gapMax = 240 } = {}) { this.r = mulberry(seed); this.o = { firstAt, gapMin, gapMax }; this.t = 0; this.next = firstAt; this.last = null; }
  /** returns an event when one is due at this tick, else null */
  tick(dt) {
    this.t += dt; if (this.t < this.next) return null;
    let e; do { e = EVENTS[Math.floor(this.r() * EVENTS.length)]; } while (e.id === this.last);
    this.last = e.id; this.next = this.t + this.o.gapMin + this.r() * (this.o.gapMax - this.o.gapMin); return e;
  }
}

export const addon = {
  id: 'market_events',
  needs: ['market', 'stations', 'isPlaying', 'toast', 'play'],
  install(host, opts) {
    const mk = () => new Scheduler(opts.seed ?? 9, opts); let sch = mk(), active = null, fired = 0;
    const clear = () => { if (active) { const b = host.cap('market')().book[active.e.station]; if (b && b[active.e.good]) b[active.e.good].shock = 0; active = null; } };
    host.on('start', () => { clear(); sch = mk(); fired = 0; });
    return {
      update(dt) {
        if (!host.cap('isPlaying')()) return;
        if (active) { active.left -= dt; if (active.left <= 0) { host.cap('toast')('prices are back to normal'); clear(); } }
        const e = sch.tick(dt);
        if (e) { clear(); const b = host.cap('market')().book[e.station]; b[e.good].shock = e.shock; active = { e, left: opts.duration || 150 }; fired++; host.cap('toast')(e.text, 3500); host.cap('play')('powerup', { volume: 0.5 }); }
      },
      destroy() { clear(); },
      report: () => ({ active: active ? { id: active.e.id, left: Math.round(active.left) } : null, fired }),
      selfTest: async () => {
        const a = new Scheduler(1), b = new Scheduler(1); const seq = []; for (let i = 0; i < 4000; i++) { const x = a.tick(1), y = b.tick(1); if (x) seq.push(x.id); if ((x && x.id) !== (y && y.id)) return { ok: false, detail: 'not deterministic' }; }
        const norepeat = seq.every((v, i) => i === 0 || v !== seq[i - 1]), first = new Scheduler(1); let tFirst = 0; while (!first.tick(1)) tFirst++;
        return { ok: seq.length >= 10 && norepeat && tFirst >= 118 && tFirst <= 121, detail: `${seq.length} events in 4000 s, first at ${tFirst + 1}s` };
      },
    };
  },
};
