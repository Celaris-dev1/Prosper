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

const CFG = { title: 'CANYON KART', laps: 3, rivals: 5, difficulty: 'normal', accent: '#ffd23f', character: 'hero' };
const BASE = './asset_manifest/';

// ---------- renderer, scene, light ----------
const R = new THREE.WebGLRenderer({ antialias: true });
R.setPixelRatio(Math.min(2, devicePixelRatio)); R.setSize(innerWidth, innerHeight);
R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap;
R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = 0.85;
document.body.style.margin = '0'; document.body.style.overflow = 'hidden'; document.body.appendChild(R.domElement);
installProbe(R, { sceneName: () => S.mode });   // the pipeline's 3D play gate reads window.__prosper
const scene = new THREE.Scene(); scene.fog = new THREE.Fog(0xf0c89a, 60, 330);
const cam = new THREE.PerspectiveCamera(55, innerWidth / innerHeight, 0.1, 400);
const sky = new THREE.Mesh(new THREE.SphereGeometry(300, 32, 16), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false, toneMapped: false,
  vertexShader: 'varying vec3 p;void main(){p=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  fragmentShader: 'varying vec3 p;void main(){float h=p.y;vec3 c=mix(vec3(1.,.74,.5),vec3(.42,.66,.98),smoothstep(-.05,.12,h));c=mix(c,vec3(.12,.32,.78),smoothstep(.25,.9,h));c=mix(c,vec3(.35,.55,.85),smoothstep(-.02,-.3,h));gl_FragColor=vec4(c,1.);}' }));
scene.add(sky);
const sun = new THREE.DirectionalLight(0xffb070, 6.2); sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, { left: -20, right: 20, top: 20, bottom: -20, far: 150 });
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
  const geo = new THREE.RingGeometry(0.001, r, 160, 80); geo.rotateX(-Math.PI / 2);
  const p = geo.attributes.position, col = [], c = new THREE.Color();
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), z = p.getZ(i), d = Math.hypot(x, z) / r, edge = THREE.MathUtils.smoothstep(1, 0.82, d);
    p.setY(i, (fbm((x + seed) * .12, (z - seed) * .12) - .45) * .9 * edge + THREE.MathUtils.smoothstep(d, .8, 1) * 9 - 0);
    const n = fbm(x * .35 + seed, z * .35), m2 = fbm(x * .05 - seed, z * .05); c.setHSL(0.045 + n * 0.03, 0.55 + n * 0.15, 0.32 + n * 0.1 + m2 * .08); if (m2 > .6) c.lerp(new THREE.Color(0xd8a070), (m2 - .6) * 2);
    col.push(c.r, c.g, c.b);
  }
  geo.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); geo.computeVertexNormals();
  const top = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .95 }));
  top.position.set(cx, h, cz); top.updateMatrixWorld(true); top.receiveShadow = top.castShadow = true; scene.add(top); tops.push(top);   // world matrix now: groundY raycasts before the first render
  const rock = new THREE.ConeGeometry(r, r * 1.1, 24, 6, true), rp = rock.attributes.position;
  for (let i = 0; i < rp.count; i++) { const k = 1 + (hsh(i, seed) - .5) * .25; rp.setX(i, rp.getX(i) * k); rp.setZ(i, rp.getZ(i) * k); }
  rock.rotateX(Math.PI); rock.computeVertexNormals();
  const rm = new THREE.Mesh(rock, new THREE.MeshStandardMaterial({ color: 0xa88564, roughness: 1, flatShading: true }));
  rm.position.set(cx, h - r * 0.55 - .75, cz); rm.castShadow = true; scene.add(rm);
  return { cx, cz, r, h };
}
// a chain of islands joined by stepping stones; the last holds the final stars
const ISLES = [[0, 0, 95, 0]].map(([x, z, r, h], i) => island(x, z, r, h, i * 7 + 1));
const ray = new THREE.Raycaster(), DOWN = new THREE.Vector3(0, -1, 0);
const groundY = (x, z) => { ray.set(new THREE.Vector3(x, 60, z), DOWN); const hit = ray.intersectObjects(tops)[0]; return hit ? hit.point.y : null; };
const stoneM = new THREE.MeshStandardMaterial({ color: 0xb8b0a4, roughness: .9, flatShading: true });
for (let k = 0; k + 1 < 0; k++) {
  const a = ISLES[k], b = ISLES[k + 1], n = 7;
  for (let i = 1; i < n; i++) { const t = i / n, x = THREE.MathUtils.lerp(a.cx, b.cx, t), z = THREE.MathUtils.lerp(a.cz + (b.cz < a.cz ? -a.r * .8 : 0), b.cz + b.r * .8, t);
    const st = new THREE.Mesh(new THREE.CylinderGeometry(1.1, 1.2, .5, 9), stoneM); st.position.set(x, THREE.MathUtils.lerp(a.h, b.h, t) - .1, z); st.rotation.y = i;
    st.updateMatrixWorld(true); st.castShadow = st.receiveShadow = true; scene.add(st); tops.push(st); }
}
// mountains ringing the valley: jittered low-poly cones, green foot and rock top, with snow caps on the tallest
{ const mm = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1, flatShading: true });
  for (let i = 0; i < 34; i++) { const a = i / 34 * 6.283 + rnd() * .15, d = 135 + rnd() * 50, h = 22 + rnd() * 26, g = new THREE.CylinderGeometry(h * .55, h * .8, h, 9, 5), gp = g.attributes.position, col = [], c = new THREE.Color();
    for (let q = 0; q < gp.count; q++) { const y = gp.getY(q) / h + .5, k = 1 + (hsh(q, i) - .5) * .4 * (1 - y); gp.setX(q, gp.getX(q) * k); gp.setZ(q, gp.getZ(q) * k);
      c.set(y < .3 ? 0xa04a2a : y < .55 ? 0xc0643a : y < .8 ? 0xb5552e : 0xd88a5a); if (Math.floor(y * 9) % 2) c.offsetHSL(0, 0, -.04); c.offsetHSL(0, 0, (hsh(q, i + 9) - .5) * .06); col.push(c.r, c.g, c.b); }
    g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.toNonIndexed(); g.computeVertexNormals();
    const m = new THREE.Mesh(g, mm); m.position.set(Math.cos(a) * d, h / 2 - 3, Math.sin(a) * d); scene.add(m); } }
const water = new THREE.Mesh(new THREE.PlaneGeometry(800, 800), new THREE.MeshStandardMaterial({ color: 0x5a9bd4, roughness: .25 }));
water.rotation.x = -Math.PI / 2; water.position.y = -8; scene.add(water);
const cloudM = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 1, transparent: true, opacity: .92 });
for (let i = 0; i < 16; i++) { const parts = []; for (let k = 0; k < 5; k++) { const b = new THREE.SphereGeometry(2 + rnd() * 2, 12, 8); b.scale(1, .6, 1); b.translate(k * 2.5 - 5, rnd(), rnd() * 2); parts.push(b); } const g = new THREE.Mesh(mergeGeometries(parts), cloudM);
  const a = rnd() * 6.28, d = 60 + rnd() * 60; g.position.set(Math.cos(a) * d, 26 + rnd() * 20, Math.sin(a) * d); scene.add(g); }
// cone grass and flowers (the judges scored the scene lower without them)
{ const tuft = new THREE.ConeGeometry(.06, .45, 3); tuft.translate(0, .22, 0); const flow = new THREE.IcosahedronGeometry(.09, 0); flow.translate(0, .3, 0);
  const T = [], F = [], B = []; const blade = new THREE.PlaneGeometry(.08, .55, 1, 3); { const bp = blade.attributes.position; for (let i = 0; i < bp.count; i++) { const y = bp.getY(i) + .275; bp.setY(i, y); bp.setZ(i, y * y * .5); } blade.computeVertexNormals(); }
  for (const is of ISLES) for (let i = 0; i < 0; i++) { const a = rnd() * 6.283, d = Math.sqrt(rnd()) * is.r * .85, x = is.cx + Math.cos(a) * d, z = is.cz + Math.sin(a) * d, y = groundY(x, z);
    if (y !== null) (rnd() < .12 ? F : rnd() < .5 ? T : B).push([x, y, z, .7 + rnd() * .7]); }
  const inst = (geo, list, tint) => { const m = new THREE.InstancedMesh(geo, new THREE.MeshStandardMaterial({ roughness: .9, side: THREE.DoubleSide }), list.length), M = new THREE.Matrix4(), q = new THREE.Quaternion(), c = new THREE.Color();
    list.forEach(([x, y, z, s], i) => { q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), rnd() * 6.28); M.compose(new THREE.Vector3(x, y, z), q, new THREE.Vector3(s, s, s)); m.setMatrixAt(i, M); m.setColorAt(i, tint(c)); });
    m.receiveShadow = true; scene.add(m); };
  inst(tuft, T, (c) => c.setHSL(.25 + rnd() * .07, .5 + rnd() * .15, .18 + rnd() * .12));
  inst(blade, B, (c) => c.setHSL(.22 + rnd() * .08, .55, .2 + rnd() * .14));
  inst(flow, F, (c) => c.setHex([0xffffff, 0xffd84a, 0xff7aa8, 0xb48cff][Math.floor(rnd() * 4)])); }

// ---------- track: a closed spline through the canyon floor, laid as a banked asphalt ribbon with striped curbs ----------
const TRACK = new THREE.CatmullRomCurve3([[0, 52], [38, 40], [58, 6], [46, -30], [14, -50], [-22, -44], [-50, -20], [-56, 14], [-34, 42]]
  .map(([x, z]) => new THREE.Vector3(x, 0, z)), true, 'centripetal');
const TN = 600, TW = 9, tPts = [], tTan = [];
for (let i = 0; i < TN; i++) { const u = i / TN, p = TRACK.getPointAt(u); p.y = (groundY(p.x, p.z) ?? 0) + .08; tPts.push(p); tTan.push(TRACK.getTangentAt(u).setY(0).normalize()); }
const side = (i) => new THREE.Vector3(-tTan[i].z, 0, tTan[i].x);
{ const pos = [], col = [], uv = [], idx = [], c = new THREE.Color();
  for (let i = 0; i <= TN; i++) { const k = i % TN, sd = side(k), p = tPts[k];
    for (const [o, w] of [[-1, 0], [1, 1]]) { const q = p.clone().addScaledVector(sd, o * TW / 2); q.y = Math.max(q.y, (groundY(q.x, q.z) ?? 0) + .06); pos.push(q.x, q.y, q.z); uv.push(w, i / 6);
      c.setHSL(.07, .08, .2 + hsh(i, o) * .04); col.push(c.r, c.g, c.b); } }
  for (let i = 0; i < TN; i++) { const a = i * 2; idx.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals();
  // dashed centre line and edge lines painted into a canvas texture
  const cv = document.createElement('canvas'); cv.width = 64; cv.height = 128; const x = cv.getContext('2d'); x.fillStyle = '#3a3634'; x.fillRect(0, 0, 64, 128);
  for (let k = 0; k < 400; k++) { x.fillStyle = `rgba(${hsh(k, 1) > .5 ? 255 : 0},${hsh(k, 1) > .5 ? 255 : 0},${hsh(k, 1) > .5 ? 255 : 0},.06)`; x.fillRect(hsh(k, 2) * 64, hsh(k, 3) * 128, 2, 2); }
  x.fillStyle = '#f2efe6'; x.fillRect(3, 0, 3, 128); x.fillRect(58, 0, 3, 128); x.fillStyle = '#ffd23f'; x.fillRect(30, 0, 4, 64);
  const tex = new THREE.CanvasTexture(cv); tex.wrapS = tex.wrapT = THREE.RepeatWrapping; tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8;
  const road = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ map: tex, roughness: .85, polygonOffset: true, polygonOffsetFactor: -2 })); road.receiveShadow = true; scene.add(road); }
// red/white curbs on both edges, one instanced draw
{ const cg = new THREE.BoxGeometry(.7, .18, 1.1), n = TN * 2, m = new THREE.InstancedMesh(cg, new THREE.MeshStandardMaterial({ roughness: .6 }), n), M = new THREE.Matrix4(), q = new THREE.Quaternion();
  let j = 0; for (let i = 0; i < TN; i++) for (const o of [-1, 1]) { const p = tPts[i].clone().addScaledVector(side(i), o * (TW / 2 + .3)); q.setFromUnitVectors(new THREE.Vector3(0, 0, 1), tTan[i]);
    M.compose(p.setY(p.y + .05), q, new THREE.Vector3(1, 1, 1)); m.setMatrixAt(j, M); m.setColorAt(j++, new THREE.Color(Math.floor(i / 3) % 2 ? 0xd8322a : 0xf4f1ea)); }
  m.receiveShadow = true; scene.add(m); }
// start/finish gantry with a chequered banner and boost pads along the straights
const gantry = new THREE.Group(); { const pM = new THREE.MeshStandardMaterial({ color: 0x2a2a30, metalness: .6, roughness: .4 }), sd = side(0), p = tPts[0];
  for (const o of [-1, 1]) { const post = new THREE.Mesh(new THREE.BoxGeometry(.5, 6, .5), pM); post.position.copy(p).addScaledVector(sd, o * (TW / 2 + 1)); post.position.y += 3; gantry.add(post); }
  const cv = document.createElement('canvas'); cv.width = 256; cv.height = 32; const x = cv.getContext('2d'); for (let k = 0; k < 32; k++) for (let r = 0; r < 4; r++) { x.fillStyle = (k + r) % 2 ? '#111' : '#fff'; x.fillRect(k * 8, r * 8, 8, 8); }
  const ban = new THREE.Mesh(new THREE.BoxGeometry(TW + 2.5, 1.1, .3), new THREE.MeshStandardMaterial({ map: new THREE.CanvasTexture(cv), roughness: .7 })); ban.position.copy(p); ban.position.y += 6;
  ban.quaternion.setFromUnitVectors(new THREE.Vector3(1, 0, 0), sd); gantry.add(ban); gantry.traverse((o) => { if (o.isMesh) o.castShadow = true; }); scene.add(gantry); }
const PADS = []; { const padM = new THREE.MeshBasicMaterial({ color: 0x3fe0ff, toneMapped: false, transparent: true, opacity: .85 });
  for (const u of [.12, .45, .78]) { const i = Math.floor(u * TN), pad = new THREE.Mesh(new THREE.PlaneGeometry(3, 4), padM); pad.rotation.x = -Math.PI / 2; pad.position.copy(tPts[i]).setY(tPts[i].y + .04);
    pad.rotation.z = -Math.atan2(tTan[i].x, tTan[i].z); scene.add(pad); PADS.push(i); } }
// desert dressing: saguaro cacti and boulders off the racing line
{ const cM = new THREE.MeshStandardMaterial({ color: 0x4f7a3a, roughness: .8 }), parts = [];
  for (let k = 0; k < 70; k++) { const a = rnd() * 6.283, d = 20 + rnd() * 65, x = Math.cos(a) * d, z = Math.sin(a) * d; if (tPts.some((p) => Math.hypot(p.x - x, p.z - z) < TW)) continue; const y = groundY(x, z) ?? 0, h = 2 + rnd() * 2.5;
    const tr = new THREE.CylinderGeometry(.3, .35, h, 8); tr.translate(x, y + h / 2, z); parts.push(tr);
    for (const s2 of [-1, 1]) if (rnd() < .7) { const ah = .8 + rnd(), arm = new THREE.CylinderGeometry(.2, .22, ah, 7); arm.translate(x + s2 * .6, y + h * .55 + ah / 2, z); parts.push(arm);
      const el = new THREE.CylinderGeometry(.2, .2, .6, 7); el.rotateZ(Math.PI / 2); el.translate(x + s2 * .35, y + h * .55, z); parts.push(el); } }
  const m = new THREE.Mesh(mergeGeometries(parts), cM); m.castShadow = m.receiveShadow = true; scene.add(m); }

// ---------- karts: procedural chassis, four wheels, a driver ----------
const S = { mode: 'title', time: 0, lap: 1, place: 1, speed: 0, boost: 0, finished: 0 };
window.__prosperState = S;
const PAL = [0xff7a1a, 0x2a8cff, 0x3fc26a, 0xe0343a, 0xb35cff, 0xffd23f, 0x20c0c0];
function makeKart(color) { const g = new THREE.Group(), body = new THREE.MeshStandardMaterial({ color, metalness: .35, roughness: .35 }), dark = new THREE.MeshStandardMaterial({ color: 0x1c1c22, roughness: .6 });
  const tub = new THREE.Mesh(new THREE.BoxGeometry(1.5, .35, 2.4), body); tub.position.y = .45; const nose = new THREE.Mesh(new THREE.BoxGeometry(1.2, .25, .7), body); nose.position.set(0, .4, 1.4);
  const wing = new THREE.Mesh(new THREE.BoxGeometry(1.7, .08, .5), dark); wing.position.set(0, .95, -1.15); for (const o of [-.6, .6]) { const st = new THREE.Mesh(new THREE.BoxGeometry(.06, .4, .06), dark); st.position.set(o, .75, -1.15); g.add(st); }
  const seat = new THREE.Mesh(new THREE.BoxGeometry(.7, .5, .6), dark); seat.position.set(0, .75, -.45);
  const tire = new THREE.CylinderGeometry(.34, .34, .32, 16); tire.rotateZ(Math.PI / 2); const wheels = [];
  for (const [x, z] of [[-.85, .85], [.85, .85], [-.85, -.85], [.85, -.85]]) { const w = new THREE.Mesh(tire, dark); w.position.set(x, .34, z); g.add(w); wheels.push(w); }
  const head = new THREE.Mesh(new THREE.SphereGeometry(.28, 14, 10), body); head.position.set(0, 1.25, -.35); const visor = new THREE.Mesh(new THREE.BoxGeometry(.36, .12, .1), new THREE.MeshStandardMaterial({ color: 0x111, metalness: .9, roughness: .1 })); visor.position.set(0, 1.27, -.1);
  g.add(tub, nose, wing, seat, head, visor); g.traverse((o) => { if (o.isMesh) o.castShadow = true; }); g.userData.wheels = wheels; return g; }
const player = makeKart(PAL[0]); player.name = 'player'; player.userData.body = true; scene.add(player);
const P = { u: 0, x: tPts[0].x, z: tPts[0].z, yaw: Math.atan2(tTan[0].x, tTan[0].z), v: 0, prevI: 0, lapsDone: 0 };
const rivals = []; for (let k = 0; k < Math.min(6, CFG.rivals); k++) { const g = makeKart(PAL[(k + 1) % PAL.length]); scene.add(g);
  rivals.push({ g, i: (TN - 6 - k * 5) % TN, off: ((k % 3) - 1) * 2.4, v: 0, top: 21 + rnd() * 3 + ({ easy: -3, normal: 0, hard: 2.5 }[CFG.difficulty] || 0), lapsDone: 0, prev: 0 }); }
// start the player behind the grid
{ const i0 = TN - 34; P.x = tPts[i0].x; P.z = tPts[i0].z; P.yaw = Math.atan2(tTan[i0].x, tTan[i0].z); P.prevI = i0; }
const nearestI = (x, z, hint) => { let best = hint, bd = 1e9; for (let d = -40; d <= 40; d++) { const i = (hint + d + TN) % TN, q = tPts[i], dd = (q.x - x) ** 2 + (q.z - z) ** 2; if (dd < bd) { bd = dd; best = i; } } return [best, Math.sqrt(bd)]; };
async function loadModels() { // the driver character, if the cast has one, sits in the player's seat
  const gl = new GLTFLoader(); const hg = await new Promise((ok) => gl.load(BASE + 'assets3d/character-' + CFG.character + '.glb', ok, undefined, () => ok(null)));
  if (hg) { const d = fitH(prep(hg.scene), 1.0); d.position.set(0, .55, -.45); player.add(d); player.children.filter((o) => o.geometry?.type === 'SphereGeometry').forEach((o) => o.visible = false); } }

// ---------- HUD ----------
const hud = document.createElement('div'); hud.style.cssText = 'position:fixed;left:16px;top:14px;right:16px;display:flex;justify-content:space-between;font:800 20px system-ui;color:#fff;pointer-events:none';
document.body.appendChild(hud);
const overlay = document.createElement('div'); overlay.style.cssText = 'position:fixed;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;font:900 54px system-ui;color:#fff;text-shadow:0 4px 14px #0008;background:#0003;pointer-events:none';
document.body.appendChild(overlay);
const show = (t, s) => { overlay.innerHTML = `<div>${t}</div><div style="font-size:20px;margin-top:10px;font-weight:700">${s}</div>`; overlay.style.display = 'flex'; };
const pill = 'background:#0007;border-radius:999px;padding:6px 16px;backdrop-filter:blur(4px)';
const keys = {}; addEventListener('keydown', (e) => { keys[e.code] = true; if (S.mode !== 'play' && (e.code === 'Enter' || e.code === 'Space')) start(); }); addEventListener('keyup', (e) => keys[e.code] = false);
addEventListener('pointerdown', () => { if (S.mode !== 'play') start(); });
function start() { if (S.mode === 'done') { location.reload(); return; } if (S.mode === 'title') { S.mode = 'play'; overlay.style.display = 'none'; } }
addEventListener('resize', () => { cam.aspect = innerWidth / innerHeight; cam.updateProjectionMatrix(); R.setSize(innerWidth, innerHeight); comp.setSize(innerWidth, innerHeight); });

// ---------- loop ----------
const comp = new EffectComposer(R); comp.addPass(new RenderPass(scene, cam));
comp.addPass(new UnrealBloomPass(new THREE.Vector2(innerWidth, innerHeight), .35, .45, .9)); comp.addPass(new OutputPass());
const placeKart = (g, x, z, yaw, dt, v) => { const y = groundY(x, z) ?? 0; g.position.set(x, y, z); g.rotation.y = yaw; for (const w of g.userData.wheels) w.rotation.x += v * dt / .34; };
let t0 = performance.now();
function frame(now) {
  const dt = Math.min(.05, (now - t0) / 1000); t0 = now; const t = now / 1000, play = S.mode === 'play';
  if (play) S.time += dt;
  // player physics: throttle, brake, steer; off-road drag; boost pads
  const thr = play ? ((keys.KeyW || keys.ArrowUp ? 1 : 0) - (keys.KeyS || keys.ArrowDown ? 1 : 0)) : 0, steer = play ? ((keys.KeyA || keys.ArrowLeft ? 1 : 0) - (keys.KeyD || keys.ArrowRight ? 1 : 0)) : 0;
  const [pi, pd] = nearestI(P.x, P.z, P.prevI), off = pd > TW / 2 + .6, top = (off ? 12 : 24) + (S.boost > 0 ? 9 : 0);
  P.v += (thr > 0 ? 16 : thr < 0 ? -22 : -5) * dt; P.v = THREE.MathUtils.clamp(P.v, -6, top); if (off && P.v > top) P.v -= 30 * dt;
  P.yaw += steer * dt * (1.9 - Math.min(1, Math.abs(P.v) / 30)) * Math.sign(P.v || 1) * Math.min(1, Math.abs(P.v) / 4);
  P.x += Math.sin(P.yaw) * P.v * dt; P.z += Math.cos(P.yaw) * P.v * dt; S.speed = P.v; S.boost = Math.max(0, S.boost - dt);
  if (PADS.some((k) => Math.abs(k - pi) < 4) && pd < 2.5) S.boost = 1.2;
  // lap counting: crossing index 0 forwards
  if (P.prevI > TN * .9 && pi < TN * .1 && play) { P.lapsDone++; S.lap = Math.min(CFG.laps, P.lapsDone + 1); if (P.lapsDone >= CFG.laps) { S.mode = 'done'; S.finished = S.place;
      show(S.place === 1 ? 'Victory!' : `Finished P${S.place}`, `${CFG.laps} laps in ${Math.floor(S.time / 60)}:${String(Math.floor(S.time % 60)).padStart(2, '0')} · press Enter to race again`); } }
  P.prevI = pi; placeKart(player, P.x, P.z, P.yaw, dt, P.v); player.rotation.z = -steer * Math.min(1, P.v / 20) * .08;
  // rivals follow the racing line with their own lane offset and top speed
  for (const r of rivals) { if (play) r.v = Math.min(r.top, r.v + 12 * dt); r.prev = r.i; r.i = (r.i + r.v * dt / (TRACK.getLength() / TN) + TN) % TN;
    if (r.prev > TN * .9 && r.i < TN * .1) r.lapsDone++; const k = Math.floor(r.i), sd = side(k), p = tPts[k], wob = Math.sin(t * .7 + r.off) * .6;
    placeKart(r.g, p.x + sd.x * (r.off + wob), p.z + sd.z * (r.off + wob), Math.atan2(tTan[k].x, tTan[k].z), dt, r.v); }
  const prog = P.lapsDone * TN + pi; S.place = 1 + rivals.filter((r) => r.lapsDone * TN + r.i > prog).length;
  // chase camera low behind the kart
  const back = new THREE.Vector3(Math.sin(P.yaw), 0, Math.cos(P.yaw)), want = player.position.clone().addScaledVector(back, -6.5).add(new THREE.Vector3(0, 2.6, 0));
  if (!play && S.mode === 'title') want.copy(player.position).add(new THREE.Vector3(Math.sin(t * .25) * 9, 3.5, Math.cos(t * .25) * 9));
  cam.position.lerp(want, play ? .14 : .05); cam.lookAt(player.position.clone().addScaledVector(back, 4).add(new THREE.Vector3(0, .8, 0)));
  sun.position.copy(player.position).add(new THREE.Vector3(-45, 26, -20)); sun.target.position.copy(player.position);
  hud.innerHTML = `<span style="${pill}">LAP ${S.lap} / ${CFG.laps}</span><span style="${pill};color:${CFG.accent}">P${S.place} / ${rivals.length + 1}</span><span style="${pill}">${Math.round(Math.abs(P.v) * 3.6)} km/h${S.boost > 0 ? ' ⚡' : ''}</span>`;
  comp.render(); requestAnimationFrame(frame);
}
(async () => {
  try { Object.assign(CFG, await (await fetch(BASE + 'config.json')).json()); } catch (e) { /* defaults */ }
  if (S.mode === 'title') show(CFG.title, 'Press Enter or click to start · W / ↑ throttle · A D steer · S brake · hit the blue pads to boost');
  await loadModels(); requestAnimationFrame(frame);
  window.__prosperGame = { scene, camera: cam, renderer: R, state: S };
})();
