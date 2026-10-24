// BULLSEYE: wiring. Board scoring, the throw, x01 legs and the match, the checkout planner and the bot (darts/Darts.js)
// and the pub (world/Pub.js) are units; this file owns the throw from the oche (aim on the board with the hand's
// sway, a held draw with a swinging power marker, release, the dart's flight and thunk), the rival's visits seen from
// beside the oche, collecting darts, the chalked scores and checkout hints, a pub murmur that cheers a 180, sounds,
// the HUD, and the attract mode where two bots play a leg behind the menu.
import * as THREE from 'three';
import { Game, defineKnobs } from '../runtime/index.js';
import { AddonHost, AddonRunner } from '../addons/host.js';
import { ADDONS } from '../addons/index.js';
import { BOARD, score, target, land, sway, Match, plan, botDart } from '../darts/Darts.js';
import { Pub, buildDart } from '../world/Pub.js';

async function main() {
  const CFG = await fetch('asset_manifest/config.json').then((r) => r.json()).catch(() => ({}));
  const K = defineKnobs({ id: 'darts3d', title: 'BULLSEYE', start: 501, legs: 2, rivalSkill: 0.55, sway: 0.008, scatter: 0.004, sweet: 0.08, hints: true, you: 'YOU', rival: 'BIG DAVE', neon: 'BULLSEYE', pubName: 'THE OCHE & ARROWS', wall: '#6b3a2a', flights: '#e8342a', rivalFlights: '#2a8ae8', accent: '#f0c040', accent2: '#e8342a', ...CFG },
    { start: { choices: [301, 501, 701] }, legs: { min: 1, max: 7, int: true }, rivalSkill: { min: 0, max: 1 }, sway: { min: 0, max: 0.03 }, scatter: { min: 0, max: 0.02 }, sweet: { min: 0.03, max: 0.2 } });
  const H = BOARD.height, OCHE = BOARD.oche;

  const game = new Game({
    title: K.title, subtitle: `${K.start} double-out against ${K.rival}, first to ${K.legs} leg${K.legs > 1 ? 's' : ''}. Hit a double (or the bull) to finish exactly.`,
    help: [['MOUSE / W A S D', 'aim'], ['HOLD SPACE', 'draw back, release in the green'], ['ESC', 'pause']],
    theme: { accent: K.accent, accent2: K.accent2, bg: '#140e0a' }, bestKey: 'darts3d', bloom: 0.25,
  });
  const I = game.input;
  I.bindings.throw = ['Space', 'Mouse0', 'Pad0'];
  I.setTouchButtons([{ label: 'THROW', action: 'throw' }], { stick: true });

  const AU = 'asset_manifest/audio/', sounds = { thunk: 'impactPlank_medium_000', thunk2: 'impactPlank_medium_002', wire: 'impactMetal_light_001', floor: 'impactGeneric_light_002', bust: 'error_007', chalk: 'scratch_001', collect: 'handleSmallLeather', game: 'jingles_SAX02', ton: 'confirmation_002', max: 'jingles_HIT00', win: 'jingles_HIT02', lose: 'jingles_NES14' };
  for (const k of Object.keys(sounds)) sounds[k] = AU + sounds[k] + '.ogg';
  const models = { rival: 'asset_manifest/assets3d/chars/character-male-e.glb' };
  await game.boot({ models, sounds });
  game.applyLook('night', { fog: [0x140e0a, 0.02], exposure: 0.95, sun: [0xffd8a8, 0.4, [0.3, 1, 0.8]], hemi: 0.8, sky: 0x3a2618, ground: 0x1a100a });
  game.scene.traverse((o) => { if (o.name === 'sky_dome') o.visible = false; });
  game.scene.background = new THREE.Color(0x140e0a);
  game.camera.near = 0.02; game.camera.updateProjectionMatrix();

  const pub = new Pub(game, { wall: K.wall, neon: K.neon, pubName: K.pubName });
  const rival = game.assets.model('rival', { height: 1.78 }); game.scene.add(rival); const ranim = game.assets.animator(rival); ranim.play('idle');
  // the reticle on the board face is the player's body for the play gate
  const ret = new THREE.Group(); ret.userData.body = true; game.scene.add(ret);
  { const m = new THREE.MeshBasicMaterial({ color: K.accent, transparent: true, opacity: 0.95, depthTest: false }); const ring = new THREE.Mesh(new THREE.RingGeometry(0.009, 0.0125, 24), m); ring.renderOrder = 11; ret.add(ring); for (const [x, y] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const t = new THREE.Mesh(new THREE.PlaneGeometry(x ? 0.012 : 0.002, y ? 0.012 : 0.002), m); t.position.set(x * 0.02, y * 0.02, 0); t.renderOrder = 11; ret.add(t); } }
  const hand = buildDart(K.flights); game.camera.add(hand); game.scene.add(game.camera); hand.scale.setScalar(1);
  const flying = []; // darts in the air or in the board: { mesh, from, to, t, T, done, falls }

  // power meter beside the reticle: a marker that swings up and down while the throw is drawn
  const meter = document.createElement('div'); meter.style.cssText = 'position:fixed;left:calc(50% + 120px);top:calc(50% - 90px);width:14px;height:180px;border-radius:7px;background:#000a;border:2px solid #fff3;pointer-events:none;z-index:5';
  const sweet = document.createElement('div'), mark = document.createElement('div');
  sweet.style.cssText = `position:absolute;left:0;right:0;top:${(0.5 - K.sweet) * 100}%;height:${K.sweet * 200}%;background:#3ae07a88`; mark.style.cssText = 'position:absolute;left:-5px;right:-5px;height:4px;background:#fff;border-radius:2px;box-shadow:0 0 8px #fff';
  meter.append(sweet, mark); document.body.append(meter); meter.hidden = true;

  // a pub murmur (band-passed noise) that swells for big scores
  let bed = null, roar = 0;
  function murmur(level) {
    const ctx = game.audio.ctx; if (!ctx || !game.audio.sfxBus) return;
    if (!bed) { const b = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate), d = b.getChannelData(0); let l = 0; for (let i = 0; i < d.length; i++) { l = l * 0.7 + (Math.random() * 2 - 1) * 0.3; d[i] = l * (0.7 + 0.3 * Math.sin(i / 3000)); } const s = ctx.createBufferSource(); s.buffer = b; s.loop = true; const f = ctx.createBiquadFilter(); f.type = 'bandpass'; f.frequency.value = 500; f.Q.value = 0.8; const g = ctx.createGain(); g.gain.value = 0; s.connect(f); f.connect(g); g.connect(game.audio.sfxBus); s.start(); bed = { g, f }; }
    bed.g.gain.setTargetAtTime(level, ctx.currentTime, 0.3); bed.f.frequency.setTargetAtTime(450 + level * 1500, ctx.currentTime, 0.3);
  }

  let m = null, demo = true, phase = 'aim', phaseT = 0, aim = { x: 0, y: 0.103 }, holdT = 0, holding = false, power = 0.5, swayT = 0, visitDarts = [], rng = Math.random, toast = '', lastVisit = '';
  const chalk = [[K.start], [K.start]];
  const names = () => [K.you, K.rival];
  function newMatch(isDemo) { demo = isDemo; m = new Match({ start: K.start, legs: isDemo ? 1 : K.legs }); chalk[0] = [K.start]; chalk[1] = [K.start]; clearDarts(true); startVisit(); }
  function clearDarts(now) { for (const f of flying) { if (now) game.scene.remove(f.mesh); else f.collect = 0; } if (now) flying.length = 0; }
  function startVisit() { phase = m.turn === 0 && !demo ? 'aim' : 'bot'; phaseT = 0; visitDarts = []; holding = false; holdT = 0; swayT = rng() * 10; refresh(); }
  function refresh() {
    const [a, b] = names(); pub.setChalk(chalk[0], chalk[1], a.slice(0, 8), b.slice(0, 8));
    pub.setWall(`${a} ${m.won[0]} - ${m.won[1]} ${b.split(' ').pop()}`, `first to ${m.toWin} · ${K.start} double out`, `avg ${m.average(0).toFixed(1)} · ${m.average(1).toFixed(1)}`);
  }

  function throwDart(p, isBot) {
    const s = score(p.x, p.y), d = buildDart(isBot ? K.rivalFlights : K.flights); game.scene.add(d);
    const from = isBot ? new THREE.Vector3(0.55, 1.62, OCHE - 0.1) : hand.getWorldPosition(new THREE.Vector3());
    const r = Math.hypot(p.x, p.y), falls = r > BOARD.edge, to = new THREE.Vector3(p.x, H + p.y, 0.012);
    flying.push({ mesh: d, from, to, t: 0, T: land({ x: 0, y: 0 }, { power, sigma: 0 }).t * 1.1, s, falls, done: false, vy: 0 });
    game.audio.play('swing', { volume: demo ? 0.05 : 0.18, pitch: 1.4 });
    return s;
  }
  function settleDart(s, isBot) {
    const res = m.dart(s); visitDarts.push(s);
    if (!demo) game.audio.play(s.pts === 0 ? 'floor' : 'thunk', { volume: 0.5 });
    const L = m.legs[lastThrower];
    if (res.res === 'bust') { if (!demo) { game.audio.play('bust', { volume: 0.5 }); game.ui.banner('BUST', 900); } endVisit(true, res); }
    else if (res.res === 'win') { endVisit(false, res); }
    else if (res.res === 'visit') endVisit(false, res);
    else if (!isBot && !demo) { const left = L.left; game.ui.toast(`${s.label} · ${left} left${K.hints && left <= 170 ? ` · aim ${plan(left, 3 - visitDarts.length)}` : ''}`, 1100); }
  }
  function endVisit(bust, res) {
    const who = lastThrower, total = bust ? 0 : visitDarts.reduce((a, s) => a + s.pts, 0), L = m.legs[who];
    chalk[who].push(L.left); game.audio.play('chalk', { volume: demo ? 0.05 : 0.3 });
    lastVisit = bust ? 'BUST' : String(total);
    if (!demo && !bust) { if (total === 180) { game.audio.play('max', { volume: 0.6 }); game.ui.banner('ONE HUNDRED AND EIGHTY!', 1600); roar = 1; } else if (total >= 100) { game.audio.play('ton', { volume: 0.4 }); game.ui.banner(total >= 140 ? `TON ${total - 100}!` : `TON${total > 100 ? ' ' + (total - 100) : ''}`, 1000); roar = 0.5; } else if (!res.legOver) game.ui.toast(`${who === 0 ? 'You' : K.rival} scored ${total} · ${L.left} left`, 1200); }
    phase = res.legOver ? 'legover' : 'collect'; phaseT = 0;
    if (res.legOver) { if (!demo) { game.audio.play('game', { volume: 0.6 }); game.ui.banner(`GAME SHOT! ${who === 0 ? K.you : K.rival} WINS THE LEG`, 1600); roar = 0.8; } }
    refresh();
  }
  let lastThrower = 0;
  newMatch(true);
  function finish() {
    phase = 'done'; if (demo) { newMatch(true); return; }
    const [a, b] = m.won; game.score = a * 1000 + Math.round(m.average(0) * 10);
    m.winner === 0 ? game.win(`Won ${a} - ${b} · average ${m.average(0).toFixed(1)}`, game.score) : game.lose(`Lost ${a} - ${b} · average ${m.average(0).toFixed(1)}`, game.score);
  }

  const host = new AddonHost({}), addons = new AddonRunner(host);
  host.provide(game.addonCaps()); host.provide({ match: () => m, addScore: (n) => { game.score += n; } }); addons.installAll(ADDONS); window.__prosperAddonTest = () => addons.selfTestAll();
  game.hooks.start.push(() => host.emit('start')); game.hooks.over.push((won) => host.emit(won ? 'won' : 'lost'));
  game.hooks.update.push((dt) => addons.update(dt)); game.hooks.state.push(() => ({ addons: addons.report() }));
  game.onStart = () => { newMatch(false); game.score = 0; game.ui.banner(`GAME ON · ${K.start}`, 1100); };
  const hud = { you: game.ui.chip('tl', K.you, String(K.start)), rival: game.ui.chip('tr', K.rival, String(K.start)), darts: game.ui.chip('tc', 'DARTS', '▮▮▮'), hint: game.ui.chip('bottom', 'AIM', 'T20') };

  function tick(dt, live) {
    if (!m || phase === 'done') return;
    phaseT += dt; swayT += dt; roar = Math.max(0, roar - dt * 0.4);
    // darts in flight
    for (const f of flying) {
      if (f.done) { if (f.collect !== undefined) { f.collect += dt; if (f.collect > 0.5) f.mesh.visible = false; } continue; }
      f.t += dt; const u = Math.min(1, f.t / f.T);
      const p = f.from.clone().lerp(f.to, u); p.y += Math.sin(u * Math.PI) * 0.14; f.mesh.position.copy(p);
      const ahead = f.from.clone().lerp(f.to, Math.min(1, u + 0.05)); ahead.y += Math.sin(Math.min(1, u + 0.05) * Math.PI) * 0.14; f.mesh.lookAt(ahead.x * 2 - p.x, ahead.y * 2 - p.y, ahead.z * 2 - p.z); f.mesh.rotateY(Math.PI); f.mesh.rotateZ(f.t * 18);
      if (u >= 1) {
        f.done = true;
        if (f.falls) { f.mesh.position.set(f.to.x, 0.02, 0.3 + rng() * 0.3); f.mesh.rotation.set(-Math.PI / 2 + 0.3, rng() * 6, 0); }
        else { f.mesh.rotation.set(-0.12 - rng() * 0.08, (rng() - 0.5) * 0.1, rng() * 6); }
        settleDart(f.s, f.bot);
      }
    }
    const busy = flying.some((f) => !f.done);
    if (phase === 'aim') {
      const mv = I.axis('move'), lk = I.axis('look'); aim.x = Math.max(-0.26, Math.min(0.26, aim.x + mv.x * dt * 0.12 + lk.x * 0.05)); aim.y = Math.max(-0.26, Math.min(0.26, aim.y + mv.y * dt * 0.12 - lk.y * 0.05));
      if (busy) return;
      if (I.down('throw') && (holding || (live && I.pressed('throw')) || phaseT > 0.25)) { holding = true; holdT += dt; power = 0.5 - 0.5 * Math.cos(holdT * 2.6); }
      else if (holding) {
        holding = false; const sw = sway(swayT, K.sway, holdT), p = land({ x: aim.x + sw.x, y: aim.y + sw.y }, { power, sigma: K.scatter, r: rng });
        lastThrower = 0; throwDart(p, false); holdT = 0; if (visitDarts.length >= 2) phase = 'wait';
      }
    } else if (phase === 'bot') {
      if (busy || visitDarts.length >= 3) return;
      if (phaseT > (demo ? 0.9 : 1.1)) { phaseT = 0; const who = m.turn, d = botDart(m.current.left, 3 - visitDarts.length, { skill: demo ? 0.6 : who === 1 ? K.rivalSkill : 0.6, r: rng }); power = 0.5; lastThrower = who; const s = throwDart(d, true); flying[flying.length - 1].bot = true; ranim.play('interact-right', { loop: false }); void s; }
    } else if (phase === 'collect') {
      if (phaseT > 0.4 && !flying.some((f) => f.collect !== undefined)) { clearDarts(false); game.audio.play('collect', { volume: demo ? 0.05 : 0.3 }); }
      if (phaseT > (demo ? 1.4 : 1.8)) { for (const f of flying) game.scene.remove(f.mesh); flying.length = 0; startVisit(); }
    } else if (phase === 'legover') {
      if (phaseT > (demo ? 2.0 : 2.6)) { for (const f of flying) game.scene.remove(f.mesh); flying.length = 0; if (m.winner !== null) return finish(); m.nextLeg(); chalk[0] = [K.start]; chalk[1] = [K.start]; startVisit(); }
    } else if (phase === 'wait') { if (!busy && visitDarts.length < 3 && phaseT > 0.5) phase = 'aim'; }
  }

  let fresh = true; const camPos = new THREE.Vector3(), look = new THREE.Vector3();
  game.onUpdate = (dt) => { tick(dt, fresh); fresh = false; };
  game.onRender = (dt) => {
    fresh = true;
    if (game.mode === 'menu' || game.mode === 'loading' || (game.mode === 'over' && demo)) tick(Math.min(dt, 1 / 30), false);
    pub.update(dt);
    if (!m) return;
    const mine = !demo && game.mode === 'playing' && m.turn === 0 && (phase === 'aim' || phase === 'wait');
    // camera: at the oche looking down the throw when it's ours, beside the oche for the rival's visit, drifting in attract mode
    let fov = 50;
    if (demo || game.mode !== 'playing') { const a = performance.now() * 0.00006; camPos.set(-1.7 + Math.sin(a) * 0.6, 2.1, 6.0 + Math.cos(a) * 0.3); look.set(0.15, 1.35, 0.4); fov = 50; }
    else if (mine) { camPos.set(0, H - 0.04, OCHE + 0.12); look.set(aim.x * 0.6, H + aim.y * 0.6, 0); fov = 24; }
    else if (phase === 'collect' || phase === 'legover') { camPos.set(0.3, H + 0.02, 1.1); look.set(0, H, 0); fov = 36; }
    else { camPos.set(-0.9, 1.7, OCHE + 1.0); look.set(0.1, H - 0.05, 0); fov = 40; }
    game.camera.position.lerp(camPos, Math.min(1, dt * 4)); game.camera._lk = (game.camera._lk || look.clone()).lerp(look, Math.min(1, dt * 5)); game.camera.lookAt(game.camera._lk);
    game.camera.fov += (fov * (innerWidth / innerHeight < 0.8 ? 1.5 : 1) - game.camera.fov) * Math.min(1, dt * 4); game.camera.updateProjectionMatrix();
    // reticle shows the aim plus the hand's sway; the held dart in view, drawn back while holding
    const sw = sway(swayT, K.sway, holdT); ret.visible = mine && phase === 'aim'; ret.position.set(aim.x + sw.x, H + aim.y + sw.y, 0.02);
    hand.visible = mine && !flying.some((f) => !f.done) && visitDarts.length < 3; const pull = holding ? Math.min(1, holdT * 3) * 0.06 : 0;
    hand.position.set(0.05, -0.055, -0.2 + pull); hand.rotation.set(0.05, 0.08, 0.2);
    meter.hidden = !(mine && holding); mark.style.top = `calc(${(1 - power) * 100}% - 2px)`; mark.style.background = Math.abs(power - 0.5) <= K.sweet ? '#3ae07a' : '#fff';
    // the rival: waits by the bar end, steps to the oche for his visit
    const rivalUp = (phase === 'bot' && (m.turn === 1 || demo)) || (demo && phase !== 'collect');
    const rx = rivalUp ? 0.5 : 1.5, rz = rivalUp ? OCHE + 0.25 : OCHE + 1.2; rival.position.x += (rx - rival.position.x) * Math.min(1, dt * 3); rival.position.z += (rz - rival.position.z) * Math.min(1, dt * 3);
    rival.rotation.y = rivalUp ? Math.PI : Math.PI * 1.25; if (!rivalUp && phaseT > 0.6) ranim.play('idle');
    murmur(game.mode === 'playing' && !demo ? 0.05 + roar * 0.3 : 0.03);
    if (game.mode === 'playing' && !demo) {
      hud.you.set(String(m.legs[0].left) + (m.turn === 0 ? ' ◀' : '')); hud.rival.set(String(m.legs[1].left) + (m.turn === 1 ? ' ◀' : ''));
      hud.darts.set(phase === 'aim' || phase === 'wait' || phase === 'bot' ? '▮'.repeat(Math.max(0, 3 - visitDarts.length)) + '▯'.repeat(Math.min(3, visitDarts.length)) + `  ${visitDarts.reduce((a, s) => a + s.pts, 0)}` : lastVisit);
      const left = m.current.left; hud.hint.set(m.turn === 0 && K.hints ? plan(left, 3 - visitDarts.length) : `${K.rival} throwing`);
    }
  };
  game.state = () => ({ mode: game.mode, phase, turn: m && m.turn, left: m && m.legs.map((l) => l.left), legs: m && m.won, darts: visitDarts.map((s) => s.label), winner: m && m.winner, demo, aim: { x: +aim.x.toFixed(3), y: +aim.y.toFixed(3) } });
  window.__darts = { match: () => m, phase: () => phase,
    throw: (label = 'T20', p = 0.5) => { if (phase !== 'aim' || flying.some((f) => !f.done)) return phase; const t = target(label); aim = { x: t.x, y: t.y }; power = p; lastThrower = 0; throwDart(land(t, { power: p, sigma: 0, r: rng }), false); if (visitDarts.length >= 2) phase = 'wait'; return phase; } };
}
main().catch((e) => { console.error('[darts] failed to start', e); const d = document.createElement('pre'); d.style.cssText = 'color:#f66;padding:16px;font:12px monospace'; d.textContent = 'failed to start: ' + (e && e.stack || e); document.body.append(d); });
