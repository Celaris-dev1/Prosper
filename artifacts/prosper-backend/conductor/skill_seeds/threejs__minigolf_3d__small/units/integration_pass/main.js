// PUTT PARK: wiring. The holes, ball physics, course drawing and HUD are units; this file owns aiming, the power
// meter, the camera, stroke counting and the round.
import * as THREE from 'three';
import { Game, ChaseCam, defineKnobs, clamp, damp, dampAngle } from '../runtime/index.js';
import { AddonHost, AddonRunner } from '../addons/host.js';
import { ADDONS } from '../addons/index.js';
import { HOLES, buildHole, T, BALL_R } from '../course/Holes.js';
import { makeBall, putt, step, ground } from '../physics/Ball.js';
import { Course, scenery, FLOOR } from '../course/Course.js';
import { Hud, callName } from '../hud_ui/Hud.js';

async function main() {
  const CFG = await fetch('asset_manifest/config.json').then((r) => r.json()).catch(() => ({}));
  const K = defineKnobs({ id: 'minigolf3d', title: 'PUTT PARK', holes: 9, maxStrokes: 7, shuffle: false, look: 'day', ball: 'red', accent: '#ffd23f', accent2: '#4fd18b', ...CFG },
    { holes: { min: 1, max: HOLES.length, int: true }, maxStrokes: { min: 3, max: 12, int: true }, look: { choices: ['day', 'dusk', 'pastel', 'overcast', 'night'] }, ball: { choices: ['red', 'blue'] } });

  const game = new Game({
    title: K.title, subtitle: `${K.holes} holes of mini golf. Sink it in as few strokes as you can.`,
    help: [['A / D  or  ARROWS', 'aim'], ['HOLD SPACE / mouse', 'charge, release to putt'], ['RIGHT-DRAG', 'aim with the mouse'], ['C', 'look over the hole'], ['ESC', 'pause']],
    theme: { accent: K.accent, accent2: K.accent2, bg: '#0b1a10' }, bestKey: 'minigolf3d', bloom: 0.2,
  });
  game.input.bindings.fire = ['Space', 'Mouse0', 'Pad0']; game.input.bindings.view = ['KeyC', 'Pad3'];
  game.input.setTouchButtons([{ label: 'PUTT', action: 'fire' }, { label: 'VIEW', action: 'view' }]);
  const KIT = 'asset_manifest/assets3d/', NAT = KIT + 'nature/', AU = 'asset_manifest/audio/';
  const tiles = ['straight', 'corner', 'end', 'start', 'side', 'inner-corner', 'open', 'hole-open', 'hole-square', 'bump', 'hill-round', 'obstacle-block', 'obstacle-diamond', 'windmill', 'castle', 'ball-red', 'ball-blue', 'flag-red', 'structure-windmill'];
  const models = {}; for (const n of tiles) models[n] = KIT + n + '.glb'; for (const n of ['tree', 'tree-tall', 'rock-a', 'rock-b']) models[n] = NAT + n + '.glb';
  const sounds = { putt: 'impactGeneric_light_002', wall: 'impactPlank_medium_001', sink: 'impactBell_heavy_001', drop: 'drop_002', cheer: 'confirmation_002' };
  for (const k of Object.keys(sounds)) sounds[k] = AU + sounds[k] + '.ogg';
  await game.boot({ models, sounds });
  game.applyLook(K.look, { fog: [0xcfe6ff, 0.004] });
  scenery(game);

  const cam = new ChaseCam(game.camera, { distance: 6.5, height: 3.6, lookHeight: 0.2, stiffness: 5, fov: 50, minPitch: 0.15, maxPitch: 1.1 });
  const hud = new Hud(game);
  const ballObj = game.assets.model('ball-' + K.ball, { scale: T, pivot: 'center' }); ballObj.userData.body = true; game.scene.add(ballObj);
  const dots = new THREE.Group(); game.scene.add(dots);
  const dotMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(K.accent), transparent: true, opacity: 0.9 });
  for (let i = 0; i < 14; i++) dots.add(new THREE.Mesh(new THREE.SphereGeometry(0.075, 10, 8), dotMat));

  // the round
  const order = HOLES.map((h, i) => i); if (K.shuffle) order.sort(() => Math.random() - 0.5);
  const round = order.slice(0, K.holes);
  let idx = 0, hole = null, course = null, ball = null, strokes = 0, aim = 0, power = 0, charging = false, chargeT = 0, t = 0, card = [], wait = 0, view = false, lastRest = null, aces = 0;

  function loadHole(i) {
    if (course) course.dispose();
    hole = buildHole(HOLES[round[i]]); course = new Course(game, hole); ball = makeBall(hole.tee.x, hole.tee.z); lastRest = { x: ball.x, z: ball.z };
    strokes = 0; aim = aimAtCup(); cam.yaw = -aim; view = false; charging = false; power = 0;
    game.ui.banner(`HOLE ${i + 1} · PAR ${hole.par}`, 1600); game.ui.toast(hole.name, 1600);
  }
  // first aim: toward the next bend, not through a wall
  function aimAtCup() { const c = hole.cells.find((c) => c.ch === 'S'), d = [...'NESW'].find((k) => !c.walls.has(k)) || 'N'; return { N: 0, E: Math.PI / 2, S: Math.PI, W: -Math.PI / 2 }[d]; }

  function finishHole(picked) {
    const s = picked ? K.maxStrokes : strokes; card[idx] = { par: hole.par, strokes: s };
    if (s === 1) aces++;
    game.score += Math.max(0, hole.par + 3 - s) * 100 + (s === 1 ? 500 : 0);
    game.ui.banner(picked ? 'PICKED UP' : callName(s, hole.par), 2000);
    if (!picked && s <= hole.par) game.audio.play('cheer');
    hud.showCard(round.map((r, i) => card[i] || { par: HOLES[r].par, strokes: null }));
    wait = 2.6;
    host.emit('hole', { hole: idx, strokes: s, par: hole.par });
  }

  const toPar = () => card.reduce((s, r) => s + (r ? r.strokes - r.par : 0), 0);

  const host = new AddonHost({}), runner = new AddonRunner(host);
  host.provide(game.addonCaps()); host.provide({ ball: () => ball, hole: () => hole, addScore: (n) => { game.score += n; } }); runner.installAll(ADDONS); window.__prosperAddonTest = () => runner.selfTestAll();
  game.hooks.start.push(() => host.emit('start')); game.hooks.over.push((won) => host.emit(won ? 'won' : 'lost'));
  game.hooks.update.push((dt) => runner.update(dt)); game.hooks.state.push(() => ({ addons: runner.report() }));

  game.onStart = () => { idx = Math.min(round.length - 1, Math.max(0, (Number(new URLSearchParams(location.search).get('hole')) || 1) - 1));   // ?hole=4 starts there (tests)
     card = []; aces = 0; t = 0; wait = 0; hud.showCard([], false); loadHole(idx); game.audio.play('confirm'); };
  game.onOver = () => hud.showCard(round.map((r, i) => card[i] || { par: HOLES[r].par, strokes: null }));

  game.onUpdate = (dt) => {
    const inp = game.input; t += dt;
    if (wait > 0) {
      wait -= dt;
      if (wait <= 0) {
        hud.showCard([], false);
        if (idx + 1 >= round.length) { const tp = toPar(), total = card.reduce((s, r) => s + r.strokes, 0); game.win(`${total} strokes (${tp === 0 ? 'E' : (tp > 0 ? '+' : '') + tp})${aces ? ` · ${aces} ace${aces > 1 ? 's' : ''}` : ''}`, game.score); return; }
        idx++; loadHole(idx);
      }
    }
    if (inp.pressed('view')) view = !view;
    const rolling = ball.moving;
    if (!rolling && !ball.sunk && wait <= 0) {
      const turn = -inp.axis('move').x * 1.6 * dt - inp.axis('look').x * 0.8;
      aim += turn;
      if (inp.down('fire')) { if (!charging) { charging = true; chargeT = 0; } chargeT += dt; power = 0.5 - 0.5 * Math.cos(chargeT * Math.PI / 0.9); }   // 0 -> 1 -> 0 every 1.8 s
      else if (charging) {
        charging = false;
        if (power > 0.03) { lastRest = { x: ball.x, z: ball.z }; putt(ball, aim, power); strokes++; game.audio.play('putt', { volume: 0.4 + power * 0.6 }); cam.shake.add(0.05 + power * 0.08); }
        power = 0;
      }
    }
    const wasMoving = ball.moving;
    step(ball, hole, dt, t);
    for (const [kind, v] of ball.events.splice(0)) {
      if (kind === 'wall' || kind === 'post' || kind === 'blade') game.audio.play('wall', { volume: Math.min(1, v / 10), pitch: kind === 'post' ? 1.3 : 1 });
      else if (kind === 'lip') game.ui.toast('LIPPED OUT', 900);
      else if (kind === 'sink') { game.audio.play('sink'); game.audio.play('drop', { volume: 0.6 }); finishHole(false); }
    }
    if (wasMoving && !ball.moving && !ball.sunk) {
      if (strokes >= K.maxStrokes) finishHole(true);
      else { const d = [Math.atan2(hole.cup.x - ball.x, -(hole.cup.z - ball.z))][0]; if (Math.hypot(hole.cup.x - ball.x, hole.cup.z - ball.z) < T * 1.6) aim = d; }   // a short putt left: aim at the cup
    }
    course.update(dt, t, ball);
  };

  const tmp = new THREE.Vector3();
  game.onRender = (dt) => {
    if (game.mode === 'menu' || game.mode === 'loading') {
      if (!hole) { hole = buildHole(HOLES[round[0]]); course = new Course(game, hole); ball = makeBall(hole.tee.x, hole.tee.z); }
      const a = performance.now() / 9000; game.camera.position.set(Math.sin(a) * 18, 11, Math.cos(a) * 18); game.camera.lookAt(0, 0, 0);
      course.update(dt, performance.now() / 1000, ball); placeBall(); return;
    }
    if (!ball) return;
    placeBall();
    // club and aim dots only while aiming
    const aiming = !ball.moving && !ball.sunk && wait <= 0 && game.mode === 'playing';
    dots.visible = aiming;
    if (aiming) {
      const fx = Math.sin(aim), fz = -Math.cos(aim);
      const len = 1.2 + power * 6;
      dots.children.forEach((d, i) => { const k = (i + 1) / dots.children.length * len; d.position.set(ball.x + fx * k, FLOOR + 0.08, ball.z + fz * k); d.scale.setScalar(1 - i / dots.children.length * 0.6); });
    }
    if (view) {
      tmp.set(0, Math.max(hole.size.w, hole.size.h) * 1.15 + 6, hole.size.h * 0.35);
      game.camera.position.lerp(tmp, 1 - Math.exp(-4 * dt)); game.camera.lookAt(0, 0, 0);
    } else {
      if (!ball.moving) cam.yaw = dampAngle(cam.yaw, -aim, 8, dt);
      cam.pitch = damp(cam.pitch, ball.moving ? 0.55 : 0.32, 3, dt);
      cam.update(dt, tmp.set(ball.x, FLOOR, ball.z));
    }
    hud.update({ hole: idx, holes: round.length, par: hole.par, strokes, toPar: toPar(), charging, power });
  };
  function placeBall() {
    const [h] = ground(hole, ball.x, ball.z);
    ballObj.position.set(ball.x, FLOOR + h + BALL_R - (ball.sunk ? BALL_R * 2.2 : 0), ball.z);
    const sp = Math.hypot(ball.vx, ball.vz); if (sp > 0.01) ballObj.rotateOnWorldAxis(tmp.set(-ball.vz / sp, 0, ball.vx / sp), sp / 60 / BALL_R);
  }
  game.state = () => ({ mode: game.mode, score: game.score, hole: idx + 1, holes: round.length, par: hole ? hole.par : 0, strokes, toPar: toPar(), moving: !!(ball && ball.moving),
    sunk: !!(ball && ball.sunk), x: ball ? +ball.x.toFixed(2) : 0, z: ball ? +ball.z.toFixed(2) : 0, aim: +aim.toFixed(3), power: +power.toFixed(2) });
  // test hook: putt(angle, power) from the console or a bot
  window.__minigolf = { putt: (a, p) => { if (ball && !ball.moving && !ball.sunk) { aim = a; lastRest = { x: ball.x, z: ball.z }; putt(ball, a, p); strokes++; } }, hole: () => hole, ball: () => ball };
}
main().catch((e) => { console.error('[minigolf] failed to start', e); const d = document.createElement('pre'); d.style.cssText = 'color:#f66;padding:16px;font:12px monospace'; d.textContent = 'failed to start: ' + (e && e.stack || e); document.body.append(d); });
