// The Starlane system: four stations, three scenery planets, a starfield, and asteroid fields that hurt. Positions come from the economy's STATIONS
// so the map and the market agree; everything here is scenery plus a rock list for collisions.
import * as THREE from 'three';
import { STATIONS } from '../economy_system/Market.js';

export const DOCK_RADIUS = 26;
const mulberry = (a) => () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
// asteroid fields sit between stations (never on a station) so a straight line sometimes costs hull
export const FIELDS = [{ x: 260, z: -90, r: 70, n: 34 }, { x: 120, z: 330, r: 60, n: 28 }, { x: -230, z: 200, r: 80, n: 36 }, { x: 330, z: 190, r: 55, n: 24 }, { x: -120, z: -200, r: 65, n: 26 }];
const PLANETS = [{ x: -900, z: -700, r: 230, a: '#c8793a', b: '#7a3b1d', bands: true }, { x: 1100, z: 700, r: 160, a: '#3b6fc8', b: '#1d3a7a', bands: false }, { x: 300, z: -1300, r: 320, a: '#a0b8c8', b: '#566c80', bands: true }];

function planetTexture(a, b, bands, seed) {
  const c = document.createElement('canvas'); c.width = 256; c.height = 128; const g = c.getContext('2d'), r = mulberry(seed);
  const grad = g.createLinearGradient(0, 0, 0, 128); grad.addColorStop(0, a); grad.addColorStop(1, b); g.fillStyle = grad; g.fillRect(0, 0, 256, 128);
  for (let i = 0; i < (bands ? 14 : 40); i++) { g.globalAlpha = 0.12 + r() * 0.18; g.fillStyle = r() > 0.5 ? a : b; if (bands) g.fillRect(0, r() * 128, 256, 3 + r() * 9); else { g.beginPath(); g.ellipse(r() * 256, r() * 128, 8 + r() * 30, 4 + r() * 14, 0, 0, 7); g.fill(); } }
  g.globalAlpha = 1; const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
function label(text, color) {
  const c = document.createElement('canvas'); c.width = 512; c.height = 96; const g = c.getContext('2d');
  g.font = '700 46px system-ui,sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.shadowColor = color; g.shadowBlur = 14; g.fillStyle = '#fff'; g.fillText(text, 256, 48);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, transparent: true, depthWrite: false })); s.scale.set(34, 6.4, 1); return s;
}

export function buildWorld(game) {
  const { scene, assets } = game, r = mulberry(11), world = { stations: [], rocks: [], update() {} };
  // stars: a shell of points, plus the sun
  const sp = new Float32Array(2400 * 3); for (let i = 0; i < 2400; i++) { const v = new THREE.Vector3(r() - 0.5, r() - 0.5, r() - 0.5).normalize().multiplyScalar(2600); sp.set([v.x, v.y, v.z], i * 3); }
  const sg = new THREE.BufferGeometry(); sg.setAttribute('position', new THREE.BufferAttribute(sp, 3));
  const stars = new THREE.Points(sg, new THREE.PointsMaterial({ color: 0xffffff, size: 3, sizeAttenuation: false, fog: false })); stars.frustumCulled = false; scene.add(stars);
  const sun = new THREE.DirectionalLight(0xfff0d8, 2.6); sun.position.set(-400, 300, 200); scene.add(sun, new THREE.HemisphereLight(0x4a62a8, 0x0a0c18, 0.8)); game.sun = sun;
  PLANETS.forEach((p, i) => {
    const m = new THREE.Mesh(new THREE.SphereGeometry(p.r, 48, 32), new THREE.MeshStandardMaterial({ map: planetTexture(p.a, p.b, p.bands, 20 + i), roughness: 0.9 }));
    m.position.set(p.x, -60, p.z); scene.add(m);
    if (p.bands && i === 0) { const ring = new THREE.Mesh(new THREE.RingGeometry(p.r * 1.35, p.r * 1.9, 64), new THREE.MeshBasicMaterial({ color: 0xd8c39a, side: THREE.DoubleSide, transparent: true, opacity: 0.45 })); ring.rotation.x = -1.25; ring.position.copy(m.position); scene.add(ring); }
  });
  // stations
  const palette = [0xffb347, 0x7ee081, 0xff6b4a, 0xd88aff];
  STATIONS.forEach((s, i) => {
    const g = new THREE.Group(); g.position.set(s.x, 0, s.z); g.name = 'station-' + s.id; scene.add(g);
    const hang = assets.model(['hangar_largeA', 'hangar_roundA', 'hangar_largeA', 'hangar_smallA'][i], { length: 26 }); hang.rotation.y = i * 0.9; g.add(hang);
    const dish = assets.model('satelliteDish_large', { length: 14 }); dish.position.set(13, 0, -9); dish.rotation.y = 0.6; g.add(dish);
    const gate = assets.model('gate_complex', { length: 16 }); gate.position.set(-12, 0, 11); gate.rotation.y = -0.4; g.add(gate);
    const rocket = assets.model('rocket_baseA', { length: 9 }); rocket.position.set(-2, 0, -15); g.add(rocket);
    const ring = new THREE.Mesh(new THREE.TorusGeometry(DOCK_RADIUS - 2, 0.35, 8, 72), new THREE.MeshBasicMaterial({ color: palette[i], transparent: true, opacity: 0.8 })); ring.rotation.x = Math.PI / 2; ring.position.y = 1; g.add(ring);
    const beam = new THREE.Mesh(new THREE.CylinderGeometry(0.6, 0.6, 90, 8, 1, true), new THREE.MeshBasicMaterial({ color: palette[i], transparent: true, opacity: 0.22, depthWrite: false })); beam.position.y = 45; g.add(beam);
    const tag = label(s.name, '#' + palette[i].toString(16).padStart(6, '0')); tag.position.y = 26; g.add(tag);
    world.stations.push({ def: s, group: g, ring, pos: new THREE.Vector3(s.x, 0, s.z), color: palette[i] });
  });
  // asteroid fields: instanced rocks (a few draw calls) plus a rock list for collisions
  const names = ['meteor', 'meteor_detailed', 'rock_largeA', 'rocks_smallA'], tr = names.map(() => []);
  for (const f of FIELDS) for (let k = 0; k < f.n; k++) {
    const a = r() * Math.PI * 2, d = Math.sqrt(r()) * f.r, size = 3 + r() * 5, x = f.x + Math.cos(a) * d, z = f.z + Math.sin(a) * d;
    if (STATIONS.some((s) => Math.hypot(s.x - x, s.z - z) < 60)) continue;
    const t = Math.floor(r() * names.length); tr[t].push({ x, y: (r() - 0.5) * 4, z, ry: r() * 6.28, s: size / 4 }); world.rocks.push({ x, z, r: size * 0.8 });
  }
  names.forEach((n, i) => { if (tr[i].length) { const b = assets.batch(n, tr[i], { length: 4 }); b.userData.rocks = tr[i].length; scene.add(b); world.rocksBatch = (world.rocksBatch || []).concat(b); } });
  world.update = (dt, t) => { for (const s of world.stations) { s.ring.rotation.z += dt * 0.4; s.ring.material.opacity = 0.65 + Math.sin(t * 2 + s.def.x) * 0.15; } };
  world.nearestStation = (p) => { let best = null, bd = 1e12; for (const s of world.stations) { const d = (s.pos.x - p.x) ** 2 + (s.pos.z - p.z) ** 2; if (d < bd) { bd = d; best = s; } } return best ? { st: best, d: Math.sqrt(bd) } : null; };
  world.hitRock = (p, rad = 1.6) => { for (const k of world.rocks) { const d = Math.hypot(k.x - p.x, k.z - p.z); if (d < k.r + rad) return { k, d }; } return null; };
  return world;
}
