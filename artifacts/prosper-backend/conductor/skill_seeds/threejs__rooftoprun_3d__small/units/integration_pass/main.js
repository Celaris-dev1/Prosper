// Rooftop Run: an endless runner across city rooftops at night. Three lanes; jump the gaps and vents, slide under the
// pipes, grab coins. Built with the Sky Islands toolkit (generated cast, pill HUD, bloom) on a neon night city drawn in
// code. Model slot: character-hero (the runner). Knobs (asset_manifest/config.json): title, lives, difficulty, accent, character.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { installProbe } from '../prosper/prosper-probe.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

const CFG = { title: 'ROOFTOP RUN', lives: 3, difficulty: 'normal', accent: '#ffd23f', character: 'hero' };
const BASE = './asset_manifest/';

// ---------- renderer, scene, night light ----------
const R = new THREE.WebGLRenderer({ antialias: true });
R.setPixelRatio(Math.min(2, devicePixelRatio)); R.setSize(innerWidth, innerHeight);
R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap;
R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = 1.1;
document.body.style.margin = '0'; document.body.style.overflow = 'hidden'; document.body.appendChild(R.domElement);
installProbe(R, { sceneName: () => S.mode });
const scene = new THREE.Scene(); scene.fog = new THREE.Fog(0x2a1f4a, 30, 170);
const cam = new THREE.PerspectiveCamera(62, innerWidth / innerHeight, 0.1, 500);
const sky = new THREE.Mesh(new THREE.SphereGeometry(400, 32, 16), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false, toneMapped: false,
  vertexShader: 'varying vec3 p;void main(){p=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  fragmentShader: 'varying vec3 p;float h(vec2 q){return fract(sin(dot(q,vec2(12.9898,78.233)))*43758.5453);}void main(){float y=p.y;vec3 c=mix(vec3(.55,.25,.45),vec3(.09,.07,.24),smoothstep(-.02,.35,y));c=mix(c,vec3(.02,.02,.08),smoothstep(.35,1.,y));vec2 g=floor(p.xz/max(.2,p.y+.2)*180.);float s=step(.997,h(g))*smoothstep(.1,.5,y);gl_FragColor=vec4(c+s*.9,1.);}' }));
scene.add(sky);
const moon = new THREE.Mesh(new THREE.SphereGeometry(14, 32, 16), new THREE.MeshBasicMaterial({ color: 0xfff1d0, fog: false })); moon.position.set(-90, 90, 260); scene.add(moon);
const moonL = new THREE.DirectionalLight(0xb8c4ff, 2.2); moonL.castShadow = true; moonL.shadow.mapSize.set(2048, 2048);
Object.assign(moonL.shadow.camera, { left: -14, right: 14, top: 14, bottom: -14, far: 120 }); moonL.shadow.bias = -0.0004; moonL.shadow.normalBias = 0.02; scene.add(moonL, moonL.target);
scene.add(new THREE.HemisphereLight(0x6a5aff, 0x1a1020, 0.7));
const neon = new THREE.PointLight(0xff3fa8, 30, 18, 1.6); scene.add(neon);
const fill = new THREE.PointLight(0xffd6b0, 14, 10, 1.4); scene.add(fill);   // a warm light on the runner from behind the camera
const neon2 = new THREE.PointLight(0x3fe0ff, 30, 18, 1.6); scene.add(neon2);

// ---------- helpers ----------
let sd = 7; const rnd = () => (sd = (sd * 16807) % 2147483647) / 2147483647;
const prep = (o) => { o.traverse((m) => { if (m.isMesh) { if (m.geometry && !m.geometry.attributes.normal) m.geometry.computeVertexNormals();
  if (m.material && m.material.metalness === 1 && !m.material.metalnessMap) { m.material.metalness = 0; m.material.roughness = 0.8; } m.castShadow = m.receiveShadow = true; } }); return o; };
const fitH = (o, h) => { const w = new THREE.Group(); o.updateMatrixWorld(true); const b = new THREE.Box3().setFromObject(o, true), z = b.getSize(new THREE.Vector3()); o.scale.multiplyScalar(h / Math.max(z.y, 1e-3));
  o.updateMatrixWorld(true); const b2 = new THREE.Box3().setFromObject(o, true), c = b2.getCenter(new THREE.Vector3()); o.position.sub(new THREE.Vector3(c.x, b2.min.y, c.z)); w.add(o); return w; };
// window texture: rows of lit and dark windows, used as the emissive map of every building
function windowTex(seed, warm) { const c = document.createElement('canvas'); c.width = 64; c.height = 128; const g = c.getContext('2d'); g.fillStyle = '#0d0b18'; g.fillRect(0, 0, 64, 128);
  let s = seed; const r = () => (s = (s * 16807) % 2147483647) / 2147483647;
  for (let y = 4; y < 124; y += 8) for (let x = 3; x < 61; x += 8) { if (r() < .42) { g.fillStyle = r() < .3 ? '#7fd8ff' : warm ? '#ffcf7a' : '#ffe3a8'; g.globalAlpha = .55 + r() * .45; g.fillRect(x, y, 5, 5); } }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; return t; }
const wins = [windowTex(11, true), windowTex(29, false), windowTex(53, true)];
const bodyMats = [0x2c2a44, 0x3a2f4a, 0x252c40, 0x3d3550].map((c, i) => new THREE.MeshStandardMaterial({ color: c, roughness: .85, emissive: 0xffffff, emissiveMap: wins[i % 3], emissiveIntensity: .55 }));
const roofM = new THREE.MeshStandardMaterial({ color: 0x55506a, roughness: .9 }), ledgeM = new THREE.MeshStandardMaterial({ color: 0x7a7490, roughness: .8 });
const metalM = new THREE.MeshStandardMaterial({ color: 0x8a8ea0, metalness: .6, roughness: .45 }), pipeM = new THREE.MeshStandardMaterial({ color: 0xc8662e, metalness: .4, roughness: .5 });
// rooftop AC unit: painted body, dark plinth, side louvres, caged fan, status LED and a duct elbow
const acBodyM = new THREE.MeshStandardMaterial({ color: 0x6d7690, metalness: .5, roughness: .5 }), acDarkM = new THREE.MeshStandardMaterial({ color: 0x23232e, metalness: .3, roughness: .7 });
const ledM = new THREE.MeshBasicMaterial({ color: 0x3dff9a, toneMapped: false });
function acUnit(w, h, d, fanR) { const g = new THREE.Group();
  const base = new THREE.Mesh(new THREE.BoxGeometry(w + .12, .12, d + .12), acDarkM); base.position.y = .06; g.add(base);
  const body = new THREE.Mesh(new THREE.BoxGeometry(w, h - .12, d), acBodyM); body.position.y = .12 + (h - .12) / 2; g.add(body);
  const lg = new THREE.BoxGeometry(.03, .05, d * .82), n = Math.max(4, Math.floor(h * 7));
  const lou = new THREE.InstancedMesh(lg, acDarkM, n * 2); const m4 = new THREE.Matrix4(); let i = 0;
  for (const sx of [-1, 1]) for (let k = 0; k < n; k++) { m4.makeTranslation(sx * (w / 2 + .015), .25 + k * (h - .4) / n, 0); lou.setMatrixAt(i++, m4); } g.add(lou);
  const ring = new THREE.Mesh(new THREE.TorusGeometry(fanR, .05, 6, 20), acDarkM); ring.rotation.x = Math.PI / 2; ring.position.y = h + .02; g.add(ring);
  const fan = new THREE.Mesh(new THREE.CylinderGeometry(fanR * .95, fanR * .95, .04, 6), acDarkM); fan.position.y = h - .02; g.add(fan); g.userData.fan = fan;
  const led = new THREE.Mesh(new THREE.BoxGeometry(.08, .08, .02), ledM); led.position.set(w * .3, h * .75, d / 2 + .01); g.add(led);
  const duct = new THREE.Mesh(new THREE.CylinderGeometry(.09, .09, .6, 8), metalM); duct.rotation.z = Math.PI / 2; duct.position.set(-w / 2 - .3, .35, d * .2); g.add(duct);
  return g; }
const neonCols = [0xff3fa8, 0x3fe0ff, 0xffd23f, 0x8a5bff];

// ---------- distant skyline (static, merged) ----------
{ const geos = [[], [], []];
  for (let i = 0; i < 260; i++) { const side = i % 2 ? 1 : -1, w = 6 + rnd() * 12, h = 18 + rnd() * 70, d = 6 + rnd() * 12, g = new THREE.BoxGeometry(w, h, d);
    const uv = g.attributes.uv; for (let k = 0; k < uv.count; k++) uv.setXY(k, uv.getX(k) * w / 8, uv.getY(k) * h / 16);
    g.translate(side * (24 + rnd() * 90), h / 2 - 30, -40 + i * 3.2); geos[i % 3].push(g); }
  geos.forEach((gs, i) => { const m = new THREE.Mesh(mergeGeometries(gs), bodyMats[i]); scene.add(m); }); }

// ---------- the run: rooftop segments generated ahead, recycled behind ----------
const LANES = [-2.6, 0, 2.6], W = 11.5;
{ const street = new THREE.Mesh(new THREE.PlaneGeometry(600, 2000), new THREE.MeshStandardMaterial({ color: 0x120e20, roughness: .9 })); street.rotation.x = -Math.PI / 2; street.position.set(0, -32, 900); scene.add(street);
  const lamps = []; for (let i = 0; i < 400; i++) { const g = new THREE.SphereGeometry(.5, 6, 4); g.translate((rnd() < .5 ? -1 : 1) * (14 + rnd() * 120), -31.5, -60 + rnd() * 1800); lamps.push(g); }
  scene.add(new THREE.Mesh(mergeGeometries(lamps), new THREE.MeshBasicMaterial({ color: 0xffc070, toneMapped: false }))); }
const segs = [];     // { z0, z1, y, group }
const hazards = [];  // { type: 'vent'|'pipe', lane, z, mesh }
const coins = [];
const gold = new THREE.MeshStandardMaterial({ color: 0xe0a020, metalness: .85, roughness: .3, emissive: 0xffa000, emissiveIntensity: .55 });
const coinGeo = (() => { const b = new THREE.CylinderGeometry(.34, .34, .1, 32); b.rotateX(Math.PI / 2); const r = new THREE.TorusGeometry(.34, .035, 8, 32); return mergeGeometries([b.toNonIndexed(), r.toNonIndexed()].map((g) => { g.deleteAttribute('uv'); return g; })); })();
let genZ = -10, genY = 0, segN = 0;
function addSeg() {
  const start = segN < 1, len = start ? 40 : 22 + rnd() * 26, gap = start ? 0 : (segN < 4 ? 3 : 3 + rnd() * (CFG.difficulty === 'hard' ? 4.5 : 3.2));
  const z0 = genZ + gap, z1 = z0 + len, y = start ? 0 : THREE.MathUtils.clamp(genY + (rnd() - .5) * 2.4, -1.5, 1.5);
  const g = new THREE.Group(), h = 40, mat = bodyMats[segN % 4];
  const body = new THREE.Mesh(new THREE.BoxGeometry(W, h, len), mat); { const uv = body.geometry.attributes.uv; for (let k = 0; k < uv.count; k++) uv.setXY(k, uv.getX(k) * (k < 8 ? len : W) / 8, uv.getY(k) * h / 16); }
  body.position.set(0, y - h / 2, z0 + len / 2); body.receiveShadow = true; g.add(body);
  const roof = new THREE.Mesh(new THREE.BoxGeometry(W, .2, len), roofM); roof.position.set(0, y - .1, z0 + len / 2); roof.receiveShadow = true; g.add(roof);
  for (const sx of [-1, 1]) { const ledge = new THREE.Mesh(new THREE.BoxGeometry(.4, .5, len), ledgeM); ledge.position.set(sx * (W / 2 - .2), y + .25, z0 + len / 2); ledge.castShadow = ledge.receiveShadow = true; g.add(ledge); }
  // roof dressing on the outer edges: water tower, antenna, neon sign
  if (!start || segN === 1) { const sx = rnd() < .5 ? -1 : 1;
    if (rnd() < .6) { const tw = new THREE.Group(); const tank = new THREE.Mesh(new THREE.CylinderGeometry(1.1, 1.1, 1.8, 14), new THREE.MeshStandardMaterial({ color: 0x6a4a32, roughness: .9 })); tank.position.y = 2.6; const cap = new THREE.Mesh(new THREE.ConeGeometry(1.2, .7, 14), roofM); cap.position.y = 3.85;
      tw.add(tank, cap); for (const [a, b] of [[-.7, -.7], [.7, -.7], [-.7, .7], [.7, .7]]) { const leg = new THREE.Mesh(new THREE.CylinderGeometry(.06, .06, 1.8, 6), metalM); leg.position.set(a, .9, b); tw.add(leg); }
      tw.position.set(sx * (W / 2 + 1.6), y, z0 + len * (.3 + rnd() * .4)); tw.traverse((o) => { if (o.isMesh) o.castShadow = true; }); g.add(tw); }
    const col = neonCols[Math.floor(rnd() * 4)], sign = new THREE.Mesh(new THREE.BoxGeometry(.2, 1.2, 4.5), new THREE.MeshBasicMaterial({ color: col, toneMapped: false }));
    sign.position.set(-sx * (W / 2 + .6), y + 1.8, z0 + len * (.2 + rnd() * .6)); g.add(sign);
    const frame = new THREE.Mesh(new THREE.BoxGeometry(.3, 1.5, 4.8), new THREE.MeshStandardMaterial({ color: 0x15121f })); frame.position.copy(sign.position).add(new THREE.Vector3(-sx * .1, 0, 0)); g.add(frame);
    const ant = new THREE.Mesh(new THREE.CylinderGeometry(.04, .06, 5, 6), metalM); ant.position.set(sx * (W / 2 + .8), y + 2.5, z0 + len * .8); g.add(ant);
    const blink = new THREE.Mesh(new THREE.SphereGeometry(.12, 8, 6), new THREE.MeshBasicMaterial({ color: 0xff2a2a, toneMapped: false })); blink.position.copy(ant.position).add(new THREE.Vector3(0, 2.6, 0)); g.add(blink); g.userData.blink = blink; }
  // edge clutter outside the lanes: AC units, crates and glowing skylights
  for (let z = z0 + 2; z < z1 - 2; z += 2.5 + rnd() * 3) { const sx = rnd() < .5 ? -1 : 1, x = sx * (4.3 + rnd() * .9), k = rnd(); let m;
    if (k < .4) { m = acUnit(1.1, .8, 1.1, .35); m.position.set(x, y, z); m.rotation.y = rnd() < .5 ? 0 : Math.PI / 2; }
    else if (k < .7) { m = new THREE.Mesh(new THREE.BoxGeometry(.8, .8, .8), new THREE.MeshStandardMaterial({ color: 0x8a6a44, roughness: .9 })); m.position.set(x, y + .4, z); m.rotation.y = rnd(); }
    else { m = new THREE.Mesh(new THREE.BoxGeometry(1.2, .25, 1.6), new THREE.MeshStandardMaterial({ color: 0x9fe8ff, emissive: 0x5fc8ff, emissiveIntensity: .8 })); m.position.set(x, y + .12, z); }
    m.traverse((o) => { if (o.isMesh) o.castShadow = o.receiveShadow = true; }); g.add(m); }
  scene.add(g); segs.push({ z0, z1, y, g });
  // hazards and coin rows on this roof (none on the first stretch)
  for (let z = z0 + (start ? 25 : 8); z < z1 - 6; z += 9 + rnd() * 7) { const lane = Math.floor(rnd() * 3), type = rnd() < .5 ? 'vent' : 'pipe'; let mesh;
    if (type === 'vent') { mesh = acUnit(1.8, 1.0, 1.4, .5); mesh.position.set(LANES[lane], y, z); }
    else { mesh = new THREE.Group(); const p = new THREE.Mesh(new THREE.CylinderGeometry(.18, .18, W - .8, 12), pipeM); p.rotation.z = Math.PI / 2; p.position.y = 1.25; mesh.add(p);
      for (const sx of [-1, 1]) { const post = new THREE.Mesh(new THREE.BoxGeometry(.2, 1.3, .2), metalM); post.position.set(sx * (W / 2 - .7), .65, 0); mesh.add(post); } mesh.position.set(0, y, z); }
    mesh.traverse((o) => { if (o.isMesh) o.castShadow = o.receiveShadow = true; }); scene.add(mesh); hazards.push({ type, lane, z, y, mesh }); }
  for (let z = z0 + (start ? 14 : 4); z < z1 - 3; z += 14 + rnd() * 10) { const lane = Math.floor(rnd() * 3);
    if (hazards.some((hz) => Math.abs(hz.z - z) < 6 && (hz.type === 'pipe' || hz.lane === lane))) continue;
    for (let k = 0; k < 5; k++) { const c = new THREE.Mesh(coinGeo, gold); c.position.set(LANES[lane], y + 1, z + k * 1.6); c.castShadow = true; scene.add(c); coins.push(c); } }
  genZ = z1; genY = y; segN++;
}
const segAt = (z) => segs.find((s) => z >= s.z0 && z <= s.z1);

// ---------- HUD ----------
const hud = document.createElement('div');
hud.style.cssText = 'position:fixed;left:16px;top:14px;right:16px;display:flex;justify-content:space-between;align-items:center;font:800 20px system-ui;letter-spacing:.5px;color:#fff;pointer-events:none';
document.body.appendChild(hud);
const overlay = document.createElement('div');
overlay.style.cssText = 'position:fixed;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;font:800 46px system-ui;color:#fff;text-shadow:0 0 18px #ff3fa8,0 3px 8px #0009;background:#0a061866';
document.body.appendChild(overlay);
const show = (title, sub) => { overlay.innerHTML = `<div>${title}</div><div style="font-size:20px;margin-top:10px;text-shadow:0 2px 4px #000">${sub}</div>`; overlay.style.display = 'flex'; };
let best = 0; try { best = +localStorage.getItem('rooftoprun.best') || 0; } catch (e) { /* storage blocked */ }

// ---------- player ----------
const S = { mode: 'title', time: 0, dist: 0, coins: 0, lives: CFG.lives, lane: 1, hurt: 0 };
window.__prosperState = S;
const hero = new THREE.Group(); hero.name = 'player'; hero.userData.body = true; scene.add(hero);
let model = null, mixer = null, runA = null;
const P = { x: 0, y: 0, z: 0, vy: 0, slide: 0, speed: 0, ground: true };
async function loadModels() {
  const gl = new GLTFLoader(); const hg = await new Promise((ok) => gl.load(BASE + 'assets3d/character-' + CFG.character + '.glb', ok, undefined, () => ok(null)));
  model = hg ? prep(hg.scene) : new THREE.Mesh(new THREE.CapsuleGeometry(.35, .8, 4, 12), new THREE.MeshStandardMaterial({ color: 0xff8a3d }));
  const w = fitH(model, 1.7); w.rotation.y = 0; hero.add(w);
  if (hg && hg.animations?.length) { mixer = new THREE.AnimationMixer(model); const c = hg.animations.find((a) => /run|sprint/i.test(a.name)) || hg.animations.find((a) => /walk/i.test(a.name)) || hg.animations[0]; runA = mixer.clipAction(c); runA.play(); }
}
const keys = {};
addEventListener('keydown', (e) => { if (keys[e.code]) return; keys[e.code] = true; if (S.mode !== 'play') { if (e.code === 'Enter' || e.code === 'Space') start(); return; }
  if (e.code === 'KeyA' || e.code === 'ArrowLeft') S.lane = Math.max(0, S.lane - 1); if (e.code === 'KeyD' || e.code === 'ArrowRight') S.lane = Math.min(2, S.lane + 1);
  if ((e.code === 'Space' || e.code === 'KeyW' || e.code === 'ArrowUp') && P.ground) { P.vy = 9.5; P.ground = false; P.slide = 0; }
  if ((e.code === 'KeyS' || e.code === 'ArrowDown')) { P.slide = .75; if (!P.ground) P.vy = -14; } });
addEventListener('keyup', (e) => keys[e.code] = false);
let sx0 = 0, sy0 = 0; addEventListener('pointerdown', (e) => { sx0 = e.clientX; sy0 = e.clientY; if (S.mode !== 'play') start(); });
addEventListener('pointerup', (e) => { if (S.mode !== 'play') return; const dx = e.clientX - sx0, dy = e.clientY - sy0; if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy)) S.lane = THREE.MathUtils.clamp(S.lane + Math.sign(dx), 0, 2);
  else if (dy < -40 && P.ground) { P.vy = 9.5; P.ground = false; } else if (dy > 40) P.slide = .75; else if (P.ground) { P.vy = 9.5; P.ground = false; } });
addEventListener('resize', () => { cam.aspect = innerWidth / innerHeight; cam.updateProjectionMatrix(); R.setSize(innerWidth, innerHeight); comp.setSize(innerWidth, innerHeight); });
function start() { if (S.mode === 'over') { location.reload(); return; } if (S.mode === 'title') { S.mode = 'play'; overlay.style.display = 'none'; } }
function hit(msg) { if (S.hurt > 0) return; S.lives--; S.hurt = 1.5; P.speed *= .5;
  if (S.lives <= 0) { S.mode = 'over'; const d = Math.floor(S.dist); if (d > best) { best = d; try { localStorage.setItem('rooftoprun.best', String(d)); } catch (e) { /* storage blocked */ } }
    show('Game over', `${d} m · ${S.coins} coins · best ${best} m · press Enter to run again`); } }

// ---------- loop ----------
const comp = new EffectComposer(R); comp.addPass(new RenderPass(scene, cam));
comp.addPass(new UnrealBloomPass(new THREE.Vector2(innerWidth, innerHeight), .7, .5, .75)); comp.addPass(new OutputPass());
let t0 = performance.now();
function frame(now) {
  const dt = Math.min(.05, (now - t0) / 1000); t0 = now; const t = now / 1000; const play = S.mode === 'play';
  while (genZ < P.z + 220) addSeg();
  while (segs.length && segs[0].z1 < P.z - 30) { scene.remove(segs.shift().g); }
  for (let i = hazards.length - 1; i >= 0; i--) if (hazards[i].z < P.z - 20) { scene.remove(hazards[i].mesh); hazards.splice(i, 1); }
  if (play) { S.time += dt; const top = { easy: 12, normal: 15, hard: 18 }[CFG.difficulty] || 15; P.speed = Math.min(top + S.time * .12, P.speed + dt * 6); } else P.speed = 0;
  P.z += P.speed * dt; S.dist += P.speed * dt; P.x += (LANES[S.lane] - P.x) * Math.min(1, dt * 12);
  const seg = segAt(P.z), floor = seg ? seg.y : -60; P.vy -= 26 * dt; P.y += P.vy * dt;
  if (seg && P.y <= floor && P.y > floor - 1.2) { P.y = floor; P.vy = 0; P.ground = true; } else if (!seg || P.y < floor - 1.2) P.ground = false;
  if (seg && P.y < floor - 1.2 && P.y > floor - 3) { /* hit the wall of a higher roof */ P.z -= P.speed * dt; }
  if (P.y < -14) { hit(); const next = segs.find((s) => s.z0 > P.z) || segs[segs.length - 1]; P.z = next.z0 + 1; P.y = next.y + .1; P.vy = 0; }
  P.slide = Math.max(0, P.slide - dt);
  S.hurt = Math.max(0, S.hurt - dt);
  if (play) for (const hz of hazards) { if (Math.abs(hz.z - P.z) > .8) continue;
    if (hz.type === 'vent' && hz.lane === S.lane && P.y - hz.y < 1.0) hit();
    if (hz.type === 'pipe' && P.slide <= 0 && P.y - hz.y < 1.2) hit(); }
  for (const hz of hazards) if (hz.mesh.userData.fan) hz.mesh.userData.fan.rotation.y += dt * 10;
  for (let i = coins.length - 1; i >= 0; i--) { const c = coins[i]; c.rotation.y = t * 3 + c.position.z * .3;
    if (c.position.z < P.z - 20) { scene.remove(c); coins.splice(i, 1); continue; }
    if (play && Math.abs(c.position.z - P.z) < 1 && Math.abs(c.position.x - P.x) < 1 && Math.abs(c.position.y - (P.y + 1)) < 1.3) { scene.remove(c); coins.splice(i, 1); S.coins++; } }
  for (const s of segs) if (s.g.userData.blink) s.g.userData.blink.visible = Math.floor(t * 1.5 + s.z0) % 2 === 0;
  // runner pose: lean into lane changes, crouch to slide, tuck in the air
  hero.position.set(P.x, P.y, P.z); hero.rotation.set(0, 0, (P.x - LANES[S.lane]) * .12);
  if (hero.children[0]) { const w = hero.children[0]; w.scale.y = P.slide > 0 ? .55 : 1; w.rotation.x = P.slide > 0 ? -.5 : (!P.ground ? .25 : .08 + Math.sin(t * 16) * .04); w.position.y = P.ground && !P.slide ? Math.abs(Math.sin(t * 8)) * .12 : 0; }
  if (mixer) mixer.update(dt * (P.speed / 10));
  hero.visible = !(S.hurt > 0 && Math.floor(t * 12) % 2);
  // camera behind and above, rising over roof steps
  const want = new THREE.Vector3(P.x * .6, Math.max(P.y, floor) + 4.4, P.z - 7.2); if (!play) want.set(Math.sin(t * .3) * 4, P.y + 4, P.z - 8);
  cam.position.lerp(want, play ? .12 : .03); cam.lookAt(P.x * .4, Math.max(P.y, floor) + .9, P.z + 7);
  moonL.position.set(P.x - 14, P.y + 26, P.z - 24); fill.position.set(P.x + 1.5, P.y + 3, P.z - 3.5); moonL.target.position.set(P.x, P.y, P.z + 6);
  neon.position.set(-6, P.y + 3, P.z + 6 + Math.sin(t) * 2); neon2.position.set(6, P.y + 3, P.z + 14);
  { const pill = 'background:linear-gradient(180deg,#0000004d,#00000073);border:2px solid #ffffff40;border-radius:999px;padding:6px 16px;text-shadow:0 2px 3px #0009;box-shadow:0 4px 12px #0003';
    const ac = CFG.accent, html = `<span style="${pill}">${Math.floor(S.dist)} m <span style="opacity:.6;font-size:15px">best ${best}</span></span><span style="${pill}"><span style="color:${ac}">●</span> ${S.coins}</span><span style="${pill};color:#ff5a6e">${'♥'.repeat(Math.max(0, S.lives))}<span style="color:#ffffff40">${'♥'.repeat(Math.max(0, CFG.lives - S.lives))}</span></span>`;
    if (html !== hud.__h) { hud.innerHTML = html; hud.__h = html; } }
  comp.render(); requestAnimationFrame(frame);
}

(async () => {
  try { Object.assign(CFG, await (await fetch(BASE + 'config.json')).json()); } catch (e) { /* defaults */ }
  S.lives = CFG.lives;
  if (S.mode === 'title') show(CFG.title, 'Press Enter or tap to run · A/D or swipe: lanes · W/Space: jump · S: slide');
  await loadModels(); requestAnimationFrame(frame);
  window.__prosperGame = { scene, camera: cam, renderer: R, state: S };
})();
