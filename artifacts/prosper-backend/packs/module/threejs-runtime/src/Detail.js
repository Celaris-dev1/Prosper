// Ground detail every template gets: instanced grass tufts, small flowers and pebbles scattered over large upward-facing
// surfaces, tinted from the surface's own colour. The AA judges' most common world note after "add shadows" was "the
// main platform is a large flat slab: add grass tufts, small flowers and pebbles" (scripts/aa results). Placement is
// raycast onto the real surfaces, seeded (same layout every load), capped, and skipped for water, roads, sky and
// characters. window.PROSPER_DETAIL = false or game.polish = { detail: false } turns it off.
import * as THREE from 'three';
import { uvColor } from './Look.js';

const MAX = 1800;

function surfaceColor(o) {
  const m = Array.isArray(o.material) ? o.material[0] : o.material;
  if (!m || !m.color) return null;
  const c = m.color.clone();
  if (m.map) { const uc = uvColor(o, m.map); if (uc) c.multiply(uc); }
  return c;
}

// grass, dirt, sand, snow: not water (blue), not tarmac (grey and dark), not lava or neon
function natural(c) {
  const hsl = {}; c.getHSL(hsl);
  if (hsl.l < 0.12) return false;
  if (hsl.h > 0.5 && hsl.h < 0.72 && hsl.s > 0.3) return false;             // water, ice-blue
  if (hsl.s < 0.12 && hsl.l < 0.7) return false;                             // asphalt, stone floors
  return true;
}

function candidates(scene) {
  const out = [], b = new THREE.Box3(), s = new THREE.Vector3();
  scene.traverse((o) => {
    if (!o.isMesh || !o.geometry || o.isInstancedMesh || o.userData.backdrop || o.userData.look || o.userData.voidFloor || o.userData.detail) return;
    for (let q = o; q; q = q.parent) if (q.userData.body || q.userData.cast || q.userData.castModel) return;
    const m = Array.isArray(o.material) ? o.material[0] : o.material;
    if (!m || m.transparent || m.isShaderMaterial || m.isMeshBasicMaterial) return;
    b.setFromObject(o).getSize(s);
    const area = s.x * s.z;
    if (area < 1.5 || area > 40000) return;
    const groundName = /block|tile|platform|ground|terrain|floor|island|grass|plain|field/i.test((o.name || '') + ' ' + (o.parent && o.parent.name || ''));
    if (s.y > Math.max(s.x, s.z) * (groundName ? 1.6 : 0.5)) return;   // slabs, or ground blocks named as such (Kenney platforms are cubes); not trees
    const c = surfaceColor(o);
    if (!c || !natural(c)) return;
    out.push({ o, box: b.clone(), area, color: c });
  });
  return out;
}

function tuftGeometry() {
  const g = new THREE.ConeGeometry(0.05, 0.32, 3, 1);
  g.translate(0, 0.16, 0);
  const parts = [];
  for (const [x, z, r, t] of [[0, 0, 0, 0], [0.06, 0.02, 0.35, 0.3], [-0.05, 0.04, -0.3, -0.25], [0.01, -0.06, 0.2, 0.1]]) {
    const p = g.clone(); p.rotateZ(r); p.rotateX(t); p.translate(x, 0, z); parts.push(p);
  }
  return merge(parts);
}

function merge(geos) {
  const flat = geos.map((g) => { const gi = g.index ? g.toNonIndexed() : g; gi.computeVertexNormals(); return gi; });
  let n = 0; for (const g of flat) n += g.attributes.position.count;
  const pos = new Float32Array(n * 3), nor = new Float32Array(n * 3); let k = 0;
  for (const gi of flat) {
    pos.set(gi.attributes.position.array, k * 3); nor.set(gi.attributes.normal.array, k * 3); k += gi.attributes.position.count;
  }
  const out = new THREE.BufferGeometry(); out.setAttribute('position', new THREE.BufferAttribute(pos.slice(0, k * 3), 3)); out.setAttribute('normal', new THREE.BufferAttribute(nor.slice(0, k * 3), 3));
  return out;
}

// Large natural surfaces get world-space noise in their albedo (patches of lighter and darker grass, a little hue drift),
// so a flat mint slab reads as ground. Each such mesh gets its own material copy; nothing else is touched.
const NOISE = `
  float dHash(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
  float dNoise(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f);
    return mix(mix(dHash(i), dHash(i+vec2(1,0)), f.x), mix(dHash(i+vec2(0,1)), dHash(i+vec2(1,1)), f.x), f.y); }
  float dFbm(vec2 p){ return dNoise(p)*0.55 + dNoise(p*2.3+7.1)*0.3 + dNoise(p*5.1-3.7)*0.15; }`;
function noiseGround(o) {
  if (o.userData.noised) return;
  o.userData.noised = true;
  const patch = (src) => { const m = src.clone();
  m.onBeforeCompile = (sh) => {
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vDetW;')
      .replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvDetW = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vDetW;' + NOISE)
      .replace('#include <color_fragment>', `#include <color_fragment>
        float dn = dFbm(vDetW.xz * 0.9);
        float dd = dNoise(vDetW.xz * 2.6);
        diffuseColor.rgb *= 0.72 + 0.5 * smoothstep(0.3, 0.7, dn) + 0.12 * (dd - 0.5);   // value noise sits near 0.5: stretch it
        diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(1.08, 1.0, 0.86), smoothstep(0.55, 0.8, dn) * 0.5);`);
  };
  m.customProgramCacheKey = () => 'prosper-ground-noise';
  return m; };
  o.material = Array.isArray(o.material) ? o.material.map(patch) : patch(o.material);
}

// A soft contact shadow under every character (Assets bodies and cast models): the judges asked for "a blob-shadow
// decal under the player so its position and landings read". Added once per character, as a child at its feet.
let _blobTex = null;
function blobTexture() {
  if (_blobTex) return _blobTex;
  const cv = document.createElement('canvas'); cv.width = cv.height = 64;
  const cx = cv.getContext('2d'), g = cx.createRadialGradient(32, 32, 2, 32, 32, 31);
  g.addColorStop(0, 'rgba(0,0,0,0.55)'); g.addColorStop(0.6, 'rgba(0,0,0,0.25)'); g.addColorStop(1, 'rgba(0,0,0,0)');
  cx.fillStyle = g; cx.fillRect(0, 0, 64, 64);
  _blobTex = new THREE.CanvasTexture(cv);
  return _blobTex;
}
function blobShadows(scene) {
  const b = new THREE.Box3(), s = new THREE.Vector3();
  scene.traverse((o) => {
    if (!(o.userData.body || o.userData.cast) || o.userData.blob || o.isMesh) return;
    o.userData.blob = true;
    b.setFromObject(o).getSize(s);
    const r = Math.max(0.25, Math.min(3, Math.max(s.x, s.z) * 0.6));
    if (!isFinite(r) || s.y > 8) return;
    const m = new THREE.Mesh(new THREE.CircleGeometry(r, 24), new THREE.MeshBasicMaterial({ map: blobTexture(), transparent: true, depthWrite: false, fog: false }));
    m.rotation.x = -Math.PI / 2; m.position.y = 0.03; m.renderOrder = 1; m.userData.detail = true; m.userData.lookSkip = true;
    m.raycast = () => {};
    const sc = o.getWorldScale(new THREE.Vector3()); m.scale.set(1 / (sc.x || 1), 1 / (sc.z || 1), 1);
    o.add(m);
  });
}

export function detailTick(game, frame) {
  if (typeof window !== 'undefined' && window.PROSPER_DETAIL === false) return;
  if ((game.polish || {}).detail === false) return;
  if (frame % 30 === 7) { try { blobShadows(game.scene); } catch (e) { /* no blob */ } }
  if (game._detail === game.scene) return;
  const now = performance.now();
  if (!game._detT0) game._detT0 = now;
  if (frame < 3 || now - game._detT0 < 1200) return;      // after the level is built (time, not frames: slow machines)
  game._detail = game.scene;
  const scene = game.scene, list = candidates(scene);
  if (!list.length) return;
  for (const c of list) { try { noiseGround(c.o); } catch (e) { /* keep the plain material */ } }
  const total = list.reduce((a, c) => a + Math.min(c.area, 900), 0);
  const per = Math.min(1.1, MAX / Math.max(1, total));      // instances per square unit
  let seed = 1234567; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const ray = new THREE.Raycaster(), down = new THREE.Vector3(0, -1, 0), hitTargets = list.map((c) => c.o);
  const tufts = [], flowers = [], pebbles = [];
  for (const c of list) {
    const n = Math.round(Math.min(c.area, 900) * per);
    for (let i = 0; i < n; i++) {
      const x = c.box.min.x + rnd() * (c.box.max.x - c.box.min.x), z = c.box.min.z + rnd() * (c.box.max.z - c.box.min.z);
      ray.set(new THREE.Vector3(x, c.box.max.y + 2, z), down);
      const h = ray.intersectObjects(hitTargets, false)[0];   // the visible top only: stacked blocks hide each other's tops
      if (!h || h.object !== c.o || !h.face) continue;
      const nrm = h.face.normal.clone().transformDirection(c.o.matrixWorld);
      if (nrm.y < 0.85) continue;                                            // tops only, not cliff sides
      const r = rnd(), item = { p: h.point, s: 0.45 + rnd() * 0.6, ry: rnd() * Math.PI * 2, c: c.color };
      (r < 0.72 ? tufts : r < 0.84 ? flowers : pebbles).push(item);
    }
  }
  const add = (geo, mat, items, tint) => {
    if (!items.length) return;
    const im = new THREE.InstancedMesh(geo, mat, items.length), m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), col = new THREE.Color();
    items.forEach((it, i) => {
      q.setFromEuler(e.set(0, it.ry, 0));
      m4.compose(it.p, q, new THREE.Vector3(it.s, it.s, it.s));
      im.setMatrixAt(i, m4);
      im.setColorAt(i, tint(it, col));
    });
    im.castShadow = false; im.receiveShadow = true; im.userData.detail = true; im.userData.lookSkip = true; im.frustumCulled = false;
    scene.add(im);
  };
  const hsl = {};
  add(tuftGeometry(), new THREE.MeshStandardMaterial({ roughness: 0.9 }), tufts, (it, col) => {
    it.c.getHSL(hsl); return col.setHSL(hsl.h + (rnd() - 0.5) * 0.05, Math.min(1, hsl.s * 1.25 + 0.05), Math.max(0.1, Math.min(0.5, hsl.l * (0.5 + rnd() * 0.25))));   // darker than the ground: tufts read as depth, not as frost
  });
  const FLOWER = [0xffffff, 0xffd84a, 0xff7aa8, 0xb48cff, 0xff8a3a];
  const fg = new THREE.IcosahedronGeometry(0.07, 0); fg.translate(0, 0.2, 0);
  add(fg, new THREE.MeshStandardMaterial({ roughness: 0.6 }), flowers, (it, col) => col.setHex(FLOWER[Math.floor(rnd() * FLOWER.length)]));
  const pg = new THREE.DodecahedronGeometry(0.1, 0); pg.scale(1, 0.55, 1);
  add(pg, new THREE.MeshStandardMaterial({ roughness: 0.95, flatShading: true }), pebbles, (it, col) => col.setHSL(0.08, 0.06, 0.45 + rnd() * 0.2));
}
