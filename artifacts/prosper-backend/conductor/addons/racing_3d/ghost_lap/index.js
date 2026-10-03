// Ghost lap: records the player's pose through each lap and replays the fastest lap so far as a translucent car.
import * as THREE from 'three';

const STEP = 0.05;

/** Keeps the best lap's poses. rec() while driving, finish(time) at the line, sample(t) to replay. Pure (no THREE). */
export class Recorder {
  constructor() { this.cur = []; this.best = null; this.acc = 0; }
  rec(t, x, z, h) { if (!this.cur.length || t - this.cur[this.cur.length - 1].t >= STEP) this.cur.push({ t, x, z, h }); }
  /** Lap done in `time` seconds: keep it if it is the fastest. Returns true when it became the ghost. Starts a new recording either way. */
  finish(time) {
    const better = isFinite(time) && time > 1 && this.cur.length > 2 && (!this.best || time < this.best.time);
    if (better) this.best = { time, frames: this.cur };
    this.cur = []; return better;
  }
  reset() { this.cur = []; this.best = null; }
  sample(t) {
    const b = this.best; if (!b || t < 0 || t > b.time) return null;
    const f = b.frames; let lo = 0, hi = f.length - 1;
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (f[m].t <= t) lo = m; else hi = m; }
    const a = f[lo], c = f[hi], k = c.t > a.t ? Math.min(1, Math.max(0, (t - a.t) / (c.t - a.t))) : 0;
    let dh = c.h - a.h; while (dh > Math.PI) dh -= 2 * Math.PI; while (dh < -Math.PI) dh += 2 * Math.PI;
    return { x: a.x + (c.x - a.x) * k, z: a.z + (c.z - a.z) * k, h: a.h + dh * k };
  }
}

export const addon = {
  id: 'ghost_lap',
  needs: ['scene', 'player', 'racePhase', 'isPlaying'],
  install(host, opts) {
    const scene = host.cap('scene'), player = host.cap('player'), rec = new Recorder();
    const ghost = new THREE.Mesh(new THREE.BoxGeometry(2.0, 0.9, 4.4), new THREE.MeshBasicMaterial({ color: new THREE.Color(opts.color || '#7fe9ff'), transparent: true, opacity: opts.opacity ?? 0.4, depthWrite: false }));
    const nose = new THREE.Mesh(new THREE.BoxGeometry(1.2, 0.5, 1.2), ghost.material); nose.position.set(0, 0.5, 0.2); ghost.add(nose);
    ghost.visible = false; scene.add(ghost);
    let t = 0, improved = 0, laps = 0;
    host.on('start', () => { rec.reset(); t = 0; ghost.visible = false; improved = 0; laps = 0; });
    host.on('lap', (car, time) => { if (car !== player) return; laps++; if (rec.finish(time)) improved++; t = 0; });
    return {
      update(dt) {
        if (!host.cap('isPlaying')() || host.cap('racePhase')() !== 'racing') { ghost.visible = false; return; }
        t += dt; rec.rec(t, player.pos.x, player.pos.z, player.heading);
        const s = rec.sample(t);
        if (!s) { ghost.visible = false; return; }
        ghost.visible = true; ghost.position.set(s.x, 0.7, s.z); ghost.rotation.y = s.h;
      },
      destroy() { scene.remove(ghost); },
      report: () => ({ hasGhost: !!rec.best, bestLap: rec.best ? +rec.best.time.toFixed(2) : null, ghostVisible: ghost.visible, laps, improved }),
      selfTest: async () => {
        const r = new Recorder(); for (let i = 0; i <= 100; i++) r.rec(i * 0.1, i, 0, 0);
        const a = r.finish(10), mid = r.sample(5), edge = r.sample(10.5);
        for (let i = 0; i <= 120; i++) r.rec(i * 0.1, i, 5, 0); const slower = r.finish(12);
        for (let i = 0; i <= 80; i++) r.rec(i * 0.1, i, 9, 3.1); const faster = r.finish(8), wrap = r.sample(4);
        return { ok: a && !slower && faster && mid && Math.abs(mid.x - 50) < 0.6 && edge === null && wrap && Math.abs(wrap.z - 9) < 1e-6, detail: `mid ${mid && mid.x.toFixed(1)}, best ${r.best && r.best.time}` };
      },
    };
  },
};
