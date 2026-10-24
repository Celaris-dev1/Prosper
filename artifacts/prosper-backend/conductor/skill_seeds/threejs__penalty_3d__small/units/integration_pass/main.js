// SPOT KICK: wiring. Ball flight, the frame, the keeper's reach, bots and the shootout rules (penalty/Penalty.js) and
// the stadium (world/Stadium.js) are units; this file owns the two roles the player swaps between every kick: the
// kicker (aim on the goal, bend, the held power meter with its over-hit zone, the run-up) and the keeper (read the
// run-up, commit a dive with the direction keys, a reflex slow-motion as the ball is struck), the bot on the other
// side, the cameras for each role, the net billow, the crowd bed and the whistle, the shootout HUD, and the attract
// mode where two bot teams take penalties behind the menu.
import * as THREE from 'three';
import { Game, defineKnobs } from '../runtime/index.js';
import { AddonHost, AddonRunner } from '../addons/host.js';
import { ADDONS } from '../addons/index.js';
import { PITCH, Kick, Keeper, strike, botKeep, botAim, Shootout } from '../penalty/Penalty.js';
import { Stadium, buildBall } from '../world/Stadium.js';

async function main() {
  const CFG = await fetch('asset_manifest/config.json').then((r) => r.json()).catch(() => ({}));
  const K = defineKnobs({ id: 'penalty3d', title: 'SPOT KICK', kicks: 5, kickSkill: 0.85, keeperSkill: 0.7, rivalKick: 0.7, reflex: 0.45, aimLine: true, team: 'YOU', rival: 'RIVALS', home: '#e8342a', away: '#2a5ae8', grass: '#2f8a3a', kicker: 'character-male-b', accent: '#ffd23a', accent2: '#e8342a', ...CFG },
    { kicks: { min: 1, max: 10, int: true }, kickSkill: { min: 0, max: 1 }, keeperSkill: { min: 0, max: 1 }, rivalKick: { min: 0, max: 1 }, reflex: { min: 0.2, max: 1 }, kicker: { choices: ['character-male-b', 'character-female-a'] } });

  const game = new Game({
    title: K.title, subtitle: `Penalty shootout: ${K.kicks} kicks each, then sudden death. Take your penalties, then go in goal and save theirs.`,
    help: [['W A S D', 'aim · dive as keeper'], ['HOLD SPACE', 'power, release to shoot'], ['Q / E', 'bend the shot'], ['SPACE', 'stay big as keeper'], ['ESC', 'pause']],
    theme: { accent: K.accent, accent2: K.accent2, bg: '#0b0f14' }, bestKey: 'penalty3d', bloom: 0.3,
  });
  const I = game.input;
  I.bindings.shoot = ['Space', 'Mouse0', 'Pad0'];
  I.bindings.dive = ['KeyA', 'KeyD', 'KeyW', 'KeyS', 'ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown'];
  I.bindings.bendL = ['KeyQ', 'Pad4']; I.bindings.bendR = ['KeyE', 'Pad5'];
  I.setTouchButtons([{ label: 'KICK / DIVE', action: 'shoot' }], { stick: true });

  const AU = 'asset_manifest/audio/', sounds = { kick: 'impactPunch_heavy_000', kick2: 'impactPunch_heavy_002', post: 'impactMetal_heavy_001', save: 'impactPunch_medium_001', net: 'cloth4', step0: 'footstep_grass_000', step1: 'footstep_grass_002', step2: 'footstep_grass_004', bounce: 'impactSoft_heavy_000', miss: 'error_007', goal: 'confirmation_002', tick: 'tick_004', win: 'jingles_HIT02', lose: 'jingles_NES14', sudden: 'jingles_SAX02' };
  for (const k of Object.keys(sounds)) sounds[k] = AU + sounds[k] + '.ogg';
  const CHARS = ['character-male-b', 'character-male-e', 'character-female-a', 'character-female-c'];
  const models = {}; for (const n of CHARS) models[n] = 'asset_manifest/assets3d/chars/' + n + '.glb';
  await game.boot({ models, sounds });
  game.applyLook('night', { fog: [0x0b0f14, 0.006], exposure: 1.05, sun: [0xfff6e4, 2.6, [0.35, 1, 0.55]], hemi: 0.9, sky: 0x1a2440, ground: 0x18301c });
  game.camera.near = 0.05; game.camera.far = 400; game.camera.updateProjectionMatrix();

  const stadium = new Stadium(game, { grass: K.grass, home: K.home, away: K.away });
  for (const [x, z] of [[-14, -16], [14, -16]]) { const s = new THREE.SpotLight(0xfff4e0, 900, 70, 0.5, 0.6); s.position.set(x, 30, z + 20); s.target.position.set(0, 0, PITCH.goalZ + 3); s.castShadow = x < 0; if (s.castShadow) s.shadow.mapSize.set(1024, 1024); game.scene.add(s, s.target); }

  { const fillL = new THREE.DirectionalLight(0xdfe6ff, 1.3); fillL.position.set(-10, 25, -45); game.scene.add(fillL); }   // floodlights from the goal end light the far stand and the keeper's back
  // people: our kicker and theirs, our keeper and theirs (only the two on the pitch for this kick are shown)
  const mk = (name, h = 1.82) => { const m = game.assets.model(name, { height: h }); game.scene.add(m); return { m, a: game.assets.animator(m) }; };
  const ourKicker = mk(K.kicker), theirKicker = mk('character-male-e');
  const kpHold = [new THREE.Group(), new THREE.Group()], ourKeeper = mk('character-female-c', 1.86), theirKeeper = mk(K.kicker === 'character-female-a' ? 'character-male-b' : 'character-female-a', 1.86);
  for (const [g, p] of [[kpHold[0], ourKeeper], [kpHold[1], theirKeeper]]) { game.scene.remove(p.m); g.add(p.m); p.m.position.y = -1.0; game.scene.add(g); }
  const ball = buildBall(); game.scene.add(ball);
  const ret = new THREE.Group(); ret.userData.body = true; game.scene.add(ret);
  { const m = new THREE.MeshBasicMaterial({ color: K.accent, transparent: true, opacity: 0.9, depthTest: false }); const ring = new THREE.Mesh(new THREE.RingGeometry(0.22, 0.28, 32), m); const dot = new THREE.Mesh(new THREE.CircleGeometry(0.05, 16), m); ret.add(ring, dot); ret.renderOrder = 10; ring.renderOrder = dot.renderOrder = 10; }
  const pathGeo = new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array(90 * 3), 3));
  const path = new THREE.Line(pathGeo, new THREE.LineDashedMaterial({ color: K.accent, dashSize: 0.25, gapSize: 0.18, transparent: true, opacity: 0.5 })); path.frustumCulled = false; game.scene.add(path);
  const diveMark = new THREE.Mesh(new THREE.RingGeometry(0.3, 0.38, 24), new THREE.MeshBasicMaterial({ color: 0x3ae07a, transparent: true, opacity: 0.8, depthTest: false })); diveMark.renderOrder = 10; game.scene.add(diveMark);

  // power meter
  const meter = document.createElement('div'); meter.style.cssText = 'position:fixed;right:20%;top:28%;width:18px;height:190px;border-radius:9px;background:#0009;border:2px solid #fff4;overflow:hidden;pointer-events:none;z-index:5';
  const zoneG = document.createElement('div'), zoneR = document.createElement('div'), fill = document.createElement('div');
  zoneG.style.cssText = 'position:absolute;left:0;right:0;bottom:55%;height:30%;background:#3ae07a55'; zoneR.style.cssText = 'position:absolute;left:0;right:0;bottom:85%;height:15%;background:#ff4a3a77';
  fill.style.cssText = 'position:absolute;left:3px;right:3px;bottom:0;background:#fff;border-radius:6px'; meter.append(zoneG, zoneR, fill); document.body.append(meter); meter.hidden = true;
  // shootout dots
  const board = document.createElement('div'); board.style.cssText = 'position:fixed;left:50%;top:12px;transform:translateX(-50%);padding:8px 14px;border-radius:12px;background:#0b0f14cc;border:1px solid #ffffff22;font:700 13px system-ui,sans-serif;letter-spacing:.08em;color:#f6f6f6;pointer-events:none;z-index:5;display:grid;grid-template-columns:auto auto auto;gap:4px 10px;align-items:center';
  document.body.append(board); board.hidden = true;
  const dotsHTML = (arr, n) => { let s = ''; const len = Math.max(n, arr.length); for (let i = 0; i < len; i++) s += `<span style="display:inline-block;width:13px;height:13px;margin:0 2px;border-radius:50%;vertical-align:middle;${i < arr.length ? (arr[i] ? 'background:#3ae07a' : 'background:#ff4a3a') : 'border:2px solid #ffffff55;box-sizing:border-box'}"></span>`; return s; };
  const drawBoard = () => { if (!so) return; const g = so.goals; board.innerHTML = `<span style="color:${K.home}">${K.team}</span><span>${dotsHTML(so.kicks[0], K.kicks)}</span><b style="font-size:18px">${g[0]}</b><span style="color:${K.away}">${K.rival}</span><span>${dotsHTML(so.kicks[1], K.kicks)}</span><b style="font-size:18px">${g[1]}</b>`; stadium.setScreen(`${K.team} ${g[0]} - ${g[1]} ${K.rival}`, so.suddenDeath ? 'SUDDEN DEATH' : `KICK ${Math.min(so.kicks[0].length, so.kicks[1].length) + 1}`); };

  // crowd bed (band-passed noise that swells with the moment) and the referee's whistle, made in Web Audio
  let bed = null;
  function crowd(level) {
    const ctx = game.audio.ctx; if (!ctx || !game.audio.sfxBus) return;
    if (!bed) {
      const b = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate), d = b.getChannelData(0); let last = 0; for (let i = 0; i < d.length; i++) { last = last * 0.6 + (Math.random() * 2 - 1) * 0.4; d[i] = last; }
      const src = ctx.createBufferSource(); src.buffer = b; src.loop = true; const bp = ctx.createBiquadFilter(); bp.type = 'bandpass'; bp.frequency.value = 700; bp.Q.value = 0.6; const g = ctx.createGain(); g.gain.value = 0;
      src.connect(bp); bp.connect(g); g.connect(game.audio.sfxBus); src.start(); bed = { g, bp };
    }
    bed.g.gain.setTargetAtTime(level, ctx.currentTime, 0.25); bed.bp.frequency.setTargetAtTime(600 + level * 900, ctx.currentTime, 0.3);
  }
  function whistle(len = 0.35, vol = 0.18) {
    const ctx = game.audio.ctx; if (!ctx || game.audio.settings.muted) return; const t = ctx.currentTime;
    const o = ctx.createOscillator(), l = ctx.createOscillator(), lg = ctx.createGain(), g = ctx.createGain(); o.frequency.value = 2900; l.frequency.value = 32; lg.gain.value = 160; l.connect(lg); lg.connect(o.frequency);
    g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(vol, t + 0.02); g.gain.setValueAtTime(vol, t + len - 0.05); g.gain.exponentialRampToValueAtTime(0.0001, t + len);
    o.connect(g); g.connect(game.audio.sfxBus); o.start(t); l.start(t); o.stop(t + len + 0.05); l.stop(t + len + 0.05);
  }

  let so = null, demo = true, phase = 'setup', phaseT = 0, kick = null, keeper = new Keeper(), st = null, aim = { x: 2.2, y: 0.6 }, curl = 0, power = 0, holding = false, ev = 0, committed = false, pend = -1, rng = Math.random, slow = 1, lastResult = '';
  const RUN0 = new THREE.Vector3(-1.3, 0, 1.7), RUN1 = new THREE.Vector3(-0.32, 0, 0.32), kpos = new THREE.Vector3();
  const playerKicks = () => !demo && so.turn === 0, playerKeeps = () => !demo && so.turn === 1;
  function newShootout(isDemo) { demo = isDemo; so = new Shootout(K.kicks); board.hidden = isDemo; nextKick(); }
  function nextKick() {
    phase = 'setup'; phaseT = 0; kick = null; st = null; keeper = new Keeper(); committed = false; pend = -1; power = 0; holding = false; ev = 0; slow = 1; curl = 0;
    if (!playerKicks()) aim = { x: 0, y: 1 }; else aim = { x: Math.max(-3.3, Math.min(3.3, aim.x)), y: Math.max(0.3, Math.min(2.2, aim.y)) };
    kpos.copy(RUN0); ball.position.set(0, PITCH.ballR, 0); ball.rotation.set(0, 0, 0);
    drawBoard();
    if (!demo) { const n = Math.min(so.kicks[0].length, so.kicks[1].length) + 1; game.ui.banner(playerKicks() ? `YOU KICK · ${so.suddenDeath ? 'SUDDEN DEATH' : 'KICK ' + n}` : `YOU KEEP · ${so.suddenDeath ? 'SUDDEN DEATH' : 'SAVE ' + n}`, 1000); game.ui.toast(playerKicks() ? 'W A S D aim · Q / E bend · hold SPACE for power' : 'Dive with A / D (add W high or S low) · SPACE stay big', 2200); }
  }
  function takeKick() {
    const isP = playerKicks();
    const a = isP ? { x: aim.x, y: aim.y, power, curl } : botAim({ skill: demo ? 0.75 : K.rivalKick, r: rng });
    st = strike(a, rng, isP ? K.kickSkill : demo ? 0.75 : K.rivalKick); kick = new Kick(st);
    if (!playerKeeps()) botKeep(keeper, st, { skill: demo ? 0.7 : K.keeperSkill, r: rng });
    phase = 'flight'; phaseT = 0; ev = 0;
    game.audio.play(power > 0.85 ? 'kick2' : 'kick', { volume: demo ? 0.25 : 0.9 });
    (so.turn === 0 ? ourKicker : theirKicker).a.play('walk');
  }
  function commitDive(ax, ay) {   // ax, ay as the player sees them from behind the goal: screen left is world +x
    committed = true; const tx = -ax * 2.9, ty = ay > 0.3 ? 2.05 : ay < -0.3 ? 0.35 : ax ? 0.8 : 1.25;
    keeper.dive(tx, ty, 0); diveMark.position.set(tx, ty, PITCH.goalZ + 0.2); diveMark.visible = true;
  }
  function result() {
    const r = kick.result, scored = r === 'goal', turn = so.turn; so.add(scored); lastResult = r; phase = 'result'; phaseT = 0; slow = 1;
    const ours = turn === 0, good = ours === scored;
    if (!demo) {
      game.score = so.goals[0];
      game.ui.banner(scored ? (ours ? 'GOAL!' : 'THEY SCORE') : r === 'saved' ? (ours ? 'SAVED' : 'GREAT SAVE!') : (ours ? 'MISSED' : 'THEY MISS!'), 1300);
      if (good) game.audio.play('goal', { volume: 0.5 }); else if (!scored && ours) game.audio.play('miss', { volume: 0.5 });
    }
    if (scored) stadium.cheer = ours ? 1 : 0.6; else stadium.groan = 1, stadium.cheer = !ours ? 0.8 : 0.2;
    const kickerP = turn === 0 ? ourKicker : theirKicker, keeperP = turn === 0 ? theirKeeper : ourKeeper;
    kickerP.a.play(scored ? 'emote-yes' : 'emote-no'); if (r === 'saved') keeperP.a.play('emote-yes');
    drawBoard();
  }
  function finish() {
    phase = 'done';
    if (demo) { newShootout(true); return; }
    whistle(0.9, 0.2); board.hidden = false; const [a, b] = so.goals;
    so.winner === 0 ? game.win(`Won the shootout ${a} - ${b}`, a) : game.lose(`Lost the shootout ${a} - ${b}`, a);
  }

  const host = new AddonHost({}), addons = new AddonRunner(host);
  host.provide(game.addonCaps()); host.provide({ shootout: () => so, addScore: (n) => { game.score += n; } }); addons.installAll(ADDONS); window.__prosperAddonTest = () => addons.selfTestAll();
  game.hooks.start.push(() => host.emit('start')); game.hooks.over.push((won) => host.emit(won ? 'won' : 'lost'));
  game.hooks.update.push((dt) => addons.update(dt)); game.hooks.state.push(() => ({ addons: addons.report() }));
  game.onStart = () => { newShootout(false); game.score = 0; whistle(); };
  const hud = { role: game.ui.chip('tl', 'ROLE', '—'), info: game.ui.chip('tr', 'BEND', '0') };

  function tick(dt, live) {
    if (!so || phase === 'done') return;
    phaseT += dt; const kp = so.turn === 0 ? ourKicker : theirKicker;
    // keeper sways on the line until he commits
    if (!keeper.target && phase !== 'result') keeper.x = Math.sin(game.t * 1.8 + so.kicks[0].length) * 0.25;
    if (playerKicks() && (phase === 'setup' || phase === 'aim')) {
      const m = I.axis('move'); aim.x = Math.max(-4.2, Math.min(4.2, aim.x + m.x * dt * 2.6)); aim.y = Math.max(0.15, Math.min(3.0, aim.y + m.y * dt * 1.8));
      curl = Math.max(-1, Math.min(1, curl + ((I.down('bendR') ? 1 : 0) - (I.down('bendL') ? 1 : 0)) * dt * 1.6));
    }
    if (phase === 'setup') {
      kp.a.play('idle');
      if (phaseT > (demo ? 0.9 : 0.8)) { phase = playerKicks() ? 'aim' : 'wait'; phaseT = 0; if (!playerKicks()) whistle(0.3, demo ? 0.05 : 0.16); }
    } else if (phase === 'aim') {
      if (I.down('shoot') && (holding || (live && I.pressed('shoot')) || phaseT > 0.2)) { if (!holding) whistle(0.25, 0.12); holding = true; power = Math.min(1, power + dt / 0.95); }
      else if (holding) { phase = 'runup'; phaseT = 0; }
    } else if (phase === 'wait') { if (phaseT > (demo ? 0.5 : 0.7)) { phase = 'runup'; phaseT = 0; } }
    else if (phase === 'runup') {
      const T = 0.8, u = Math.min(1, phaseT / T); kpos.lerpVectors(RUN0, RUN1, u); kp.a.play('sprint');
      if (Math.floor(phaseT / 0.2) !== Math.floor((phaseT - dt) / 0.2)) game.audio.play('step' + Math.floor(Math.random() * 3), { volume: demo ? 0.08 : 0.3 });
      if (u >= 1) takeKick();
    } else if (phase === 'flight') {
      slow = playerKeeps() && !committed && kick.t < kick.T + 0.1 ? K.reflex : 1; const h = dt * slow;
      kick.step(h, keeper); keeper.step(h);
      for (; ev < kick.events.length; ev++) {
        const [e] = kick.events[ev], vol = demo ? 0.2 : 1;
        if (e === 'post' || e === 'bar') { game.audio.play('post', { volume: vol }); stadium.groan = 0.6; }
        else if (e === 'save') game.audio.play('save', { volume: vol });
        else if (e === 'goal') { game.audio.play('net', { volume: 0.8 * vol }); stadium.hitNet(kick.p.x, kick.p.y, 1); }
      }
      if (kick.result === 'goal' && kick.p.z < PITCH.goalZ - PITCH.netDepth * 0.7 && stadium.bulge.amp < 0.3) stadium.hitNet(kick.p.x, kick.p.y, 0.7);
      if (kick.done) result();
    } else if (phase === 'result') { if (phaseT > (demo ? 1.4 : 1.9)) { if (so.winner !== null) finish(); else nextKick(); } }
    // the player's dive: any direction key (or the button with the stick) commits, after a short window to combine keys
    if (playerKeeps() && !committed && (phase === 'wait' || phase === 'runup' || phase === 'flight')) {
      if (pend < 0 && live && (I.pressed('dive') || I.pressed('shoot'))) pend = 0.07;
      if (pend >= 0) { pend -= dt; if (pend < 0) { const m = I.axis('move'); commitDive(Math.abs(m.x) > 0.3 ? Math.sign(m.x) : 0, m.y); } }
    }
  }

  let fresh = true; const camPos = new THREE.Vector3(), look = new THREE.Vector3(), tmp = new THREE.Vector3();
  game.onUpdate = (dt) => { tick(dt, fresh); fresh = false; };
  game.onRender = (dt) => {
    fresh = true;
    if (game.mode === 'menu' || game.mode === 'loading' || (game.mode === 'over' && demo)) tick(Math.min(dt, 1 / 30), false);
    stadium.update(dt);
    if (!so) return;
    const kickTurn = phase === 'result' ? (so.kicks[0].length > so.kicks[1].length ? 0 : 1) : so.turn;
    // kicker and keeper on show
    const kp = kickTurn === 0 ? ourKicker : theirKicker, other = kickTurn === 0 ? theirKicker : ourKicker;
    kp.m.visible = true; other.m.visible = false; kp.m.position.copy(kpos);
    kp.m.rotation.y = phase === 'flight' || phase === 'result' ? Math.PI : Math.atan2(RUN1.x - RUN0.x, RUN1.z - RUN0.z);   // along the run-up, then square to goal
    const kH = kickTurn === 0 ? kpHold[1] : kpHold[0], kHo = kickTurn === 0 ? kpHold[0] : kpHold[1], kpr = kickTurn === 0 ? theirKeeper : ourKeeper;
    kH.visible = true; kHo.visible = false;
    kH.position.set(keeper.x, Math.max(1.0, keeper.y), PITCH.goalZ + 0.35);
    const lean = keeper.target ? Math.min(1, Math.hypot(keeper.x - 0, keeper.y - 1) / 1.8) : 0, side = Math.sign(keeper.x) || 0;
    kH.rotation.set(0, 0, -side * lean * 1.35 * Math.min(1, Math.abs(keeper.x) / 1.2));
    if (keeper.target && phase === 'flight') kpr.a.play('jump', { loop: false }); else if (phase !== 'result') kpr.a.play(phase === 'runup' || phase === 'wait' ? 'crouch' : 'idle');
    // ball
    if (kick && (phase === 'flight' || phase === 'result')) { ball.position.set(kick.p.x, kick.p.y, kick.p.z); ball.rotation.x -= dt * 14 * slow; ball.rotation.y += dt * kick.curlA * slow * 0.4; }
    // aim aids
    const aiming = playerKicks() && (phase === 'setup' || phase === 'aim') && game.mode === 'playing';
    ret.visible = aiming; ret.position.set(aim.x, aim.y, PITCH.goalZ + 0.02);
    path.visible = aiming && K.aimLine;
    if (path.visible) { const g = new Kick({ ax: aim.x, ay: aim.y, speed: 16 + Math.max(power, 0.7) * 15, curl }), P = pathGeo.attributes.position; let n = 0; while (!g.result && n < 90) { g.step(1 / 90); P.setXYZ(n++, g.p.x, g.p.y, g.p.z); } for (let i = n; i < 90; i++) P.setXYZ(i, g.p.x, g.p.y, g.p.z); P.needsUpdate = true; path.computeLineDistances(); }
    diveMark.visible = playerKeeps() && committed && phase !== 'result';
    meter.hidden = !(playerKicks() && phase === 'aim' && holding && game.mode === 'playing'); fill.style.height = `${power * 100}%`; fill.style.background = power > 0.85 ? '#ff4a3a' : power > 0.55 ? '#3ae07a' : '#fff';
    // cameras: behind the spot when we kick, behind the goal when we keep, a broadcast angle in attract mode
    if (demo || game.mode !== 'playing') { const a = game.t * 0.08; camPos.set(Math.sin(a) * 9 + 6, 5.5, 6 + Math.cos(a) * 3); look.set(0, 1.0, PITCH.goalZ * 0.6); }
    else if (kickTurn === 0) { camPos.set(1.5, 2.3, 6.4); look.set(aim.x * 0.3, 1.0, PITCH.goalZ); if (kick && phase !== 'setup') look.lerp(tmp.set(kick.p.x, kick.p.y, kick.p.z), 0.35); }
    else { camPos.set(0, 4.3, PITCH.goalZ - 5.6); look.set(0, 0.9, PITCH.goalZ + 4.5); if (kick) look.lerp(tmp.set(kick.p.x, kick.p.y, kick.p.z), 0.25); }
    stadium.netLines.material.opacity = !demo && game.mode === 'playing' && kickTurn === 1 ? 0.22 : 0.55;   // the net fades when we watch from behind it
    const cut = game.camera.position.distanceTo(camPos) > 9;
    if (cut) { game.camera.position.copy(camPos); game.camera._lk = look.clone(); } else { game.camera.position.lerp(camPos, Math.min(1, dt * 3)); game.camera._lk = (game.camera._lk || look.clone()).lerp(look, Math.min(1, dt * 4)); }
    game.camera.lookAt(game.camera._lk); game.camera.fov = innerWidth / innerHeight < 0.8 ? 74 : 52; game.camera.updateProjectionMatrix();
    crowd(demo || game.mode !== 'playing' ? 0.04 : 0.08 + stadium.cheer * 0.35 + (phase === 'runup' ? 0.06 : 0) + stadium.groan * 0.08);
    if (game.mode === 'playing' && !demo) { hud.role.set(kickTurn === 0 ? 'KICKER' : 'KEEPER'); hud.info.set(kickTurn === 0 ? `${curl > 0.05 ? '→' : curl < -0.05 ? '←' : '·'} ${Math.round(Math.abs(curl) * 100)}%` : committed ? 'DIVED' : 'READY'); }
  };
  game.state = () => ({ mode: game.mode, phase, turn: so && so.turn, goals: so && so.goals, kicks: so && so.kicks.map((k) => k.length), winner: so && so.winner, demo, aim: { ...aim }, curl: +curl.toFixed(2), power: +power.toFixed(2), last: lastResult });
  window.__pen = { so: () => so, phase: () => phase, keeper: () => keeper, skip: () => { if (phase !== 'flight') phaseT = 99; return phase; },
    kick: (x = 2.6, y = 0.5, p = 0.7, c = 0) => { if (playerKicks() && (phase === 'aim' || phase === 'setup')) { aim = { x, y }; power = p; curl = c; phase = 'runup'; phaseT = 0; } return phase; },
    dive: (ax = 1, ay = 0) => { if (playerKeeps() && !committed && (phase === 'wait' || phase === 'runup' || phase === 'flight')) commitDive(ax, ay); return phase; } };
}
main().catch((e) => { console.error('[penalty] failed to start', e); const d = document.createElement('pre'); d.style.cssText = 'color:#f66;padding:16px;font:12px monospace'; d.textContent = 'failed to start: ' + (e && e.stack || e); document.body.append(d); });
