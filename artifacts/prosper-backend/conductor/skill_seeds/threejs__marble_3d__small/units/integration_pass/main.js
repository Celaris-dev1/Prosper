// TILT TRAIL: wiring. Levels and marble physics (board/Board.js) and the sky course (world/Stage.js) are units; this
// file owns the tilt input (camera-relative keys, stick, touch stick), the camera that swings in behind the roll,
// lives, the level clock, gems and score, sounds, and the attract-mode bot rolling behind the menu.
import * as THREE from 'three';
import { Game, ChaseCam, defineKnobs, dampAngle } from '../runtime/index.js';
import { AddonHost, AddonRunner } from '../addons/host.js';
import { ADDONS } from '../addons/index.js';
import { LEVELS, Level, Marble, botTilt, BALL } from '../board/Board.js';
import { Stage, THEME_NAMES } from '../world/Stage.js';

async function main() {
  const CFG = await fetch('asset_manifest/config.json').then((r) => r.json()).catch(() => ({}));
  const K = defineKnobs({ id: 'marble3d', title: 'TILT TRAIL', lives: 3, levels: LEVELS.length, startLevel: 1, timeScale: 1, theme: 'candy', look: 'day', ball: '#ff4f6d', accent: '#ffe14a', accent2: '#ff4f9a', ...CFG },
    { lives: { min: 1, max: 9, int: true }, levels: { min: 1, max: LEVELS.length, int: true }, startLevel: { min: 1, max: LEVELS.length, int: true }, timeScale: { min: 0.5, max: 2 },
      theme: { choices: THEME_NAMES }, look: { choices: ['day', 'dusk', 'pastel', 'night', 'neon'] } });
  const qLevel = +new URLSearchParams(location.search).get('level') || 0;

  const game = new Game({
    title: K.title, subtitle: `Tilt the world. Roll the marble to the goal. ${Math.min(K.levels, LEVELS.length)} sky courses.`,
    help: [['WASD / ARROWS / STICK', 'tilt the world'], ['Q / E', 'swing the camera'], ['R', 'restart the course (costs a life)'], ['ESC', 'pause']],
    theme: { accent: K.accent, accent2: K.accent2, bg: '#1a1030' }, bestKey: 'marble3d', bloom: K.look === 'night' || K.look === 'neon' ? 0.55 : 0.25,
  });
  const I = game.input;
  I.bindings.camL = ['KeyQ', 'Pad4']; I.bindings.camR = ['KeyE', 'Pad5']; I.bindings.restart = ['KeyR', 'Pad3'];
  I.setTouchButtons([{ label: '⟲', action: 'camL' }, { label: '⟳', action: 'camR' }], { stick: true });

  const C = 'asset_manifest/assets3d/marble/', AU = 'asset_manifest/audio/', models = {};
  for (const n of ['banner-high', 'support-color-four-top', 'support-color-four-middle', 'fan-standing-four']) models[n] = C + n + '.glb';
  const sounds = { gem: 'pepSound2', fall: 'phaserDown2', bumper: 'powerUp3', tick: 'tone1', wall: 'impactPlate_light_000', land: 'impactGlass_light_001', goal: 'jingles_NES03', over: 'jingles_NES09' };
  for (const k of Object.keys(sounds)) sounds[k] = AU + sounds[k] + '.ogg';
  await game.boot({ models, sounds });
  game.applyLook(K.look, { fog: [K.look === 'night' ? 0x0c1230 : K.look === 'neon' ? 0x1a0a3a : K.look === 'dusk' ? 0x8a5a7a : 0xd8e8ff, 0.008] });

  const stage = new Stage(game, { theme: K.theme, ball: K.ball });
  const cam = new ChaseCam(game.camera, { distance: 10, height: 5.5, lookHeight: 0.4, stiffness: 5, fov: 58, minPitch: 0.2, maxPitch: 1.0 });
  cam.pitch = 0.5;

  const order = LEVELS.slice(Math.max(0, (qLevel || K.startLevel) - 1)).slice(0, Math.max(1, K.levels));
  let idx = 0, level = null, marble = null, tilt = { x: 0, z: 0 }, clock = 0, lives = K.lives, demo = true, botState = {}, path = null, wait = 0, gemsTotal = 0;
  function load(n, isDemo = demo) {
    idx = n; level = new Level(order[n % order.length]); marble = marble ? (marble.reset(level), marble) : new Marble(level);
    stage.build(level); path = level.path(); botState = {}; tilt = { x: 0, z: 0 }; clock = Math.round(level.def.time * K.timeScale); wait = 0;
    cam.yaw = 0; if (!isDemo) game.ui.banner(`${n + 1}. ${level.def.name.toUpperCase()}`, 1500);
  }
  function respawn() { marble.reset(level); botState = {}; tilt = { x: 0, z: 0 }; cam.yaw = 0; }
  demo = true; load(0);

  const hud = { level: game.ui.chip('tl', 'COURSE', '1'), time: game.ui.chip('tc', 'TIME', '0'), gems: game.ui.chip('tr', 'GEMS', '0'), lives: game.ui.chip('tr', 'LIVES', '♥♥♥') };
  const host = new AddonHost({}), addons = new AddonRunner(host);
  host.provide(game.addonCaps()); host.provide({ marble: () => marble, level: () => level, addScore: (n) => { game.score += n; } }); addons.installAll(ADDONS); window.__prosperAddonTest = () => addons.selfTestAll();
  game.hooks.start.push(() => host.emit('start')); game.hooks.over.push((won) => host.emit(won ? 'won' : 'lost'));
  game.hooks.update.push((dt) => addons.update(dt)); game.hooks.state.push(() => ({ addons: addons.report() }));

  game.onStart = () => { demo = false; lives = K.lives; gemsTotal = 0; game.score = 0; load(0, false); game.audio.play('confirm'); };

  function loseLife(why) {
    lives--; game.audio.play('fall');
    if (lives <= 0) { game.audio.play('over'); game.lose(`${why} on course ${idx + 1} · ${gemsTotal} gems`, game.score); return; }
    game.ui.toast(`${why.toUpperCase()} · ${lives} ${lives === 1 ? 'LIFE' : 'LIVES'} LEFT`, 1400); respawn(); clock = Math.round(level.def.time * K.timeScale);
  }

  function events(live) {
    for (const e of marble.events.splice(0)) {
      const [k] = e;
      if (k === 'bump') { stage.bump(e[1]); if (live) game.audio.play('bumper', { volume: 0.5 }); cam.shake.add(0.15); }
      if (!live) continue;
      if (k === 'gem') { game.audio.play('gem', { volume: 0.6 }); gemsTotal++; game.score += 100; }
      else if (k === 'wall') game.audio.play('wall', { volume: Math.min(0.6, e[1] / 12) });
      else if (k === 'land') game.audio.play('land', { volume: Math.min(0.6, e[1] / 14) });
    }
  }

  let lastTick = 0;
  game.onUpdate = (dt) => {
    if (wait > 0) { wait -= dt; if (wait <= 0) { if (idx + 1 >= order.length) game.win(`all ${order.length} courses · ${gemsTotal} gems`, game.score + lives * 500); else load(idx + 1, false); } return; }
    const mv = I.axis('move'), w = cam.moveVector(mv, new THREE.Vector3());
    tilt.x += (w.x * BALL.maxTilt - tilt.x) * Math.min(1, dt * 8); tilt.z += (w.z * BALL.maxTilt - tilt.z) * Math.min(1, dt * 8);
    if (I.down('camL')) cam.yaw += dt * 2; if (I.down('camR')) cam.yaw -= dt * 2;
    if (I.pressed('restart')) { loseLife('restarted'); return; }
    marble.step(dt, tilt); events(true);
    clock -= dt;
    if (clock < 10 && Math.ceil(clock) !== lastTick) { lastTick = Math.ceil(clock); if (clock > 0) game.audio.play('tick', { volume: 0.35 }); }
    if (marble.done) {
      const bonus = Math.max(0, Math.round(clock * 10)); game.score += 500 + bonus; game.audio.play('goal');
      game.ui.banner(`GOAL! +${500 + bonus}`, 1600); host.emit('course', idx + 1); wait = 1.8;
    } else if (marble.fell) loseLife('fell off');
    else if (clock <= 0) loseLife('out of time');
  };

  game.onRender = (dt) => {
    if (game.mode === 'menu' || game.mode === 'loading' || (game.mode === 'over' && demo)) {
      // attract mode: the bot rolls the courses behind the menu
      const h = Math.min(dt, 1 / 30), want = botTilt(marble, path, botState);
      tilt.x += (Math.max(-BALL.maxTilt, Math.min(BALL.maxTilt, want.x)) - tilt.x) * Math.min(1, h * 8); tilt.z += (Math.max(-BALL.maxTilt, Math.min(BALL.maxTilt, want.z)) - tilt.z) * Math.min(1, h * 8);
      marble.step(h, tilt); events(false);
      if (marble.done) load((idx + 1) % order.length, true); else if (marble.fell || marble.t > 120) respawn();
    }
    // the camera swings round behind the roll once the marble is moving
    const sp = Math.hypot(marble.vx, marble.vz);
    if (sp > 2.5 && !marble.air) cam.yaw = dampAngle(cam.yaw, Math.atan2(-marble.vx, -marble.vz), Math.min(1.6, sp * 0.25), dt);
    stage.update(dt, marble, tilt);
    cam.update(dt, new THREE.Vector3(marble.x, marble.fell ? marble.y : Math.max(marble.y, (level.floorAt(marble.x, marble.z) ?? marble.y)), marble.z));
    if (game.mode === 'playing') {
      hud.level.set(`${idx + 1} / ${order.length}`); hud.time.set(Math.max(0, Math.ceil(clock))); hud.gems.set(gemsTotal); hud.lives.set('♥'.repeat(Math.max(0, lives)));
      hud.time.el.style.color = clock < 10 ? '#ff6a6a' : '';
    }
  };
  game.state = () => ({ mode: game.mode, score: game.score, course: idx + 1, courses: order.length, lives, gems: gemsTotal, time: +clock.toFixed(1), x: +marble.x.toFixed(2), y: +marble.y.toFixed(2), z: +marble.z.toFixed(2), air: marble.air, done: marble.done });
  window.__marble = { marble: () => marble, level: () => level, bot: () => botTilt(marble, path, botState), load: (n) => load(n, false) };
}
main().catch((e) => { console.error('[marble] failed to start', e); const d = document.createElement('pre'); d.style.cssText = 'color:#f66;padding:16px;font:12px monospace'; d.textContent = 'failed to start: ' + (e && e.stack || e); document.body.append(d); });
