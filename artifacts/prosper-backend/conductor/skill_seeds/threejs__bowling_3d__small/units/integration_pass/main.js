// STRIKE LANE: wiring. Lane physics, scoring and the bot (lane/Bowling.js) and the alley (world/Alley.js) are units;
// this file owns the throw (slide, spin, a swinging aim arrow, a power meter), turns against an optional rival, the
// score sheet (DOM and the overhead monitor), cameras that follow the ball down the lane, sounds, the pinsetter
// sweep, and the attract-mode bot bowling behind the menu.
import * as THREE from 'three';
import { Game, defineKnobs, damp } from '../runtime/index.js';
import { AddonHost, AddonRunner } from '../addons/host.js';
import { ADDONS } from '../addons/index.js';
import { LANE, rack, scoreFrames, nextBall, freshRack, Roll, botThrow } from '../lane/Bowling.js';
import { Alley } from '../world/Alley.js';

/** Sheet marks per frame: X, /, - and digits, from the rolls so far. */
function marks(rolls) {
  const out = []; let i = 0;
  for (let f = 0; f < 10 && i < rolls.length; f++) {
    if (f < 9) {
      if (rolls[i] === 10) { out.push(['', 'X']); i += 1; continue; }
      const a = rolls[i], b = rolls[i + 1]; out.push([a ? String(a) : '-', b === undefined ? '' : a + b === 10 ? '/' : b ? String(b) : '-']); i += 2;
    } else {
      const t = rolls.slice(i), m = [];
      t.forEach((v, k) => { const prev = t[k - 1]; m.push(v === 10 && (k === 0 || prev === 10 || (k === 2 && t[0] + t[1] === 10)) ? 'X' : k > 0 && prev !== 10 && !(k === 2 && t[0] + t[1] === 10) && prev + v === 10 ? '/' : v ? String(v) : '-'); });
      out.push(m); i = rolls.length;
    }
  }
  return out;
}

async function main() {
  const CFG = await fetch('asset_manifest/config.json').then((r) => r.json()).catch(() => ({}));
  const K = defineKnobs({ id: 'bowling3d', title: 'STRIKE LANE', rival: 'pro', frames: 10, aimSpeed: 1, powerSpeed: 1, ball: '#2d6bff', neon: '#ff3fa4', neon2: '#3fe0ff', look: 'neon', accent: '#ff3fa4', accent2: '#3fe0ff', ...CFG },
    { rival: { choices: ['off', 'rookie', 'pro', 'champion'] }, frames: { min: 1, max: 10, int: true }, aimSpeed: { min: 0.3, max: 3 }, powerSpeed: { min: 0.3, max: 3 }, look: { choices: ['neon', 'night', 'dusk'] } });
  const RIVAL = { rookie: { err: 0.14, name: 'ROOKIE' }, pro: { err: 0.05, name: 'PRO' }, champion: { err: 0.018, name: 'CHAMP' } }[K.rival];

  const game = new Game({
    title: K.title, subtitle: RIVAL ? `Ten frames against the ${RIVAL.name.toLowerCase()}. Hook it into the pocket.` : 'Ten frames. Hook it into the pocket.',
    help: [['A / D', 'slide left / right'], ['Q / E', 'spin (hook)'], ['SPACE / W / CLICK', 'lock aim, then power'], ['ESC', 'pause']],
    theme: { accent: K.accent, accent2: K.accent2, bg: '#0b0816' }, bestKey: 'bowling3d', bloom: 0.5,
  });
  const I = game.input;
  I.bindings.throw = ['Space', 'KeyW', 'ArrowUp', 'Mouse0', 'Pad0']; I.bindings.spinL = ['KeyQ', 'Pad4']; I.bindings.spinR = ['KeyE', 'Pad5'];
  I.setTouchButtons([{ label: 'SPIN◀', action: 'spinL' }, { label: 'THROW', action: 'throw' }, { label: '▶SPIN', action: 'spinR' }], { stick: true });

  const AU = 'asset_manifest/audio/', sounds = { pin1: 'impactWood_medium_000', pin2: 'impactWood_medium_001', pinBig: 'impactWood_heavy_000', plank: 'impactPlank_medium_000', release: 'impactSoft_heavy_000', gutter: 'impactPunch_medium_000', strike: 'jingles_HIT00', spare: 'jingles_HIT03', turkey: 'jingles_NES00', tick: 'click_001', lock: 'drop_001' };
  for (const k of Object.keys(sounds)) sounds[k] = AU + sounds[k] + '.ogg';
  await game.boot({ models: {}, sounds });
  game.applyLook(K.look, { fog: 0 });
  game.scene.traverse((o) => { if (o.name === 'sky_dome') o.visible = false; });
  game.camera.near = 0.03; game.camera.updateProjectionMatrix();

  const alley = new Alley(game, { ball: K.ball, neon: K.neon, neon2: K.neon2 });
  // the score sheet: one canvas painted for the DOM and copied onto the overhead monitor
  const sheet = document.createElement('canvas'); sheet.width = 1024; sheet.height = 200;
  sheet.style.cssText = 'position:fixed;left:50%;bottom:64px;transform:translateX(-50%);width:min(80vw,520px);border-radius:8px;box-shadow:0 6px 24px #0008;opacity:0.92;pointer-events:none;z-index:5;display:none';
  document.body.append(sheet);

  let bowlers = [], turn = 0, pins = rack(), roll = null, phase = 'setup', px = 0, spin = 0.5, aimT = 0, power = 0, powT = 0, phaseT = 0, demo = true, streak = 0, rng = Math.random, lastKnock = 0;
  const camPos = new THREE.Vector3(0, 0.9, -2.4), camLook = new THREE.Vector3(0, 0.1, 10);
  function newGame(isDemo) {
    demo = isDemo; turn = 0; pins = rack(); roll = null; phase = 'setup'; px = 0; spin = 0.5; streak = 0; phaseT = 0;
    bowlers = isDemo ? [{ name: 'BOT', rolls: [], bot: { err: 0.03 } }] : [{ name: 'YOU', rolls: [], bot: null }];
    if (!isDemo && RIVAL) bowlers.push({ name: RIVAL.name, rolls: [], bot: { err: RIVAL.err } });
    paint(); alley.setPins(pins);
  }
  const cur = () => bowlers[turn];
  const done = (b) => nextBall(b.rolls).over || nextBall(b.rolls).frame >= K.frames;

  function paint() {
    const g = sheet.getContext('2d'), W = sheet.width, H = sheet.height, rows = Math.max(1, bowlers.length), rh = H / Math.max(2, rows);
    g.fillStyle = '#0d0b18'; g.fillRect(0, 0, W, H);
    const nameW = 110, fw = (W - nameW - 120) / 10;
    bowlers.forEach((b, r) => {
      const y = r * rh, m = marks(b.rolls), sc = scoreFrames(b.rolls), active = r === turn && !demo;
      g.fillStyle = active ? '#ff3fa433' : '#ffffff08'; g.fillRect(0, y + 2, W, rh - 4);
      g.fillStyle = active ? K.accent : '#cfd3ff'; g.font = 'bold 30px system-ui, sans-serif'; g.textBaseline = 'middle'; g.textAlign = 'left'; g.fillText(b.name, 12, y + rh / 2);
      for (let f = 0; f < 10; f++) {
        const x = nameW + f * fw; g.strokeStyle = '#ffffff40'; g.lineWidth = 2; g.strokeRect(x, y + 6, fw, rh - 12);
        const mk = m[f] || [], boxes = f === 9 ? 3 : 2, bw = fw / (f === 9 ? 3 : 2.4);
        for (let k = 0; k < boxes; k++) { const bx = x + fw - (boxes - k) * bw; g.strokeRect(bx, y + 6, bw, rh * 0.42); const s = f === 9 ? mk[k] : mk[k]; if (s) { g.fillStyle = s === 'X' ? '#ffd23f' : s === '/' ? '#3fe0ff' : '#fff'; g.font = 'bold 26px system-ui'; g.textAlign = 'center'; g.fillText(s, bx + bw / 2, y + 6 + rh * 0.21); } }
        if (sc[f] !== undefined && sc[f] !== null) { g.fillStyle = '#fff'; g.font = 'bold 28px system-ui'; g.textAlign = 'center'; g.fillText(String(sc[f]), x + fw / 2, y + rh * 0.72); }
      }
      const tot = sc.filter((v) => v !== null).pop() || 0; g.fillStyle = K.accent2; g.font = 'bold 40px system-ui'; g.textAlign = 'center'; g.fillText(String(tot), W - 60, y + rh / 2);
    });
    alley.paintSheet((ctx, w, h) => ctx.drawImage(sheet, 0, 0, w, h));
  }
  const total = (b) => scoreFrames(b.rolls).filter((v) => v !== null).pop() || 0;

  const hud = { frame: game.ui.chip('tl', 'FRAME', '1'), spin: game.ui.chip('tr', 'SPIN', 'hook'), power: game.ui.bar('bottom', 'POWER') };
  const host = new AddonHost({}), addons = new AddonRunner(host);
  host.provide(game.addonCaps()); host.provide({ bowling: () => ({ bowlers, pins }), addScore: (n) => { game.score += n; } }); addons.installAll(ADDONS); window.__prosperAddonTest = () => addons.selfTestAll();
  game.hooks.start.push(() => host.emit('start')); game.hooks.over.push((won) => host.emit(won ? 'won' : 'lost'));
  game.hooks.update.push((dt) => addons.update(dt)); game.hooks.state.push(() => ({ addons: addons.report() }));

  newGame(true);
  game.onStart = () => { newGame(false); sheet.style.display = 'block'; game.audio.play('confirm'); };
  game.hooks.over.push(() => { sheet.style.display = 'none'; });

  function throwBall(th) {
    roll = new Roll(pins, th, LANE, rng); phase = 'rolling'; phaseT = 0; lastKnock = 0;
    if (!demo) game.audio.play('release', { volume: 0.6 });
  }
  function rollEvents() {
    for (const e of roll.events.splice(0)) {
      const [k] = e; if (demo) continue;
      if (k === 'pin') { const big = e[2] > 3; game.audio.play(big ? 'pinBig' : Math.random() < 0.5 ? 'pin1' : 'pin2', { volume: Math.min(0.8, 0.2 + e[2] * 0.08), pitch: 0.9 + Math.random() * 0.25 }); }
      else if (k === 'gutter') game.audio.play('gutter', { volume: 0.5 });
    }
  }
  function finishRoll() {
    const b = cur(), n = roll.knocked, wasFull = roll.start === 10; b.rolls.push(n);
    const fallen = new Set(roll.pins.filter((p) => p.down || p.gone).map((p) => p.n));
    pins = pins.filter((p) => !fallen.has(p.n)).map((p) => ({ ...p, ...roll.pins.find((q) => q.n === p.n), vx: 0, vz: 0 }));
    let label = '';
    if (n === 10 && wasFull) { streak = b.bot ? streak : streak + 1; label = streak >= 3 && !b.bot ? 'TURKEY!' : streak === 2 && !b.bot ? 'DOUBLE!' : 'STRIKE!'; if (!demo) game.audio.play(streak >= 3 && !b.bot ? 'turkey' : 'strike'); }
    else if (!pins.length) { label = 'SPARE!'; if (!b.bot) streak = 0; if (!demo) game.audio.play('spare'); }
    else { if (!b.bot) streak = 0; label = n === 0 ? (roll.ball.gutter ? 'GUTTER' : 'MISS') : `${n} PIN${n > 1 ? 'S' : ''}`; }
    if (label.endsWith('!')) alley.celebrate(label);
    if (!demo) { game.ui.banner(`${b.name === 'YOU' ? '' : b.name + ' · '}${label}`, 1100); if (label.endsWith('!')) host.emit(label.toLowerCase().replace('!', ''), b.name); }
    phase = 'result'; phaseT = 0; paint();
  }
  function nextTurn() {
    const b = cur(), frameDone = nextBall(b.rolls).ball === 0 || done(b);
    if (bowlers.every(done)) return end();
    if (frameDone) { if (bowlers.length > 1) turn = (turn + 1) % bowlers.length; pins = rack(); }
    else if (freshRack(b.rolls)) pins = rack();
    alley.setPins(pins); phase = 'setup'; phaseT = 0; roll = null; if (cur().bot) px = 0; paint();
  }
  function end() {
    if (demo) { newGame(true); return; }
    const me = total(bowlers[0]), riv = bowlers[1] ? total(bowlers[1]) : null;
    game.score = me;
    if (riv === null) game.win(`${me} pins · ${bowlers[0].rolls.length} balls`, me);
    else if (me >= riv) game.win(`${me} to ${riv} · you beat the ${bowlers[1].name.toLowerCase()}`, me);
    else game.lose(`${me} to ${riv} · the ${bowlers[1].name.toLowerCase()} wins`, me);
  }

  function tick(dt, live) {
    const b = cur(); phaseT += dt;
    if (phase === 'setup') {
      if (b.bot) { if (phaseT > (demo ? 0.7 : 1.1)) { const th = botThrow(pins, { err: b.bot.err, r: rng }); px = th.x; alley.aim(th.x, th.angle, false); throwBall(th); } return; }
      const mv = I.axis('move'); px = Math.max(-LANE.width / 2 + 0.12, Math.min(LANE.width / 2 - 0.12, px + mv.x * dt * 0.6));
      if (I.pressed('spinL')) { spin = Math.max(-1, +(spin - 0.25).toFixed(2)); game.audio.play('tick', { volume: 0.3 }); }
      if (I.pressed('spinR')) { spin = Math.min(1, +(spin + 0.25).toFixed(2)); game.audio.play('tick', { volume: 0.3 }); }
      aimT += dt * K.aimSpeed; const angle = Math.sin(aimT * 2.2) * 0.045 - spin * 0.012;
      alley.aim(px, angle, true); b.angle = angle;
      if (live && I.pressed('throw') && phaseT > 0.25) { phase = 'power'; phaseT = 0; powT = 0; game.audio.play('lock', { volume: 0.5 }); }
    } else if (phase === 'power') {
      powT += dt * K.powerSpeed; power = 0.5 - 0.5 * Math.cos(powT * 3.4); hud.power.set(power);
      if (live && I.pressed('throw')) {
        const wild = power > 0.93 ? (Math.random() - 0.5) * 0.02 : 0;
        throwBall({ x: px, angle: b.angle + wild, speed: LANE.minSpeed + power * (LANE.maxSpeed - LANE.minSpeed), spin }); alley.aim(px, 0, false);
      }
    } else if (phase === 'rolling') {
      roll.step(dt); rollEvents();
      if (roll.done) finishRoll();
    } else if (phase === 'result') {
      if (phaseT > 1.0) { alley.startSweep(); phase = 'sweep'; phaseT = 0; }
    } else if (phase === 'sweep') {
      if (phaseT > 0.75) alley.setPins(pins);
      if (phaseT > 1.9) nextTurn();
    }
  }

  // input is read once per rendered frame: several fixed steps in one slow frame must not repeat a press
  let fresh = true;
  game.onUpdate = (dt) => { tick(dt, fresh); fresh = false; };

  game.onRender = (dt) => {
    fresh = true;
    if (game.mode === 'menu' || game.mode === 'loading' || (game.mode === 'over' && demo)) tick(Math.min(dt, 1 / 30), false);
    if (roll) { alley.setBall(roll.ball, phase === 'rolling' ? dt : 0); if (phase === 'rolling' || phase === 'result') alley.setPins([...roll.pins, ...pins.filter((p) => !roll.pins.find((q) => q.n === p.n))]); }
    else { alley.setBall({ x: px, z: -0.25, vx: 0, vz: 0, gutter: false, gone: false }, 0); }
    alley.update(dt);
    // cameras: behind the bowler, chasing the ball, then watching the pins
    const bz = roll ? roll.ball.z : 0;
    if (phase === 'setup' || phase === 'power') { camPos.set(px * 0.6, 0.85, -2.3); camLook.set(px * 0.2, 0.05, 9); }
    else if ((phase === 'rolling' && bz < 13) ) { camPos.set(roll.ball.x * 0.5, 0.55, bz - 2.1); camLook.set(roll.ball.x * 0.4, 0.05, bz + 6); }
    else { camPos.set(0, 1.0, LANE.length - 3.0); camLook.set(0, 0.1, LANE.length + 0.4); }
    const k = phase === 'rolling' ? 6 : 3.5;
    game.camera.position.x = damp(game.camera.position.x, camPos.x, k, dt); game.camera.position.y = damp(game.camera.position.y, camPos.y, k, dt); game.camera.position.z = damp(game.camera.position.z, camPos.z, k, dt);
    alley._look = alley._look || camLook.clone(); alley._look.lerp(camLook, Math.min(1, dt * k)); game.camera.fov = innerWidth / innerHeight < 0.8 ? 62 : 46; game.camera.updateProjectionMatrix(); game.camera.lookAt(alley._look);
    if (game.mode === 'playing') {
      const b = cur(), nb = nextBall(b.rolls); hud.frame.set(`${Math.min(10, nb.frame + 1)}${bowlers.length > 1 ? ' · ' + b.name : ''}`);
      hud.spin.set(spin === 0 ? 'straight' : `${spin > 0 ? 'hook ▶' : '◀ hook'} ${Math.round(Math.abs(spin) * 100)}%`);
      hud.power.el.style.opacity = phase === 'power' ? 1 : 0.35;
      game.score = total(bowlers[0]);
    }
  };
  game.state = () => ({ mode: game.mode, score: game.score, phase, turn: cur() && cur().name, frame: cur() ? nextBall(cur().rolls).frame + 1 : 0, rolls: bowlers.map((b) => b.rolls.slice()), totals: bowlers.map(total), standing: pins.length, spin, x: px });
  window.__bowling = { bowlers: () => bowlers, pins: () => pins, phase: () => phase, throwBot: (err = 0.01) => { const th = botThrow(pins, { err }); throwBall(th); } };
}
main().catch((e) => { console.error('[bowling] failed to start', e); const d = document.createElement('pre'); d.style.cssText = 'color:#f66;padding:16px;font:12px monospace'; d.textContent = 'failed to start: ' + (e && e.stack || e); document.body.append(d); });
