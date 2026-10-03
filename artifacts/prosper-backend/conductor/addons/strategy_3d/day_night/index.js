// Day and night: the sun colour, strength and height follow the day number (one full cycle every `cycleDays` days).
import * as THREE from 'three';

const KEYS = [   // phase 0..1: colour, intensity, sun height
  { t: 0.00, c: 0xffb27a, i: 1.4, y: 0.35 }, { t: 0.25, c: 0xfff3dd, i: 2.8, y: 1.0 }, { t: 0.50, c: 0xffa05a, i: 1.5, y: 0.3 },
  { t: 0.75, c: 0x5a74c8, i: 0.55, y: 0.5 }, { t: 1.00, c: 0xffb27a, i: 1.4, y: 0.35 },
];
export function sample(phase) {
  const p = ((phase % 1) + 1) % 1; let a = KEYS[0], b = KEYS[1];
  for (let i = 0; i < KEYS.length - 1; i++) if (p >= KEYS[i].t && p <= KEYS[i + 1].t) { a = KEYS[i]; b = KEYS[i + 1]; break; }
  const f = (p - a.t) / Math.max(1e-6, b.t - a.t), col = new THREE.Color(a.c).lerp(new THREE.Color(b.c), f);
  return { color: col, intensity: a.i + (b.i - a.i) * f, y: a.y + (b.y - a.y) * f };
}

export const addon = {
  id: 'day_night',
  needs: ['scene', 'sun', 'city'],
  install(host, opts) {
    const sun = host.cap('sun'), city = host.cap('city'), cycle = Math.max(2, opts.cycleDays || 6);
    const base = sun.position.clone(), len = base.length(), target = { color: new THREE.Color(sun.color), intensity: sun.intensity, y: base.y / len };
    let phase = 0;
    const apply = (snap) => {
      phase = ((city.day + 1) / cycle) % 1; const s = sample(phase); target.color.copy(s.color); target.intensity = s.intensity; target.y = s.y;
      if (snap) { sun.color.copy(s.color); sun.intensity = s.intensity; }
    };
    host.on('day', () => apply(false)); host.on('start', () => apply(true)); try { apply(true); } catch { /* the glue's city may not exist yet: the 'start' event applies it */ }
    return {
      update(dt) {
        const k = Math.min(1, dt * 1.5); sun.color.lerp(target.color, k); sun.intensity += (target.intensity - sun.intensity) * k;
        const ang = phase * Math.PI * 2; sun.position.set(Math.cos(ang) * len * 0.6, len * target.y, Math.sin(ang) * len * 0.5);
      },
      report: () => ({ phase: +phase.toFixed(2), intensity: +sun.intensity.toFixed(2) }),
      selfTest: async () => { const a = sample(0.25).intensity, b = sample(0.75).intensity; return { ok: a > b * 2, detail: `noon ${a.toFixed(1)} vs night ${b.toFixed(1)}` }; },
    };
  },
};
