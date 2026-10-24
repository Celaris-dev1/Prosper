// HOOP SHOT: wiring. Ball flight, rim and board, the contest and the bot (hoops/Hoops.js) and the arena (world/Arena.js)
// are units; this file owns the shooter (picking up from the rack, the held jump shot with its release meter, aim
// correction), moving between racks against the clock, the shot camera, ball spin and the net swish, crowd cheers,
// sounds, the HUD and scoreboard, and the attract mode where the bot shoots the contest behind the menu.
import * as THREE from 'three';
import { Game, defineKnobs } from '../runtime/index.js';
import { AddonHost, AddonRunner } from '../addons/host.js';
import { ADDONS } from '../addons/index.js';
import { COURT, RACKS, release, Contest, botRelease } from '../hoops/Hoops.js';
import { Arena, buildBall } from '../world/Arena.js';

async function main() {
  const CFG = await fetch('asset_manifest/config.json').then((r) => r.json()).catch(() => ({}));
  const K = defineKnobs({ id: 'basketball3d', title: 'HOOP SHOT', time: 60, target: 16, greenWindow: 0.05, aimJitter: 0.03, shooter: 'character-male-b', wood: '#c8955a', paint: '#1f4fa8', team: '#e8342a', accent: '#ff7a28', accent2: '#2a5ae8', ...CFG },
    { time: { min: 20, max: 180, int: true }, target: { min: 1, max: 30, int: true }, greenWindow: { min: 0.02, max: 0.15 }, aimJitter: { min: 0, max: 0.08 }, shooter: { choices: ['character-male-b', 'character-female-a'] } });
  const APEX = 0.42;

  const game = new Game({
    title: K.title, subtitle: `Three-point contest: five racks, five balls each, the last one a money ball worth two. ${K.time} seconds. Score ${K.target} to win.`,
    help: [['HOLD SPACE', 'jump, release at the top'], ['A / D', 'correct your aim'], ['ESC', 'pause']],
    theme: { accent: K.accent, accent2: K.accent2, bg: '#0e1016' }, bestKey: 'basketball3d', bloom: 0.35,
  });
  const I = game.input;
  I.bindings.shoot = ['Space', 'KeyW', 'Mouse0', 'Pad0'];
  I.setTouchButtons([{ label: 'SHOOT', action: 'shoot' }], { stick: true });

  const AU = 'asset_manifest/audio/', sounds = { bounce: 'impactSoft_heavy_000', bounce2: 'impactSoft_heavy_003', rim: 'impactMetal_medium_000', rim2: 'impactMetal_medium_002', board: 'impactPlate_light_001', swish: 'cloth4', grab: 'cloth1', buzzer: 'bong_001', money: 'confirmation_002', perfect: 'maximize_006', tick: 'tick_004', miss: 'error_007', streak: 'jingles_SAX02', win: 'jingles_HIT02', lose: 'jingles_NES14' };
  for (const k of Object.keys(sounds)) sounds[k] = AU + sounds[k] + '.ogg';
  const models = {}; for (const n of ['character-male-b', 'character-female-a']) models[n] = 'asset_manifest/assets3d/chars/' + n + '.glb';
  await game.boot({ models, sounds });
  game.applyLook('night', { fog: 0, exposure: 1.15, sun: [0xfff4e0, 2.4, [0.2, 1, 0.4]], hemi: 1.1, sky: 0xb8c0d8, ground: 0x2a2018 });
  game.scene.traverse((o) => { if (o.name === 'sky_dome') o.visible = false; });
  game.scene.background = new THREE.Color(0x0c0d10);
  game.camera.near = 0.05; game.camera.updateProjectionMatrix();

  const arena = new Arena(game, { wood: K.wood, paint: K.paint, team: K.team });
  const spot = new THREE.SpotLight(0xfff4e0, 60, 30, 0.6, 0.5); spot.position.set(0, 11, 2); spot.target.position.set(0, 0, 1); spot.castShadow = true; game.scene.add(spot, spot.target);
  const hero = game.assets.model(K.shooter, { height: 1.85 }); hero.userData.body = true; game.scene.add(hero);
  const anim = game.assets.animator(hero); anim.play('idle');
  const ball = buildBall(false), money = buildBall(true); game.scene.add(ball, money); money.visible = false;
  const aimArrow = new THREE.Mesh(new THREE.ConeGeometry(0.12, 0.5, 3), new THREE.MeshBasicMaterial({ color: K.accent, transparent: true, opacity: 0.7 })); aimArrow.rotation.x = -Math.PI / 2; game.scene.add(aimArrow);

  // release meter
  const meter = document.createElement('div'); meter.style.cssText = 'position:fixed;right:22%;top:30%;width:16px;height:180px;border-radius:8px;background:#0008;border:2px solid #fff4;overflow:hidden;pointer-events:none;z-index:5';
  const zone = document.createElement('div'), fill = document.createElement('div');
  zone.style.cssText = `position:absolute;left:0;right:0;background:#3ae07a;opacity:.85`; fill.style.cssText = 'position:absolute;left:2px;right:2px;bottom:0;background:#fff;border-radius:5px';
  meter.append(zone, fill); document.body.append(meter);
  const meterMax = APEX * 2; zone.style.bottom = `${(APEX - K.greenWindow) / meterMax * 100}%`; zone.style.height = `${K.greenWindow * 2 / meterMax * 100}%`;

  let c = null, demo = true, phase = 'walk', phaseT = 0, shot = null, aimOff = 0, aimAdj = 0, holdT = 0, ev = 0, pos = new THREE.Vector3(), rng = Math.random, lastFeedback = '', clockOn = false, botTiming = 0;
  const rackPos = (i) => { const r = RACKS[i % RACKS.length]; return new THREE.Vector3(r.x, 0, r.z); };
  function newContest(isDemo) { demo = isDemo; c = new Contest({ time: isDemo ? 999 : K.time }); phase = 'walk'; phaseT = 0; shot = null; clockOn = false; arena.resetRacks(); pos.copy(rackPos(0)); ball.visible = false; money.visible = false; }
  newContest(true);

  const hud = { score: game.ui.chip('tl', 'SCORE', '0'), clock: game.ui.chip('tr', 'TIME', String(K.time)), rack: game.ui.chip('tc', 'RACK', '1 / 5'), last: game.ui.chip('bottom', 'SHOT', '—') };
  const host = new AddonHost({}), addons = new AddonRunner(host);
  host.provide(game.addonCaps()); host.provide({ contest: () => c, addScore: (n) => { game.score += n; } }); addons.installAll(ADDONS); window.__prosperAddonTest = () => addons.selfTestAll();
  game.hooks.start.push(() => host.emit('start')); game.hooks.over.push((won) => host.emit(won ? 'won' : 'lost'));
  game.hooks.update.push((dt) => addons.update(dt)); game.hooks.state.push(() => ({ addons: addons.report() }));
  game.onStart = () => { newContest(false); game.score = 0; game.audio.play('buzzer', { volume: 0.6 }); game.ui.banner('RACK 1', 900); };

  const cur = () => (c.money ? money : ball);
  function shoot(timing) {
    const spotR = RACKS[c.rack % RACKS.length];
    shot = demo || (c && phase === 'botrise') ? botRelease(spotR, { skill: 0.85, r: rng }) : release(spotR, { power: 1, timing, aim: aimOff + aimAdj });
    phase = 'flight'; phaseT = 0; ev = 0; anim.play('idle');
    const t = Math.abs(timing); lastFeedback = t <= K.greenWindow ? 'PERFECT RELEASE' : timing < 0 ? (t < 0.12 ? 'slightly early' : 'EARLY') : (t < 0.12 ? 'slightly late' : 'LATE');
    if (!demo && t <= K.greenWindow) game.audio.play('perfect', { volume: 0.35 });
  }
  function shotEvents() {
    for (; ev < shot.events.length; ev++) {
      const [k, a] = shot.events[ev], vol = demo ? 0.15 : 1;
      if (k === 'rim') game.audio.play(Math.random() < 0.5 ? 'rim' : 'rim2', { volume: Math.min(1, a / 5) * vol });
      else if (k === 'board') game.audio.play('board', { volume: Math.min(1, a / 5) * vol });
      else if (k === 'net') { game.audio.play('swish', { volume: 0.8 * vol }); arena.swish = 1; }
      else if (k === 'floor') game.audio.play(Math.random() < 0.5 ? 'bounce' : 'bounce2', { volume: Math.min(1, a / 5) * vol * 0.8 });
    }
  }
  function settle() {
    const wasMoney = c.money, pts = c.shot(shot.made, shot.swish);
    if (!demo) {
      game.score = c.score;
      if (shot.made) { arena.cheer = wasMoney ? 1 : 0.6; if (wasMoney) game.audio.play('money', { volume: 0.6 }); game.ui.toast(`${shot.swish ? 'SWISH' : 'GOOD'}${wasMoney ? ' · MONEY BALL +2' : ' +1'}`, 900); if (c.streak === 5) { game.audio.play('streak', { volume: 0.5 }); game.ui.banner('ON FIRE · 5 IN A ROW', 1100); } }
      else game.ui.toast(`MISS · ${lastFeedback}`, 900);
      hud.last.set(lastFeedback);
    }
    if (c.over) return finish();
    if (c.ball === 0) { phase = 'walk'; phaseT = 0; if (!demo) game.ui.banner(`RACK ${c.rack + 1}${c.rack === 4 ? ' · LAST RACK' : ''}`, 900); }
    else { phase = 'pickup'; phaseT = 0; }
  }
  function finish() {
    phase = 'done'; ball.visible = money.visible = false;
    if (demo) { newContest(true); return; }
    game.audio.play('buzzer');
    c.score >= K.target ? game.win(`${c.score} points · ${c.made}/${c.shots} made`, c.score) : game.lose(`${c.score} of ${K.target} · ${c.made}/${c.shots} made`, c.score);
  }

  function tick(dt, live) {
    if (!c || phase === 'done') return;
    if (clockOn && !demo && game.mode === 'playing') { const before = Math.ceil(c.left); c.tick(dt); if (c.left <= 5 && Math.ceil(c.left) !== before) game.audio.play('tick', { volume: 0.5 }); if (c.over && phase !== 'flight') return finish(); }
    phaseT += dt;
    const bot = demo || game.mode !== 'playing';
    if (phase === 'walk') {
      const target = rackPos(c.rack); pos.lerp(target, Math.min(1, dt * 4)); anim.play('walk');
      if (pos.distanceTo(target) < 0.08 || phaseT > 1.0) { pos.copy(target); phase = 'pickup'; phaseT = 0; }
    } else if (phase === 'pickup') {
      anim.play('pick-up');
      if (phaseT > (bot ? 0.45 : 0.35)) { arena.showBall(c.rack % 5, c.ball, false); game.audio.play('grab', { volume: bot ? 0.1 : 0.4 }); phase = 'ready'; phaseT = 0; aimOff = (rng() - 0.5) * 2 * K.aimJitter; aimAdj = 0; holdT = 0; botTiming = (rng() - 0.5) * 0.1; clockOn = true; anim.play('holding-both'); }
    } else if (phase === 'ready') {
      if (bot) { if (phaseT > 0.35) { phase = 'botrise'; phaseT = 0; } return; }
      aimAdj += I.axis('move').x * dt * 0.06;
      if (I.down('shoot') && (live && I.pressed('shoot') || phaseT > 0.15)) { phase = 'rise'; phaseT = 0; holdT = 0; anim.play('jump'); }
    } else if (phase === 'rise') {
      holdT += dt; aimAdj += I.axis('move').x * dt * 0.06;
      if (!I.down('shoot') || holdT >= meterMax) shoot(holdT - APEX);
    } else if (phase === 'botrise') { anim.play('jump'); if (phaseT >= APEX + botTiming) shoot(0); }
    else if (phase === 'flight') { shot.step(dt); shotEvents(); if (shot.done) settle(); }
  }

  let fresh = true; const camPos = new THREE.Vector3(), look = new THREE.Vector3(), rimP = new THREE.Vector3(0, COURT.rimH, COURT.hoopZ), tmp = new THREE.Vector3();
  game.onUpdate = (dt) => { tick(dt, fresh); fresh = false; };
  game.onRender = (dt) => {
    fresh = true;
    if (game.mode === 'menu' || game.mode === 'loading' || (game.mode === 'over' && demo)) tick(Math.min(dt, 1 / 30), false);
    arena.update(dt);
    // shooter: faces the hoop, jumps on the rise
    const jt = phase === 'rise' ? holdT : phase === 'botrise' ? phaseT : phase === 'flight' ? APEX * 2 * Math.min(1, 0.5 + phaseT / (APEX * 2)) : 0;
    const jumpY = phase === 'rise' || phase === 'botrise' || (phase === 'flight' && phaseT < APEX) ? Math.max(0, Math.sin(Math.PI * Math.min(1, jt / (APEX * 2)))) * 0.55 : 0;
    hero.position.set(pos.x, jumpY, pos.z); const face = Math.atan2(-pos.x, COURT.hoopZ - pos.z); hero.rotation.y = face;
    // the ball: on the rack, in the hands, or in flight with backspin
    const b = cur(), other = b === ball ? money : ball; other.visible = false;
    if (phase === 'flight' && shot) { b.visible = true; b.position.set(shot.p.x, shot.p.y, shot.p.z); b.rotation.x -= dt * 12; }
    else if (phase === 'ready' || phase === 'rise' || phase === 'botrise') { b.visible = true; tmp.set(Math.sin(face), 0, Math.cos(face)); b.position.set(pos.x + tmp.x * 0.25, jumpY + (phase === 'ready' ? 1.15 : 1.15 + Math.min(1, jt / APEX) * 0.85), pos.z + tmp.z * 0.25); }
    else b.visible = false;
    // aim arrow on the floor in front of the shooter, showing the line after correction
    const aiming = (phase === 'ready' || phase === 'rise') && !demo && game.mode === 'playing', yaw = Math.atan2(-pos.x, COURT.hoopZ - pos.z) + (aimOff + aimAdj) * 6;
    aimArrow.visible = aiming; aimArrow.position.set(pos.x + Math.sin(yaw) * 1.0, 0.03, pos.z + Math.cos(yaw) * 1.0); aimArrow.rotation.set(-Math.PI / 2, 0, -yaw + Math.PI);
    aimArrow.material.color.set(Math.abs(aimOff + aimAdj) < 0.006 ? 0x3ae07a : K.accent);
    // camera: behind the shooter on the line to the hoop, easing toward the ball in flight
    const away = tmp.set(pos.x, 0, pos.z - COURT.hoopZ).normalize(); away.z += 0.8; away.normalize();   // back toward open court, so corner shots keep the camera out of the stands
    camPos.set(pos.x + away.x * 4.4 + away.z * 1.7, 3.2, pos.z + away.z * 4.4 - away.x * 1.7); camPos.x = Math.max(-11, Math.min(11, camPos.x));
    look.copy(rimP).lerp(new THREE.Vector3(pos.x, 1.6, pos.z), 0.25);
    if (phase === 'flight' && shot) look.lerp(new THREE.Vector3(shot.p.x, shot.p.y, shot.p.z), 0.35);
    game.camera.position.lerp(camPos, Math.min(1, dt * 3)); game.camera._lk = (game.camera._lk || look.clone()).lerp(look, Math.min(1, dt * 4)); game.camera.lookAt(game.camera._lk);
    game.camera.fov = innerWidth / innerHeight < 0.8 ? 72 : 55; game.camera.updateProjectionMatrix();
    // meter and HUD
    meter.hidden = !(phase === 'rise' && !demo && game.mode === 'playing'); fill.style.height = `${Math.min(1, holdT / meterMax) * 100}%`;
    fill.style.background = Math.abs(holdT - APEX) <= K.greenWindow ? '#3ae07a' : '#fff';
    arena.setBoard(String(c.score), demo ? '' : c.left.toFixed(1));
    if (game.mode === 'playing' && !demo) { hud.score.set(String(c.score)); hud.clock.set(c.left.toFixed(1)); hud.rack.set(`${Math.min(5, c.rack + 1)} / 5 · ball ${c.ball + 1}${c.money ? ' · MONEY' : ''}`); }
  };
  game.state = () => ({ mode: game.mode, score: c.score, phase, rack: c.rack, ball: c.ball, made: c.made, shots: c.shots, left: +c.left.toFixed(1), demo, aim: +(aimOff + aimAdj).toFixed(3) });
  window.__hoops = { contest: () => c, phase: () => phase, auto: () => { if (phase === 'ready') { aimAdj = -aimOff; shoot(0); } return phase; } };
}
main().catch((e) => { console.error('[hoops] failed to start', e); const d = document.createElement('pre'); d.style.cssText = 'color:#f66;padding:16px;font:12px monospace'; d.textContent = 'failed to start: ' + (e && e.stack || e); document.body.append(d); });
