// STONE COLD: wiring. The sheet physics, rules, scoring and the planning bot (curling/Curling.js) and the curling hall
// (world/Rink.js) are units; this file owns the delivery (aim at the skip's broom, pick the turn, hold to build weight
// on a meter and release), the slide out of the hack, sweeping (hold while your stone runs, the sweepers brush in
// front of it and the ice sprays), the rival team's turns with their own sweeping, the cameras (down the sheet to aim,
// chasing the stone, over the house as it comes to rest), the HUD (score, end and stone, hammer, a house map, the
// weight meter), sounds (rumble, clacks, brushing, applause) and the attract mode where two bot teams play behind the menu.
import * as THREE from 'three';
import { Game, defineKnobs } from '../runtime/index.js';
import { AddonHost, AddonRunner } from '../addons/host.js';
import { ADDONS } from '../addons/index.js';
import { S, Match, path, speedFor, botShot, botSweep, mulberry, dist, inHouse, scoreEnd } from '../curling/Curling.js';
import { Rink, Z, HACK, buildBroom } from '../world/Rink.js';

async function main() {
  const CFG = await fetch('asset_manifest/config.json').then((r) => r.json()).catch(() => ({}));
  const K = defineKnobs({ id: 'curling3d', title: 'STONE COLD', ends: 3, stones: 6, rivalSkill: 0.65, pace: 2, guide: true, team: 'RED', rival: 'YELLOW', c0: '#d8262e', c1: '#f2c418', house: '#1a5ad8', accent: '#4ac8ff', accent2: '#d8262e', ...CFG },
    { ends: { min: 1, max: 10, int: true }, stones: { min: 2, max: 8, int: true }, rivalSkill: { min: 0, max: 1 }, pace: { min: 1, max: 4 } });

  const game = new Game({
    title: K.title, subtitle: `Curling in the hall. Call the line with the skip's broom, choose the turn, set the weight and sweep it home. ${K.ends} ends, ${K.stones} stones a team.`,
    help: [['A D / ← →', 'move the skip\'s broom (aim)'], ['Q · E', 'counter-clockwise · clockwise turn'], ['hold SPACE / W, release', 'set the weight and deliver'], ['hold SPACE / W', 'sweep your running stone'], ['ESC', 'pause']],
    theme: { accent: K.accent, accent2: K.accent2, bg: '#0a1020' }, bestKey: 'curling3d', bloom: 0.12,
  });
  const I = game.input;
  I.bindings.throw = ['Space', 'KeyW', 'ArrowUp', 'Mouse0', 'Pad0']; I.bindings.spinL = ['KeyQ', 'Pad4']; I.bindings.spinR = ['KeyE', 'Pad5'];
  I.setTouchButtons([{ label: 'THROW / SWEEP', action: 'throw' }, { label: '↺', action: 'spinL' }, { label: '↻', action: 'spinR' }], { stick: true });

  const AU = 'asset_manifest/audio/', sounds = { clack: 'impactMining_001', clack2: 'impactMining_003', brush1: 'footstep_snow_000', brush2: 'footstep_snow_002', release: 'footstep_concrete_000', turn: 'tick_002', bad: 'error_004', point: 'confirmation_001', win: 'jingles_HIT05', lose: 'jingles_NES14', end: 'jingles_STEEL00' };
  for (const k of Object.keys(sounds)) sounds[k] = AU + sounds[k] + '.ogg';
  const C = 'asset_manifest/assets3d/chars/', models = { t0: C + 'character-male-b.glb', s0: C + 'character-female-a.glb', t1: C + 'character-male-e.glb', s1: C + 'character-female-c.glb' };
  await game.boot({ models, sounds });
  game.scene.traverse((o) => { if (o.name === 'sky_dome' || o.isLight) o.visible = false; });
  game.scene.fog = new THREE.Fog(0x0a0e18, 30, 70); game.scene.background = new THREE.Color(0x0a0e18);
  game.camera.far = 200; game.camera.updateProjectionMatrix();
  game.audio.stopMusic(); game.audio._wantMusic = null;
  const rink = new Rink(game, { c0: K.c0, c1: K.c1, house: K.house, title: K.title, names: [K.team, K.rival], ends: K.ends });

  // two teams of three: a thrower and two sweepers with brooms
  const fig = (key) => { const m = game.assets.model(key, { height: 1.75 }); game.scene.add(m); const an = game.assets.animator(m); an.play('idle'); m.traverse((o) => { if (o.isMesh) o.castShadow = true; }); return { m, an, anim: 'idle' }; };
  const teams = [0, 1].map((t) => ({ thrower: fig('t' + t), sweepers: [fig('s' + t), fig('s' + t)], brooms: [buildBroom(t ? K.c1 : K.c0), buildBroom(t ? K.c1 : K.c0)] }));
  teams.forEach((T) => T.brooms.forEach((b) => game.scene.add(b)));
  teams[0].thrower.m.userData.body = true;
  const skip = fig('s0'), skipBroom = buildBroom(K.c0); game.scene.add(skipBroom);
  const anim = (f, a, o) => { if (f.anim !== a) { f.an.play(a, o); f.anim = a; } };

  // aiming guide: the curl of a draw-weight stone along the called line
  const guideGeo = new THREE.BufferGeometry(), guide = new THREE.Points(guideGeo, new THREE.PointsMaterial({ size: 0.07, color: 0x6ad8ff, transparent: true, opacity: 0.8, depthWrite: false })); guide.frustumCulled = false; game.scene.add(guide);
  const ring = new THREE.Mesh(new THREE.RingGeometry(0.16, 0.2, 32), new THREE.MeshBasicMaterial({ color: 0x6ad8ff, transparent: true, opacity: 0.8, depthWrite: false })); ring.rotation.x = -Math.PI / 2; game.scene.add(ring);

  let m = null, demo = true, rng = mulberry(3), plan = null, aimX = 0, spin = 1, charge = 0, charging = false, chargeT = 0, phase = 'idle', phaseT = 0, slideY = HACK, throwerY = HACK - 0.5, pending = null, sweeping = false, brushT = 0, lastSettle = 0, scoredT = 0, overT = 0;
  function newMatch(isDemo) {
    demo = isDemo; m = new Match({ ends: isDemo ? 1 : K.ends, stones: isDemo ? 4 : K.stones, seed: (Math.random() * 1e6) | 0, hammer: isDemo ? null : 1 });
    rink.clearStones(); rink.setBoard(m.endScores, m.score, m.hammer, m.end); m.events.length = 0; phase = 'idle'; phaseT = 0; overT = 0; plan = null; aimX = 0; spin = 1; charging = false; charge = 0;
  }
  newMatch(true);
  const snd = (k, o = {}) => game.audio.play(k, { volume: (o.volume ?? 0.5) * (demo ? 0.12 : 1), pitch: o.pitch ?? 1, pan: o.pan ?? 0 });

  // the stone's rumble down the ice and the crowd's applause, synthesised
  let rumble = null;
  function ensureRumble() {
    const ctx = game.audio.ctx; if (rumble || !ctx || !game.audio.sfxBus) return;
    const n = ctx.sampleRate * 2, b = ctx.createBuffer(1, n, ctx.sampleRate), d = b.getChannelData(0); let last = 0; for (let i = 0; i < n; i++) { last = last * 0.97 + (Math.random() * 2 - 1) * 0.03; d[i] = last * 6; }
    const s = ctx.createBufferSource(); s.buffer = b; s.loop = true; const f = ctx.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 220; const g = ctx.createGain(); g.gain.value = 0; s.connect(f); f.connect(g); g.connect(game.audio.sfxBus); s.start(); rumble = { g, f };
  }
  let clapBuf = null;
  function applause(level, dur = 2.5) {
    const ctx = game.audio.ctx; if (!ctx || !game.audio.sfxBus || level <= 0 || demo) return;
    if (!clapBuf) { const n = ctx.sampleRate * 3; clapBuf = ctx.createBuffer(1, n, ctx.sampleRate); const d = clapBuf.getChannelData(0); for (let c = 0; c < 1400; c++) { const at = Math.floor(Math.random() * (n - 2000)), a = 0.3 + Math.random() * 0.7, len = 300 + Math.random() * 500; for (let i = 0; i < len; i++) d[at + i] += (Math.random() * 2 - 1) * a * Math.exp(-i / (len * 0.25)); } }
    const s = ctx.createBufferSource(); s.buffer = clapBuf; s.loop = true; const f = ctx.createBiquadFilter(); f.type = 'bandpass'; f.frequency.value = 1800; f.Q.value = 0.5; const g = ctx.createGain(), t = ctx.currentTime;
    g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.3 * level, t + 0.25); g.gain.setValueAtTime(0.3 * level, t + dur * 0.5); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    s.connect(f); f.connect(g); g.connect(game.audio.sfxBus); s.start(); s.stop(t + dur + 0.1); rink.cheer = Math.max(rink.cheer, level * 2);
  }

  // weight: the meter maps to where a straight stone would stop, then to hitting weight
  const weightOf = (c) => c <= 0.7 ? speedFor(17 + (c / 0.7) * 15) : speedFor(32) + (c - 0.7) / 0.3 * (4.0 - speedFor(32));
  const zoneOf = (c) => { if (c > 0.85) return 'PEEL'; if (c > 0.7) return 'HIT'; const d = 17 + (c / 0.7) * 15; return d < S.HOG + 0.2 ? 'HOG' : d < S.TEE - S.HOUSE ? 'GUARD' : d < S.BACK ? 'HOUSE' : 'BACK'; };

  // HUD: chips, a house map and the weight meter
  const hud = { score: game.ui.chip('tl', 'SCORE', '0 – 0'), end: game.ui.chip('tc', 'END', '1'), hammer: game.ui.chip('tr', 'HAMMER', ''), info: game.ui.chip('bottom', 'TURN', '') };
  const map = document.createElement('canvas'); map.width = map.height = 220; map.style.cssText = 'position:fixed;right:14px;top:64px;width:132px;height:132px;z-index:5;pointer-events:none;border-radius:50%;box-shadow:0 4px 18px #0008;display:none'; document.body.append(map);
  const meter = document.createElement('div'); meter.style.cssText = 'position:fixed;left:50%;bottom:76px;transform:translateX(-50%);width:min(420px,80vw);height:22px;z-index:5;pointer-events:none;display:none;border-radius:11px;overflow:hidden;box-shadow:0 2px 12px #0008;background:linear-gradient(90deg,#3a3a48 0 12%,#2a7a4a 12% 30%,#1a5ad8 30% 61%,#7a3a8a 61% 70%,#c8862a 70% 85%,#c8262a 85% 100%)';
  meter.innerHTML = '<div style="position:absolute;inset:0;display:flex;font:700 10px system-ui,sans-serif;color:#fff;letter-spacing:.08em;align-items:center"><span style="width:12%;text-align:center">HOG</span><span style="width:18%;text-align:center">GUARD</span><span style="width:31%;text-align:center">HOUSE</span><span style="width:9%;text-align:center">BACK</span><span style="width:15%;text-align:center">HIT</span><span style="width:15%;text-align:center">PEEL</span></div><div id="cmark" style="position:absolute;top:-3px;bottom:-3px;width:4px;background:#fff;box-shadow:0 0 8px #fff;left:0"></div>';
  document.body.append(meter); const mark = meter.querySelector('#cmark');
  function drawMap() {
    const x = map.getContext('2d'), w = 220, c = w / 2, k = c / (S.HOUSE + 0.35); x.clearRect(0, 0, w, w); x.fillStyle = '#e8f0f6'; x.beginPath(); x.arc(c, c, c, 0, 7); x.fill();
    const rr = (r, col) => { x.fillStyle = col; x.beginPath(); x.arc(c, c, r * k, 0, 7); x.fill(); }; rr(S.HOUSE, K.house); rr(S.R12, '#f4f8fb'); rr(S.R4, K.c0 === K.house ? '#d8262e' : '#d8262e'); rr(S.BUTTON, '#f4f8fb');
    x.strokeStyle = '#0006'; x.lineWidth = 1; x.beginPath(); x.moveTo(0, c); x.lineTo(w, c); x.moveTo(c, 0); x.lineTo(c, w); x.stroke();
    const [st, n] = scoreEnd(m.stones), inH = m.stones.filter((s) => s.live && inHouse(s)).sort((a, b) => dist(a) - dist(b));
    for (const s of m.stones) { if (!s.live) continue; const px = c + s.x * k, py = c - (s.y - S.TEE) * k; if (Math.hypot(px - c, py - c) > c + 10) continue; x.fillStyle = '#555'; x.beginPath(); x.arc(px, py, S.r * k, 0, 7); x.fill(); x.fillStyle = s.team ? K.c1 : K.c0; x.beginPath(); x.arc(px, py, S.r * k * 0.62, 0, 7); x.fill(); const i = inH.indexOf(s); if (st !== null && i >= 0 && i < n) { x.strokeStyle = '#fff'; x.lineWidth = 3; x.beginPath(); x.arc(px, py, S.r * k + 3, 0, 7); x.stroke(); } }
  }

  const host = new AddonHost({}), addons = new AddonRunner(host);
  host.provide(game.addonCaps()); host.provide({ match: () => m, addScore: (n) => { game.score += n; } }); addons.installAll(ADDONS); window.__prosperAddonTest = () => addons.selfTestAll();
  game.hooks.start.push(() => host.emit('start')); game.hooks.over.push((won) => host.emit(won ? 'won' : 'lost'));
  game.hooks.update.push((dt) => addons.update(dt)); game.hooks.state.push(() => ({ addons: addons.report() }));
  game.onStart = () => { newMatch(false); game.score = 0; ensureRumble(); game.ui.banner(`END 1 · ${K.rival} HAS THE HAMMER`, 1600); };

  function handleEvents() {
    for (const e of m.events) {
      const k = e[0];
      if (k === 'clack') { const v = e[1]; snd(Math.random() < 0.5 ? 'clack' : 'clack2', { volume: Math.min(0.9, 0.15 + v * 0.3), pitch: 0.9 + Math.random() * 0.2, pan: e[2] / 3 }); if (v > 1.5) applause(0.4, 1.6); }
      else if (k === 'out') { /* stones fade out */ }
      else if (k === 'hogged') { snd('bad', { volume: 0.4 }); if (!demo) game.ui.toast('Hogged: the stone must clear the far hog line', 1600); }
      else if (k === 'fgz') { snd('bad', { volume: 0.5 }); if (!demo) game.ui.banner('FREE GUARD ZONE · STONES RESET', 1600); }
      else if (k === 'scored') {
        const [, t, n, sc] = e; rink.setBoard(m.endScores, sc, m.hammer, m.end); snd(t === 0 ? 'end' : t === 1 ? 'turn' : 'turn', { volume: 0.6 }); applause(n ? 0.5 + n * 0.25 : 0.2, 3);
        if (!demo) game.ui.banner(t === null ? 'BLANK END · HAMMER KEPT' : `${t === 0 ? K.team : K.rival} SCORES ${n}`, 2200);
        scoredT = 0;
      }
      else if (k === 'extra') { if (!demo) game.ui.banner('ALL SQUARE · EXTRA END', 1800); }
      else if (k === 'over') snd(e[1] === 0 ? 'win' : 'lose', { volume: 0.7 });
    }
    m.events.length = 0;
  }

  /** One delivery: the thrower slides from the hack and lets go at the near hog line. */
  function deliver(angle, speed, sp) { pending = { angle, speed, spin: sp }; phase = 'slide'; phaseT = 0; slideY = HACK; snd('release', { volume: 0.3, pitch: 0.7 }); }

  function tick(dt, live) {
    if (!m) return;
    const pace = demo ? 3 : K.pace;
    if (m.over) { overT += dt; if (demo && overT > 3) newMatch(true); else if (!demo && overT > 2.5 && game.mode === 'playing') { const s = m.stats, msg = `${m.score[0]} – ${m.score[1]} · ${s.counted[0]} counted · ${s.steals[0]} stolen · ${s.buttons[0]} on the button`; game.score = m.score[0] * 100 + Math.max(0, m.score[0] - m.score[1]) * 50 + s.buttons[0] * 25 + s.steals[0] * 25; m.winner === 0 ? game.win(`You win ${msg}`, game.score) : game.lose(`${K.rival} wins ${msg}`, game.score); } return; }
    if (m.state === 'scored') { scoredT += dt; if (scoredT > (demo ? 2 : 3.2)) { m.nextEnd(); rink.clearStones(); rink.setBoard(m.endScores, m.score, m.hammer, m.end); phase = 'idle'; if (!demo && !m.over) game.ui.banner(`END ${m.end + 1} · ${m.hammer === 0 ? K.team : K.rival} HAS THE HAMMER`, 1500); } handleEvents(); return; }
    const mine = !demo && m.turn === 0 && !window.__curlBot;
    if (m.state === 'aim' && phase === 'idle') {
      phaseT += dt;
      if (mine) {
        const mv = I.axis('move'); aimX = Math.max(-2.2, Math.min(2.2, aimX + mv.x * 1.6 * dt));
        if (live && I.pressed('spinL')) { spin = -1; snd('turn', { volume: 0.3, pitch: 0.8 }); } if (live && I.pressed('spinR')) { spin = 1; snd('turn', { volume: 0.3, pitch: 1.2 }); }
        if (I.down('throw') && phaseT > 0.4) { if (!charging) { charging = true; chargeT = 0; } chargeT += dt; const p = (chargeT / 1.5) % 2; charge = p < 1 ? p : 2 - p; }
        else if (charging) { charging = false; deliver(Math.atan2(aimX, S.TEE), weightOf(charge), spin); }
      } else if (phaseT > (demo ? 0.6 : 1.4)) {
        const sh = botShot(m, m.turn, { skill: demo ? 0.8 : m.turn === 0 ? 0.8 : K.rivalSkill, r: rng }); plan = sh.plan; aimX = Math.tan(sh.angle) * S.TEE; spin = sh.spin;
        deliver(sh.angle, sh.speed, sh.spin);
      }
    } else if (phase === 'slide') {
      phaseT += dt * pace * 0.8; slideY = HACK + Math.min(1, phaseT / 2.4) ** 0.8 * -HACK;
      if (phaseT >= 2.4) { const p = pending; pending = null; m.throw(p.angle, p.speed, p.spin); phase = 'run'; phaseT = 0; if (mine) plan = null; }
    } else if (m.state === 'moving') {
      const isMine = m.flying && m.flying.team === 0 && !demo && !window.__curlBot;
      sweeping = isMine ? I.down('throw') : botSweep(m, plan);
      m.step(dt * pace, sweeping); phaseT += dt;
      if (sweeping && m.flying) { brushT -= dt * pace; if (brushT <= 0) { brushT = 0.22; snd(Math.random() < 0.5 ? 'brush1' : 'brush2', { volume: 0.25, pitch: 1.3 + Math.random() * 0.2 }); } rink.sprayAt(m.flying.x, m.flying.y + 0.35, 2); }
      if (m.state !== 'moving') { lastSettle = 0; phase = 'settle'; phaseT = 0; }
    } else if (phase === 'settle') {
      phaseT += dt; if (phaseT > (demo ? 0.8 : 1.4)) { phase = 'idle'; phaseT = 0; if (m.state === 'aim' && !demo) { snd('turn', { volume: 0.25 }); } }
    }
    handleEvents();
    if (!demo) game.score = m.score[0] * 100;
  }

  // per-frame placement of the people: the throwing team at the near end, the other team waiting by the far house
  const up = new THREE.Vector3(0, 1, 0), dir = new THREE.Vector3(), tmp = new THREE.Vector3();
  function place(dt) {
    const throwing = m.state === 'moving' ? (m.flying ? m.flying.team : m.turn) : m.turn, fl = m.flying;
    teams.forEach((T, t) => {
      const th = T.thrower, active = t === throwing;
      if (active && phase === 'slide') { throwerY = slideY - 0.35; th.m.position.set(-0.12, -0.3, Z(throwerY)); th.m.rotation.y = Math.PI; anim(th, 'interact-right'); }
      else if (active && (phase === 'run' || phase === 'settle')) { throwerY += Math.max(0, 2.2 - throwerY) * Math.min(1, dt * 1.5); th.m.position.set(-0.12, Math.min(0, th.m.position.y + dt * 0.4), Z(throwerY)); th.m.rotation.y = Math.PI; anim(th, th.m.position.y < -0.05 ? 'interact-right' : 'idle'); }
      else if (active) { throwerY = HACK - 0.5; th.m.position.set(-0.12, 0, Z(throwerY)); th.m.rotation.y = Math.PI; anim(th, 'idle'); }
      else { th.m.position.set(3.0, 0, Z(S.BACK + 1.2 + t * 0.5)); th.m.rotation.y = -Math.PI / 2; anim(th, 'idle'); }
      T.sweepers.forEach((sw, i) => {
        const side = i ? 1 : -1, br = T.brooms[i];
        if (active && fl && m.state === 'moving') {
          const v = Math.hypot(fl.vx, fl.vy), ahead = 0.95 + i * 0.45; sw.m.position.set(fl.x + side * 0.7, 0, Z(fl.y + ahead)); sw.m.rotation.y = side < 0 ? Math.PI / 2 + Math.PI : Math.PI / 2; sw.m.rotation.y = side < 0 ? -Math.PI / 2 : Math.PI / 2;
          anim(sw, v * (demo ? 3 : K.pace) > 4 ? 'sprint' : v > 0.05 ? 'walk' : 'idle', { speed: Math.min(1.6, 0.6 + v * 0.4) });
          const wig = sweeping ? Math.sin(game.clock?.elapsedTime * 20 || performance.now() / 50 + i * 2) * 0.12 : 0;
          br.position.set(fl.x + wig, sweeping ? 0 : 0.12, Z(fl.y + 0.3 + i * 0.22));
        } else if (active) { sw.m.position.set(side * (S.W + 0.75), 0, Z(-2 - i * 1.5)); sw.m.rotation.y = side < 0 ? -Math.PI / 2 : Math.PI / 2; anim(sw, 'idle'); br.position.set(side * (S.W + 0.45), 0, Z(-2.2 - i * 1.5)); }
        else { sw.m.position.set(-3.0 + i * 0.6, 0, Z(S.BACK + 1.0 + i * 0.4)); sw.m.rotation.y = Math.PI / 2; anim(sw, 'idle'); br.position.set(-2.7 + i * 0.6, 0, Z(S.BACK + 0.8 + i * 0.4)); }
        // the broom leans from its pad to the sweeper's hands
        tmp.copy(sw.m.position).add(new THREE.Vector3(0, 1.0, 0)); dir.subVectors(tmp, br.position).normalize(); br.quaternion.setFromUnitVectors(up, dir);
      });
    });
    // the skip stands in the far house holding the broom where the shot is called
    const aiming = m.state === 'aim' || phase === 'slide';
    if (aiming) skip.m.position.set(aimX + 0.35, 0, Z(S.TEE + 0.55)); else skip.m.position.lerp(tmp.set(0.4, 0, Z(S.BACK + 1.4)), Math.min(1, dt * 2)); skip.m.rotation.y = 0; anim(skip, 'idle');
    if (aiming) skipBroom.position.set(aimX, 0.02, Z(S.TEE)); else skipBroom.position.set(skip.m.position.x - 0.3, 0.02, skip.m.position.z - 0.4); tmp.set(skip.m.position.x - 0.05, 1.05, skip.m.position.z - 0.15); dir.subVectors(tmp, skipBroom.position).normalize(); skipBroom.quaternion.setFromUnitVectors(up, dir);
    // the guide: a draw-weight path along the called line with the chosen turn
    const show = aiming && K.guide && !demo && m.turn === 0;
    guide.visible = ring.visible = show;
    if (show) { const pts = path(Math.atan2(aimX, S.TEE), charging ? weightOf(charge) : speedFor(S.TEE), spin, false, S.END); const a = new Float32Array(pts.length * 3); pts.forEach((p, i) => { a[i * 3] = p[0]; a[i * 3 + 1] = 0.01; a[i * 3 + 2] = Z(p[1]); }); guideGeo.setAttribute('position', new THREE.BufferAttribute(a, 3)); const e = pts[pts.length - 1]; ring.position.set(e[0], 0.012, Z(e[1])); }
  }

  let fresh = true; const camPos = new THREE.Vector3(), look = new THREE.Vector3(), lookS = new THREE.Vector3(0, 0, -20);
  game.onUpdate = (dt) => { tick(dt, fresh); fresh = false; };
  game.onRender = (dt) => {
    fresh = true;
    if (game.mode === 'menu' || game.mode === 'loading' || (game.mode === 'over' && demo)) tick(Math.min(dt, 1 / 30), false);
    if (!m) return;
    rink.syncStones(m.stones, dt * (demo ? 3 : K.pace)); place(dt);
    const fl = m.flying, portrait = innerWidth / innerHeight < 0.8; let fov = 40;
    // cameras: down the sheet to aim; chasing the stone; over the house as it settles
    if (game.mode === 'menu' || game.mode === 'loading') { const a = rink.t * 0.06; camPos.set(Math.sin(a) * 9, 4.5, Z(S.TEE) + Math.cos(a) * 9); look.set(0, 0, Z(S.TEE)); fov = 45; }
    else if (phase === 'slide') { camPos.set(1.5, 2.7, Z(slideY - 3.8)); look.set(0, 0.2, Z(slideY + 7)); fov = portrait ? 62 : 46; }
    else if (fl && m.state === 'moving' && fl.y < S.HOG - 1) { camPos.set(fl.x * 0.6 + 1.6, 3.2, Z(fl.y - 4.4)); look.set(fl.x, 0, Z(fl.y + 5)); fov = portrait ? 64 : 48; }
    else if ((fl && m.state === 'moving') || phase === 'settle' || m.state === 'scored') { camPos.set(0, portrait ? 12 : 10.5, Z(S.TEE - (portrait ? 2.6 : 3.6))); look.set(0, 0, Z(S.TEE - 0.2)); fov = portrait ? 56 : 36; }
    else { camPos.set(0, 1.55, Z(HACK - 2.4)); look.set(aimX * 0.5, 0, Z(S.TEE - 1.5)); fov = portrait ? 34 : 20; }
    game.camera.position.lerp(camPos, Math.min(1, dt * 3)); lookS.lerp(look, Math.min(1, dt * 4)); game.camera.lookAt(lookS);
    if (Math.abs(game.camera.fov - fov) > 0.05) { game.camera.fov += (fov - game.camera.fov) * Math.min(1, dt * 3); game.camera.updateProjectionMatrix(); }
    rink.update(dt, fl ? { x: fl.x, z: Z(fl.y) } : { x: 0, z: Z(S.TEE - 2) });
    // rumble follows the running stone's speed
    if (rumble) { const v = fl && m.state === 'moving' ? Math.hypot(fl.vx, fl.vy) : 0; rumble.g.gain.value += ((game.mode === 'playing' ? Math.min(0.35, v * 0.12) : 0) - rumble.g.gain.value) * Math.min(1, dt * 6); rumble.f.frequency.value = 140 + v * 60; }
    const playing = game.mode === 'playing' && !demo; map.style.display = playing ? 'block' : 'none'; meter.style.display = playing && m.turn === 0 && m.state === 'aim' && phase === 'idle' ? 'block' : 'none';
    if (playing) {
      drawMap(); mark.style.left = `calc(${(charge * 100).toFixed(1)}% - 2px)`;
      hud.score.set(`${K.team} ${m.score[0]} – ${m.score[1]} ${K.rival}`); hud.end.set(`${Math.min(m.end + 1, Math.max(K.ends, m.end + 1))}/${K.ends} · stone ${Math.min(m.shot + 1, m.perTeam * 2)}/${m.perTeam * 2}`); hud.hammer.set(m.hammer === 0 ? K.team : K.rival);
      hud.info.set(m.state === 'moving' ? (m.flying && m.flying.team === 0 ? (sweeping ? 'SWEEPING!' : 'hold SPACE to sweep') : `${K.rival} delivering`) : m.turn === 0 ? `${spin > 0 ? '↻ clockwise' : '↺ counter'} · ${charging ? zoneOf(charge) : 'hold SPACE for weight'} · you have ${m.stonesLeft(0)} left` : `${K.rival} to throw · ${m.stonesLeft(1)} left`);
    }
  };
  game.state = () => ({ mode: game.mode, demo, score: m && m.score.slice(), end: m && m.end, shot: m && m.shot, state: m && m.state, phase, over: m && m.over, winner: m && m.winner, stones: m && m.stones.filter((s) => s.live).length, thrower: { z: +teams[0].thrower.m.position.z.toFixed(2) } });
  window.__curling = { match: () => m, bot: (on = true) => { window.__curlBot = on; } };
}
main().catch((e) => { console.error('[curling] failed to start', e); const d = document.createElement('pre'); d.style.cssText = 'color:#f66;padding:16px;font:12px monospace'; d.textContent = 'failed to start: ' + (e && e.stack || e); document.body.append(d); });
