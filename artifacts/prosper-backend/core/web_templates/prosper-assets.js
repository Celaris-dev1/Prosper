// Pipeline-owned model helper for three.js builds. The asset_manifest unit downloads licensed models (Kenney CC0 kits)
// into asset_manifest/assets/downloaded/<id>/; this file turns them into scene objects without a unit writing a loader.
//
//   import { model } from 'prosper/assets';
//   const car = model('player_car', { size: 4 });           // a Group, usable at once; the GLB fills it when loaded
//   const rock = model('rock', { fallback: myBoxMesh });     // keeps the fallback mesh until (unless) a model arrives
//
// Ids match the manifest entity id exactly, then without its "hint_" prefix, then by shared words ("car" finds
// hint_player_car). A missing model never throws: the group keeps the fallback (or stays empty).
// autoDress(scene) also gives primitive-built bodies (mesh.userData.body = true, e.g. a player car made of boxes)
// the matching model, so a game that never calls model() still shows the real asset. userData.noDress opts out.
import * as THREE from 'three-real';

let manifestP = null;
let loaderP = null;
const cache = new Map();          // url -> Promise<gltf scene>
const PRIMS = new Set(['BoxGeometry', 'CylinderGeometry', 'ConeGeometry', 'SphereGeometry', 'CapsuleGeometry',
  'DodecahedronGeometry', 'IcosahedronGeometry', 'OctahedronGeometry', 'TetrahedronGeometry', 'TorusGeometry']);

const words = (s) => String(s || '').replace(/([a-z])([A-Z])/g, '$1 $2').toLowerCase().split(/[^a-z0-9]+/).filter((w) => w.length > 2);
const GENERIC = new Set(['hint', 'model', 'sprite', 'mesh', 'asset', 'the', 'and', 'glb']);

function manifest() {
  if (!manifestP) {
    manifestP = fetch('asset_manifest/assets/manifest.json')
      .then((r) => (r.ok ? r.json() : { sourced: [] }))
      .then((m) => (m.sourced || []).filter((e) => /\.(glb|gltf)$/i.test(e.local_path || ''))
        .map((e) => ({ id: e.entity_id, url: 'asset_manifest/' + e.local_path.replace(/^asset_manifest\//, ''),
          words: new Set(words(e.entity_id).filter((w) => !GENERIC.has(w))) })))
      .catch(() => []);
  }
  return manifestP;
}

export async function listModels() { return (await manifest()).map((e) => e.id); }

export async function findModel(id) {
  const all = await manifest();
  const want = String(id || '');
  let hit = all.find((e) => e.id === want) || all.find((e) => e.id === 'hint_' + want);
  if (!hit) {
    const ws = words(want).filter((w) => !GENERIC.has(w));
    let best = 0;
    for (const e of all) {
      const n = ws.filter((w) => e.words.has(w)).length;
      if (n > best) { best = n; hit = e; }
    }
  }
  return hit || null;
}

function gltfLoader() {
  if (!loaderP) loaderP = import('./three/addons/loaders/GLTFLoader.js').then((m) => new m.GLTFLoader());
  return loaderP;
}

async function loadScene(url) {
  if (!cache.has(url)) cache.set(url, gltfLoader().then((l) => new Promise((res, rej) => l.load(url, (g) => res(g.scene), undefined, rej))));
  return (await cache.get(url)).clone(true);
}

// Fit obj inside `box` (a Box3 in the parent's space) or to `size` on its longest side; sit it on the box floor.
function fit(obj, { size, box, keepAspect = true }) {
  obj.updateMatrixWorld(true);
  const b = new THREE.Box3().setFromObject(obj);
  if (b.isEmpty()) return obj;
  const s = b.getSize(new THREE.Vector3());
  let k = 1;
  if (box && !box.isEmpty()) {
    const t = box.getSize(new THREE.Vector3());
    // fit the footprint (x/z) so a car the size of its collision box looks right; height follows
    const kx = t.x / Math.max(1e-6, s.x), kz = t.z / Math.max(1e-6, s.z), ky = t.y / Math.max(1e-6, s.y);
    k = keepAspect ? Math.min(Math.max(kx, kz), ky * 2.5) : Math.min(kx, ky, kz);
    // a model authored facing +x into a box elongated in z: turn it a quarter so the long sides agree
    if ((s.x > s.z * 1.3 && t.z > t.x * 1.3) || (s.z > s.x * 1.3 && t.x > t.z * 1.3)) {
      obj.rotation.y += Math.PI / 2; return fit(obj, { size, box, keepAspect });
    }
  } else if (size) {
    k = size / Math.max(s.x, s.y, s.z);
  }
  obj.scale.multiplyScalar(k);
  obj.updateMatrixWorld(true);
  const b2 = new THREE.Box3().setFromObject(obj);
  const c = b2.getCenter(new THREE.Vector3());
  const floor = box && !box.isEmpty() ? box.min.y : 0;
  const cx = box && !box.isEmpty() ? box.getCenter(new THREE.Vector3()).x : 0;
  const cz = box && !box.isEmpty() ? box.getCenter(new THREE.Vector3()).z : 0;
  obj.position.x += cx - c.x; obj.position.z += cz - c.z; obj.position.y += floor - b2.min.y;
  return obj;
}

function shadowed(o) { o.traverse((m) => { if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; } }); return o; }

export async function loadModel(id, opts = {}) {
  try {
    const hit = await findModel(id);
    if (!hit) return null;
    const scene = await loadScene(hit.url);
    scene.name = 'model:' + hit.id;
    return shadowed(fit(scene, opts));
  } catch (e) {
    try { console.warn('[prosper-assets] ' + id + ':', e && e.message || e); } catch (_) {}
    return null;
  }
}

// Synchronous: returns a Group now; the model is added when it arrives and then the fallback is hidden.
export function model(id, opts = {}) {
  const g = new THREE.Group();
  g.name = String(id);
  const fb = opts.fallback || null;
  if (fb) g.add(fb);
  let box = null;
  if (fb) { fb.updateMatrixWorld(true); box = new THREE.Box3().setFromObject(fb); }
  loadModel(id, { size: opts.size || (box ? undefined : 1), box }).then((m) => {
    if (!m) return;
    g.add(m);
    if (fb) fb.visible = false;
  });
  return g;
}

const ROLE_WORDS = {
  player: ['player', 'hero', 'car', 'ship', 'craft', 'kart', 'vehicle', 'character'],
  enemy: ['enemy', 'rival', 'opponent', 'ai', 'monster', 'foe', 'boss'],
};

function primitiveOnly(obj) {
  let prims = 0, other = 0;
  obj.traverse((m) => { if (m.isMesh && m.geometry) { if (PRIMS.has(m.geometry.type)) prims++; else other++; } });
  return prims > 0 && other === 0;
}

// Give primitive-built bodies a real model. Safe to call every few frames; each object is tried once.
export function autoDress(scene) {
  scene.traverse((o) => {
    const u = o.userData;
    if (!u || !u.body || u.noDress || u._dressTried || !o.visible) return;
    u._dressTried = true;
    if (!primitiveOnly(o)) return;
    const n = words(o.name).join(' ');
    const role = /enemy|rival|opponent|\bai\b|monster|foe|boss/.test(n) ? 'enemy' : 'player';
    const candidates = [o.name, ...ROLE_WORDS[role]].filter(Boolean);
    (async () => {
      for (const c of candidates) {
        const hit = await findModel(c);
        if (!hit) continue;
        // fit to the body's own bounds, measured in its local space
        const inv = new THREE.Matrix4().copy(o.matrixWorld).invert();
        const box = new THREE.Box3();
        o.traverse((m) => {
          if (!m.isMesh) return;
          m.updateMatrixWorld(true);
          const bb = new THREE.Box3().setFromObject(m).applyMatrix4(inv);
          box.union(bb);
        });
        const m = await loadModel(hit.id, { box });
        if (!m) return;
        o.traverse((c2) => { if (c2.isMesh && c2.material) c2.material = Array.isArray(c2.material) ? c2.material.map(hide) : hide(c2.material); });
        o.add(m);
        u.dressed = hit.id;
        return;
      }
    })();
  });
}

function hide(mat) { const h = mat.clone(); h.visible = false; return h; }

if (typeof window !== 'undefined') window.ProsperAssets = { model, loadModel, listModels, findModel, autoDress };
