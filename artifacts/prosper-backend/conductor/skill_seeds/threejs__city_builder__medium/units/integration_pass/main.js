// HEXHAVEN: wiring. The island, the economy and the HUD are units; this file owns input, the day clock, rendering of the hex board and co-op.
import * as THREE from 'three';
import { Game, TopDownCam, Net, defineKnobs, clamp } from '../runtime/index.js';
import { City, BUILDINGS, ORDER, HUB, TERRAIN } from '../city_system/City.js';
import { toWorld, fromWorld, key } from '../hex_system/Hex.js';
import { Hud } from '../hud_ui/Hud.js';
import { AddonHost, AddonRunner } from '../addons/host.js';
import { ADDONS } from '../addons/index.js';

const SIZE = 2;                                   // world width of one hex (tiles are 1 wide at scale 1)
const SEA = ['water-rocks', 'water-island'];

async function main() {
  const CFG = await fetch('asset_manifest/config.json').then((r) => r.json()).catch(() => ({}));
  const K = defineKnobs({ id: 'hexhaven', title: 'HEXHAVEN', difficulty: 'normal', goal: 80, days: 90, seed: 7, dayLength: 3, accent: '#f4c95d', accent2: '#7ad66b', ...CFG },
    { difficulty: { choices: ['easy', 'normal', 'hard'] }, goal: { min: 10, max: 200, int: true }, days: { min: 20, max: 400, int: true }, seed: { min: 1, max: 99999, int: true }, dayLength: { min: 0.5, max: 10 } });
  const params = new URLSearchParams(location.search);

  const game = new Game({
    title: K.title, subtitle: 'Settle the island. Feed your people. Grow the town.',
    help: [['WASD / ARROWS', 'pan the camera'], ['1-6', 'pick a building'], ['CLICK', 'build on a hex'], ['X', 'demolish mode'], ['F', 'game speed 1x / 2x / 3x'], ['ESC', 'pause']],
    theme: { accent: K.accent, accent2: K.accent2, bg: '#0b2236' }, bestKey: 'hexhaven', background: 0x6fb5e6, fog: { color: 0x9fd0f0, density: 0.006 }, bloom: 0.1,
  });
  game.input.setTouchButtons([], { stick: false });   // played with taps on the board and the build bar
  game.input.bindings.demolish = ['KeyX', 'Delete']; game.input.bindings.speed = ['KeyF'];
  ORDER.forEach((id, i) => { game.input.bindings['b' + (i + 1)] = ['Digit' + (i + 1)]; });
  const KIT = 'asset_manifest/assets3d/', AU = 'asset_manifest/audio/';
  const names = [...new Set([...Object.values(TERRAIN), ...SEA, 'dirt', 'dirt-lumber', HUB.model, ...ORDER.map((id) => BUILDINGS[id].model), 'building-cabin', 'building-tower', 'unit-ship', 'unit-tree'])];
  const models = {}; for (const n of names) models[n] = KIT + n + '.glb';
  const sounds = { click: 'click_001', build: 'drop_001', confirm: 'confirmation_001', deny: 'error_004', grow: 'select_001', coin: 'handleCoins', upgrade: 'maximize_003', demolish: 'doorClose_1', win: 'jingles_HIT03', lose: 'jingles_HIT00' };
  for (const k of Object.keys(sounds)) sounds[k] = AU + sounds[k] + '.ogg';
  await game.boot({ models, sounds });

  const sun = game.addSun({ color: 0xfff3dd, intensity: 2.6, sky: 0xcfe6ff, ground: 0x6a8a58, size: 36, dir: [-0.5, 1, 0.4] });
  const cam = new TopDownCam(game.camera, { height: 26, tilt: 0.92, stiffness: 7, fov: 40 });
  const world = new THREE.Group(); world.name = 'island'; game.scene.add(world);
  const sea = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), new THREE.MeshStandardMaterial({ color: 0x2f86c8, roughness: 0.35, metalness: 0.1 }));
  sea.rotation.x = -Math.PI / 2; sea.position.y = -0.05; sea.receiveShadow = true; game.scene.add(sea);

  let city = new City({ seed: K.seed, goal: K.goal, days: K.days, difficulty: K.difficulty }), drawn = false, hud = null, terrain = null, buildings = new Map(), ships = [];
  const host = new AddonHost({}), runner = new AddonRunner(host);
  const S = { picked: 'house', demolish: false, speed: 1, acc: 0, hint: '', over: false };
  const pan = new THREE.Vector3(), ptr = { x: 0, y: 0, inside: false };
  const hexGeo = new THREE.CylinderGeometry(SIZE * 0.5774, SIZE * 0.5774, 0.06, 6);
  const cursor = new THREE.Mesh(hexGeo, new THREE.MeshBasicMaterial({ color: 0x66ff88, transparent: true, opacity: 0.55, depthWrite: false })); cursor.visible = false; game.scene.add(cursor);
  const dom = game.renderer.domElement;
  const ndc = (e) => { const r = dom.getBoundingClientRect(); ptr.x = ((e.clientX - r.left) / r.width) * 2 - 1; ptr.y = -(((e.clientY - r.top) / r.height) * 2 - 1); };
  dom.addEventListener('pointermove', (e) => { ndc(e); ptr.inside = true; }); dom.addEventListener('pointerleave', () => { ptr.inside = false; });
  dom.addEventListener('pointerdown', (e) => { if (e.button === 0 && game.mode === 'playing') { ndc(e); clickBoard(); } });

  // co-op: every build and demolition is mirrored to the other players (payload is a short string: id,q,r)
  let net = null;
  async function goOnline() {
    net = new Net({ room: params.get('room') || 'hexhaven-' + K.seed, name: params.get('guest') || '' });
    try {
      await net.connect(); game.ui.toast('co-op: room ' + net.room);
      net.on('event', ({ kind, payload }) => {
        if (!city || game.mode !== 'playing') return;
        const [id, q, r] = String(payload).split(','), a = +q, b = +r;
        if (kind === 'build' && BUILDINGS[id] && city.build(id, a, b)) refresh(); else if (kind === 'demolish' && city.demolish(a, b)) refresh();
      });
    } catch (e) { net = null; game.ui.setStatus('co-op needs the game server'); }
  }
  if (params.get('online')) goOnline();
  const send = (kind, payload) => net && net.sendEvent(kind, payload);

  // ── drawing the board ──
  const h = (q, r, n) => (Math.abs(Math.imul(q * 73856093 ^ r * 19349663, 2654435761)) >>> 0) % n;
  function refresh() {
    if (terrain) for (const g of terrain) { world.remove(g); }
    terrain = []; for (const m of buildings.values()) world.remove(m); buildings.clear();
    const by = {};
    for (const c of city.cells.values()) {
      const p = toWorld(c.q, c.r, SIZE), pos = { x: p.x, y: 0, z: p.z, ry: (h(c.q, c.r, 6) * Math.PI) / 3 };
      if (c.b) {
        const def = c.b === 'hub' ? HUB : BUILDINGS[c.b]; if (c.b === 'lumber') (by['grass'] ||= []).push({ ...pos, ry: 0 });
        const m = game.assets.model(def.model, { scale: SIZE }); m.position.set(p.x, 0, p.z); m.rotation.y = (h(c.q, c.r, 3) * Math.PI) / 3; if (c.b === 'hub') { m.userData.body = true; m.name = 'castle'; }
        world.add(m); buildings.set(key(c.q, c.r), m); continue;
      }
      let model = TERRAIN[c.t];
      if (c.t === 'water' && h(c.q, c.r, 9) === 0) model = SEA[h(c.q, c.r + 1, 2)];
      (by[model] ||= []).push(pos);
    }
    for (const [name, list] of Object.entries(by)) { const g = game.assets.batch(name, list, { scale: SIZE, shadows: false }); world.add(g); terrain.push(g); }
  }
  function ground(q, r) { return toWorld(q, r, SIZE); }
  function spawnShips() {
    for (const s of ships) game.scene.remove(s.mesh); ships = [];
    const water = [...city.cells.values()].filter((c) => c.t === 'water' && c.q * c.q + c.r * c.r > 36);
    for (let i = 0; i < 3 && water.length; i++) { const c = water[h(i, 5, water.length)], p = toWorld(c.q, c.r, SIZE), m = game.assets.model('unit-ship', { scale: SIZE * 1.4 }); m.userData.body = true; m.name = 'ship'; m.position.set(p.x, 0.1, p.z); game.scene.add(m); ships.push({ mesh: m, cx: p.x, cz: p.z, a: i * 2, sp: 0.25 + i * 0.07 }); }
  }

  // ── actions ──
  function pick(id) { S.picked = S.picked === id ? null : id; S.demolish = false; game.audio.play('click', { volume: 0.5 }); }
  function toggleDemolish() { S.demolish = !S.demolish; if (S.demolish) S.picked = null; game.audio.play('click', { volume: 0.5 }); }
  function cycleSpeed() { S.speed = S.speed >= 3 ? 1 : S.speed + 1; game.audio.play('click', { volume: 0.5 }); }
  function cellUnderPointer() { const p = cam.groundAt(ptr.x, ptr.y, 0.2); return fromWorld(p.x, p.z, SIZE); }
  function clickBoard() {
    const [q, r] = cellUnderPointer(), c = city.cell(q, r); if (!c) return;
    if (S.demolish) { const was = c.b; if (city.demolish(q, r)) { host.emit('demolished', was, q, r); game.audio.play('demolish', { volume: 0.7 }); send('demolish', `x,${q},${r}`); refresh(); } else game.audio.play('deny'); return; }
    if (!S.picked) return;
    const why = city.why(S.picked, q, r);
    if (why) { game.ui.toast(why.toUpperCase()); game.audio.play('deny'); return; }
    city.build(S.picked, q, r); game.audio.play('build'); send('build', `${S.picked},${q},${r}`); host.emit('built', S.picked, q, r); refresh();
  }
  function pickByKey() { ORDER.forEach((id, i) => { if (game.input.pressed('b' + (i + 1))) pick(id); }); }

  // add-ons (day-night, random events, trade ships, ...) reach the game only through this host; `city` is a live view so a new game swaps it under them
  const cityView = new Proxy({}, { get: (_, k) => { const v = city[k]; return typeof v === 'function' ? v.bind(city) : v; }, set: (_, k, v) => { city[k] = v; return true; } });
  host.provide({ scene: game.scene, sun, city: cityView, assets: game.assets, toWorld: (q, r) => toWorld(q, r, SIZE), refresh: () => refresh(), toast: (t) => game.ui.toast(t), play: (n, o) => game.audio.play(n, o), addScore: (n) => { game.score += n; } });
  host.provide(game.addonCaps()); runner.installAll(ADDONS); window.__prosperAddonTest = () => runner.selfTestAll();

  hud = new Hud(game, { onPick: pick, onDemolish: toggleDemolish, onSpeed: cycleSpeed });

  function newCity() {
    city = new City({ seed: K.seed, goal: K.goal, days: K.days, difficulty: K.difficulty }); drawn = true;
    Object.assign(S, { picked: 'house', demolish: false, speed: 1, acc: 0, over: false });
    refresh(); spawnShips(); pan.set(0, 0, 1); cam.center.set(0, 0, 1);
    cam.height = clamp(26 * (1.7 / Math.max(0.6, game.camera.aspect)), 26, 48);
  }
  game.onStart = () => { newCity(); host.emit('start'); game.audio.play('confirm'); game.ui.banner(`REACH ${K.goal} CITIZENS IN ${K.days} DAYS`, 2200); };

  game.onUpdate = (dt) => {
    const inp = game.input;
    pickByKey(); if (inp.pressed('demolish')) toggleDemolish(); if (inp.pressed('speed')) cycleSpeed();
    if (!S.over) {
      S.acc += dt * S.speed;
      while (S.acc >= K.dayLength && !S.over) { S.acc -= K.dayLength; city.tick(); handle(); host.emit('day', city.day); }
    }
    // hover cursor
    S.hint = '';
    if (ptr.inside && game.mode === 'playing') {
      const [q, r] = cellUnderPointer(), c = city.cell(q, r);
      if (c) {
        const p = ground(q, r); cursor.visible = true; cursor.position.set(p.x, 0.25, p.z);
        const ok = S.demolish ? !!c.b && c.b !== 'hub' : S.picked ? city.canBuild(S.picked, q, r) : false; cursor.material.color.set(ok ? 0x66ff88 : 0xff5566);
        if (S.picked && !ok) S.hint = (city.why(S.picked, q, r) || '').toUpperCase(); else if (c.b) S.hint = c.b === 'hub' ? 'CASTLE: 6 homes, +3 coins a day' : BUILDINGS[c.b].name.toUpperCase() + ' · ' + BUILDINGS[c.b].info;
      } else cursor.visible = false;
    } else cursor.visible = false;
    const mv = inp.axis('move'), reach = 12;
    pan.x = clamp(pan.x + mv.x * dt * 14, -reach, reach); pan.z = clamp(pan.z - mv.y * dt * 14, -reach, reach);
    cam.update(dt, pan); runner.update(dt);
    for (const s of ships) { s.a += dt * s.sp; s.mesh.position.set(s.cx + Math.cos(s.a) * 0.9, 0.1 + Math.sin(s.a * 3) * 0.03, s.cz + Math.sin(s.a) * 0.9); s.mesh.rotation.y = -s.a; }
    hud.update(city, { picked: S.picked, demolish: S.demolish, speed: S.speed, hint: S.hint });
  };
  function handle() {
    for (const [kind] of city.events.splice(0)) {
      if (kind === 'grow') game.audio.play('grow', { volume: 0.25 });
      else if (kind === 'starve') { game.ui.toast('PEOPLE ARE STARVING'); game.audio.play('deny', { volume: 0.6 }); cam.shake.add(0.2); }
      else if (kind === 'won') { S.over = true; host.emit('won'); game.score = city.score(); game.audio.play('win'); game.win(`${city.pop} citizens on day ${city.day}`, city.score()); }
      else if (kind === 'lost') { S.over = true; host.emit('lost'); game.score = city.score(); game.audio.play('lose'); game.lose(`${city.pop}/${city.goal} citizens when the days ran out`, city.score()); }
    }
    game.score = city.score();
  }
  game.onRender = (dt) => {
    if (game.mode === 'menu' || game.mode === 'loading') {
      if (!drawn) newCity();
      const t = performance.now() / 9000; cam.yaw = Math.sin(t) * 0.4; cam.update(dt);
    }
  };
  game.state = () => ({ mode: game.mode, score: game.score, day: city ? city.day : 0, pop: city ? city.pop : 0, housing: city ? city.housing() : 0, built: city ? city.built : 0, wood: city ? Math.floor(city.res.wood) : 0, food: city ? Math.floor(city.res.food) : 0, coins: city ? Math.floor(city.res.coins) : 0, speed: S.speed, addons: runner.report() });
}
main().catch((e) => { console.error('[hexhaven] failed to start', e); const d = document.createElement('pre'); d.style.cssText = 'color:#f66;padding:16px;font:12px monospace'; d.textContent = 'failed to start: ' + (e && e.stack || e); document.body.append(d); });
