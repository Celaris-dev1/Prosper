// STAR CARNIVAL: wiring. Table physics, rules and the bot (pinball/Pinball.js) and the machine (world/Table.js) are
// units; this file owns the controls (flippers, the plunger pull and release, nudging with a tilt warning), stepping
// the table at 120 Hz, turning the table's events into lamp flashes, sounds, dot-matrix messages and banners, the
// rolling-ball rumble, the camera standing at the machine, the HUD, and the attract mode where the bot plays behind
// the menu.
import * as THREE from 'three';
import { Game, defineKnobs } from '../runtime/index.js';
import { AddonHost, AddonRunner } from '../addons/host.js';
import { ADDONS } from '../addons/index.js';
import { T, Table, botControl, mulberry } from '../pinball/Pinball.js';
import { Machine } from '../world/Table.js';

async function main() {
  const CFG = await fetch('asset_manifest/config.json').then((r) => r.json()).catch(() => ({}));
  const K = defineKnobs({ id: 'pinball3d', title: 'STAR CARNIVAL', balls: 3, ballSave: 8, replay: 250000, slope: 1, tilt: 3, c1: '#e8304a', c2: '#7a2ad0', c3: '#ff9a2a', cabinet: '#5a1f8a', dmd: '#ff8a1a', accent: '#ffd34a', accent2: '#e8304a', ...CFG },
    { balls: { min: 1, max: 5, int: true }, ballSave: { min: 0, max: 20 }, replay: { min: 10000, max: 5000000, int: true }, slope: { min: 0.6, max: 1.6 }, tilt: { min: 1, max: 9, int: true } });

  const game = new Game({
    title: K.title, subtitle: `${K.balls} balls. Light the lanes for bonus multipliers, clear the drop bank, hit both standups for the jackpot. Replay at ${K.replay.toLocaleString()}.`,
    help: [['A / ← · D / →', 'left · right flipper'], ['HOLD W / ↓', 'pull the plunger, let go to launch'], ['SPACE', 'nudge (too much and it TILTS)'], ['ESC', 'pause']],
    theme: { accent: K.accent, accent2: K.accent2, bg: '#0a0614' }, bestKey: 'pinball3d', bloom: 0.55,
  });
  const I = game.input;
  I.bindings.flipL = ['KeyA', 'ArrowLeft', 'ShiftLeft', 'KeyZ', 'Pad4', 'Pad6'];
  I.bindings.flipR = ['KeyD', 'ArrowRight', 'ShiftRight', 'Slash', 'KeyM', 'Pad5', 'Pad7'];
  I.bindings.plunge = ['KeyW', 'ArrowUp', 'KeyS', 'ArrowDown', 'Enter', 'Pad0'];
  I.bindings.nudge = ['Space', 'Pad3'];
  I.setTouchButtons([{ label: 'LEFT', action: 'flipL' }, { label: 'RIGHT', action: 'flipR' }, { label: 'PLUNGE', action: 'plunge' }, { label: 'NUDGE', action: 'nudge' }], { stick: false });

  const AU = 'asset_manifest/audio/', sounds = { flip: 'impactPlate_light_000', flipHit: 'impactPlate_light_002', bumper: 'pepSound1', sling: 'impactMetal_medium_001', kick: 'impactMetal_heavy_002', drop: 'impactPlank_medium_001', dropsUp: 'switch_002', standup: 'impactGeneric_light_001', bank: 'powerUp7', lane: 'tone1', mult: 'threeTone1', skill: 'jingles_HIT03', jackpotLit: 'zap1', jackpot: 'jingles_NES08', launch: 'phaserUp3', knock: 'impactBell_heavy_001', ball: 'pepSound3', save: 'confirmation_003', drain: 'lowDown', tilt: 'tick_002', over: 'jingles_NES14' };
  for (const k of Object.keys(sounds)) sounds[k] = AU + sounds[k] + '.ogg';
  await game.boot({ sounds });
  game.applyLook('night', { fog: [0x0a0614, 0.06], exposure: 1.0, sun: [0xffe0d0, 0.35, [0.2, 1, 0.6]], hemi: 0.55, sky: 0x2a1840, ground: 0x0a0614 });
  game.scene.traverse((o) => { if (o.name === 'sky_dome') o.visible = false; });
  game.scene.background = new THREE.Color(0x0a0614);
  game.camera.near = 0.02; game.camera.updateProjectionMatrix();
  game.audio.stopMusic(); game.audio._wantMusic = null;

  const mc = new Machine(game, { title: K.title, c1: K.c1, c2: K.c2, c3: K.c3, cabinet: K.cabinet, dmd: K.dmd });

  // the rolling ball: looped low noise whose level and pitch follow the ball's speed
  let roll = null;
  function rumble(speed) {
    const ctx = game.audio.ctx; if (!ctx || !game.audio.sfxBus) return;
    if (!roll) { const b = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate), d = b.getChannelData(0); let l = 0; for (let i = 0; i < d.length; i++) { l = l * 0.92 + (Math.random() * 2 - 1) * 0.08; d[i] = l * 3; } const s = ctx.createBufferSource(); s.buffer = b; s.loop = true; const f = ctx.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 300; const g = ctx.createGain(); g.gain.value = 0; s.connect(f); f.connect(g); g.connect(game.audio.sfxBus); s.start(); roll = { g, f }; }
    roll.g.gain.setTargetAtTime(Math.min(1, speed / 35) * 0.35, ctx.currentTime, 0.05); roll.f.frequency.setTargetAtTime(160 + speed * 14, ctx.currentTime, 0.05);
  }

  let tb = null, demo = true, botState = {}, rng = mulberry(7), pull = 0, pulling = false, tiltWarn = 0, nudges = [], tilted = false, msg = null, msgT = 0, overT = 0, best = 0, replayed = false, nudgeT = 0;
  function newGame(isDemo) { demo = isDemo; tb = new Table({ balls: isDemo ? 3 : K.balls, save: K.ballSave, seed: (Math.random() * 1e9) | 0, slope: K.slope }); botState = {}; pull = 0; pulling = false; tilted = false; nudges = []; tiltWarn = 0; msg = null; overT = 0; replayed = false; }
  newGame(true);
  const say = (big, t = 1.6) => { msg = big; msgT = t; };
  const snd = (k, o = {}) => game.audio.play(k, { volume: (o.volume ?? 0.5) * (demo ? 0.12 : 1), pitch: o.pitch ?? 1, pan: o.pan ?? 0 });
  const panOf = (x) => (x - 5) / 6;

  function handleEvents() {
    for (const e of tb.events) {
      const [k, a, b] = e;
      if (k === 'flip') snd('flip', { volume: 0.35, pitch: 1 + a * 0.06, pan: a ? 0.3 : -0.3 });
      else if (k === 'flipHit') snd('flipHit', { volume: Math.min(0.5, b / 60), pan: a ? 0.3 : -0.3 });
      else if (k === 'bumper') { mc.flash('bumper', a, 0.12); snd('bumper', { volume: 0.55, pitch: [1, 1.12, 0.9][a], pan: panOf(tb.L.bumpers[a].x) }); snd('kick', { volume: 0.18 }); }
      else if (k === 'sling') { mc.flash('sling', a, 0.1); snd('sling', { volume: 0.5, pan: a ? 0.4 : -0.4 }); }
      else if (k === 'drop') { snd('drop', { volume: 0.5, pan: -0.5 }); }
      else if (k === 'bank') { snd('bank', { volume: 0.5 }); say('DROP BANK  5000'); mc.flash('gi', 0, 0.4); }
      else if (k === 'dropsUp') snd('dropsUp', { volume: 0.35, pan: -0.5 });
      else if (k === 'standup') { mc.flash('stand', a, 0.2); snd('standup', { volume: 0.5, pan: 0.5 }); }
      else if (k === 'jackpotLit') { snd('jackpotLit', { volume: 0.5 }); say('JACKPOT IS LIT'); }
      else if (k === 'jackpot') { snd('jackpot', { volume: 0.7 }); say('JACKPOT 25000', 2.2); mc.flash('gi', 0, 1.0); mc.flash('jack', 0, 1.2); if (!demo) game.ui.banner('JACKPOT!', 1300); }
      else if (k === 'lane') snd('lane', { volume: 0.35, pitch: 1 + a * 0.25 });
      else if (k === 'mult') { snd('mult', { volume: 0.5 }); say(`BONUS ${a}X`); mc.flash('gi', 0, 0.3); }
      else if (k === 'skill') { snd('skill', { volume: 0.7 }); say('SKILL SHOT 10000', 2); mc.flash('gi', 0, 0.6); if (!demo) game.ui.banner('SKILL SHOT!', 1200); }
      else if (k === 'launch') { snd('launch', { volume: 0.25 + a * 0.2, pitch: 0.8 + a * 0.4 }); snd('kick', { volume: 0.3 }); }
      else if (k === 'save') { snd('save', { volume: 0.5 }); say('BALL SAVED'); if (!demo) game.ui.toast('Ball saved, shoot again', 1300); }
      else if (k === 'drain') { snd('drain', { volume: 0.5 }); tilted = false; tiltWarn = 0; nudges = []; say(`BONUS ${b.toLocaleString()}`, 2); }
      else if (k === 'ball') { if (a > 1) snd('ball', { volume: 0.4 }); say(`BALL ${a}`, 1.2); }
      else if (k === 'over') { snd('over', { volume: 0.6 }); say('GAME OVER', 4); }
    }
    tb.events.length = 0;
  }

  const host = new AddonHost({}), addons = new AddonRunner(host);
  host.provide(game.addonCaps()); host.provide({ table: () => tb, addScore: (n) => { if (tb) tb.score += n; } }); addons.installAll(ADDONS); window.__prosperAddonTest = () => addons.selfTestAll();
  game.hooks.start.push(() => host.emit('start')); game.hooks.over.push((won) => host.emit(won ? 'won' : 'lost'));
  game.hooks.update.push((dt) => addons.update(dt)); game.hooks.state.push(() => ({ addons: addons.report() }));
  game.onStart = () => { newGame(false); game.score = 0; game.ui.banner(`BALL 1 · PULL AND LAUNCH`, 1300); };
  const hud = { score: game.ui.chip('tl', 'SCORE', '0'), ball: game.ui.chip('tc', 'BALL', `1 / ${K.balls}`), bonus: game.ui.chip('tr', 'BONUS', '1X') }, plBar = game.ui.bar('bottom', 'PLUNGER');

  function tick(dt, live) {
    if (!tb) return;
    msgT -= dt;
    if (tb.over) { overT += dt; if (demo && overT > 4) newGame(true); else if (!demo && overT > 2.2 && game.mode === 'playing') finish(); return; }
    if (demo) { for (let i = 0; i < 2; i++) { botControl(tb, { skill: 0.9, r: rng, state: botState }); tb.step(1 / 120); } handleEvents(); return; }
    // player: flippers (dead while tilted), the plunger, a nudge
    if (window.__pinballBot) botControl(tb, { skill: 0.95, r: rng, state: botState });
    else { tb.setFlip(0, !tilted && I.down('flipL')); tb.setFlip(1, !tilted && I.down('flipR')); }
    if (I.down('plunge')) { pulling = true; pull = Math.min(1, pull + dt * 1.4); }
    else if (pulling) { pulling = false; if (tb.launch(pull)) game.audio.play('kick', { volume: 0.4 }); pull = 0; }
    nudgeT -= dt;
    if (live && I.pressed('nudge') && nudgeT <= 0 && tb.ball && !tb.inLane && !tilted) {
      nudgeT = 0.5; const b = tb.ball; b.vx += (rng() - 0.5) * 3; b.vy += 2.5; snd('tilt', { volume: 0.4 }); game.shake && game.shake(0.15);
      const now = tb.t; nudges = nudges.filter((t) => now - t < 5); nudges.push(now);
      if (nudges.length >= 3) { tiltWarn++; nudges = []; if (tiltWarn >= K.tilt) { tilted = true; say('TILT', 3); snd('over', { volume: 0.4, pitch: 0.7 }); game.ui.banner('TILT!', 1400); tb.setFlip(0, false); tb.setFlip(1, false); } else { say(`DANGER ${tiltWarn}/${K.tilt}`, 1.2); game.ui.toast('Careful: one more shove and it tilts', 1000); } }
    }
    const before = tb.score;
    tb.step(dt);
    if (tilted && tb.score > before) tb.score = before;                              // a tilted ball scores nothing
    handleEvents();
    game.score = tb.score;
    if (!replayed && tb.score >= K.replay) { replayed = true; snd('knock', { volume: 0.8 }); say('REPLAY!', 2.4); game.ui.banner('REPLAY!', 1500); }
  }
  function finish() {
    const s = tb.score; best = Math.max(best, s);
    if (s >= K.replay) game.win(`${s.toLocaleString()} points: replay earned`, s); else game.lose(`${s.toLocaleString()} points · replay at ${K.replay.toLocaleString()}`, s);
  }

  let fresh = true; const camPos = new THREE.Vector3(), look = new THREE.Vector3();
  game.onUpdate = (dt) => { tick(dt, fresh); fresh = false; };
  game.onRender = (dt) => {
    fresh = true;
    if (game.mode === 'menu' || game.mode === 'loading' || (game.mode === 'over' && demo)) tick(Math.min(dt, 1 / 30), false);
    mc.update(dt, tb, demo ? 0 : pull);
    // the dot-matrix display: a message for a moment, otherwise score, ball and multiplier
    if (msg && msgT > 0) mc.dmd.show(msg);
    else if (demo || game.mode !== 'playing') { const ph = Math.floor(performance.now() / 2600) % 3; mc.dmd.show(ph === 0 ? K.title : ph === 1 ? 'PRESS START' : `HIGH SCORE ${Math.max(best, game.ui.best || 0).toLocaleString()}`); }
    else mc.dmd.show(tb.score.toLocaleString(), `BALL ${tb.ballNo}`, `${tb.mult}X${tb.jackpot > 0 ? ' JACKPOT' : ''}`);
    rumble(tb && tb.ball && !tb.inLane && game.mode !== 'paused' ? Math.hypot(tb.ball.vx, tb.ball.vy) * (demo ? 0.15 : 1) : 0);
    // camera: standing at the front of the machine, leaning a little toward where the ball is; a slow orbit in attract mode
    const by = tb && tb.ball ? tb.ball.y : 4, portrait = innerWidth / innerHeight < 0.8;
    if (demo || game.mode !== 'playing') { const a = performance.now() * 0.00008; camPos.set(Math.sin(a) * 0.9, 1.75 + Math.sin(a * 1.3) * 0.1, 0.9 + Math.cos(a) * 0.35); look.set(0, 1.0, -0.85); }
    else { const k = Math.max(0, Math.min(1, (by - 2) / 16)); camPos.set(0, 1.78 + k * 0.06, 0.72 - k * 0.1); look.set(0, 0.9 + k * 0.06, -0.62 - k * 0.5); }
    game.camera.position.lerp(camPos, Math.min(1, dt * 3)); game.camera._lk = (game.camera._lk || look.clone()).lerp(look, Math.min(1, dt * 3)); game.camera.lookAt(game.camera._lk);
    const fov = portrait ? 80 : 50; game.camera.fov += (fov - game.camera.fov) * Math.min(1, dt * 4); game.camera.updateProjectionMatrix();
    if (game.mode === 'playing' && !demo) {
      hud.score.set(tb.score.toLocaleString()); hud.ball.set(`${Math.min(tb.ballNo, K.balls)} / ${K.balls}${tilted ? ' TILT' : ''}`);
      hud.bonus.set(`${tb.mult}X · ${(tb.bonus * tb.mult).toLocaleString()}`); plBar.set(tb.inLane ? pull : 0);
    }
  };
  game.state = () => ({ mode: game.mode, demo, score: tb && tb.score, ball: tb && tb.ballNo, inLane: tb && tb.inLane, over: tb && tb.over, mult: tb && tb.mult, tilted, pos: tb && tb.ball ? { x: +tb.ball.x.toFixed(2), y: +tb.ball.y.toFixed(2) } : null });
  window.__pinball = { table: () => tb, launch: (p = 0.9) => tb && tb.launch(p), bot: (on = true) => { window.__pinballBot = on; } };
  void T;
}
main().catch((e) => { console.error('[pinball] failed to start', e); const d = document.createElement('pre'); d.style.cssText = 'color:#f66;padding:16px;font:12px monospace'; d.textContent = 'failed to start: ' + (e && e.stack || e); document.body.append(d); });
