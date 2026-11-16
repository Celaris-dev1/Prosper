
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
