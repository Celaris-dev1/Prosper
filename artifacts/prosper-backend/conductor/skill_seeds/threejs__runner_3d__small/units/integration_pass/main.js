// RUSH HOUR: wiring. The street generator and runner logic, the city and the HUD chips are units; this file owns input
// (keys, pad, swipes), the runner model and its animations, the chase camera and the run's end.
import * as THREE from 'three';
import { Game, defineKnobs, damp } from '../runtime/index.js';
import { AddonHost, AddonRunner } from '../addons/host.js';
import { ADDONS } from '../addons/index.js';
import { Street, Runner, stepRun, botActions, RUN, laneX } from '../track/Track.js';
import { City } from '../world/City.js';

const DENSITY = { relaxed: 0.8, normal: 1, busy: 1.3 };

async function main() {
  const CFG = await fetch('asset_manifest/config.json').then((r) => r.json()).catch(() => ({}));
  const K = defineKnobs({ id: 'runner3d', title: 'RUSH HOUR', startSpeed: 16, maxSpeed: 34, traffic: 'normal', goal: 0, look: 'day', runner: 'character-male-b', seed: 0, accent: '#ffcc22', accent2: '#ff4f6d', ...CFG },
    { startSpeed: { min: 8, max: 26 }, maxSpeed: { min: 18, max: 48 }, traffic: { choices: ['relaxed', 'normal', 'busy'] }, goal: { min: 0, max: 20000, int: true },
      look: { choices: ['day', 'dusk', 'night', 'neon', 'overcast'] }, runner: { choices: ['character-male-b', 'character-female-a', 'character-male-e', 'character-female-c'] }, seed: { min: 0, max: 999999, int: true } });
  const night = K.look === 'night' || K.look === 'neon';

  const game = new Game({
    title: K.title, subtitle: K.goal ? `Run ${K.goal} m through rush-hour traffic.` : 'Dodge the traffic. Grab the coins. How far can you run?',
    help: [['A / D  or  ARROWS', 'change lane'], ['W / SPACE / UP', 'jump'], ['S / SHIFT / DOWN', 'slide'], ['SWIPE', 'on a phone'], ['ESC', 'pause']],
    theme: { accent: K.accent, accent2: K.accent2, bg: '#0d0f16' }, bestKey: 'runner3d', bloom: night ? 0.55 : 0.2,
  });
  const I = game.input;
  I.bindings.left = ['KeyA', 'ArrowLeft']; I.bindings.right = ['KeyD', 'ArrowRight'];
  I.bindings.jump = ['KeyW', 'ArrowUp', 'Space', 'Pad0']; I.bindings.slide = ['KeyS', 'ArrowDown', 'ShiftLeft', 'ShiftRight', 'Pad1'];
  I.setTouchButtons([{ label: '◀', action: 'left' }, { label: '▶', action: 'right' }, { label: 'JUMP', action: 'jump' }, { label: 'SLIDE', action: 'slide' }], { stick: false });
  // swipes: a quick drag anywhere is a lane change, jump or slide
  const swipe = { left: false, right: false, jump: false, slide: false }; let t0 = null;
  addEventListener('touchstart', (e) => { const t = e.changedTouches[0]; t0 = { x: t.clientX, y: t.clientY, at: performance.now() }; }, { passive: true });
  addEventListener('touchend', (e) => {
    if (!t0) return; const t = e.changedTouches[0], dx = t.clientX - t0.x, dy = t.clientY - t0.y; t0 = null;
    if (Math.max(Math.abs(dx), Math.abs(dy)) < 30) return;
    if (Math.abs(dx) > Math.abs(dy)) swipe[dx < 0 ? 'left' : 'right'] = true; else swipe[dy < 0 ? 'jump' : 'slide'] = true;
  }, { passive: true });
  // pad stick flicks change lanes too
  let stickLatch = 0;

  const C = 'asset_manifest/assets3d/', AU = 'asset_manifest/audio/', models = {};
  for (const n of ['sedan', 'taxi', 'van', 'truck', 'police', 'delivery', 'suv', 'hatchback-sports', 'garbage-truck', 'cone']) models[n] = C + 'cars/' + n + '.glb';
  for (const n of ['construction-barrier', 'construction-cone', 'light-square', 'light-curved', 'road-sign-empty-hanging', 'traffic-light-hanging', 'dumpster']) models[n] = C + 'roads/' + n + '.glb';
  for (const n of ['building-a', 'building-b', 'building-c', 'building-d', 'building-e', 'building-f', 'building-g', 'building-h', 'building-skyscraper-a', 'building-skyscraper-b', 'building-skyscraper-c', 'detail-parasol-a', 'detail-awning']) models[n] = C + 'city/' + n + '.glb';
  for (const n of ['character-male-b', 'character-female-a', 'character-male-e', 'character-female-c']) models[n] = C + 'chars/' + n + '.glb';
  for (const n of ['coin-gold', 'coin-silver']) models[n] = C + 'plat/' + n + '.glb';
  const sounds = { jump: 'phaseJump1', coin: 'pepSound1', slide: 'lowDown', milestone: 'powerUp2', crash: 'impactMetal_heavy_001', step: 'footstep_concrete_000' };
  for (const k of Object.keys(sounds)) sounds[k] = AU + sounds[k] + '.ogg';
  await game.boot({ models, sounds });
  game.applyLook(K.look, { fog: [night ? 0x10142a : 0xcfd8e6, 0.011] });

  const city = new City(game, { seed: K.seed || 3, night });
  const body = game.assets.model(K.runner, { height: 2.0 }); body.rotation.y = Math.PI; body.userData.body = true; game.scene.add(body);
  const anim = game.assets.animator(body); anim.play('sprint');
  const shadowBlob = new THREE.Mesh(new THREE.CircleGeometry(0.6, 20), new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.3 }));
  shadowBlob.rotation.x = -Math.PI / 2; shadowBlob.position.y = 0.02; game.scene.add(shadowBlob);

  const runner = new Runner(); let street = null, rows = [], run = null, nextMile = 500, demo = true, stepT = 0, animState = 'sprint', camX = 0, shake = 0;
  const metres = () => Math.floor(runner.s / 2);
  function reset(isDemo) {
    demo = isDemo; runner.reset(); runner.speed = K.startSpeed; street = new Street(K.seed || (isDemo ? 3 : Math.floor(Math.random() * 99999) + 1), { density: DENSITY[K.traffic] || 1 });
    rows = []; city.clear(); run = { runner, maxSpeed: Math.max(K.startSpeed, K.maxSpeed), accel: RUN.accel }; nextMile = 500; animState = ''; setAnim('sprint');
  }
  function setAnim(n, opts) { if (animState !== n) { anim.play(n, opts); animState = n; } }
  reset(true);

  const hud = { dist: game.ui.chip('tl', 'DISTANCE', '0 m'), coins: game.ui.chip('tr', 'COINS', '0'), speed: game.ui.chip('tc', 'SPEED', '0') };
  const host = new AddonHost({}), addons = new AddonRunner(host);
  host.provide(game.addonCaps()); host.provide({ runner, rows: () => rows, addScore: (n) => { game.score += n; } }); addons.installAll(ADDONS); window.__prosperAddonTest = () => addons.selfTestAll();
  game.hooks.start.push(() => host.emit('start')); game.hooks.over.push((won) => host.emit(won ? 'won' : 'lost'));
  game.hooks.update.push((dt) => addons.update(dt)); game.hooks.state.push(() => ({ addons: addons.report() }));

  game.onStart = () => { reset(false); game.audio.play('confirm'); game.ui.banner('GO!', 900); };

  function advance(dt, act) {
    while (!rows.length || rows[rows.length - 1].s < runner.s + 200) rows.push(street.next(runner.speed));
    while (rows.length && rows[0].s < runner.s - 30) rows.shift();
    runner.act(act); stepRun(run, rows, dt);
  }

  let held = { left: 0, right: 0 };
  game.onUpdate = (dt) => {
    const stick = I.axis('move').x; let flickL = false, flickR = false;
    if (Math.abs(stick) > 0.6 && !stickLatch) { stickLatch = 1; if (stick < 0) flickL = true; else flickR = true; } else if (Math.abs(stick) < 0.3) stickLatch = 0;
    advance(dt, { left: I.pressed('left') || swipe.left || flickL, right: I.pressed('right') || swipe.right || flickR, jump: I.pressed('jump') || swipe.jump, slide: I.pressed('slide') || swipe.slide });
    swipe.left = swipe.right = swipe.jump = swipe.slide = false;
    game.score = metres() + runner.coins * 10;
    for (const [kind, v] of runner.events.splice(0)) {
      if (kind === 'coin') game.audio.play('coin', { volume: 0.45, pitch: 1 + (runner.coins % 5) * 0.05 });
      else if (kind === 'jump') game.audio.play('jump', { volume: 0.5 });
      else if (kind === 'slide') game.audio.play('slide', { volume: 0.5 });
      else if (kind === 'land') game.audio.play('step', { volume: 0.5 });
      else if (kind === 'crash') { game.audio.play('crash'); shake = 0.6; setAnim('die', { loop: false }); game.lose(`hit a ${v === 'low' ? 'barrier' : v === 'high' ? 'sign bar' : v} at ${metres()} m · ${runner.coins} coins`, game.score); }
    }
    if (metres() >= nextMile) { game.ui.banner(`${nextMile} m`, 1000); game.audio.play('milestone', { volume: 0.5 }); host.emit('milestone', nextMile); nextMile += 500; }
    if (K.goal && metres() >= K.goal && !runner.dead) game.win(`${K.goal} m · ${runner.coins} coins`, game.score + 1000);
    stepT -= dt * runner.speed / 16; if (stepT <= 0 && runner.y === 0 && runner.slide === 0) { stepT = 0.32; game.audio.play('step', { volume: 0.12 }); }
  };

  const look = new THREE.Vector3();
  game.onRender = (dt) => {
    if (game.mode === 'menu' || game.mode === 'loading' || (game.mode === 'over' && demo)) {
      // attract mode: the bot runs the street behind the menu
      if (!runner.dead) { const a = botActions(runner, rows), L = a.left && (held.left -= dt) <= 0, R = a.right && (held.right -= dt) <= 0; if (L) held.left = 0.15; if (R) held.right = 0.15; if (!a.left) held.left = 0; if (!a.right) held.right = 0;
        advance(Math.min(dt, 1 / 30), { left: L, right: R, jump: a.jump, slide: a.slide }); runner.events.length = 0; }
      else reset(true);
    }
    if (!runner.dead) setAnim(runner.y > 0.05 ? 'jump' : runner.slide > 0 ? 'crouch' : 'sprint', { speed: runner.speed / 16 });
    anim.update(dt * (animState === 'sprint' ? Math.min(1.8, runner.speed / 18) : 1));
    body.position.set(runner.x, runner.y + 0.32, 0); body.rotation.z = (laneX(runner.lane) - runner.x) * -0.08;
    shadowBlob.position.set(runner.x, 0.33, 0); shadowBlob.scale.setScalar(Math.max(0.4, 1 - runner.y * 0.15));
    city.update(dt, runner.s, rows);
    camX = damp(camX, runner.x * 0.55, 6, dt); shake = Math.max(0, shake - dt);
    const sx = shake * (Math.random() - 0.5) * 0.8, fovKick = (runner.speed - RUN.startSpeed) * 0.5;
    game.camera.position.set(camX + sx, 4.4 + sx, 7.8); look.set(camX * 0.8, 1.3, -8); game.camera.lookAt(look);
    game.camera.fov = damp(game.camera.fov, 60 + fovKick, 2, dt); game.camera.updateProjectionMatrix();
    if (game.mode === 'playing') { hud.dist.set(metres() + ' m'); hud.coins.set(runner.coins); hud.speed.set(Math.round(runner.speed * 1.8) + ' km/h'); }
  };
  game.state = () => ({ mode: game.mode, score: game.score, metres: metres(), coins: runner.coins, speed: +runner.speed.toFixed(1), lane: runner.lane, x: +runner.x.toFixed(2), y: +runner.y.toFixed(2), sliding: runner.slide > 0, dead: runner.dead });
  window.__runner = { runner, rows: () => rows, bot: () => botActions(runner, rows) };
}
main().catch((e) => { console.error('[runner] failed to start', e); const d = document.createElement('pre'); d.style.cssText = 'color:#f66;padding:16px;font:12px monospace'; d.textContent = 'failed to start: ' + (e && e.stack || e); document.body.append(d); });
