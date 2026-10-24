// CENTRE COURT: wiring. Ball physics, the shot solver, rules, scoring and the bot (tennis/Tennis.js) and the stadium
// (world/Court.js) are units; this file owns your player (running, the queued swing whose timing sets the shot's
// quality, aiming with the stick, drive, lob and drop shot, the toss-and-hit serve), the rival bot, the players'
// animations and rackets, the umpire in the chair calling the score, applause that grows with the rally, sounds,
// the scoreboard and serve-speed board, the broadcast camera, the HUD, and an attract match behind the menu.
import * as THREE from 'three';
import { Game, defineKnobs } from '../runtime/index.js';
import { AddonHost, AddonRunner } from '../addons/host.js';
import { ADDONS } from '../addons/index.js';
import { COURT, Rally, bot, clampPlayer } from '../tennis/Tennis.js';
import { Court, buildRacket } from '../world/Court.js';

async function main() {
  const CFG = await fetch('asset_manifest/config.json').then((r) => r.json()).catch(() => ({}));
  const K = defineKnobs({ id: 'tennis3d', title: 'CENTRE COURT', sets: 1, games: 4, rivalSkill: 0.6, surface: 'grass', speed: 1, assist: 0.6, you: 'YOU', rival: 'DUVAL', venue: 'CENTRE COURT', voice: true, racket: '#e8342a', rivalRacket: '#2a6ae8', accent: '#d8ec3a', accent2: '#6a2a8a', ...CFG },
    { sets: { choices: [1, 3, 5] }, games: { min: 1, max: 6, int: true }, rivalSkill: { min: 0, max: 1 }, surface: { choices: ['grass', 'clay', 'hard'] }, speed: { min: 0.7, max: 1.3 }, assist: { min: 0, max: 1 } });
  const L = COURT.L;

  const game = new Game({
    title: K.title, subtitle: `${K.sets > 1 ? `Best of ${K.sets} sets` : 'One set'} to ${K.games} games against ${K.rival} on ${K.surface}. Time your swing as the ball arrives; steer it with the stick.`,
    help: [['W A S D / ARROWS', 'run · aim the shot left or right'], ['SPACE', 'swing (drive) · toss and serve'], ['SHIFT', 'lob · safe second serve'], ['E', 'drop shot'], ['ESC', 'pause']],
    theme: { accent: K.accent, accent2: K.accent2, bg: '#0d2016' }, bestKey: 'tennis3d', bloom: 0.15,
  });
  const I = game.input;
  I.bindings.swing = ['Space', 'Mouse0', 'Pad0']; I.bindings.lob = ['ShiftLeft', 'ShiftRight', 'Pad1']; I.bindings.drop = ['KeyE', 'Pad2'];
  I.setTouchButtons([{ label: 'HIT', action: 'swing' }, { label: 'LOB', action: 'lob' }, { label: 'DROP', action: 'drop' }], { stick: true });

  const AU = 'asset_manifest/audio/', sounds = { hit: 'impactPunch_medium_000', hit2: 'impactPunch_medium_002', bounce: 'impactSoft_medium_001', net: 'impactSoft_heavy_000', post: 'impactGeneric_light_000', step: 'footstep_concrete_001', fault: 'error_004', point: 'tick_001', game: 'confirmation_001', set: 'jingles_STEEL00', win: 'jingles_HIT05', lose: 'jingles_NES14' };
  for (const k of Object.keys(sounds)) sounds[k] = AU + sounds[k] + '.ogg';
  const C = 'asset_manifest/assets3d/chars/', models = { p0: C + 'character-male-b.glb', p1: C + 'character-female-a.glb', ump: C + 'character-female-c.glb' };
  await game.boot({ models, sounds });
  game.applyLook('day', { fog: [0xc8dcef, 0.004], exposure: 1.05, sun: [0xfff2dc, 2.4, [0.5, 1, 0.35]], hemi: 0.8, sky: 0x9ac4f0, ground: 0x4a6a3a });
  game.scene.traverse((o) => { if (o.name === 'sky_dome') o.visible = false; });
  game.audio.stopMusic(); game.audio._wantMusic = null;

  const court = new Court(game, { surface: K.surface, venue: K.venue, names: [K.you, K.rival] });
  // players with rackets in the right hand; the umpire in the chair
  const figs = [0, 1].map((i) => {
    const m = game.assets.model('p' + i, { height: 1.8 }); game.scene.add(m); const an = game.assets.animator(m); an.play('idle');
    const rk = buildRacket(i ? K.rivalRacket : K.racket), arm = m.getObjectByName('arm-right');
    if (arm) { m.updateMatrixWorld(true); const ws = new THREE.Vector3(); arm.getWorldScale(ws); rk.scale.setScalar(1.2 / ws.x); arm.add(rk); rk.position.set(0, -0.26 / ws.x, 0.06 / ws.x); rk.rotation.set(Math.PI * 0.3, 0, -0.7); }
    else { m.add(rk); rk.position.set(0.3, 0.9, 0.2); }
    return { m, an, rk, anim: 'idle', swingT: 0 };
  });
  figs[0].m.userData.body = true;
  const ump = game.assets.model('ump', { height: 1.7 }); game.scene.add(ump); const uan = game.assets.animator(ump); uan.play('sit'); ump.position.copy(court.chairSeat).add(new THREE.Vector3(0, -0.55, 0)); ump.rotation.y = Math.PI / 2;

  // applause: a buffer of a crowd clapping, played with a swell and fade
  let clapBuf = null;
  function applause(level, dur = 2.5) {
    const ctx = game.audio.ctx; if (!ctx || !game.audio.sfxBus || level <= 0) return;
    if (!clapBuf) { const n = ctx.sampleRate * 3; clapBuf = ctx.createBuffer(1, n, ctx.sampleRate); const d = clapBuf.getChannelData(0); for (let c = 0; c < 1400; c++) { const at = Math.floor(Math.random() * (n - 2000)), a = 0.3 + Math.random() * 0.7, len = 300 + Math.random() * 500; for (let i = 0; i < len; i++) d[at + i] += (Math.random() * 2 - 1) * a * Math.exp(-i / (len * 0.25)); } }
    const s = ctx.createBufferSource(); s.buffer = clapBuf; s.loop = true; const f = ctx.createBiquadFilter(); f.type = 'bandpass'; f.frequency.value = 1800; f.Q.value = 0.5; const g = ctx.createGain(), t = ctx.currentTime;
    g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.35 * level, t + 0.25); g.gain.setValueAtTime(0.35 * level, t + dur * 0.5); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    s.connect(f); f.connect(g); g.connect(game.audio.sfxBus); s.start(); s.stop(t + dur + 0.1);
  }
  // the umpire's voice, where the browser can speak
  function call(text) {
    if (!K.voice || demo || !window.speechSynthesis || game.audio.settings?.muted) return;
    try { const u = new SpeechSynthesisUtterance(text.toLowerCase().replace('adv', 'advantage').replace(/\b0\b/g, 'love')); u.rate = 0.95; u.pitch = 0.9; u.volume = 0.8; speechSynthesis.cancel(); speechSynthesis.speak(u); } catch (e) { /* no voice */ }
  }

  let R = null, demo = true, st = [{}, {}], armed = null, deadMsg = '', lastServe = 0, swingMiss = 0;
  const names = () => [K.you, K.rival];
  function newMatch(isDemo) {
    demo = isDemo; R = new Rally({ sets: isDemo ? 1 : K.sets, games: isDemo ? 2 : K.games, server: isDemo ? 1 : 0, seed: (Math.random() * 1e9) | 0, speed: K.speed, surface: K.surface });
    st = [{}, {}]; armed = null; refresh();
  }
  function refresh() { const m = R.m; court.setBoard({ names: names(), sets: m.sets, games: m.games, call: m.winner !== null ? `GAME SET MATCH ${names()[m.winner]}` : m.tb ? `TIEBREAK ${m.points[0]}-${m.points[1]}` : m.callText(names()), server: m.server, setScores: m.setScores }); }
  newMatch(true);

  const snd = (k, o = {}) => game.audio.play(k, { volume: (o.volume ?? 0.5) * (demo ? 0.15 : 1), pitch: o.pitch ?? 1, pan: o.pan ?? 0 });
  function handleEvents() {
    for (const e of R.events) {
      const [k, a, b, c, d, f] = e;
      if (k === 'hit') { snd(c > 22 ? 'hit' : 'hit2', { volume: 0.25 + Math.min(0.4, c / 70), pitch: 1.25 + (b === 'lob' ? -0.1 : 0) + (Math.random() - 0.5) * 0.1, pan: R.ball.p[0] / 8 }); const fg = figs[a]; fg.swingT = 0.5; fg.an.play(f === 'backhand' ? 'attack-melee-left' : 'attack-melee-right', { loop: false, speed: 1.6 }); fg.anim = 'swing'; }
      else if (k === 'serve') { snd('hit', { volume: 0.6, pitch: 1.15 }); lastServe = b * 3.6; court.setSpeed(lastServe); figs[a].swingT = 0.5; figs[a].an.play('attack-melee-right', { loop: false, speed: 1.8 }); figs[a].anim = 'swing'; }
      else if (k === 'toss') { figs[a].an.play('holding-right', { loop: false }); figs[a].anim = 'toss'; figs[a].swingT = 0.9; }
      else if (k === 'bounce') { snd('bounce', { volume: 0.25, pitch: 1.6, pan: a / 8 }); court.mark(a, b); }
      else if (k === 'net') snd('net', { volume: 0.4, pitch: 1.2 });
      else if (k === 'cord') snd('post', { volume: 0.4, pitch: 1.6 });
      else if (k === 'fault') { snd('fault', { volume: 0.35 }); deadMsg = a === 2 ? 'DOUBLE FAULT' : 'FAULT'; if (!demo) { game.ui.banner(deadMsg, 900); call(deadMsg); } }
      else if (k === 'let') { deadMsg = 'LET'; if (!demo) { game.ui.banner('LET', 800); call('let, first service'); } }
      else if (k === 'point') {
        const [, w, why, res, shots] = e, m = R.m;
        applause(why === 'ace' || why === 'winner' ? Math.min(1, 0.4 + shots * 0.05) : Math.min(0.8, 0.15 + shots * 0.04), 1.5 + Math.min(3, shots * 0.25)); court.cheer = Math.min(1, shots * 0.08 + (why === 'winner' || why === 'ace' ? 0.5 : 0));
        const why2 = { ace: 'ACE', double: 'DOUBLE FAULT', winner: 'WINNER', out: 'OUT', net: 'NET' }[why];
        if (res === 'point') deadMsg = m.tb ? `${m.points[0]}-${m.points[1]}` : m.callText(names()); else if (res === 'game') deadMsg = `GAME ${names()[w]}`; else if (res === 'set') deadMsg = `SET ${names()[w]}`; else deadMsg = `GAME SET MATCH ${names()[w]}`;
        if (!demo) {
          snd(res === 'point' ? 'point' : res === 'game' ? 'game' : 'set', { volume: 0.4 });
          game.ui.banner(res === 'point' ? `${why2} · ${deadMsg}` : deadMsg, 1300); call(res === 'point' && why === 'out' ? `out. ${deadMsg}` : deadMsg);
          if (res === 'point' && m.isBreakPoint()) game.ui.toast(R.m.server === 1 ? 'Break point!' : 'Break point against you', 1300);
          game.score = m.sets[0] * 1000 + (m.games[0] + m.setScores.reduce((s, g) => s + g[0], 0)) * 100 + m.points[0] * 10;
        }
        refresh();
      }
    }
    R.events.length = 0;
  }

  const host = new AddonHost({}), addons = new AddonRunner(host);
  host.provide(game.addonCaps()); host.provide({ rally: () => R, addScore: (n) => { game.score += n; } }); addons.installAll(ADDONS); window.__prosperAddonTest = () => addons.selfTestAll();
  game.hooks.start.push(() => host.emit('start')); game.hooks.over.push((won) => host.emit(won ? 'won' : 'lost'));
  game.hooks.update.push((dt) => addons.update(dt)); game.hooks.state.push(() => ({ addons: addons.report() }));
  game.onStart = () => { newMatch(false); game.score = 0; game.ui.banner(`${K.you} TO SERVE`, 1200); };
  const hud = { you: game.ui.chip('tl', K.you, '0 · 0'), call: game.ui.chip('tc', 'SCORE', 'LOVE ALL'), rival: game.ui.chip('tr', K.rival, '0 · 0'), hint: game.ui.chip('bottom', 'SERVE', 'SPACE to toss') };

  function finish() { const m = R.m, won = m.winner === 0, line = `${m.setScores.map((s) => s.join('-')).join('  ')}`; won ? game.win(`Won ${line}`, game.score) : game.lose(`Lost ${line}`, game.score); }
  function tick(dt, live) {
    if (!R) return;
    const P = R.players[0];
    if (demo) { bot(R, 0, { skill: 0.8, state: st[0], dt }); bot(R, 1, { skill: 0.8, state: st[1], dt }); }
    else if (R.state !== 'over') {
      bot(R, 1, { skill: K.rivalSkill, state: st[1], dt });
      const mv = I.axis('move'), spd = 6.2 * Math.sqrt(K.speed);
      if (R.state === 'serve' && R.server === 0) {
        // the server can shuffle along the baseline on the correct side of the centre mark before tossing
        const sx = Math.sign(R.serverX || 1); P.vx = mv.x * spd * 0.5; P.vz = -mv.y * spd * 0.5; P.x = Math.max(0.15, Math.min(COURT.W - 0.2, (P.x + P.vx * dt) * sx)) * sx; P.z = Math.max(L + 0.05, Math.min(L + 2, P.z + P.vz * dt));
        if (live && (I.pressed('swing') || I.pressed('lob'))) R.toss();
      }
      else if (R.state === 'toss' && R.server === 0) {
        if (live && (I.pressed('swing') || I.pressed('lob'))) { const y = R.ball.p[1], q = Math.max(0, Math.min(1, 1 - Math.abs(y - 2.95) / 0.9)); R.serve({ aim: mv.x, q, power: I.down('lob') ? 0.5 : 1 }); if (q < 0.4) game.ui.toast('Mistimed: hit it at the top of the toss', 900); }
      } else if (R.state === 'rally' || R.state === 'serve') {
        const has = Math.abs(mv.x) + Math.abs(mv.y) > 0.15;
        if (has) { P.vx = mv.x * spd; P.vz = -mv.y * spd; P.x += P.vx * dt; P.z += P.vz * dt; clampPlayer(P); }
        else if (R.state === 'rally' && K.assist > 0 && R.lastHitter === 1) { const ic = R.intercept(0); if (ic) { const tx = ic.x - 0.55, tz = ic.z + 0.25, dx = tx - P.x, dz = tz - P.z, d = Math.hypot(dx, dz), s = Math.min(spd * K.assist, d / dt); P.vx = d > 0.03 ? dx / d * s : 0; P.vz = d > 0.03 ? dz / d * s : 0; P.x += P.vx * dt; P.z += P.vz * dt; clampPlayer(P); } else { P.vx = P.vz = 0; } }
        else if (R.state === 'rally' && K.assist > 0 && R.lastHitter === 0) { const dx = 0 - P.x, dz = L + 0.6 - P.z, d = Math.hypot(dx, dz), s = Math.min(spd * K.assist * 0.6, d / dt); P.vx = d > 0.05 ? dx / d * s : 0; P.vz = d > 0.05 ? dz / d * s : 0; P.x += P.vx * dt; P.z += P.vz * dt; clampPlayer(P); }
        else { P.vx = P.vz = 0; }
        // the queued swing: press as the ball comes; it strikes when the ball reaches you, timing sets the quality
        if (live && R.state === 'rally') { const t = I.pressed('swing') ? 'drive' : I.pressed('lob') ? 'lob' : I.pressed('drop') ? 'drop' : null; if (t && !armed) armed = { type: t, t: 0 }; }
        if (armed) {
          armed.t += dt; const rc = R.reach(0);
          if (rc && (rc.d < 1.05 || rc.front < 0.15)) {
            const tm = armed.t, q0 = tm < 0.04 ? 0.55 : tm < 0.12 ? 0.8 : tm <= 0.6 ? 1 : Math.max(0.25, 1 - (tm - 0.6) * 0.9), q = Math.max(0.05, q0 - Math.max(0, rc.d - 0.5) * 0.25);
            R.hit(0, { type: armed.type, aim: mv.x, q, power: armed.type === 'drive' ? 0.75 + 0.25 * Math.min(1, tm / 0.4) : 0.5 }); armed = null;
          } else if (armed.t > 1.3) { armed = null; figs[0].an.play('attack-melee-right', { loop: false, speed: 1.6 }); figs[0].swingT = 0.5; figs[0].anim = 'swing'; swingMiss = 0.8; }
        }
      }
    }
    R.step(dt); handleEvents();
    if (R.state === 'dead' && R.deadT > (demo ? 1.2 : 1.8)) { R.next(); armed = null; st = [{}, {}]; refresh(); }
    if (R.state === 'over' && !demo && game.mode === 'playing') { if ((R.overT = (R.overT || 0) + dt) > 2.2) finish(); }
    if (R.state === 'over' && demo) { if ((R.overT = (R.overT || 0) + dt) > 3) newMatch(true); }
    swingMiss = Math.max(0, swingMiss - dt);
  }

  let fresh = true; const camPos = new THREE.Vector3(), look = new THREE.Vector3(), held = [0, 0, 0];
  game.onUpdate = (dt) => { tick(dt, fresh); fresh = false; };
  game.onRender = (dt) => {
    fresh = true;
    if (game.mode === 'menu' || game.mode === 'loading' || (game.mode === 'over' && demo)) tick(Math.min(dt, 1 / 30), false);
    if (!R) return;
    // players: position, facing the net (turning toward the ball when it's theirs), run/walk/idle/swing animations
    R.players.forEach((p, i) => {
      const fg = figs[i], sp = Math.hypot(p.vx, p.vz); fg.m.position.set(p.x, 0, p.z);
      const face = p.side > 0 ? Math.PI : 0, toBall = Math.atan2(R.ball.p[0] - p.x, R.ball.p[2] - p.z), turn = sp > 0.5 ? Math.atan2(p.vx, p.vz) : face;
      const want = fg.swingT > 0 ? face + (R.ball.p[0] - p.x) * 0.15 * -p.side : sp > 2.5 ? turn : face; let dr = want - fg.m.rotation.y; dr = Math.atan2(Math.sin(dr), Math.cos(dr)); fg.m.rotation.y += dr * Math.min(1, dt * 10); void toBall;
      fg.swingT = Math.max(0, fg.swingT - dt);
      if (fg.swingT <= 0) { const a = sp > 3.2 ? 'sprint' : sp > 0.5 ? 'walk' : 'idle'; if (fg.anim !== a) { fg.an.play(a, { speed: a === 'walk' ? 1.4 : 1 }); fg.anim = a; } }
    });
    // ball: in the server's hand before the toss
    let hp = null; if (R.state === 'serve') { const s = R.players[R.server]; held[0] = s.x + s.side * -0.32; held[1] = 1.0; held[2] = s.z - s.side * 0.15; hp = held; }
    court.update(dt, R.ball, hp);
    ump.rotation.y = Math.PI / 2 + Math.atan2(R.ball.p[2], 6) * 0.4;
    // camera: broadcast view from behind your baseline; a wide drifting shot in attract mode
    const portrait = innerWidth / innerHeight < 0.8, P = R.players[0];
    if (demo || game.mode !== 'playing') { const a = performance.now() * 0.00005; camPos.set(Math.sin(a) * 22, 10 + Math.sin(a * 1.7) * 2, Math.cos(a) * 26); look.set(0, 0, 0); }
    else { camPos.set(P.x * 0.35, portrait ? 9.5 : 6.4, L + (portrait ? 15 : 11.5)); look.set(P.x * 0.2, 0.3, portrait ? -2 : -1); }
    game.camera.position.lerp(camPos, Math.min(1, dt * 2.5)); game.camera._lk = (game.camera._lk || look.clone()).lerp(look, Math.min(1, dt * 3)); game.camera.lookAt(game.camera._lk);
    const fov = portrait ? 66 : 44; game.camera.fov += (fov - game.camera.fov) * Math.min(1, dt * 3); game.camera.updateProjectionMatrix();
    if (game.mode === 'playing' && !demo) {
      const m = R.m, gt = (i) => `${m.sets[i]} · ${m.games[i]}${m.server === i ? ' ●' : ''}`;
      hud.you.set(gt(0)); hud.rival.set(gt(1)); hud.call.set(R.state === 'dead' && deadMsg ? deadMsg : m.tb ? `TB ${m.points[0]}-${m.points[1]}` : m.callText(names()));
      hud.hint.set(R.state === 'serve' && R.server === 0 ? `SPACE to toss${R.second ? ' · 2nd serve' : ''}` : R.state === 'toss' && R.server === 0 ? 'SPACE at the top · steer A/D' : armed ? 'SWING READY' : swingMiss > 0 ? 'missed it' : lastServe && R.shots === 1 ? `${Math.round(lastServe)} km/h` : 'SPACE drive · SHIFT lob · E drop');
    }
  };
  game.state = () => ({ mode: game.mode, demo, state: R && R.state, server: R && R.server, points: R && R.m.points, games: R && R.m.games, sets: R && R.m.sets, winner: R && R.m.winner, you: R && { x: +R.players[0].x.toFixed(2), z: +R.players[0].z.toFixed(2) }, ball: R && R.ball.p.map((v) => +v.toFixed(2)) });
  window.__tennis = { rally: () => R, dbg: () => figs.map((f) => { const v = new THREE.Vector3(), s = new THREE.Vector3(); f.rk.parent.getWorldPosition(v); f.rk.getWorldScale(s); return [v.toArray().map((n) => +n.toFixed(2)), +s.x.toFixed(3), f.rk.parent && f.rk.parent.name, f.m.position.toArray()]; }), botYou: (on = true) => { window.__tennisBot = on; } };
  game.hooks.update.push((dt) => { if (window.__tennisBot && R && !demo && R.state !== 'over') bot(R, 0, { skill: 0.9, state: st[0], dt }); });
}
main().catch((e) => { console.error('[tennis] failed to start', e); const d = document.createElement('pre'); d.style.cssText = 'color:#f66;padding:16px;font:12px monospace'; d.textContent = 'failed to start: ' + (e && e.stack || e); document.body.append(d); });
