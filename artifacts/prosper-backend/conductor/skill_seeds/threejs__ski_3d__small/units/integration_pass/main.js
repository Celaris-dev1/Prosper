// POWDER RUN: wiring. The course, skier physics and bot (ski/Ski.js) and the mountain (world/Slope.js) are units; this
// file owns the start countdown, steering, tuck and snowplough, the chase camera, the ghost racer (the bot's line),
// split times and medal times, gate feedback, snow spray, sounds, the HUD, and the attract mode where the bot skis the
// course behind the menu.
import * as THREE from 'three';
import { Game, defineKnobs } from '../runtime/index.js';
import { AddonHost, AddonRunner } from '../addons/host.js';
import { ADDONS } from '../addons/index.js';
import { SKI, DISCIPLINES, Course, Skier, botSki } from '../ski/Ski.js';
import { Slope } from '../world/Slope.js';

async function main() {
  const CFG = await fetch('asset_manifest/config.json').then((r) => r.json()).catch(() => ({}));
  const K = defineKnobs({ id: 'ski3d', title: 'POWDER RUN', discipline: 'giant', seed: 7, ghost: true, missPenalty: 3, skier: 'character-male-e', net: '#ff6a1a', red: '#e8342a', blue: '#2a6ae8', accent: '#7ad8ff', accent2: '#ff6a1a', ...CFG },
    { discipline: { choices: ['slalom', 'giant', 'downhill'] }, seed: { min: 1, max: 99999, int: true }, missPenalty: { min: 0, max: 10 }, skier: { choices: ['character-male-e', 'character-female-c'] } });
  const course = new Course(K.discipline, K.seed), D = DISCIPLINES[K.discipline], O = { missPen: K.missPenalty };

  // medal times from the bot's runs on this exact course
  const botRun = (skill) => { const s = new Skier(course, O); while (!s.done && s.t < 600) { botSki(s, { skill }); s.step(1 / 60); } return s.time; };
  const gold = Math.ceil(botRun(1) * 1.03 * 10) / 10, silver = Math.ceil(gold * 1.08 * 10) / 10, bronze = Math.ceil(gold * 1.18 * 10) / 10;

  const game = new Game({
    title: K.title, subtitle: `${D.name} · ${course.gates.length} gates · gold ${gold.toFixed(1)} s. Pass between every pair of poles.`,
    help: [['A / D', 'carve left / right'], ['W', 'tuck (faster, wider turns)'], ['S', 'snowplough brake'], ['ESC', 'pause']],
    theme: { accent: K.accent, accent2: K.accent2, bg: '#0c1622' }, bestKey: 'ski3d_' + K.discipline + '_' + K.seed, bloom: 0.25,
  });
  const I = game.input;
  I.bindings.tuck = ['KeyW', 'ArrowUp', 'Pad0']; I.bindings.brake = ['KeyS', 'ArrowDown', 'Pad1'];
  I.setTouchButtons([{ label: 'TUCK', action: 'tuck' }, { label: 'BRAKE', action: 'brake' }], { stick: true });

  const AU = 'asset_manifest/audio/', sounds = { gate: 'click_003', miss: 'error_005', beep: 'tick_001', go: 'confirmation_003', jump: 'cloth3', land: 'impactSoft_heavy_002', crash: 'impactPunch_heavy_000', fence: 'impactPlank_medium_001', snow1: 'footstep_snow_000', snow2: 'footstep_snow_002', win: 'jingles_HIT02', medal: 'jingles_HIT05', lose: 'jingles_NES14' };
  for (const k of Object.keys(sounds)) sounds[k] = AU + sounds[k] + '.ogg';
  const models = {}; for (const n of ['character-male-e', 'character-female-c']) models[n] = 'asset_manifest/assets3d/chars/' + n + '.glb';
  await game.boot({ models, sounds });
  game.applyLook('snow', { fog: [0xdce6f2, 0.0022], exposure: 0.85, sun: [0xfff6e8, 2.8, [-0.4, 1, 0.5]] });
  game.camera.near = 0.1; game.camera.far = 1200; game.camera.updateProjectionMatrix();
  const dome = game.scene.getObjectByName('sky_dome');

  const slope = new Slope(game, course, { net: K.net, red: K.red, blue: K.blue });
  const body = game.assets.model(K.skier, { height: 1.7 }); const rig = slope.rig(body); rig.userData.body = true; game.scene.add(rig);
  const anim = game.assets.animator(body); anim.play('idle');
  const ghostBody = game.assets.model(K.skier === 'character-male-e' ? 'character-female-c' : 'character-male-e', { height: 1.7 }); const ghostRig = slope.rig(ghostBody); game.scene.add(ghostRig);
  ghostRig.traverse((o) => { if (o.isMesh) { o.material = o.material.clone(); o.material.transparent = true; o.material.opacity = 0.35; o.material.depthWrite = false; o.castShadow = false; } });
  game.assets.animator(ghostBody).play('crouch');

  let s = null, ghost = null, demo = true, countdown = 0, ev = 0, splits = [], lastSplit = '', wind = null, snowT = 0;
  function newRun(isDemo) {
    demo = isDemo; s = new Skier(course, O); ghost = new Skier(course, O); ev = 0; splits = []; countdown = isDemo ? 0.5 : 2.2;
    for (let i = 0; i < slope.gates.length; i++) for (const m of slope.gates[i].mats) { m.color.set(course.gates[i].color === 'red' ? K.red : K.blue); m.emissiveIntensity = 0.15; }
    ghostRig.visible = !isDemo && K.ghost;
  }
  newRun(true);

  const hud = { time: game.ui.chip('tl', 'TIME', '0.00'), speed: game.ui.chip('tr', 'SPEED', '0 km/h'), gates: game.ui.chip('tc', 'GATES', `0 / ${course.gates.length}`), split: game.ui.chip('bottom', 'SPLIT', '—'), medal: game.ui.chip('bottom', 'GOLD', gold.toFixed(1)) };
  const host = new AddonHost({}), addons = new AddonRunner(host);
  host.provide(game.addonCaps()); host.provide({ skier: () => s, addScore: (n) => { game.score += n; } }); addons.installAll(ADDONS); window.__prosperAddonTest = () => addons.selfTestAll();
  game.hooks.start.push(() => host.emit('start')); game.hooks.over.push((won) => host.emit(won ? 'won' : 'lost'));
  game.hooks.update.push((dt) => addons.update(dt)); game.hooks.state.push(() => ({ addons: addons.report() }));
  game.onStart = () => { newRun(false); game.score = 0; game.ui.banner('READY', 700); game.audio.play('beep'); if (!wind) wind = game.audio.loop('wind', { base: 60, type: 'triangle', volume: 0.05 }); };

  const fmt = (t) => t.toFixed(2);
  function events() {
    for (; ev < s.events.length; ev++) {
      const [k, a] = s.events[ev];
      if (k === 'gate') { slope.markGate(a, true); if (!demo) { game.audio.play('gate', { volume: 0.5 }); if (a % 4 === 3 || a === course.gates.length - 1) { const gt = ghostSplit[a], diff = s.time - gt; lastSplit = `${diff >= 0 ? '+' : '−'}${Math.abs(diff).toFixed(2)}`; splits.push(diff); game.ui.toast(`Split ${Math.floor(a / 4) + 1}: ${fmt(s.time)} (${lastSplit})`, 1300); } } }
      else if (k === 'miss') { slope.markGate(a, false); if (!demo) { game.audio.play('miss'); game.ui.banner(`MISSED GATE +${K.missPenalty} s`, 900); } }
      else if (k === 'jump') { if (!demo) game.audio.play('jump', { volume: 0.6 }); anim.play('crouch'); }
      else if (k === 'land') { game.audio.play('land', { volume: demo ? 0.2 : 0.6 }); const p = rig.position; slope.puff(p.x, p.y, p.z, 0, 0, 14); }
      else if (k === 'crash') { game.audio.play('crash', { volume: demo ? 0.2 : 0.8 }); if (!demo) game.ui.banner(a === 'tree' ? 'CRASH! +1.6 s' : 'WIPEOUT! +1.6 s', 1000); anim.play('die', { loop: false }); setTimeout(() => anim.play('idle'), 1200); const p = rig.position; slope.puff(p.x, p.y, p.z, 0, 0, 24); }
      else if (k === 'fence') { if (!demo) game.audio.play('fence', { volume: 0.5 }); }
      else if (k === 'finish') {
        if (demo) { newRun(true); return; }
        const t = s.time, medal = t <= gold ? 'GOLD' : t <= silver ? 'SILVER' : t <= bronze ? 'BRONZE' : null;
        game.score = Math.max(0, Math.round((bronze * 1.5 - t) * 100));
        if (wind) wind.set(60, 0);
        medal ? game.win(`${medal} · ${fmt(t)} s${s.missed ? ` · ${s.missed} missed` : ''}`, game.score) : game.lose(`${fmt(t)} s · bronze was ${bronze.toFixed(1)} s`, game.score);
      }
    }
  }
  // the ghost's split times at each gate, for the split readout
  const ghostSplit = []; { const g = new Skier(course, O); let gi = 0; while (!g.done && g.t < 600) { botSki(g, { skill: 1 }); g.step(1 / 60); while (gi < g.gate) ghostSplit[gi++] = g.time; } }

  function tick(dt, live) {
    if (!s || s.done) return;
    if (countdown > 0) {
      const b = Math.ceil(countdown); countdown -= dt; const a = Math.ceil(countdown);
      if (!demo && a !== b) { if (a > 0) { game.ui.banner(String(a), 700); game.audio.play('beep'); } else { game.ui.banner('GO!', 700); game.audio.play('go'); } }
      return;
    }
    if (demo || game.mode !== 'playing') botSki(s, { skill: 0.9 });
    else { const mv = I.axis('move'); s.input.steer = mv.x; s.input.tuck = I.down('tuck'); s.input.brake = I.down('brake'); }
    s.step(dt); events();
    if (ghost && !ghost.done) { botSki(ghost, { skill: 1 }); ghost.step(dt); }
  }

  let fresh = true; const camPos = new THREE.Vector3(), look = new THREE.Vector3(), tmp = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0);
  const place = (r, k) => {
    const a = course.angleAt(k.d), crash = k.crashT > 0;
    r.position.set(k.x, k.y, -k.d); r.rotation.order = 'YXZ'; r.rotation.y = Math.PI - k.th; r.rotation.x = crash ? 0 : -a * 0.9 * (k.air ? 0.5 : 1); r.rotation.z = crash ? 1.3 : -k.edge * 0.22 * Math.min(1, k.v / 12);
  };
  game.onUpdate = (dt) => { tick(dt, fresh); fresh = false; };
  game.onRender = (dt) => {
    fresh = true;
    if (game.mode === 'menu' || game.mode === 'loading' || (game.mode === 'over' && demo)) tick(Math.min(dt, 1 / 30), false);
    place(rig, s); if (ghostRig.visible) place(ghostRig, ghost);
    // pose: crouch in a tuck or the air, a working stance otherwise; poles swing back in a tuck
    if (!(s.crashT > 0)) anim.play(s.input.tuck || s.air ? 'crouch' : 'idle');
    for (const p of rig.userData.poles) p.rotation.x = s.input.tuck ? -1.3 : -0.5 + Math.sin(slope.t * 3) * 0.05;
    // spray while carving hard or skidding, and snow hiss with speed
    const sp = Math.abs(s.edge) * s.v + s.skidding * 30;
    if (!s.air && s.v > 4 && sp > 8 && !(s.crashT > 0)) { const side = Math.sign(s.edge) || 1; slope.puff(s.x - side * 0.3, s.y, -s.d, -Math.sin(s.th) * s.v * 0.3 + side * 2, Math.cos(s.th) * s.v * 0.3, s.skidding > 0 ? 4 : 2); snowT -= dt; if (snowT <= 0 && !demo) { snowT = 0.22; game.audio.play(Math.random() < 0.5 ? 'snow1' : 'snow2', { volume: Math.min(0.5, sp / 60) }); } }
    slope.update(dt);
    if (wind && game.mode === 'playing' && !demo) wind.set(50 + s.v * 4, Math.min(0.12, s.v / 300));
    // chase camera: behind and above along the heading, looking down the hill
    const dir = tmp.set(Math.sin(s.th * 0.6), 0, -Math.cos(s.th * 0.6)), back = 6.5 + s.v * 0.08, crashing = s.crashT > 0;
    camPos.set(s.x - dir.x * back, s.y + 3.2 + s.v * 0.03, -s.d + back * Math.cos(s.th * 0.6));
    const gy = course.height(camPos.x, -camPos.z) + 1.5; if (camPos.y < gy) camPos.y = gy;
    look.set(s.x + dir.x * 10, course.height(s.x + dir.x * 10, s.d + 10) + 0.8, -s.d - 10);
    const k = Math.min(1, dt * (crashing ? 1.5 : 5)); game.camera.position.lerp(camPos, k); game.camera._lk = (game.camera._lk || look.clone()).lerp(look, Math.min(1, dt * 6)); game.camera.lookAt(game.camera._lk);
    game.camera.fov = (innerWidth / innerHeight < 0.8 ? 78 : 62) + Math.min(14, s.v * 0.3); game.camera.updateProjectionMatrix();
    if (dome) dome.position.copy(game.camera.position);
    if (game.sun) { game.sun.position.set(s.x - 20, s.y + 40, -s.d + 15); game.sun.target.position.set(s.x, s.y, -s.d - 10); game.sun.target.updateMatrixWorld(); }
    if (game.mode === 'playing' && !demo) {
      hud.time.set(countdown > 0 ? '0.00' : fmt(s.time)); hud.speed.set(`${Math.round(s.v * 3.6)} km/h`); hud.gates.set(`${s.passed} / ${course.gates.length}${s.missed ? ` · ${s.missed} missed` : ''}`);
      hud.split.set(lastSplit || '—');
      const next = s.time <= gold ? ['GOLD', gold] : s.time <= silver ? ['SILVER', silver] : ['BRONZE', bronze]; hud.medal.el.firstChild.textContent = next[0]; hud.medal.set(next[1].toFixed(1));
    }
  };
  game.state = () => ({ mode: game.mode, score: game.score, d: +s.d.toFixed(1), v: +s.v.toFixed(1), time: +s.time.toFixed(2), gate: s.gate, missed: s.missed, crashes: s.crashes, done: s.done, demo, gold });
  window.__ski = { skier: () => s, course, medals: { gold, silver, bronze }, bot: (secs = 5, skill = 1) => { for (let i = 0; i < secs * 60 && !s.done; i++) { countdown = 0; botSki(s, { skill }); s.step(1 / 60); events(); } return s.d; } };
}
main().catch((e) => { console.error('[ski] failed to start', e); const d = document.createElement('pre'); d.style.cssText = 'color:#f66;padding:16px;font:12px monospace'; d.textContent = 'failed to start: ' + (e && e.stack || e); document.body.append(d); });
