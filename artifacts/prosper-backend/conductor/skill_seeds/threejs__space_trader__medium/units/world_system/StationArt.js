// Procedural station art for the Starlane: an octagonal hull with panel seams and rivets, colour trim stripes, hazard bands
// around the docking bay, emissive window strips, a glowing bay mouth with landing posts, blinking nav lights, a spinning hoop
// with solar wings and a mast beacon. Everything is primitives and canvas textures. Static parts are merged per material, so a
// station costs about ten draw calls. The bay faces local +z. Gameplay never reads this: docking uses DOCK_RADIUS in Starlane.js.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

const L = 22, HALF = L / 2, BEVEL = 0.6, FRONT = HALF + BEVEL;          // hull length, and the bay face (local z)
const R = 8.5, RIN = R * Math.cos(Math.PI / 8) + BEVEL;                  // octagon radius and distance to a flat face
const BAY_W = 8.4, BAY_H = 6.2, BAY_HALF_W = BAY_W / 2, BAY_HALF_H = BAY_H / 2;
const CARDINAL = [0, Math.PI / 2, Math.PI, (3 * Math.PI) / 2], DIAG = [Math.PI / 4, (3 * Math.PI) / 4, (5 * Math.PI) / 4, (7 * Math.PI) / 4];

function rng(seed) { let a = seed | 0; return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

// canvas textures, made once and shared by every station
let TEX = null;
function textures() {
  if (TEX) return TEX;
  const canvas = (w, h, draw) => { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); return c; };
  const wrap = (c, srgb) => { const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4; if (srgb) t.colorSpace = THREE.SRGBColorSpace; return t; };
  const r = rng(5);
  // hull: 4x4 seamed panels per tile with rivets and a few vents; also used as the bump map
  const hull = canvas(256, 256, (g) => {
    g.fillStyle = '#7d8592'; g.fillRect(0, 0, 256, 256);
    for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) {
      const x = i * 64, y = j * 64, v = r();
      g.fillStyle = v < 0.3 ? 'rgba(20,24,30,0.22)' : v > 0.75 ? 'rgba(255,255,255,0.12)' : 'rgba(0,0,0,0)';
      g.fillRect(x, y, 64, 64);
      g.strokeStyle = '#1b2029'; g.lineWidth = 3; g.strokeRect(x, y, 64, 64);
      g.strokeStyle = 'rgba(225,232,242,0.35)'; g.lineWidth = 1; g.strokeRect(x + 2, y + 2, 60, 60);
      g.fillStyle = '#4a515c';
      for (const [dx, dy] of [[7, 7], [57, 7], [7, 57], [57, 57]]) { g.beginPath(); g.arc(x + dx, y + dy, 1.8, 0, 7); g.fill(); }
      if (v > 0.6 && v < 0.75) { g.fillStyle = '#2b3139'; for (let k = 0; k < 4; k++) g.fillRect(x + 18, y + 14 + k * 9, 28, 4); }
    }
  });
  // roughness varies in blotches, so the hull is not one flat sheen (green channel of the roughness map)
  const rough = canvas(128, 128, (g) => { for (let i = 0; i < 16; i++) for (let j = 0; j < 16; j++) { const v = 120 + Math.floor(r() * 120); g.fillStyle = `rgb(${v},${v},${v})`; g.fillRect(i * 8, j * 8, 8, 8); } });
  // hazard stripes: diagonal yellow and black, seamless
  const hazard = canvas(128, 128, (g, w, h) => {
    const d = g.createImageData(w, h);
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const on = (x + y) % 64 < 32, k = (y * w + x) * 4;
      d.data[k] = on ? 18 : 255; d.data[k + 1] = on ? 18 : 186; d.data[k + 2] = on ? 18 : 0; d.data[k + 3] = 255;
    }
    g.putImageData(d, 0, 0);
  });
  // window strip: lit segments on a dark band (emissive)
  const windows = canvas(128, 32, (g) => {
    g.fillStyle = '#000'; g.fillRect(0, 0, 128, 32);
    for (let x = 0; x < 128; x += 9) if (r() > 0.2) { const b = 0.55 + r() * 0.45; g.fillStyle = `rgb(${Math.round(255 * b)},${Math.round(226 * b)},${Math.round(170 * b)})`; g.fillRect(x + 1, 6, 6, 20); }
  });
  // solar wing: blue cells with silver grid lines
  const solar = canvas(256, 256, (g) => {
    g.fillStyle = '#1a2f5c'; g.fillRect(0, 0, 256, 256);
    for (let i = 0; i < 8; i++) for (let j = 0; j < 8; j++) { g.fillStyle = `rgba(60,110,200,${0.05 + r() * 0.12})`; g.fillRect(i * 32 + 2, j * 32 + 2, 28, 28); }
    g.strokeStyle = '#8fb0e6'; g.lineWidth = 2;
    for (let i = 0; i <= 256; i += 32) { g.beginPath(); g.moveTo(i, 0); g.lineTo(i, 256); g.moveTo(0, i); g.lineTo(256, i); g.stroke(); }
  });
  // soft round glow: white centre to black edge (additive)
  const glow = canvas(128, 128, (g) => {
    const grd = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    grd.addColorStop(0, '#ffffff'); grd.addColorStop(0.35, '#7a7a7a'); grd.addColorStop(1, '#000000');
    g.fillStyle = grd; g.fillRect(0, 0, 128, 128);
  });
  const hullTex = wrap(hull, true);
  // the hull's world-space UVs (extruded sides) repeat about every 6 units; the roughness map must share that transform
  hullTex.repeat.set(1 / 6, 1 / 6);
  const roughTex = wrap(rough, false); roughTex.repeat.set(1 / 6, 1 / 6);
  TEX = { hull: hullTex, rough: roughTex, hazard: wrap(hazard, true), windows: wrap(windows, true), solar: wrap(solar, true), glow: wrap(glow, true) };
  return TEX;
}

function octagon(radius, rot) {
  const s = new THREE.Shape();
  for (let k = 0; k < 8; k++) { const a = rot + (k * Math.PI) / 4; const x = Math.cos(a) * radius, y = Math.sin(a) * radius; if (k) s.lineTo(x, y); else s.moveTo(x, y); }
  s.closePath(); return s;
}
// a flat strip on the hull face at angle a (0 = +x), thickness t, width w, length len, centred at distance `rad` from the axis
const slab = (a, t, w, len, rad) => new THREE.BoxGeometry(t, w, len).rotateZ(a).translate(Math.cos(a) * rad, Math.sin(a) * rad, 0);
const box = (w, h, d, x, y, z) => new THREE.BoxGeometry(w, h, d).translate(x, y, z);
const flat = (g) => (g.index ? g.toNonIndexed() : g);
function scaleUV(g, su, sv) { const uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * su, uv.getY(i) * sv); uv.needsUpdate = true; return g; }
function merged(list, material, name) {
  const m = new THREE.Mesh(mergeGeometries(list.map(flat), false), material); m.name = name; return m;
}

/**
 * The station's visual parts. Returns { group, update(dt, t) }: add `group` to the station (local origin = its centre) and call
 * update every frame; it spins the hoop and blinks the nav lights. `color` is the station's accent colour.
 */
export function stationArt(color, { seed = 1 } = {}) {
  const T = textures(), col = new THREE.Color(color), r = rng(seed * 97 + 3);
  const hullMat = new THREE.MeshStandardMaterial({ map: T.hull, bumpMap: T.hull, bumpScale: 2, roughnessMap: T.rough, roughness: 1, metalness: 0.55 });
  const trimMat = new THREE.MeshStandardMaterial({ color: col, emissive: col, emissiveIntensity: 0.22, metalness: 0.25, roughness: 0.4 });
  const hazardMat = new THREE.MeshStandardMaterial({ map: T.hazard, roughness: 0.55, metalness: 0.1 });
  const winMat = new THREE.MeshStandardMaterial({ color: 0x161b24, emissive: 0xffe2a8, emissiveMap: T.windows, emissiveIntensity: 1.8, roughness: 0.5 });
  const solarMat = new THREE.MeshStandardMaterial({ map: T.solar, roughness: 0.35, metalness: 0.7 });
  const darkMat = new THREE.MeshStandardMaterial({ color: 0x07090e, roughness: 0.9, metalness: 0.1 });
  const glowMat = new THREE.MeshBasicMaterial({ map: T.glow, color: col, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false });

  const body = [], trim = [], hazard = [], win = [], solar = [], dark = [];

  // hull: an octagonal prism along z with chamfered edges
  body.push(new THREE.ExtrudeGeometry(octagon(R, Math.PI / 8), { depth: L, bevelEnabled: true, bevelSize: BEVEL, bevelThickness: BEVEL, bevelSegments: 2 }).translate(0, 0, -HALF));
  // colour trim along the four cardinal edges, window strips along the four diagonal faces
  for (const a of CARDINAL) trim.push(slab(a, 0.4, 1.1, L + 0.6, RIN + 0.12));
  for (const a of DIAG) win.push(slab(a, 0.3, 2.0, 15, RIN + 0.1));
  // greeble: mounts and vents on the top and bottom faces
  for (let i = 0; i < 12; i++) body.push(box(1 + r() * 1.6, 0.8, 1 + r() * 1.8, (r() - 0.5) * 9, (r() < 0.5 ? RIN : -RIN) + (r() < 0.5 ? 0.4 : -0.4), (r() - 0.5) * L * 0.8));

  // docking bay on the front face: trim frame, hazard bands above and below, a dark recess, and a glowing mouth
  const fz = FRONT + 0.2;
  trim.push(box(BAY_W + 1.4, 0.7, 0.5, 0, BAY_HALF_H + 0.35, fz), box(BAY_W + 1.4, 0.7, 0.5, 0, -BAY_HALF_H - 0.35, fz));
  trim.push(box(0.7, BAY_H + 0.7, 0.5, -BAY_HALF_W - 0.35, 0, fz), box(0.7, BAY_H + 0.7, 0.5, BAY_HALF_W + 0.35, 0, fz));
  hazard.push(scaleUV(box(BAY_W + 1.4, 0.8, 0.3, 0, BAY_HALF_H + 1.2, fz), 6, 1), scaleUV(box(BAY_W + 1.4, 0.8, 0.3, 0, -BAY_HALF_H - 1.2, fz), 6, 1));
  dark.push(box(BAY_W, BAY_H, 0.2, 0, 0, FRONT + 0.05));
  // two bright light bars inside the bay mouth, and the landing posts that flank the approach
  win.push(box(BAY_W - 0.6, 0.18, 0.1, 0, BAY_HALF_H - 0.8, FRONT + 0.12), box(BAY_W - 0.6, 0.18, 0.1, 0, -BAY_HALF_H + 0.8, FRONT + 0.12));
  for (const sx of [-1, 1]) trim.push(box(0.5, 0.6, 6, sx * 5.6, -4.5, FRONT + 3));

  // solar wings behind the hoop, on short struts
  for (const sx of [-1, 1]) {
    solar.push(box(9, 0.25, 6.5, sx * (RIN + 6.5), 0, -8));
    body.push(box(2.2, 0.35, 0.35, sx * (RIN + 1), 0, -8));
  }
  // mast with a crossbar; its tip is a blinking light
  trim.push(new THREE.CylinderGeometry(0.18, 0.25, 10, 6).translate(0, RIN + 5, -7), box(3, 0.25, 0.25, 0, RIN + 8, -7));

  // the spinning hoop around the hull: a torus with four pods, rotating about the hull axis
  const hoopGeo = mergeGeometries([new THREE.TorusGeometry(13, 0.35, 8, 56)].concat([0, 1, 2, 3].map((k) => {
    const a = (k * Math.PI) / 2; return box(1.6, 1.6, 1.2, Math.cos(a) * 13, Math.sin(a) * 13, 0);
  })).map(flat), false);
  const hoop = new THREE.Mesh(hoopGeo, trimMat); hoop.position.z = -3;

  const group = new THREE.Group(); group.name = 'station-art';
  const hullMesh = merged(body, hullMat, 'hull'); hullMesh.castShadow = true; hullMesh.receiveShadow = true;
  group.add(hullMesh, merged(trim, trimMat, 'trim'), merged(hazard, hazardMat, 'hazard'), merged(win, winMat, 'windows'), merged(solar, solarMat, 'solar'), merged(dark, darkMat, 'bay-dark'));
  // the glowing bay mouth and its halo
  const mouth = new THREE.Mesh(new THREE.PlaneGeometry(BAY_W, BAY_H), glowMat); mouth.position.set(0, 0, FRONT + 0.16); mouth.name = 'bay-mouth';
  const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: T.glow, color: col, blending: THREE.AdditiveBlending, transparent: true, depthWrite: false, opacity: 0.2, toneMapped: false }));
  halo.position.set(0, 0, FRONT + 1.5); halo.scale.set(16, 12, 1);
  group.add(mouth, halo, hoop);

  // nav lights: eight corners of the front face, the two landing-post tips, the mast tip. One InstancedMesh, recoloured per frame.
  const lights = [];
  for (let k = 0; k < 8; k++) {
    const a = Math.PI / 8 + (k * Math.PI) / 4;
    lights.push({ x: Math.cos(a) * (R + 0.2), y: Math.sin(a) * (R + 0.2), z: FRONT + 0.1, c: k % 2 ? new THREE.Color(0xff3b3b) : new THREE.Color(0xe8f4ff), period: 2.4 + r() * 0.8, phase: r() * 3 });
  }
  for (const sx of [-1, 1]) lights.push({ x: sx * 5.6, y: -4.5, z: FRONT + 6.2, c: col.clone(), period: 1.6, phase: sx > 0 ? 0.8 : 0 });
  lights.push({ x: 0, y: RIN + 10.1, z: -7, c: new THREE.Color(0xff2a2a), period: 1.2, phase: 0 });
  const navMesh = new THREE.InstancedMesh(new THREE.SphereGeometry(0.28, 8, 6), new THREE.MeshBasicMaterial({ color: 0xffffff, toneMapped: false }), lights.length);
  const m4 = new THREE.Matrix4(), tmp = new THREE.Color();
  lights.forEach((p, i) => { m4.makeTranslation(p.x, p.y, p.z); navMesh.setMatrixAt(i, m4); navMesh.setColorAt(i, p.c); });
  navMesh.name = 'nav-lights'; group.add(navMesh);

  // per frame: spin the hoop, pulse the bay mouth, blink the nav lights (short on-flash, bright enough to bloom)
  const update = (dt, t) => {
    hoop.rotation.z += dt * 0.25;
    glowMat.opacity = 0.8 + 0.2 * Math.sin(t * 1.7);
    lights.forEach((p, i) => {
      const on = (t + p.phase) % p.period < p.period * 0.22;
      tmp.copy(p.c).multiplyScalar(on ? 4 : 0.12); navMesh.setColorAt(i, tmp);
    });
    navMesh.instanceColor.needsUpdate = true;
  };
  return { group, update };
}
