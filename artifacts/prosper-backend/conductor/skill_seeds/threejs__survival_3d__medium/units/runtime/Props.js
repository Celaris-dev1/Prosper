// Scene dressing: the model names assets and counts, the runtime places them. A bare plane and a few boxes is what
// makes generated 3D look empty; scatter() and groundPlane() fill the world with varied, seeded scenery.
//
//   dress(game, { look: 'dusk', ground: { size: 160, color: 0x4a5a3a }, props: [{ model: 'tree', count: 40, height: [3, 6] }], seed: 7 })
//
// `model` names are the manifest names already loaded by game.boot(); a name that failed to load becomes the usual
// placeholder box, so dressing never throws.
import * as THREE from 'three';
import { applyLook } from './Look.js';

function rng(seed) {                                  // mulberry32: same seed, same scenery, so the screenshot gate is stable
  let a = seed >>> 0;
  return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
const pick = (r, v, d) => (Array.isArray(v) ? v[0] + (v[1] - v[0]) * r() : (v ?? d));

// A ground plane with large-scale colour variation (a flat plane is the single biggest "empty scene" tell).
export function groundPlane(game, { size = 160, color = 0x4a5a3a, variation = 0.18, y = 0, seed = 1 } = {}) {
  const seg = 48, geo = new THREE.PlaneGeometry(size, size, seg, seg); geo.rotateX(-Math.PI / 2);
  const r = rng(seed), base = new THREE.Color(color), cols = [];
  const p = geo.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const n = Math.sin(p.getX(i) * 0.09 + seed) * Math.cos(p.getZ(i) * 0.07 - seed) * 0.5 + (r() - 0.5) * 0.35;
    const c = base.clone().offsetHSL(n * 0.03, n * 0.08, n * variation); cols.push(c.r, c.g, c.b);
  }
  geo.setAttribute('color', new THREE.Float32BufferAttribute(cols, 3));
  const m = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95, metalness: 0 }));
  m.position.y = y; m.receiveShadow = true; m.name = 'ground_dressed';
  game.scene.add(m);
  return m;
}

// Scatter `count` copies of a loaded model inside a ring/rect, skipping a clear zone (e.g. the play area or track).
export function scatter(game, model, { count = 20, area = 80, clear = 0, height, scale, seed = 1, y = 0, yaw = true } = {}) {
  const r = rng(seed * 9973 + model.length), group = new THREE.Group(); group.name = `scatter_${model}`;
  for (let i = 0, tries = 0; i < count && tries < count * 20; tries++) {
    const x = (r() - 0.5) * area * 2, z = (r() - 0.5) * area * 2;
    if (Math.hypot(x, z) < clear) continue;
    const o = game.assets.model(model, { height: pick(r, height, undefined), scale: pick(r, scale, undefined), shadows: true });
    o.position.set(x, y, z); if (yaw) o.rotation.y = r() * Math.PI * 2;
    group.add(o); i++;
  }
  game.scene.add(group);
  return group;
}

export function dress(game, { look = 'day', lookOverrides = {}, ground, props = [], seed = 1 } = {}) {
  applyLook(game, look, lookOverrides);
  const out = { ground: null, props: [] };
  if (ground !== false) out.ground = groundPlane(game, { seed, ...(ground || {}) });
  props.forEach((p, i) => out.props.push(scatter(game, p.model, { seed: seed + i + 1, area: (ground && ground.size ? ground.size / 2 : 80) * 0.9, ...p })));
  return out;
}
