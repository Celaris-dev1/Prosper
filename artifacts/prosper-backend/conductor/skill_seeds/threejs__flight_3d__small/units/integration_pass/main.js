// SKY RINGS: wiring. The flight model, courses and autopilot (flight/Flight.js) and the archipelago (world/Sky.js)
// are units; this file owns stick input, the chase camera that banks with the plane, the course sequence with medal
// times (par comes from the autopilot's own run), crash and respawn with a time penalty, the engine drone, the HUD,
// and the attract-mode autopilot behind the menu.
import * as THREE from 'three';
import { Game, defineKnobs } from '../runtime/index.js';
import { AddonHost, AddonRunner } from '../addons/host.js';
import { ADDONS } from '../addons/index.js';
import { FLY, COURSES, Flight, autopilot, flyBot, forward } from '../flight/Flight.js';
import { Sky } from '../world/Sky.js';

const fmt = (t) => `${Math.floor(t / 60)}:${(t % 60).toFixed(1).padStart(4, '0')}`;

async function main() {
  const CFG = await fetch('asset_manifest/config.json').then((r) => r.json()).catch(() => ({}));
  const K = defineKnobs({ id: 'flight3d', title: 'SKY RINGS', course: 'all', invert: false, ringSize: FLY.ringR, penalty: 3, timeLimit: 1.6, speed: 1, plane: '#ff4a3a', ring: '#ffd23f', clouds: 1, look: 'day', accent: '#ffd23f', accent2: '#3fe0ff', ...CFG },
    { course: { choices: ['all', ...COURSES.map((c) => c.name)] }, invert: { bool: true }, ringSize: { min: 5, max: 16 }, penalty: { min: 0, max: 15 }, timeLimit: { min: 1.1, max: 4 }, speed: { min: 0.6, max: 1.5 }, clouds: { min: 0, max: 2 }, look: { choices: ['day', 'dusk', 'pastel', 'night'] } });
  const opts = { ringR: K.ringSize, minSpeed: FLY.minSpeed * K.speed, maxSpeed: FLY.maxSpeed * K.speed, boostSpeed: FLY.boostSpeed * K.speed };
  const order = K.course === 'all' ? COURSES : COURSES.filter((c) => c.name === K.course);
  // medal times from the autopilot's clean run on each course with these knobs
  const par = order.map((c) => { const b = flyBot(c, { o: opts }); const t = b.finished ? b.time : 90; return { gold: t * 1.15, silver: t * 1.4, bronze: t * 1.8 }; });

  const game = new Game({
    title: K.title, subtitle: `Thread the rings over the islands. ${order.length} course${order.length > 1 ? 's' : ''}, beat the medal times.`,
    help: [['W / S', K.invert ? 'nose down / up' : 'nose up / down'], ['A / D', 'bank left / right'], ['SHIFT / SPACE', 'air brake for tight turns'], ['CYAN RINGS', 'boost'], ['ESC', 'pause']],
    theme: { accent: K.accent, accent2: K.accent2, bg: '#0d2a44' }, bestKey: 'flight3d', bloom: 0.35,
  });
  const I = game.input;
  I.bindings.brake = ['ShiftLeft', 'ShiftRight', 'Space', 'Pad0', 'Pad6'];
  I.setTouchButtons([{ label: 'BRAKE', action: 'brake' }], { stick: true });

  const AU = 'asset_manifest/audio/', sounds = { ring: 'pepSound2', boost: 'phaserUp4', miss: 'lowDown', crash: 'impactMetal_heavy_000', go: 'twoTone1', finish: 'jingles_NES03', medal: 'jingles_NES09' };
  for (const k of Object.keys(sounds)) sounds[k] = AU + sounds[k] + '.ogg';
  await game.boot({ models: {}, sounds });
  game.applyLook(K.look);
  if (game.scene.fog) game.scene.fog.density = 0.0011;     // a big archipelago: thin haze, not the look's close fog
  let dome = null; game.scene.traverse((o) => { if (o.name === 'sky_dome') dome = o; });
  game.camera.far = 3000; game.camera.updateProjectionMatrix();

  const sky = new Sky(game, { plane: K.plane, ring: K.ring, clouds: K.clouds });
  let fl = null, idx = 0, demo = true, results = [], totalTime = 0, crashT = 0, endT = 0, engine = null;
  const camPos = new THREE.Vector3(), camUp = new THREE.Vector3(0, 1, 0), look = new THREE.Vector3();
  function load(n, isDemo) {
    demo = isDemo; idx = n; fl = new Flight(order[n % order.length], opts); sky.setRings(fl.rings); crashT = 0; endT = 0;
    const f = forward(fl.yaw, 0); camPos.set(fl.p.x - f.x * 16, fl.p.y + 5, fl.p.z - f.z * 16);
    if (!demo) { game.ui.banner(`${fl.course.name.toUpperCase()} · GO!`, 1300); game.audio.play('go'); }
  }
  load(0, true);

  const hud = { ring: game.ui.chip('tl', 'RING', ''), time: game.ui.chip('tc', 'TIME', '0:00.0'), par: game.ui.chip('tc', 'GOLD', ''), speed: game.ui.chip('tr', 'KM/H', '0'), alt: game.ui.chip('tr', 'ALT', '0') };
  const host = new AddonHost({}), addons = new AddonRunner(host);
  host.provide(game.addonCaps()); host.provide({ flight: () => fl, addScore: (n) => { game.score += n; } }); addons.installAll(ADDONS); window.__prosperAddonTest = () => addons.selfTestAll();
  game.hooks.start.push(() => host.emit('start')); game.hooks.over.push((won) => host.emit(won ? 'won' : 'lost'));
  game.hooks.update.push((dt) => addons.update(dt)); game.hooks.state.push(() => ({ addons: addons.report() }));

  game.onStart = () => { results = []; totalTime = 0; game.score = 0; load(0, false); if (!engine) engine = game.audio.loop('engine', { base: 60, type: 'sawtooth', volume: 0.07 }); };
  game.hooks.over.push(() => engine && engine.set(40, 0));

  function respawn() {
    // back behind the last ring passed (or the start), lined up with the next one, a few seconds lost
    const prev = fl.rings[fl.next - 1], nxt = fl.target, from = prev || { x: nxt.x - nxt.nx * 160, y: nxt.y, z: nxt.z - nxt.nz * 160 };
    const dx = nxt.x - from.x, dz = nxt.z - from.z, l = Math.hypot(dx, dz) || 1;
    fl.p = { x: from.x + dx / l * 10, y: Math.max(from.y, nxt.y) + 6, z: from.z + dz / l * 10 }; fl.yaw = Math.atan2(dx, dz); fl.pitch = 0; fl.roll = 0; fl.speed = (fl.o.minSpeed + fl.o.maxSpeed) / 2; fl.crashed = false;
    fl._side = fl._sideOf(nxt); fl.t += K.penalty;
  }
  function events() {
    for (const e of fl.events.splice(0)) {
      const [k] = e; if (demo) { if (k === 'ring') sky.passBurst(fl.rings[e[1]]); continue; }
      if (k === 'ring') { sky.passBurst(fl.rings[e[1]]); game.audio.play('ring', { volume: 0.55, pitch: 1 + e[1] * 0.03 }); host.emit('ring', e[1]); }
      else if (k === 'boost') { game.audio.play('boost', { volume: 0.5 }); game.ui.toast('BOOST!', 700); }
      else if (k === 'miss') { game.audio.play('miss', { volume: 0.4 }); game.ui.toast('MISSED · TURN BACK', 1000); }
      else if (k === 'bounds') game.ui.toast('TURNING BACK · EDGE OF THE MAP', 1200);
      else if (k === 'crash') { game.audio.play('crash'); game.ui.banner(e[1] === 'sea' ? 'SPLASH!' : 'CRASH!', 900); crashT = 1.2; }
      else if (k === 'finish') {
        const t = e[1], p = par[idx], medal = t <= p.gold ? 'GOLD' : t <= p.silver ? 'SILVER' : t <= p.bronze ? 'BRONZE' : 'NO MEDAL';
        results.push({ course: fl.course.name, t, medal }); totalTime += t;
        game.score += Math.max(0, Math.round((p.bronze * 1.6 - t) * 10)) + { GOLD: 600, SILVER: 300, BRONZE: 150, 'NO MEDAL': 0 }[medal];
        game.audio.play(medal === 'NO MEDAL' ? 'finish' : 'medal'); game.ui.banner(`${fmt(t)} · ${medal}`, 1800); host.emit('finish', fl.course.name, t, medal); endT = 2.2;
      }
    }
  }

  game.onUpdate = (dt) => {
    if (crashT > 0) { crashT -= dt; if (crashT <= 0) respawn(); return; }
    if (endT > 0) { endT -= dt; if (endT <= 0) { if (idx + 1 < order.length) load(idx + 1, false); else game.win(results.map((r) => `${r.course} ${fmt(r.t)} ${r.medal.toLowerCase()}`).join(' · '), game.score); } return; }
    const mv = I.axis('move');
    fl.input.roll = mv.x; fl.input.pitch = K.invert ? -mv.y : mv.y; fl.input.throttle = I.down('brake') ? -1 : 1;
    fl.step(dt); events();
    if (!fl.finished && fl.t > par[idx].bronze * K.timeLimit) game.lose(`out of time on ${fl.course.name}`, game.score);
  };

  game.onRender = (dt) => {
    if (game.mode === 'menu' || game.mode === 'loading' || (game.mode === 'over' && demo)) {
      const h = Math.min(dt, 1 / 30); autopilot(fl); fl.step(h); events();
      if (fl.finished || fl.crashed) load((idx + 1) % order.length, true);
    }
    sky.update(dt, fl);
    // chase camera: behind and above, easing in, the horizon tilting a little with the bank
    const f = forward(fl.yaw, fl.pitch), want = new THREE.Vector3(fl.p.x - f.x * 15, fl.p.y - f.y * 15 + 4.2, fl.p.z - f.z * 15);
    if (!fl.crashed) camPos.lerp(want, Math.min(1, dt * 4.5));
    game.camera.position.copy(camPos); if (dome) dome.position.copy(camPos);
    // keep the bank tilt in the camera's own right-hand frame
    const right = new THREE.Vector3(-Math.cos(fl.yaw), 0, Math.sin(fl.yaw)); camUp.set(0, 1, 0).addScaledVector(right, Math.sin(fl.roll) * 0.35).normalize();
    game.camera.up.copy(camUp); look.set(fl.p.x + f.x * 12, fl.p.y + f.y * 12 + 1.5, fl.p.z + f.z * 12); game.camera.lookAt(look);
    const fov = 60 + (fl.boost > 0 ? 10 : 0) + (fl.speed - fl.o.minSpeed) * 0.15; game.camera.fov += (fov - game.camera.fov) * Math.min(1, dt * 3); game.camera.updateProjectionMatrix();
    if (game.mode === 'playing') {
      hud.ring.set(`${Math.min(fl.next + 1, fl.rings.length)} / ${fl.rings.length}`); hud.time.set(fmt(fl.t)); hud.par.set(fmt(par[idx].gold));
      hud.speed.set(Math.round(fl.speed * 3.6)); hud.alt.set(Math.round(fl.p.y));
      if (engine) engine.set(55 + fl.speed * 1.4, 0.06 + (fl.boost > 0 ? 0.04 : 0));
    }
  };
  game.state = () => ({ mode: game.mode, score: game.score, course: fl.course.name, ring: fl.next, rings: fl.rings.length, t: fl.t, crashed: fl.crashed, finished: fl.finished, p: { ...fl.p }, speed: fl.speed, results });
  window.__flight = { flight: () => fl, autopilot: () => autopilot(fl), par: () => par };
}
main().catch((e) => { console.error('[flight] failed to start', e); const d = document.createElement('pre'); d.style.cssText = 'color:#f66;padding:16px;font:12px monospace'; d.textContent = 'failed to start: ' + (e && e.stack || e); document.body.append(d); });
