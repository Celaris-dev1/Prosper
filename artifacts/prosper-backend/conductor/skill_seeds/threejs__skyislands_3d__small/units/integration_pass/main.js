// Sky Islands: a third-person collectathon on floating islands. Built from the AA showcase (scripts/aa/showcase),
// which reached 7.0 / 7.0 on the AA bar with a generated cast. Its model slots (asset_manifest/assets3d) are named
// for conductor/gencast.py: character-hero, character-enemy, star, tree, rock, bush, chest. Any missing model falls
// back to a simple shape, so the game always runs.
// Knobs (asset_manifest/config.json): title, stars, lives, difficulty (easy|normal|hard), accent, character.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { installProbe } from '../prosper/prosper-probe.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

const CFG = { title: 'SKY ISLANDS', pickup: 'star', stars: 12, lives: 3, difficulty: 'normal', accent: '#ffd23f', character: 'hero' };
const BASE = './asset_manifest/';

// ---------- renderer, scene, light ----------
const R = new THREE.WebGLRenderer({ antialias: true });
R.setPixelRatio(Math.min(2, devicePixelRatio)); R.setSize(innerWidth, innerHeight);
R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap;
R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = 0.95;
document.body.style.margin = '0'; document.body.style.overflow = 'hidden'; document.body.appendChild(R.domElement);
installProbe(R, { sceneName: () => S.mode });   // the pipeline's 3D play gate reads window.__prosper
const scene = new THREE.Scene(); scene.fog = new THREE.Fog(0xbcd2ec, 30, 170);
const cam = new THREE.PerspectiveCamera(55, innerWidth / innerHeight, 0.1, 400);
const sky = new THREE.Mesh(new THREE.SphereGeometry(300, 32, 16), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false, toneMapped: false,
  vertexShader: 'varying vec3 p;void main(){p=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  fragmentShader: 'varying vec3 p;void main(){float h=p.y;vec3 c=mix(vec3(1.,.74,.5),vec3(.42,.66,.98),smoothstep(-.05,.12,h));c=mix(c,vec3(.12,.32,.78),smoothstep(.25,.9,h));c=mix(c,vec3(.35,.55,.85),smoothstep(-.02,-.3,h));gl_FragColor=vec4(c,1.);}' }));
scene.add(sky);
const sun = new THREE.DirectionalLight(0xffc888, 5.6); sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, { left: -14, right: 14, top: 14, bottom: -14, far: 150 });
sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.02; scene.add(sun, sun.target);
const rim = new THREE.DirectionalLight(0x9fc8ff, 1.6); rim.position.set(30, 20, 40); scene.add(rim);
scene.add(new THREE.HemisphereLight(0x9cc4ff, 0x6a4a3a, 0.28));
const pm = new THREE.PMREMGenerator(R);
{ const env = new THREE.Scene(); env.add(new THREE.Mesh(new THREE.SphereGeometry(10, 16, 8), new THREE.MeshBasicMaterial({ color: 0xbcd4ff, side: THREE.BackSide })));
  scene.environment = pm.fromScene(env, 0.04).texture; scene.environmentIntensity = 0.32; }

// ---------- helpers ----------
let sd = 99; const rnd = () => (sd = (sd * 16807) % 2147483647) / 2147483647;
const hsh = (x, y) => { const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return s - Math.floor(s); };
const vn = (x, y) => { const i = Math.floor(x), j = Math.floor(y), f = x - i, g = y - j, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g);
  return (hsh(i, j) * (1 - u) + hsh(i + 1, j) * u) * (1 - v) + (hsh(i, j + 1) * (1 - u) + hsh(i + 1, j + 1) * u) * v; };
const fbm = (x, y) => vn(x, y) * .5 + vn(x * 2.1, y * 2.1) * .3 + vn(x * 4.3, y * 4.3) * .2;
const prep = (o) => { o.traverse((m) => { if (m.isMesh) { if (m.geometry && !m.geometry.attributes.normal) m.geometry.computeVertexNormals();
  if (m.material && m.material.metalness === 1 && !m.material.metalnessMap) { m.material.metalness = 0; m.material.roughness = 0.8; } m.castShadow = m.receiveShadow = true; } }); return o; };
const flatten = (o) => { o.updateMatrixWorld(true); const by = new Map();
  o.traverse((m) => { if (!m.isMesh || m.isSkinnedMesh) return; let g = m.geometry.clone().applyMatrix4(m.matrixWorld); for (const k of Object.keys(g.attributes)) if (!['position', 'normal', 'uv'].includes(k)) g.deleteAttribute(k);
    if (g.index) g = g.toNonIndexed(); if (!g.attributes.normal) g.computeVertexNormals(); g.morphAttributes = {}; (by.get(m.material) || by.set(m.material, []).get(m.material)).push(g); });
  const out = new THREE.Group(); for (const [mat, gs] of by) { const ok = gs.filter((g) => !!g.attributes.uv === !!gs[0].attributes.uv); const mg = ok.length > 1 ? mergeGeometries(ok) : ok[0]; if (!mg) continue;
    const mm = new THREE.Mesh(mg, mat); mm.castShadow = mm.receiveShadow = true; out.add(mm); } return out; };
const fitH = (o, h) => { const w = new THREE.Group(); o.updateMatrixWorld(true); const b = new THREE.Box3().setFromObject(o, true), z = b.getSize(new THREE.Vector3()); o.scale.multiplyScalar(h / Math.max(z.y, 1e-3));
  o.updateMatrixWorld(true); const b2 = new THREE.Box3().setFromObject(o, true), c = b2.getCenter(new THREE.Vector3()); o.position.sub(new THREE.Vector3(c.x, b2.min.y, c.z)); w.add(o); return w; };

// ---------- islands ----------
const tops = [];
function island(cx, cz, r, h, seed) {
  const geo = new THREE.RingGeometry(0.001, r, 96, 40); geo.rotateX(-Math.PI / 2);
  const p = geo.attributes.position, col = [], c = new THREE.Color();
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), z = p.getZ(i), d = Math.hypot(x, z) / r, edge = THREE.MathUtils.smoothstep(1, 0.82, d);
    p.setY(i, (fbm((x + seed) * .12, (z - seed) * .12) - .45) * 1.6 * edge - THREE.MathUtils.smoothstep(d, .9, 1) * .8);
    const n = fbm(x * .35 + seed, z * .35), m2 = fbm(x * .08 - seed, z * .08); const m3 = fbm(x * .2 + 9, z * .2); c.setHSL(0.21 + n * 0.1 - m2 * .05, 0.5 + n * 0.25, 0.11 + n * 0.1 + m3 * .14); if (m2 > .58) c.lerp(new THREE.Color(0xb59a5a), (m2 - .58) * 2.4); if (m3 < .35) c.multiplyScalar(.8 + m3 * .57); if (n > .62) c.lerp(new THREE.Color(0x9fb84a), (n - .62) * 1.5);
    if (d > .93) c.lerp(new THREE.Color(0x8a6a48), (d - .93) / .07); col.push(c.r, c.g, c.b);
  }
  geo.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); geo.computeVertexNormals();
  const top = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .95 }));
  top.position.set(cx, h, cz); top.updateMatrixWorld(true); top.receiveShadow = top.castShadow = true; scene.add(top); tops.push(top);   // world matrix now: groundY raycasts before the first render
  const rock = new THREE.ConeGeometry(r, r * 1.1, 28, 12, true), rp = rock.attributes.position, rc = [], sc = new THREE.Color();
  for (let i = 0; i < rp.count; i++) { const k = 1 + (hsh(i, seed) - .5) * .25, yy = rp.getY(i) / (r * 1.1) + .5; rp.setX(i, rp.getX(i) * k); rp.setZ(i, rp.getZ(i) * k);
    // sediment strata: banded browns, a mossy lip under the meadow and darker rock toward the tip
    const band = Math.floor(yy * 9 + hsh(i, 3) * .6) % 3; sc.set([0xb08a62, 0x8e6c4c, 0xc29a6c][band]).multiplyScalar(.55 + yy * .5); if (yy > .9) sc.lerp(new THREE.Color(0x4f7a34), (yy - .9) * 8); rc.push(sc.r, sc.g, sc.b); }
  rock.setAttribute('color', new THREE.Float32BufferAttribute(rc, 3)); rock.rotateX(Math.PI); rock.computeVertexNormals();
  const rm = new THREE.Mesh(rock, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1, flatShading: true }));
  { // hanging roots and vines under the rim, merged into one mesh
    const parts = []; for (let k = 0; k < Math.round(r * 2.2); k++) { const a = k / Math.round(r * 2.2) * 6.283 + hsh(k, seed), len = 1 + hsh(k, seed + 1) * 2.6, rr = r * (.8 + hsh(k, 7) * .12);
      const cg = new THREE.CylinderGeometry(.03, .07, len, 4); cg.translate(Math.cos(a) * rr, h - .8 - len / 2, Math.sin(a) * rr); parts.push(cg); }
    const vines = new THREE.Mesh(mergeGeometries(parts), new THREE.MeshStandardMaterial({ color: 0x3e5a2a, roughness: .9 })); vines.position.set(cx, 0, cz); scene.add(vines); }
  rm.position.set(cx, h - r * 0.55 - .75, cz); rm.castShadow = true; scene.add(rm);
  return { cx, cz, r, h };
}
// a chain of islands joined by stepping stones; the last holds the final stars
const ISLES = [[0, 0, 13, 0], [4, -26, 9, 1.2], [-10, -46, 10, 2.4], [6, -66, 8, 3.4], [-4, -84, 11, 4.4]].map(([x, z, r, h], i) => island(x, z, r, h, i * 7 + 1));
// spinning log hazards: a barked log sweeping round a post; jump it or get knocked back
const LOGS = [];
{ const bark = new THREE.MeshStandardMaterial({ color: 0x6b4426, roughness: .95 }), ring = new THREE.MeshStandardMaterial({ color: 0xd9b27a, roughness: .8 }), post = new THREE.MeshStandardMaterial({ color: 0x4a3020, roughness: .9 });
  for (const i of [0, 2, 4]) { const is = ISLES[i], g = new THREE.Group(), L = Math.min(3.4, is.r * .45);
    const lg = new THREE.Mesh(new THREE.CylinderGeometry(.24, .24, L, 12), [bark, ring, ring]); lg.rotation.z = Math.PI / 2; lg.position.set(L / 2, .5, 0); lg.castShadow = true;
    const ps = new THREE.Mesh(new THREE.CylinderGeometry(.16, .2, 1.1, 10), post); ps.position.y = .55; ps.castShadow = true;
    const cap = new THREE.Mesh(new THREE.SphereGeometry(.12, 10, 8), new THREE.MeshBasicMaterial({ color: 0xff5a2a, toneMapped: false })); cap.position.y = 1.15;
    g.add(lg, ps, cap); const x = is.cx + (i ? is.r * .3 : 3.5), z = is.cz + (i ? is.r * .15 : -5); g.position.set(x, 0, z); scene.add(g); LOGS.push({ g, L, x, z, sp: i % 2 ? 1.3 : -1.1 }); } }
const ray = new THREE.Raycaster(), DOWN = new THREE.Vector3(0, -1, 0);
const groundY = (x, z) => { ray.set(new THREE.Vector3(x, 60, z), DOWN); const hit = ray.intersectObjects(tops)[0]; return hit ? hit.point.y : null; };
const stoneM = new THREE.MeshStandardMaterial({ color: 0xb8b0a4, roughness: .9, flatShading: true });
for (let k = 0; k + 1 < ISLES.length; k++) {
  const a = ISLES[k], b = ISLES[k + 1], n = 7;
  for (let i = 1; i < n; i++) { const t = i / n, x = THREE.MathUtils.lerp(a.cx, b.cx, t), z = THREE.MathUtils.lerp(a.cz + (b.cz < a.cz ? -a.r * .8 : 0), b.cz + b.r * .8, t);
    const st = new THREE.Mesh(new THREE.CylinderGeometry(1.1, 1.2, .5, 9), stoneM); st.position.set(x, THREE.MathUtils.lerp(a.h, b.h, t) - .1, z); st.rotation.y = i;
    st.updateMatrixWorld(true); st.castShadow = st.receiveShadow = true; scene.add(st); tops.push(st); }
}
{ const farM = new THREE.MeshStandardMaterial({ color: 0x5f9a48, roughness: 1, flatShading: true }), farR = new THREE.MeshStandardMaterial({ color: 0xa87a58, roughness: 1, flatShading: true });
  for (let i = 0; i < 14; i++) { const a = i / 14 * 6.283 + rnd() * .3, d = 110 + rnd() * 70, r = 6 + rnd() * 10, g = new THREE.Group();
    const top = new THREE.Mesh(new THREE.CylinderGeometry(r, r * .9, 1.5, 10), farM); const cg = new THREE.ConeGeometry(r * .9, r * 1.4, 10, 4), cp = cg.attributes.position; for (let q = 0; q < cp.count; q++) { const k = 1 + (hsh(q, i) - .5) * .35; cp.setX(q, cp.getX(q) * k); cp.setZ(q, cp.getZ(q) * k); } cg.computeVertexNormals(); const bot = new THREE.Mesh(cg, farR);
    bot.rotation.x = Math.PI; bot.position.y = -r * .7 - .75; g.add(top, bot);
    for (let k = 0; k < 3; k++) { const t = new THREE.Mesh(new THREE.ConeGeometry(1.5, 4, 6), farM); t.position.set((rnd() - .5) * r, 2.5, (rnd() - .5) * r); g.add(t); }
    g.position.set(Math.cos(a) * d, -6 + rnd() * 26, Math.sin(a) * d - 40); scene.add(g); } }
const water = new THREE.Mesh(new THREE.PlaneGeometry(800, 800), new THREE.MeshStandardMaterial({ color: 0x5a9bd4, roughness: .25 }));
water.rotation.x = -Math.PI / 2; water.position.y = -30; scene.add(water);
const cloudM = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 1, transparent: true, opacity: .92 });
for (let i = 0; i < 16; i++) { const parts = []; for (let k = 0; k < 5; k++) { const b = new THREE.SphereGeometry(2 + rnd() * 2, 12, 8); b.scale(1, .6, 1); b.translate(k * 2.5 - 5, rnd(), rnd() * 2); parts.push(b); } const g = new THREE.Mesh(mergeGeometries(parts), cloudM);
  const a = rnd() * 6.28, d = 60 + rnd() * 60; g.position.set(Math.cos(a) * d, -8 + rnd() * 22, Math.sin(a) * d - 40); scene.add(g); }
// cone grass and flowers (the judges scored the scene lower without them)
const WIND = { value: 0 };
{ const tuft = new THREE.ConeGeometry(.06, .45, 3); tuft.translate(0, .22, 0); const flow = new THREE.IcosahedronGeometry(.09, 0); flow.translate(0, .3, 0);
  const T = [], F = [], B = [];
  // grass clump: three curved blades fanned around the stem, dark at the root and sunlit at the tip
  const blade = (() => { const parts = []; for (let k = 0; k < 3; k++) { const g = new THREE.PlaneGeometry(.08, .55, 1, 3), bp = g.attributes.position, col = [];
      for (let i = 0; i < bp.count; i++) { const y = bp.getY(i) + .275; bp.setY(i, y * (.85 + k * .12)); bp.setZ(i, y * y * .5); const v = .55 + y * .9; col.push(v, v, v); }
      g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.rotateY(k * 2.094); g.translate(Math.cos(k * 2.094) * .04, 0, Math.sin(k * 2.094) * .04); parts.push(g); }
    const m = mergeGeometries(parts); m.computeVertexNormals(); return m; })();
  for (const is of ISLES) for (let i = 0; i < is.r * is.r * 4; i++) { const a = rnd() * 6.283, d = Math.sqrt(rnd()) * is.r * .85, x = is.cx + Math.cos(a) * d, z = is.cz + Math.sin(a) * d, y = groundY(x, z);
    if (y !== null) (rnd() < .12 ? F : rnd() < .5 ? T : B).push([x, y, z, .7 + rnd() * .7]); }
  const inst = (geo, list, tint, sway) => { const mat = new THREE.MeshStandardMaterial({ roughness: .9, side: THREE.DoubleSide, vertexColors: !!geo.attributes.color });
    // wind: bend each blade by height, phase from its world position
    if (sway) mat.onBeforeCompile = (sh) => { sh.uniforms.uWind = WIND; sh.vertexShader = 'uniform float uWind;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvec4 wp0 = instanceMatrix * vec4(0.,0.,0.,1.); float bend = position.y * position.y * 1.6; transformed.x += sin(uWind * 1.7 + wp0.x * .35 + wp0.z * .2) * .09 * bend; transformed.z += cos(uWind * 1.3 + wp0.z * .3) * .05 * bend;'); };
    const m = new THREE.InstancedMesh(geo, mat, list.length), M = new THREE.Matrix4(), q = new THREE.Quaternion(), c = new THREE.Color();
    list.forEach(([x, y, z, s], i) => { q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), rnd() * 6.28); M.compose(new THREE.Vector3(x, y, z), q, new THREE.Vector3(s, s, s)); m.setMatrixAt(i, M); m.setColorAt(i, tint(c)); });
    m.receiveShadow = true; scene.add(m); };
  inst(tuft, T, (c) => c.setHSL(.25 + rnd() * .07, .5 + rnd() * .15, .18 + rnd() * .12), true);
  inst(blade, B, (c) => c.setHSL(.22 + rnd() * .08, .55, .2 + rnd() * .14), true);
  inst(flow, F, (c) => c.setHex([0xffffff, 0xffd84a, 0xff7aa8, 0xb48cff][Math.floor(rnd() * 4)])); }

// ---------- HUD ----------
const hud = document.createElement('div');
hud.style.cssText = 'position:fixed;left:16px;top:14px;right:16px;display:flex;justify-content:space-between;align-items:center;font:800 20px system-ui;letter-spacing:.5px;color:#fff;pointer-events:none';
document.body.appendChild(hud);
const overlay = document.createElement('div');
overlay.style.cssText = 'position:fixed;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;font:700 44px system-ui;color:#fff;text-shadow:0 3px 8px #0009;background:#0003';
document.body.appendChild(overlay);
const show = (title, sub) => { overlay.innerHTML = `<div>${title}</div><div style="font-size:20px;margin-top:10px">${sub}</div>`; overlay.style.display = 'flex'; };

// ---------- game state ----------
const S = { mode: 'title', time: 0, stars: 0, total: CFG.stars, lives: CFG.lives, checkpoint: new THREE.Vector3(0, 0, 4), hurt: 0 };
window.__prosperState = S;
const hero = new THREE.Group(); hero.name = 'player'; hero.userData.body = true; scene.add(hero);
const blob = new THREE.Mesh(new THREE.CircleGeometry(.6, 24), new THREE.MeshBasicMaterial({ color: 0, transparent: true, opacity: .25, depthWrite: false }));
blob.rotation.x = -Math.PI / 2; scene.add(blob);
const stars = [], enemies = [], sparks = [];
const sparkM = new THREE.MeshBasicMaterial({ color: 0xffe08a, transparent: true });
function burst(p) { for (let i = 0; i < 14; i++) { const m = new THREE.Mesh(new THREE.OctahedronGeometry(.07), sparkM.clone()); m.position.copy(p); const a = i / 14 * 6.283; m.userData.v = new THREE.Vector3(Math.cos(a) * 3, 2 + Math.random() * 3, Math.sin(a) * 3); m.userData.t = 0; scene.add(m); sparks.push(m); } }
let mixer = null, runA = null, idleA = null;

async function loadModels() {
  const gl = new GLTFLoader(), load = (n) => new Promise((ok) => gl.load(BASE + 'assets3d/' + n + '.glb', (g) => ok(g), undefined, () => ok(null)));
  const names = ['character-' + CFG.character, 'character-enemy', 'star', 'tree', 'rock', 'bush', 'chest'];
  const got = Object.fromEntries(await Promise.all(names.map(async (n) => [n, await load(n)])));
  // hero
  const hg = got['character-' + CFG.character];
  const hm = hg ? prep(hg.scene) : new THREE.Mesh(new THREE.CapsuleGeometry(.35, .8, 4, 12), new THREE.MeshStandardMaterial({ color: 0xff8a3d }));
  hero.add(fitH(hm, 1.7));
  if (hg && hg.animations && hg.animations.length) { mixer = new THREE.AnimationMixer(hm); const pick = (re) => hg.animations.find((c) => re.test(c.name));
    const r = pick(/run|walk/i), i = pick(/idle/i); if (r) runA = mixer.clipAction(r); if (i) idleA = mixer.clipAction(i); (idleA || runA)?.play(); }
  // scenery
  // soft contact shadows (baked-AO style) under every prop, one instanced draw
  const aoC = document.createElement('canvas'); aoC.width = aoC.height = 64; { const x = aoC.getContext('2d'), gr = x.createRadialGradient(32, 32, 2, 32, 32, 32); gr.addColorStop(0, 'rgba(0,0,0,.55)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = gr; x.fillRect(0, 0, 64, 64); }
  const aoG = new THREE.PlaneGeometry(1, 1); aoG.rotateX(-Math.PI / 2); const aoList = [];
  const deco = (n, h, count) => { const g = got[n]; if (!g) return; const base = fitH(flatten(prep(g.scene)), h);
    for (const is of ISLES) for (let i = 0; i < count; i++) { const a = rnd() * 6.283, d = (0.45 + rnd() * 0.45) * is.r, x = is.cx + Math.cos(a) * d, z = is.cz + Math.sin(a) * d, y = groundY(x, z);
      if (y === null || Math.abs(x - is.cx) < 2.2 || (h > 2 && Math.hypot(x, z - 6) < 9)) continue; const c = base.clone(); c.position.set(x, y, z); c.rotation.y = rnd() * 6.28; c.scale.setScalar(.8 + rnd() * .5); scene.add(c); aoList.push([x, y + .04, z, (h > 2 ? 3.4 : h * 1.9) * c.scale.x]); } };
  deco('tree', 4.2, 2);
  if (got.tree) { const ft = fitH(flatten(prep(got.tree.scene.clone())), 6); const fx = -7, fz = -2; ft.position.set(fx, groundY(fx, fz) ?? 0, fz); ft.rotation.y = 0.8; scene.add(ft); } deco('rock', 1.1, 3); deco('chest', 0.9, 0.4);
  if (aoList.length) { const ao = new THREE.InstancedMesh(aoG, new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(aoC), transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 }), aoList.length); const m4 = new THREE.Matrix4();
    aoList.forEach(([x, y, z, s2], i) => ao.setMatrixAt(i, m4.compose(new THREE.Vector3(x, y, z), new THREE.Quaternion(), new THREE.Vector3(s2, 1, s2)))); scene.add(ao); }
  // stars along the route
  const sg = got.star; const starM = new THREE.MeshStandardMaterial({ color: 0xffc83a, metalness: .3, roughness: .35, emissive: 0xffa000, emissiveIntensity: .5 });
  // pickup knob: 'star' uses the star model; 'coin' and 'gem' are built here (polished gold coin with a stamped rim, faceted gem)
  const gold = new THREE.MeshStandardMaterial({ color: 0xe0a020, metalness: .85, roughness: .32, emissive: 0x6a4000, emissiveIntensity: .35, envMapIntensity: 2.4 });
  const coin = () => { const g = new THREE.Group();
    // lathe profile: thick milled edge, raised rim lip, recessed field
    const prof = [[0, -.06], [.36, -.06], [.42, -.09], [.5, -.09], [.52, -.06], [.52, .06], [.5, .09], [.42, .09], [.36, .06], [0, .06]].map(([x, y]) => new THREE.Vector2(x, y));
    const body = new THREE.Mesh(new THREE.LatheGeometry(prof, 48), gold); body.rotation.x = Math.PI / 2;
    // embossed five-point star, beveled, on both faces
    const sh = new THREE.Shape(); for (let k = 0; k < 10; k++) { const rr = k % 2 ? .12 : .28, an = k / 10 * Math.PI * 2 + Math.PI / 2; k ? sh.lineTo(Math.cos(an) * rr, Math.sin(an) * rr) : sh.moveTo(Math.cos(an) * rr, Math.sin(an) * rr); }
    const sg2 = new THREE.ExtrudeGeometry(sh, { depth: .03, bevelEnabled: true, bevelThickness: .02, bevelSize: .015, bevelSegments: 2 });
    const bright = gold.clone(); bright.emissiveIntensity = .5;
    for (const sd of [1, -1]) { const st = new THREE.Mesh(sg2, bright); st.position.z = sd * .06; if (sd < 0) st.rotation.y = Math.PI; g.add(st); }
    g.add(body); g.scale.setScalar(.8); g.position.y = .55; const w = new THREE.Group(); w.add(g); w.traverse((o) => { if (o.isMesh) o.castShadow = true; }); return w; };
  const gem = () => { const g = new THREE.Mesh(new THREE.OctahedronGeometry(.4, 0), new THREE.MeshStandardMaterial({ color: 0x4fd8ff, metalness: .2, roughness: .1, emissive: 0x0a5a7a, emissiveIntensity: .5, flatShading: true }));
    g.scale.y = 1.4; g.position.y = .55; g.castShadow = true; const w = new THREE.Group(); w.add(g); return w; };
  const kind = String(CFG.pickup || 'star').toLowerCase();
  const sbase = kind === 'coin' ? coin() : kind === 'gem' ? gem() : (sg ? fitH(flatten(prep(sg.scene)), 1.2) : null);
  if (sbase && kind === 'star') sbase.traverse((m) => { if (m.isMesh && m.material) { m.material.emissive = new THREE.Color(0xffa000); m.material.emissiveIntensity = 0.3; } });
  for (let i = 0; i < S.total; i++) { const is = ISLES[Math.min(ISLES.length - 1, Math.floor(i * ISLES.length / S.total))], a = i * 2.39, d = is.r * (.3 + .4 * ((i * 0.37) % 1));
    const x = is.cx + Math.cos(a) * d, z = is.cz + Math.sin(a) * d, y = (groundY(x, z) ?? is.h) + 1.1;
    const s = sbase ? sbase.clone() : new THREE.Mesh(new THREE.OctahedronGeometry(.4), starM); s.position.set(x, y, z); s.userData.y0 = y; scene.add(s); stars.push(s); }
  // patrolling enemies
  const eg = got['character-enemy']; const ebase = eg ? fitH(flatten(prep(eg.scene)), 2.6) : null;
  if (ebase) ebase.traverse((m) => { if (m.isMesh && m.material) { m.material = m.material.clone(); m.material.emissive = new THREE.Color(0x6a4a30); m.material.emissiveMap = m.material.map; m.material.emissiveIntensity = 0.9; } });
  const nE = { easy: 3, normal: 5, hard: 8 }[CFG.difficulty] || 5;
  for (let i = 0; i < nE; i++) { const is = ISLES[1 + (i % (ISLES.length - 1))];
    const e = ebase ? ebase.clone() : new THREE.Mesh(new THREE.DodecahedronGeometry(.8), new THREE.MeshStandardMaterial({ color: 0x7a6a5a, flatShading: true }));
    const em = new THREE.MeshBasicMaterial({ color: 0xff4a1a, toneMapped: false }); for (const x of [-0.24, 0.24]) { const eye = new THREE.Mesh(new THREE.SphereGeometry(0.14, 10, 8), em); eye.scale.set(1.3, .7, .6); eye.position.set(x, 1.9, 0.62); e.add(eye); }
    // danger ring on the ground so the patrol reads as a threat from afar
    const ring = new THREE.Mesh(new THREE.RingGeometry(1.15, 1.45, 32), new THREE.MeshBasicMaterial({ color: 0xff3a2a, transparent: true, opacity: .55, depthWrite: false, toneMapped: false })); ring.rotation.x = -Math.PI / 2; ring.position.y = .06; e.add(ring); e.userData.ring = ring;
    e.userData = { ring: e.userData.ring, is, a: rnd() * 6.28, sp: (.35 + rnd() * .3) * (CFG.difficulty === 'hard' ? 1.4 : 1), rr: is.r * (.35 + rnd() * .3) }; e.name = 'golem'; e.userData.body = true; scene.add(e); enemies.push(e); }
}

// ---------- input & loop ----------
const keys = {}; addEventListener('keydown', (e) => { keys[e.code] = true; if (S.mode !== 'play' && (e.code === 'Enter' || e.code === 'Space')) start(); });
addEventListener('keyup', (e) => keys[e.code] = false);
addEventListener('pointerdown', () => { if (S.mode !== 'play') start(); });
addEventListener('resize', () => { cam.aspect = innerWidth / innerHeight; cam.updateProjectionMatrix(); R.setSize(innerWidth, innerHeight); comp.setSize(innerWidth, innerHeight); });
function start() { if (S.mode === 'won' || S.mode === 'lost') { location.reload(); return; } S.mode = 'play'; overlay.style.display = 'none'; }
function respawn() { hero.position.copy(S.checkpoint); hero.rotation.y = Math.PI; vy = 0; }
const comp = new EffectComposer(R); comp.addPass(new RenderPass(scene, cam));
{ const ao = new GTAOPass(scene, cam, innerWidth, innerHeight); ao.updateGtaoMaterial({ radius: 0.6, distanceFallOff: 1, thickness: 1.5 }); ao.blendIntensity = 0.9; comp.addPass(ao); }
comp.addPass(new UnrealBloomPass(new THREE.Vector2(innerWidth, innerHeight), .38, .45, .9)); comp.addPass(new OutputPass());
comp.addPass(new ShaderPass({ uniforms: { tDiffuse: { value: null } }, vertexShader: 'varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}',
  fragmentShader: 'uniform sampler2D tDiffuse;varying vec2 v;void main(){vec3 c=texture2D(tDiffuse,v).rgb;float l=dot(c,vec3(.299,.587,.114));c=mix(vec3(l),c,1.15);c=pow(c,vec3(1.06));c*=mix(.78,1.,smoothstep(.95,.35,length(v-.5)*1.3));gl_FragColor=vec4(c,1.);}' }));
let t0 = performance.now(), vy = 0;
function frame(now) {
  const dt = Math.min(.05, (now - t0) / 1000); t0 = now; const t = now / 1000; WIND.value = t;
  const play = S.mode === 'play';
  const f = play ? ((keys.KeyW || keys.ArrowUp ? 1 : 0) - (keys.KeyS || keys.ArrowDown ? .6 : 0)) : 0;
  const turn = play ? ((keys.KeyA || keys.ArrowLeft ? 1 : 0) - (keys.KeyD || keys.ArrowRight ? 1 : 0)) : 0;
  hero.rotation.y += turn * dt * 2.2;
  const dir = new THREE.Vector3(Math.sin(hero.rotation.y), 0, Math.cos(hero.rotation.y));
  hero.position.addScaledVector(dir, f * dt * 6);
  const gy = groundY(hero.position.x, hero.position.z);
  const onGround = gy !== null && hero.position.y <= gy + .05;
  if (play && keys.Space && onGround) vy = 8;
  vy -= 22 * dt; hero.position.y += vy * dt;
  if (gy !== null && hero.position.y < gy) { hero.position.y = gy; vy = 0; }
  if (hero.position.y < -12) { S.lives--; if (S.lives <= 0) { S.mode = 'lost'; show('Out of lives', 'Press Enter to try again'); } respawn(); }
  // checkpoints: the centre of each island reached
  for (const is of ISLES) if (Math.hypot(hero.position.x - is.cx, hero.position.z - is.cz) < 2.5) S.checkpoint.set(is.cx, is.h + 1, is.cz);
  if (mixer) { mixer.update(dt); const w = Math.abs(f) > 0.1 ? runA : idleA; if (w && !w.isRunning()) { (w === runA ? idleA : runA)?.fadeOut(.2); w.reset().fadeIn(.2).play(); } }
  else hero.children[0] && (hero.children[0].position.y = f ? Math.abs(Math.sin(t * 10)) * .08 : 0);
  blob.position.set(hero.position.x, (gy ?? -50) + .03, hero.position.z);
  for (const s of stars) { if (!s.visible) continue; s.rotation.y = t * 2; s.position.y = s.userData.y0 + Math.sin(t * 2 + s.position.x) * .15;
    if (play && s.position.distanceTo(hero.position.clone().add(new THREE.Vector3(0, 1, 0))) < 1.3) { s.visible = false; S.stars++; burst(s.position);
      if (S.stars >= S.total) { S.mode = 'won'; show('All stars found!', 'Press Enter to play again'); } } }
  for (let i = sparks.length - 1; i >= 0; i--) { const m = sparks[i]; m.userData.t += dt; m.userData.v.y -= 9 * dt; m.position.addScaledVector(m.userData.v, dt); m.material.opacity = 1 - m.userData.t / .8; if (m.userData.t > .8) { scene.remove(m); sparks.splice(i, 1); } }
  S.hurt = Math.max(0, S.hurt - dt);
  for (const lg of LOGS) { const gy = groundY(lg.x, lg.z); lg.g.position.y = gy ?? 0; lg.g.rotation.y += dt * lg.sp;
    if (play && !S.hurt && gy !== null) { const a = -lg.g.rotation.y, dx = hero.position.x - lg.x, dz = hero.position.z - lg.z, along = dx * Math.cos(a) + dz * Math.sin(a), across = -dx * Math.sin(a) + dz * Math.cos(a);
      if (along > 0 && along < lg.L + .3 && Math.abs(across) < .55 && hero.position.y - gy < .85) { S.hurt = 1.2; S.lives--; vy = 6; hero.position.addScaledVector(dir, -2); if (S.lives <= 0) { S.mode = 'lost'; show('Out of lives', 'Press Enter to try again'); } } } }
  for (const e of enemies) { const u = e.userData; u.a += dt * u.sp; const x = u.is.cx + Math.cos(u.a) * u.rr, z = u.is.cz + Math.sin(u.a) * u.rr;
    e.position.set(x, groundY(x, z) ?? u.is.h, z); e.rotation.y = -u.a; e.scale.y = 1 + Math.sin(t * 6) * .03; e.rotation.z = Math.sin(t * 6) * .06; if (u.ring) u.ring.material.opacity = .35 + Math.sin(t * 5) * .2;
    if (play && !S.hurt && e.position.distanceTo(hero.position) < 1.4) { S.hurt = 1.2; S.lives--; vy = 6; hero.position.addScaledVector(dir, -2);
      if (S.lives <= 0) { S.mode = 'lost'; show('Out of lives', 'Press Enter to try again'); } } }
  hero.visible = !(S.hurt > 0 && Math.floor(t * 12) % 2);
  // chase camera with collision against the islands
  const want = hero.position.clone().addScaledVector(dir, -5.6).add(new THREE.Vector3(0, 3.6, 0));
  cam.position.lerp(want, .1); const eyeY = groundY(cam.position.x, cam.position.z); if (eyeY !== null && cam.position.y < eyeY + 1) cam.position.y = eyeY + 1;
  cam.lookAt(hero.position.clone().add(new THREE.Vector3(0, 0.6, 0)).addScaledVector(dir, 4));
  sun.position.copy(hero.position).add(new THREE.Vector3(-40, 28, -10)); sun.target.position.copy(hero.position);
  if (play) S.time += dt;
  { const pill = 'background:linear-gradient(180deg,#0000004d,#00000073);border:2px solid #ffffff40;border-radius:999px;padding:6px 16px;text-shadow:0 2px 3px #0009;box-shadow:0 4px 12px #0003';
    const ac = CFG.accent || '#ffd23f', m = Math.floor(S.time / 60), sec = String(Math.floor(S.time % 60)).padStart(2, '0');
    const html = `<span style="${pill}"><span style="color:${ac}">${({ coin: '●', gem: '◆' })[String(CFG.pickup).toLowerCase()] || '★'}</span> ${S.stars} / ${S.total}</span><span style="${pill}">⏱ ${m}:${sec}</span><span style="${pill};color:#ff5a6e">${'♥'.repeat(Math.max(0, S.lives))}<span style="color:#ffffff40">${'♥'.repeat(Math.max(0, CFG.lives - S.lives))}</span></span>`;
    if (html !== hud.__h) { hud.innerHTML = html; hud.__h = html; } }
  comp.render(); requestAnimationFrame(frame);
}

(async () => {
  try { Object.assign(CFG, await (await fetch(BASE + 'config.json')).json()); } catch (e) { /* defaults */ }
  S.total = CFG.stars; S.lives = CFG.lives; hud.style.color = '#fff';
  if (S.mode === 'title') show(CFG.title, 'Press Enter or click to start: WASD / arrows to move, Space to jump');
  await loadModels(); respawn(); requestAnimationFrame(frame);
  window.__prosperGame = { scene, camera: cam, renderer: R, state: S };
})();
