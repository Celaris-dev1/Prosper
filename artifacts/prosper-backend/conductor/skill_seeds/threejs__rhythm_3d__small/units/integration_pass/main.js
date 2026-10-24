// NEON PULSE: wiring. Songs, charts, the judge and the bot (rhythm/Rhythm.js), the synth band (rhythm/Synth.js) and
// the stage (world/Neon.js) are units; this file owns the song select (song and difficulty cards), the lead-in, the
// lane keys driving the judge on the band's clock with a latency offset, notes scrolling down the highway, hit bursts,
// judgement and combo pop-ups, the energy gauge and fail, the results card, beat pulses on the stage, and the attract
// mode where the bot plays a song behind the menu.
import * as THREE from 'three';
import { Game, defineKnobs } from '../runtime/index.js';
import { AddonHost, AddonRunner } from '../addons/host.js';
import { ADDONS } from '../addons/index.js';
import { LANES, SONGS, makeSong, makeChart, Judge, botPlan } from '../rhythm/Rhythm.js';
import { Band } from '../rhythm/Synth.js';
import { Neon } from '../world/Neon.js';

async function main() {
  const CFG = await fetch('asset_manifest/config.json').then((r) => r.json()).catch(() => ({}));
  const K = defineKnobs({ id: 'rhythm3d', title: 'NEON PULSE', song: 'pulse', difficulty: 'normal', speed: 18, offset: 0, noFail: false, lane0: '#ff3ac8', lane1: '#3ae0ff', lane2: '#ffe03a', lane3: '#7aff5a', skyTop: '#0a0420', skyMid: '#3a0a5a', skyLow: '#ff3a8a', accent: '#ff3ac8', accent2: '#3ae0ff', ...CFG },
    { song: { choices: SONGS.map((s) => s.id) }, difficulty: { choices: ['easy', 'normal', 'hard'] }, speed: { min: 8, max: 34 }, offset: { min: -0.2, max: 0.2 } });
  const DIFFS = ['easy', 'normal', 'hard'];

  const game = new Game({
    title: K.title, subtitle: 'A synthwave rhythm run: hit the notes as they cross the line, hold the long ones, keep the combo alive.',
    help: [['A S W D / ARROWS', 'the four lanes'], ['HOLD', 'long notes'], ['A / D then SPACE', 'pick a song'], ['ESC', 'pause']],
    theme: { accent: K.accent, accent2: K.accent2, bg: '#0a0420' }, bestKey: 'rhythm3d', bloom: 1.1,
  });
  const I = game.input;
  const LANE_KEYS = [['KeyA', 'ArrowLeft', 'Pad14'], ['KeyS', 'ArrowDown', 'Pad13'], ['KeyW', 'ArrowUp', 'Pad12'], ['KeyD', 'ArrowRight', 'Pad15']];   // laid out like arrows: left, down, up, right
  LANE_KEYS.forEach((k, l) => { I.bindings['lane' + l] = k; });
  I.bindings.go = ['Space', 'Enter', 'Pad0'];
  I.setTouchButtons([0, 1, 2, 3].map((l) => ({ label: ['◀', '▼', '▲', '▶'][l], action: 'lane' + l })), { stick: false });

  await game.boot({ models: {}, sounds: {} });
  game.audio.stopMusic && game.audio.stopMusic(); game.audio._wantMusic = null;
  game.applyLook('night', { fog: 0, exposure: 1.0, hemi: 0.4 });
  game.scene.traverse((o) => { if (o.name === 'sky_dome') o.visible = false; });
  game.camera.far = 900; game.camera.updateProjectionMatrix();
  const stage = new Neon(game, { colors: [K.lane0, K.lane1, K.lane2, K.lane3], sky: [K.skyTop, K.skyMid, K.skyLow] });
  // the pad for the up lane (W) is the gate's body: it dips when the lane is pressed
  stage.pads[2].g.userData.body = true;
  const band = new Band(game.audio);
  band.onStep = (s) => { if (s.kick) stage.beat(s.sec === 'chorus' ? 1 : 0.7); else if (s.snare) stage.beat(0.45); };

  // pop-ups: judgement word and combo
  const pop = document.createElement('div'); pop.style.cssText = 'position:fixed;left:50%;top:44%;transform:translate(-50%,-50%);font:900 34px system-ui,sans-serif;letter-spacing:.14em;pointer-events:none;z-index:6;text-shadow:0 0 18px currentColor;transition:opacity .25s,transform .25s;opacity:0';
  const combo = document.createElement('div'); combo.style.cssText = 'position:fixed;left:50%;top:21%;transform:translateX(-50%);font:900 56px system-ui,sans-serif;color:#fff;pointer-events:none;z-index:6;text-shadow:0 0 22px #ff3ac8,0 0 4px #fff;opacity:0';
  document.body.append(pop, combo);
  const COLORS = { perfect: '#ffffff', great: '#3ae0ff', good: '#ffe03a', miss: '#ff4a6a', break: '#ff4a6a' };
  const showPop = (kind) => { pop.textContent = kind.toUpperCase(); pop.style.color = COLORS[kind]; pop.style.opacity = 1; pop.style.transform = 'translate(-50%,-50%) scale(1.15)'; clearTimeout(showPop.t); setTimeout(() => { pop.style.transform = 'translate(-50%,-50%) scale(1)'; }, 60); showPop.t = setTimeout(() => { pop.style.opacity = 0; }, 450); };
  // song select cards
  const sel = document.createElement('div'); sel.style.cssText = 'position:fixed;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:18px;pointer-events:none;z-index:7;font-family:system-ui,sans-serif;color:#fff'; const showSel = (on) => { sel.style.display = on ? 'flex' : 'none'; }; showSel(false); document.body.append(sel);
  const drawSelect = () => {
    sel.innerHTML = `<div style="font:900 30px system-ui;letter-spacing:.3em;text-shadow:0 0 18px ${K.accent}">SELECT TRACK</div><div style="display:flex;gap:14px;flex-wrap:wrap;justify-content:center;padding:0 16px">${SONGS.map((s, i) => `<div style="width:min(200px,28vw);padding:16px;border-radius:14px;background:#0a0420cc;border:2px solid ${i === pick ? K.accent2 : '#ffffff22'};box-shadow:${i === pick ? `0 0 26px ${K.accent2}` : 'none'};transform:scale(${i === pick ? 1.06 : 1})"><div style="font:800 18px system-ui">${s.name}</div><div style="opacity:.7;margin-top:6px">${s.bpm} BPM</div><div style="margin-top:8px;color:${K.lane2}">${'★'.repeat(i + 2)}</div></div>`).join('')}</div><div style="display:flex;gap:10px">${DIFFS.map((d, i) => `<span style="padding:6px 14px;border-radius:999px;border:2px solid ${i === dpick ? K.accent : '#ffffff33'};background:${i === dpick ? K.accent + '44' : 'transparent'};font-weight:800;letter-spacing:.1em">${d.toUpperCase()}</span>`).join('')}</div><div style="opacity:.75;letter-spacing:.08em">A / D track · W / S difficulty · SPACE to play</div>`;
  };

  let pick = Math.max(0, SONGS.findIndex((s) => s.id === K.song)), dpick = Math.max(0, DIFFS.indexOf(K.difficulty));
  let demo = true, autoplay = false, phase = 'menu', phaseT = 0, song = null, notes = [], judge = null, ev = 0, acts = [], ai = 0, held = Array(LANES).fill(false), results = null;
  function startSong(isDemo) {
    demo = isDemo; const def = SONGS[pick]; song = makeSong(def); notes = makeChart(song, DIFFS[dpick]); judge = new Judge(notes, { noFail: K.noFail || isDemo }); ev = 0; held.fill(false); autoplay = false;
    acts = isDemo ? botPlan(notes, { skill: 0.85 }) : []; ai = 0; phase = 'play'; phaseT = 0; showSel(false); results = null;
    band.start(song, { volume: isDemo ? 0.45 : 1, leadIn: isDemo ? 0.5 : 2.2 });
    if (!isDemo) game.ui.banner(`${def.name.toUpperCase()} · ${DIFFS[dpick].toUpperCase()}`, 1600);
  }
  function endSong() {
    band.stop(); phase = 'results'; phaseT = 0; const j = judge, c = j.counts;
    results = { grade: j.grade, acc: j.accuracy, score: j.score, maxCombo: j.maxCombo, c };
    if (demo) return;
    game.score = j.score; game.ui.banner(j.failed ? 'FAILED' : `GRADE ${j.grade}`, 1800);
  }

  const host = new AddonHost({}), addons = new AddonRunner(host);
  host.provide(game.addonCaps()); host.provide({ judge: () => judge, addScore: (n) => { game.score += n; } }); addons.installAll(ADDONS); window.__prosperAddonTest = () => addons.selfTestAll();
  game.hooks.start.push(() => host.emit('start')); game.hooks.over.push((won) => host.emit(won ? 'won' : 'lost'));
  game.hooks.update.push((dt) => addons.update(dt)); game.hooks.state.push(() => ({ addons: addons.report() }));
  game.onStart = () => { game.audio.stopMusic && game.audio.stopMusic(); game.audio._wantMusic = null; band.stop(); demo = false; autoplay = false; judge = null; song = null; notes = []; phase = 'select'; phaseT = 0; showSel(true); drawSelect(); game.score = 0; hud.score.set('0'); hud.acc.set('—'); hud.track.set('choose a track'); hud.energy.set(0.6); };
  const hud = { score: game.ui.chip('tl', 'SCORE', '0'), track: game.ui.chip('tc', 'TRACK', '—'), acc: game.ui.chip('tr', 'ACC', '100%'), energy: game.ui.bar('bottom', 'ENERGY') };

  function tick(dt, live) {
    band.update(dt);
    phaseT += dt;
    // lane keys always dip the pads, whatever the phase
    for (let l = 0; l < LANES; l++) if (!demo) stage.press(l, I.down('lane' + l));
    if (phase === 'select') {
      if (live && (I.pressed('lane0'))) { pick = (pick + SONGS.length - 1) % SONGS.length; drawSelect(); }
      if (live && (I.pressed('lane3'))) { pick = (pick + 1) % SONGS.length; drawSelect(); }
      if (live && I.pressed('lane2')) { dpick = Math.min(2, dpick + 1); drawSelect(); }
      if (live && I.pressed('lane1')) { dpick = Math.max(0, dpick - 1); drawSelect(); }
      if (live && I.pressed('go') && phaseT > 0.3) startSong(false);
      return;
    }
    if (phase !== 'play' || !judge) { if (phase === 'results' && phaseT > (demo ? 2.5 : 3.2)) { if (demo) startSong(true); else { const r = results; r.grade !== 'F' ? game.win(`Grade ${r.grade} · ${(r.acc * 100).toFixed(1)}% · max combo ${r.maxCombo}`, r.score) : game.lose(`Failed at ${(Math.max(0, band.time()) / song.length * 100).toFixed(0)}% · ${r.c.perfect} perfect`, r.score); phase = 'done'; } } return; }
    const t = band.time();
    if (demo || autoplay) { while (ai < acts.length && acts[ai].t <= t) { const a = acts[ai++]; if (a.down) { judge.press(a.lane, a.t); stage.press(a.lane, true); } else { judge.release(a.lane, a.t); stage.press(a.lane, false); } } }
    else if (live) for (let l = 0; l < LANES; l++) { if (I.pressed('lane' + l)) judge.press(l, t - K.offset); if (judge.held[l] && !I.down('lane' + l)) judge.release(l, t - K.offset); }
    judge.update(t);
    for (; ev < judge.events.length; ev++) {
      const e = judge.events[ev];
      if (e.kind === 'perfect' || e.kind === 'great' || e.kind === 'good') { stage.burst(e.lane, e.kind); if (!demo) game.audio.play('click', { volume: 0.05, pitch: 2 }); }
      if (!demo && e.kind !== 'hold') showPop(e.kind);
    }
    for (let l = 0; l < LANES; l++) held[l] = !!judge.held[l];
    const last = notes.length ? notes[notes.length - 1] : { t: 0, len: 0 };
    if (judge.failed || t > Math.max(last.t + last.len + 1.5, song.length - 1)) endSong();
  }

  let fresh = true;
  game.onUpdate = (dt) => { tick(dt, fresh); fresh = false; };
  game.onRender = (dt) => {
    fresh = true;
    if (game.mode === 'menu' || game.mode === 'loading' || (game.mode === 'over' && demo)) { if (phase === 'menu') startSong(true); tick(Math.min(dt, 1 / 30), false); }
    stage.update(dt, { speed: K.speed, held });
    // notes on the highway: z from the time left before each crosses the line
    const t = song ? band.time() : 0, list = [];
    if (judge && (phase === 'play' || phase === 'results')) for (const n of judge.notes) {
      const z = -(n.t - t) * K.speed, zt = -(n.t + n.len - t) * K.speed;
      if (z < -130) break; if (n.len > 0 ? zt > 2 : z > 2) continue;
      const done = n.state !== 'pending' && n.state !== 'holding';
      if (n.len > 0) { if (n.state === 'pending' || n.state === 'holding' || n.state === 'break') list.push({ lane: n.lane, z: n.state === 'holding' ? 0 : z, zTail: zt, held: n.state === 'holding', broken: n.state === 'break', showHead: n.state === 'pending' }); }
      else if (!done) list.push({ lane: n.lane, z, showHead: true });
    }
    stage.drawNotes(list);
    // camera: low behind the line, swaying gently with the music
    const sw = Math.sin(stage.t * 0.6) * 0.25; game.camera.position.set(sw, 3.4 + stage.pulse * 0.05, 6.2); game.camera.lookAt(sw * 0.3, 0.2, -14);
    game.camera.fov = innerWidth / innerHeight < 0.8 ? 78 : 58; game.camera.updateProjectionMatrix();
    combo.style.opacity = judge && !demo && phase === 'play' && judge.combo >= 5 ? 1 : 0; if (judge) combo.textContent = `${judge.combo}`;
    if (game.mode === 'playing' && !demo && judge && song) {
      hud.score.set(judge.score.toLocaleString()); hud.acc.set(`${(judge.accuracy * 100).toFixed(1)}%`); hud.energy.set(judge.health);
      hud.track.set(`${song.def.name} · ${Math.max(0, Math.min(100, Math.round(t / song.length * 100)))}%  x${judge.mult}`);
    }
  };
  game.state = () => ({ mode: game.mode, phase, demo, song: song && song.def.id, diff: DIFFS[dpick], t: song ? +band.time().toFixed(2) : 0, score: judge ? judge.score : 0, combo: judge ? judge.combo : 0, counts: judge ? judge.counts : null, grade: judge ? judge.grade : null });
  window.__rhythm = { phase: () => phase, judge: () => judge, start: (i = pick, d = dpick) => { if (phase === 'select') { pick = i; dpick = d; startSong(false); } return phase; },
    auto: () => { if (phase !== 'play' || demo) return phase; acts = botPlan(notes.filter((n) => n.t > band.time()), { skill: 1 }); ai = 0; autoplay = true; return phase; } };
}
main().catch((e) => { console.error('[rhythm] failed to start', e); const d = document.createElement('pre'); d.style.cssText = 'color:#f66;padding:16px;font:12px monospace'; d.textContent = 'failed to start: ' + (e && e.stack || e); document.body.append(d); });
