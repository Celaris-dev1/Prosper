// Overdrive: a kill streak turns on a timed fire-rate boost through the player's modifier API.

/** The streak rule alone: kill(t) returns true on the kill that starts overdrive; tick(dt) runs the timers. */
export class Streak {
  constructor(need = 6, window = 8, seconds = 6) { Object.assign(this, { need, window, seconds }); this.reset(); }
  reset() { this.times = []; this.t = 0; this.left = 0; this.starts = 0; }
  get active() { return this.left > 0; }
  kill() {
    if (this.active) return false;
    this.times.push(this.t); this.times = this.times.filter((x) => this.t - x <= this.window);
    if (this.times.length >= this.need) { this.times = []; this.left = this.seconds; this.starts++; return true; }
    return false;
  }
  /** returns true on the tick the boost ends */
  tick(dt) { this.t += dt; if (this.left > 0) { this.left = Math.max(0, this.left - dt); return this.left === 0; } return false; }
}

export const addon = {
  id: 'overdrive',
  needs: ['player', 'isPlaying', 'toast', 'play'],
  install(host, opts) {
    const player = host.cap('player'), s = new Streak(opts.kills || 6, opts.window || 8, opts.seconds || 6);
    host.on('start', () => { s.reset(); player.clearMod('overdrive'); });
    host.on('kill', () => { if (s.kill()) { player.setMod('overdrive', { cooldown: 0.5, shots: 1 }); host.cap('toast')('OVERDRIVE!'); host.cap('play')('powerup', { volume: 0.7 }); } });
    return {
      update(dt) { if (host.cap('isPlaying')() && s.tick(dt)) { player.clearMod('overdrive'); host.cap('toast')('overdrive over'); } },
      report: () => ({ active: s.active, left: +s.left.toFixed(1), streak: s.times.length, starts: s.starts }),
      selfTest: async () => {
        const k = new Streak(3, 5, 2); const a = [k.kill(), (k.tick(1), k.kill()), (k.tick(1), k.kill())]; const on = k.active; const during = k.kill(); const ended = [k.tick(1), k.tick(1.5)];
        const slow = new Streak(3, 5, 2); const s2 = [slow.kill(), (slow.tick(3), slow.kill()), (slow.tick(3), slow.kill())];
        return { ok: a[0] === false && a[1] === false && a[2] === true && on && during === false && ended[0] === false && ended[1] === true && !k.active && s2.every((x) => x === false), detail: `starts ${k.starts}` };
      },
    };
  },
};
