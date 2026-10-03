// Weather: rain or snow particles in a box that follows the camera, in cycles of clear and falling weather; the fog thickens while it falls.
// Reduced motion (a11y.reducedMotion) keeps the fog change and skips the moving particles.
import * as THREE from 'three';

/** Deterministic cycle: [{ kind, from, to }] covering `total` seconds, alternating clear spells and falls. */
export function plan(total, { clearSeconds = 55, fallSeconds = 35, kind = 'auto', seed = 1 } = {}) {
  let s = (seed * 2654435761) >>> 0 || 1; const r = () => { s = (Math.imul(s, 1664525) + 1013904223) >>> 0; return s / 4294967296; };
  const out = []; let t = clearSeconds * (0.5 + r() * 0.5);
  while (t < total) {
    const len = fallSeconds * (0.7 + r() * 0.6), k = kind === 'auto' ? (r() < 0.65 ? 'rain' : 'snow') : kind;
    out.push({ kind: k, from: +t.toFixed(1), to: +(t + len).toFixed(1) }); t += len + clearSeconds * (0.6 + r() * 0.8);
  }
  return out;
}

export const addon = {
  id: 'weather',
  needs: ['scene', 'camera', 'a11y'],
  install(host, opts) {
    const scene = host.cap('scene'), camera = host.cap('camera'), a11y = host.cap('a11y');
    const N = Math.max(100, Math.min(6000, opts.particles || 1400)), BOX = 28, HEIGHT = 18;
    const pos = new Float32Array(N * 3), speed = new Float32Array(N);
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    const mat = new THREE.PointsMaterial({ color: 0xcfe3ff, size: 0.12, transparent: true, opacity: 0, depthWrite: false });
    const pts = new THREE.Points(geo, mat); pts.frustumCulled = false; pts.name = 'weather'; pts.visible = false; scene.add(pts);
    const scatter = () => { for (let i = 0; i < N; i++) { pos[i * 3] = (Math.random() - 0.5) * BOX; pos[i * 3 + 1] = Math.random() * HEIGHT; pos[i * 3 + 2] = (Math.random() - 0.5) * BOX; speed[i] = 0.7 + Math.random() * 0.6; } geo.attributes.position.needsUpdate = true; };
    scatter();
    let t = 0, spells = plan(3600, { clearSeconds: opts.clearSeconds, fallSeconds: opts.fallSeconds, kind: opts.kind || 'auto', seed: 7 });
    let current = null, level = 0, falls = 0, baseDensity = null;
    host.on('start', () => { t = 0; level = 0; falls = 0; current = null; mat.opacity = 0; pts.visible = false; });
    return {
      update(dt) {
        t += dt;
        const now = spells.find((s) => t >= s.from && t <= s.to) || null;
        if (now && !current) { falls++; if (now.kind === 'rain') { mat.color.set(0xa9c7ff); mat.size = 0.1; } else { mat.color.set(0xffffff); mat.size = 0.2; } }
        current = now;
        level += ((now ? 1 : 0) - level) * Math.min(1, dt * 0.8);
        const fog = scene.fog;
        if (fog && 'density' in fog) { if (baseDensity === null) baseDensity = fog.density; fog.density = baseDensity * (1 + 0.9 * level); }
        const moving = !a11y.reducedMotion && level > 0.02;
        pts.visible = moving; mat.opacity = 0.7 * level;
        if (!moving) return;
        pts.position.set(camera.position.x, camera.position.y - 2, camera.position.z);
        const fall = current ? (current.kind === 'rain' ? 16 : 2.2) : 2.2, drift = current && current.kind === 'snow' ? 0.6 : 0.1;
        for (let i = 0; i < N; i++) {
          pos[i * 3 + 1] -= fall * speed[i] * dt; pos[i * 3] += Math.sin(t * 0.7 + i) * drift * dt;
          if (pos[i * 3 + 1] < 0) { pos[i * 3 + 1] = HEIGHT; pos[i * 3] = (Math.random() - 0.5) * BOX; pos[i * 3 + 2] = (Math.random() - 0.5) * BOX; }
        }
        geo.attributes.position.needsUpdate = true;
      },
      destroy() { scene.remove(pts); geo.dispose(); mat.dispose(); },
      report: () => ({ falling: !!current, kind: current ? current.kind : null, level: +level.toFixed(2), falls, reduced: !!a11y.reducedMotion }),
      selfTest: async () => { const p = plan(600, { clearSeconds: 30, fallSeconds: 20, kind: 'rain' }); return { ok: p.length >= 2 && p.every((x) => x.to > x.from && x.kind === 'rain') && p.every((x, i) => i === 0 || x.from > p[i - 1].to), detail: `${p.length} falls in 600 s` }; },
    };
  },
};
