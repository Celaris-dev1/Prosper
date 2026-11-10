// Pipeline-owned (conductor/model_shop). FACTORIES, META, WORLD and PALETTE are written above this line per build.
// Loaded by a <script type="module"> placed ahead of the game's own module, so `ProsperModels` exists before any unit runs.
//
//   const bear = ProsperModels.make('bear');                 // a new Group: base on y = 0, centred, front +Z, shadows on
//   const big  = ProsperModels.make('bear', { height: 3 });  // another size
//   ProsperModels.scatter('pine_tree', [{ x, z, ry, s }]);   // many copies, instanced (returns a Group to add to the scene)
//
// Nothing here throws into the game: an unknown name or a failing factory gives a small neutral placeholder.
import * as THREE from 'three';

const words = (s) => String(s || '').replace(/([a-z])([A-Z])/g, '$1 $2').toLowerCase().split(/[^a-z0-9]+/).filter(Boolean);

function find(name) {
  const want = words(name).join('_');
  if (FACTORIES[want]) return want;
  const ws = new Set(words(name));
  let best = null, score = 0;
  for (const k of Object.keys(FACTORIES)) {
    const n = words(k).filter((w) => ws.has(w)).length;
    if (n > score) { score = n; best = k; }
  }
  return best;
}

function placeholder(h) {
  const g = new THREE.Group(), mat = new THREE.MeshStandardMaterial({ color: 0x8a94a6, flatShading: true, roughness: 0.9 });
  const body = new THREE.Mesh(new THREE.CylinderGeometry(0.22 * h, 0.3 * h, 0.7 * h, 7), mat); body.position.y = 0.35 * h;
  const top = new THREE.Mesh(new THREE.SphereGeometry(0.2 * h, 7, 5), mat); top.position.y = 0.85 * h;
  g.add(body, top); g.userData.placeholder = true;
  return g;
}

// Bring whatever the factory built to the promised frame: base on y = 0, centred on x and z, the asked height.
function normalise(inner, height) {
  inner.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(inner), size = box.getSize(new THREE.Vector3()), c = box.getCenter(new THREE.Vector3());
  if (!isFinite(size.y) || size.y <= 0) return false;
  const k = height / size.y;
  inner.scale.multiplyScalar(k);
  inner.position.set(inner.position.x * k - c.x * k, inner.position.y * k - box.min.y * k, inner.position.z * k - c.z * k);
  return true;
}

const used = new Set();   // names the game itself asked for (the play gate reads it: a model nobody asked for was drawn from boxes instead)
function make(name, opts = {}) {
  const key = find(name), meta = (key && META[key]) || {};
  if (key && !opts.__pipeline) used.add(key);
  const height = Number(opts.height) > 0 ? Number(opts.height) : (meta.height || 1.5);
  const g = new THREE.Group(); g.name = String(name);
  let inner = null;
  if (key) {
    try { inner = FACTORIES[key](THREE, opts); if (!inner || !inner.isObject3D || !normalise(inner, height)) inner = null; }
    catch (e) { inner = null; try { console.warn('[models] ' + key + ': ' + (e && e.message || e)); } catch (_) {} }
  }
  if (!inner) inner = placeholder(height);
  inner.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
  g.add(inner);
  g.userData.parts = inner.userData.parts || {};
  g.userData.model = key || null; g.userData.role = meta.role || null; g.userData.height = height;
  return g;
}

// Many copies of one model as InstancedMesh (one per sub-mesh). transforms: [{ x, y, z, ry, s }]
function scatter(name, transforms, opts = {}) {
  if (find(name) && !opts.__pipeline) used.add(find(name));
  const proto = make(name, { ...opts, __pipeline: true }), out = new THREE.Group(); out.name = 'scatter_' + name;
  proto.updateMatrixWorld(true);
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), p = new THREE.Vector3(), s = new THREE.Vector3(), w = new THREE.Matrix4();
  proto.traverse((o) => {
    if (!o.isMesh) return;
    const im = new THREE.InstancedMesh(o.geometry, o.material, transforms.length);
    transforms.forEach((t, i) => {
      q.setFromAxisAngle(up, t.ry || 0); p.set(t.x || 0, t.y || 0, t.z || 0); s.setScalar(t.s || 1);
      m.compose(p, q, s); w.multiplyMatrices(m, o.matrixWorld); im.setMatrixAt(i, w);
    });
    im.castShadow = true; im.receiveShadow = true; im.frustumCulled = false; im.instanceMatrix.needsUpdate = true;
    out.add(im);
  });
  return out;
}

const api = {
  make, scatter,
  has: (name) => !!find(name),
  list: () => Object.keys(FACTORIES).map((k) => ({ name: k, ...META[k] })),
  scenery: () => (WORLD.scenery || []).filter((n) => FACTORIES[n]),
  palette: PALETTE, world: WORLD,
  used: () => [...used],
};
globalThis.ProsperModels = api;
export { make, scatter };
export default api;
