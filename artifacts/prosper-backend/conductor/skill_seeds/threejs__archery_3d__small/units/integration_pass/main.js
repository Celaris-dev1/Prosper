// LONGBOW RANGE: wiring. Ballistics, wind, scoring, the set match, the tour and the bot (archery/Archery.js) and the
// field with its targets, flags and the bow (world/Range.js) are units; this file owns aiming, the held draw with sway,
// breath holding and release, sight marks, the arrow cam and the close-up on the face, turns against the bot archer,
// the spotting-scope card of the current end, sounds, the HUD, and the attract mode where two bots shoot behind the menu.
import * as THREE from 'three';
import { Game, defineKnobs } from '../runtime/index.js';
import { AddonHost, AddonRunner } from '../addons/host.js';
import { ADDONS } from '../addons/index.js';
import { BOW, DISTANCES, Wind, Arrow, score, sightMark, sway, SetMatch, Tour, botShot } from '../archery/Archery.js';
import { Range, LANES, buildBow, setDraw, buildArrow, drawFace } from '../world/Range.js';

async function main() {
  const CFG = await fetch('asset_manifest/config.json').then((r) => r.json()).catch(() => ({}));
  const K = defineKnobs({ id: 'archery3d', title: 'LONGBOW RANGE', mode: 'match', rival: 'pro', wind: 'breezy', sightMarks: true, arrowCam: true, par: 180, drawTime: 0.9, grass: '#5f9a3e', bow: '#2a4a8a', fletch: '#ff5a3a', accent: '#ffd23a', accent2: '#2e8fd6', ...CFG },
    { mode: { choices: ['match', 'tour'] }, rival: { choices: ['rookie', 'club', 'pro', 'olympian'] }, wind: { choices: ['calm', 'breezy', 'gusty'] }, par: { min: 60, max: 240, int: true }, drawTime: { min: 0.4, max: 2 } });
  const SKILL = { rookie: 0.45, club: 0.7, pro: 0.88, olympian: 1 }[K.rival], WIND = { calm: 0.8, breezy: 2.5, gusty: 4.5 }[K.wind];

  const game = new Game({
    title: K.title, subtitle: K.mode === 'match' ? `Olympic set match at 70 m against the ${K.rival}. First to 6 set points.` : `Two ends at 18, 30, 50 and 70 m. Score ${K.par} of 240.`,
    help: [['WASD / ARROWS', 'aim'], ['HOLD SPACE', 'draw, release to loose'], ['HOLD SHIFT', 'hold your breath'], ['ESC', 'pause']],
    theme: { accent: K.accent, accent2: K.accent2, bg: '#10180e' }, bestKey: 'archery3d', bloom: 0.25,
  });
  const I = game.input;
  I.bindings.draw = ['Space', 'Mouse0', 'Pad0']; I.bindings.breath = ['ShiftLeft', 'ShiftRight', 'Pad1', 'Pad6'];
  I.setTouchButtons([{ label: 'DRAW', action: 'draw' }, { label: 'BREATH', action: 'breath' }], { stick: true });

  const AU = 'asset_manifest/audio/', sounds = { twang: 'pluck_001', twang2: 'pluck_002', creak: 'creak2', cloth: 'cloth1', thunk: 'impactSoft_heavy_001', grass: 'impactSoft_medium_002', wood: 'impactWood_medium_001', ten: 'confirmation_001', endwin: 'select_003', endlose: 'error_003', tick: 'tick_002', x: 'jingles_PIZZI04', win: 'jingles_HIT02', lose: 'jingles_NES14' };
  for (const k of Object.keys(sounds)) sounds[k] = AU + sounds[k] + '.ogg';
  const models = { rival: 'asset_manifest/assets3d/chars/character-female-a.glb', coach: 'asset_manifest/assets3d/chars/character-male-b.glb' };
  await game.boot({ models, sounds });
  game.applyLook('day', { fog: [0xcfe6ff, 0.004] });
  game.camera.near = 0.02; game.camera.far = 900; game.camera.updateProjectionMatrix();

  const range = new Range(game, { grass: K.grass, fletch: K.fletch });
  const rivalM = game.assets.model('rival', { height: 1.65 }); rivalM.position.set(LANES.rival, 0, 0.2); rivalM.rotation.y = Math.PI; game.scene.add(rivalM);
  const rivalA = game.assets.animator(rivalM); rivalA.play('idle');
  const coach = game.assets.model('coach', { height: 1.75 }); coach.position.set(-2.4, 0, 2.4); coach.rotation.y = Math.PI * 0.8; game.scene.add(coach); game.assets.animator(coach).play('idle');
  game.scene.add(game.camera);
  const bow = buildBow(K.bow); bow.position.set(-0.11, -0.12, -0.5); bow.rotation.z = 0.06; game.camera.add(bow); setDraw(bow, 0);
  bow.userData.pin.userData.body = true;      // the sight pin, so the play gate sees aiming move
  const flyer = buildArrow(K.fletch); flyer.visible = false; game.scene.add(flyer);

  // spotting scope: the current end's arrows on a face card
  const card = document.createElement('canvas'); card.width = card.height = 360;
  card.style.cssText = 'position:fixed;right:12px;top:62px;width:150px;height:150px;border-radius:50%;box-shadow:0 4px 14px #0007;pointer-events:none;z-index:5';
  document.body.append(card); const cx = card.getContext('2d');
  function drawCard(face) {
    cx.clearRect(0, 0, 360, 360); drawFace(cx, 360, { lines: true });
    for (const h of endHits) { const px = 180 + h.x / face * 180, py = 180 - (h.y - BOW.center) / face * 180; cx.beginPath(); cx.arc(px, py, 9, 0, 7); cx.fillStyle = h.p ? '#f6f4ef' : K.fletch; cx.fill(); cx.lineWidth = 3; cx.strokeStyle = '#111'; cx.stroke(); }
  }

  let demo = true, match = null, tour = null, wind = new Wind(WIND), phase = 'aim', phaseT = 0, yaw = 0, pitch = 0, drawP = 0, fullT = 0, breath = 1, holding = false, seed = 0, arrow = null, shooter = 0, lastScore = null, endHits = [], rng = Math.random;
  const dist = () => (tour ? tour.spot.d : 70), face = () => (tour ? tour.spot.face : 0.61);
  function setFace(lane, f) { const t = range.targets[lane]; t.userData.face.scale.setScalar(f / 0.61); }
  function newGame(isDemo) {
    demo = isDemo; wind = new Wind(WIND, rng); endHits = []; phase = 'aim'; phaseT = 0; yaw = 0; pitch = 0; drawP = 0;
    if (K.mode === 'match' || isDemo) { match = new SetMatch(70, 0.61); tour = null; range.place('player', 70); range.place('rival', 70); setFace('player', 0.61); }
    else { tour = new Tour(); match = null; range.place('player', tour.spot.d); setFace('player', tour.spot.face); range.place('rival', 70); }
    rivalM.visible = !!match; shooter = match ? match.next() : 0; drawCard(face());
  }
  newGame(true);

  const hud = { left: game.ui.chip('tl', K.mode === 'match' ? 'SETS' : 'SCORE', '0 - 0'), wind: game.ui.chip('tc', 'WIND', '0 m/s'), right: game.ui.chip('tr', 'DISTANCE', '70 m'), draw: game.ui.bar('bottom', 'DRAW'), breath: game.ui.bar('bottom', 'BREATH'), end: game.ui.chip('bottom', 'END', '') };
  const host = new AddonHost({}), addons = new AddonRunner(host);
  host.provide(game.addonCaps()); host.provide({ match: () => match, tour: () => tour, addScore: (n) => { game.score += n; } }); addons.installAll(ADDONS); window.__prosperAddonTest = () => addons.selfTestAll();
  game.hooks.start.push(() => host.emit('start')); game.hooks.over.push((won) => host.emit(won ? 'won' : 'lost'));
  game.hooks.update.push((dt) => addons.update(dt)); game.hooks.state.push(() => ({ addons: addons.report() }));
  game.onStart = () => { newGame(false); game.score = 0; game.audio.play('cloth'); game.ui.banner(K.mode === 'match' ? 'SET MATCH · 70 m' : `TOUR · ${DISTANCES[0].name}`, 1400); };

  const isBot = (p) => demo || p === 1;
  const say = (t, ms = 1200) => { if (!demo) game.ui.banner(t, ms); };
  function loose(th, p) {
    const lane = p === 1 ? 'rival' : 'player';
    arrow = new Arrow({ ...th, wind: wind.speed, dist: dist() }); arrow.lane = lane; arrow.p = p;
    phase = 'flight'; phaseT = 0; flyer.visible = true; game.audio.play(rng() < 0.5 ? 'twang' : 'twang2', { volume: 0.8 }); setDraw(bow, 0, p === 1);
    if (p === 1) rivalA.play('holding-both-shoot', { loop: false });
  }
  function landed() {
    const lane = arrow.lane, laneX = LANES[lane], sc = score(arrow.hit, lane === 'rival' ? 0.61 : face());
    lastScore = sc; flyer.visible = false;
    if (arrow.hit) { range.stick(lane, arrow.hit.x, arrow.hit.y, arrow.vx, arrow.vy); game.audio.play(sc.s ? 'thunk' : 'wood', { volume: 0.8 }); endHits.push({ x: arrow.hit.x, y: arrow.hit.y, p: arrow.p }); }
    else game.audio.play('grass', { volume: 0.6 });
    if (!demo && arrow.p === 0) { if (sc.x) game.audio.play('x', { volume: 0.6 }); else if (sc.s === 10) game.audio.play('ten', { volume: 0.6 }); }
    if (!demo) game.ui.toast(`${arrow.p ? K.rival.toUpperCase() : 'YOU'} · ${sc.x ? 'X' : sc.s ? sc.s : 'MISS'}`, 1100);
    drawCard(lane === 'rival' ? 0.61 : face());
    phase = 'look'; phaseT = 0;
    if (match) match.add(arrow.p, sc); else { tour.add(sc); if (!demo) game.score = tour.total; }
  }
  function afterLook() {
    if (match) {
      const endDone = match.cur[0].length === 0 && match.cur[1].length === 0;
      if (endDone || match.winner !== null || (match.shootoff && !match.so[0] && !match.so[1])) {
        if (match.ends.length) { const t = match.ends[match.ends.length - 1]; if (endDone && !match.shootoff || match.winner !== null) { if (!demo) { game.audio.play(t[0] > t[1] ? 'endwin' : t[0] < t[1] ? 'endlose' : 'tick'); say(`END ${match.ends.length} · ${t[0]} - ${t[1]} · SETS ${match.sets[0]} - ${match.sets[1]}`, 1700); } } }
        endHits = []; range.clear('player'); range.clear('rival'); drawCard(0.61);
        if (match.shootoff && !match.so[0] && !match.so[1] && !demo) say('SHOOT-OFF · ONE ARROW · CLOSEST TO THE CENTRE', 1800);
      }
      if (match.winner !== null) {
        if (demo) { newGame(true); return; }
        game.score = Math.round(match.ends.reduce((s, e) => s + e[0], 0));
        match.winner === 0 ? game.win(`Match won ${match.sets[0]} - ${match.sets[1]}`, game.score) : game.lose(`${K.rival} wins ${match.sets[1]} - ${match.sets[0]}`, game.score);
        phase = 'done'; return;
      }
      shooter = match.next();
    } else {
      if (tour.arrows.length % 6 === 0) {
        endHits = []; range.clear('player');
        if (tour.done) { if (demo) { newGame(true); return; } game.score = tour.total; tour.total >= K.par ? game.win(`Tour complete · ${tour.total} / 240 · ${tour.xs} X`, tour.total) : game.lose(`${tour.total} of ${K.par} needed`, tour.total); phase = 'done'; return; }
        range.place('player', tour.spot.d); setFace('player', tour.spot.face); say(`NEXT · ${tour.spot.name}`, 1500); pitch = 0; yaw = 0;
      } else if (tour.arrows.length % 3 === 0) { endHits = []; range.clear('player'); say(`END TOTAL · ${tour.arrows.slice(-3).reduce((s, a) => s + a.s, 0)}`, 1200); }
      drawCard(face()); shooter = 0;
    }
    phase = 'aim'; phaseT = 0; drawP = 0; fullT = 0; seed = rng() * 9; setDraw(bow, 0, true); rivalA.play('idle');
  }

  function tick(dt, live) {
    wind.step(dt); phaseT += dt;
    if (phase === 'aim') {
      if (isBot(shooter)) {
        if (shooter === 1) rivalA.play('holding-both');
        drawP = Math.min(1, phaseT / 1.2); setDraw(bow, shooter === 0 ? drawP * 0.6 : 0, shooter === 0);
        if (phaseT > (demo ? 1.6 : shooter === 1 ? 1.8 : 1.6)) loose(botShot(dist(), wind.speed, { skill: demo ? (shooter ? 0.9 : 0.95) : SKILL, r: rng }), shooter);
        return;
      }
      const mv = I.axis('move'), slow = drawP >= 1 ? 0.05 : 0.12;
      yaw = Math.max(-0.3, Math.min(0.3, yaw + mv.x * dt * slow)); pitch = Math.max(-0.15, Math.min(0.25, pitch + mv.y * dt * slow));
      holding = I.down('draw') && (holding || (live && I.pressed('draw')) || phaseT > 0.3);
      if (holding) {
        const before = drawP; drawP = Math.min(1, drawP + dt / K.drawTime); if (before < 0.05 && drawP >= 0.05) game.audio.play('creak', { volume: 0.5 });
        if (drawP >= 1) fullT += dt;
        const br = I.down('breath') && breath > 0; breath = br ? Math.max(0, breath - dt / 3) : Math.min(1, breath + dt / 4);
      } else {
        breath = Math.min(1, breath + dt / 4);
        if (drawP > 0.15) { const s = sway(fullT, { breath: 0, seed }); loose({ pitch: pitch + s.y + (K.sightMarks ? sightMark(dist()) : sightMark(18)), yaw: yaw + s.x, draw: drawP }, 0); return; }
        drawP = Math.max(0, drawP - dt * 3); fullT = 0;
      }
      setDraw(bow, drawP * 0.6, true);
    } else if (phase === 'flight') {
      arrow.step(dt); if (arrow.done) landed();
    } else if (phase === 'look') { if (phaseT > (demo ? 1.0 : 1.4)) afterLook(); }
  }

  let fresh = true; const camPos = new THREE.Vector3(0, BOW.eye, 0.2), look = new THREE.Vector3(), tmp = new THREE.Vector3();
  game.onUpdate = (dt) => { tick(dt, fresh); fresh = false; };
  game.onRender = (dt) => {
    fresh = true;
    if (game.mode === 'menu' || game.mode === 'loading' || (game.mode === 'over' && demo)) tick(Math.min(dt, 1 / 30), false);
    range.update(dt, wind.speed);
    const d = dist(), cam = game.camera;
    bow.visible = shooter === 0 && (phase === 'aim' || (phase === 'flight' && arrow && arrow.p === 0 && arrow.t < 0.15));
    if (phase === 'flight' && arrow) {
      const laneX = LANES[arrow.lane]; flyer.position.set(laneX + arrow.x, arrow.y, arrow.z); tmp.set(arrow.vx, arrow.vy, arrow.vz).normalize(); flyer.lookAt(flyer.position.x - tmp.x, flyer.position.y - tmp.y, flyer.position.z - tmp.z);
      if (K.arrowCam && arrow.t > 0.12) { camPos.set(flyer.position.x + 0.35, flyer.position.y + 0.18, flyer.position.z + 1.6); look.set(laneX, BOW.center, -d); cam.position.lerp(camPos, Math.min(1, dt * 8)); cam.lookAt(look); }
      else if (arrow.p === 1) { cam.position.lerp(camPos.set(LANES.rival + 1.6, 1.8, 2.2), Math.min(1, dt * 3)); cam.lookAt(look.set(LANES.rival, 1.2, -d * 0.5)); }
    } else if (phase === 'look' && arrow) {
      const laneX = LANES[arrow.lane], fc = arrow.lane === 'rival' ? 0.61 : face(); camPos.set(laneX + 0.3, BOW.center + 0.15, -d + 1.0 + fc * 2.6);
      cam.position.lerp(camPos, Math.min(1, dt * 6)); cam.lookAt(look.set(laneX, BOW.center, -d));
    } else if (phase === 'aim' && shooter === 1) {
      cam.position.lerp(camPos.set(LANES.rival - 1.4, 1.75, 2.4), Math.min(1, dt * 4)); cam.lookAt(look.set(LANES.rival + 0.2, 1.3, -6));
    } else {
      // first person behind the bow: the pin sits on the aim line; at full draw the view sways
      const s = drawP > 0.2 ? sway(fullT, { breath: I.down('breath') && breath > 0 && holding ? 1 : 0, seed }) : { x: 0, y: 0 }, k = 1 - drawP * 0.35;
      cam.position.set(LANES.player, BOW.eye, 0.2);
      const py = pitch + s.y * (drawP >= 1 ? 1 : 2.5 * drawP), yw = yaw + s.x * (drawP >= 1 ? 1 : 2.5 * drawP);
      cam.rotation.set(0, 0, 0); cam.rotation.order = 'YXZ'; cam.rotation.y = -yw; cam.rotation.x = py;
      cam.fov = (innerWidth / innerHeight < 0.8 ? 64 : 50) * k;
    }
    if (!(phase === 'aim' && shooter === 0)) cam.fov = innerWidth / innerHeight < 0.8 ? 70 : 50;
    cam.updateProjectionMatrix();
    if (game.mode === 'playing' && !demo) {
      const w = wind.speed; hud.wind.set(`${w >= 0 ? '→' : '←'} ${Math.abs(w).toFixed(1)} m/s`); hud.right.set(`${d} m`);
      hud.draw.set(drawP); hud.breath.set(breath);
      if (match) { hud.left.set(`${match.sets[0]} - ${match.sets[1]}`); hud.end.set(match.shootoff ? 'SHOOT-OFF' : `${match.ends.length + 1} · ${match.cur[0].reduce((s, x) => s + x.s, 0)} - ${match.cur[1].reduce((s, x) => s + x.s, 0)}`); }
      else { hud.left.set(`${tour.total}`); hud.end.set(`${Math.floor(tour.arrows.length / 3) + 1} / 8 · ${tour.left} left here`); }
    }
    card.hidden = game.mode !== 'playing' || demo;
  };
  game.state = () => ({ mode: game.mode, score: game.score, phase, shooter, drawP: +drawP.toFixed(2), wind: +wind.speed.toFixed(2), sets: match ? match.sets : null, total: tour ? tour.total : null, last: lastScore && lastScore.s, yaw: +yaw.toFixed(3), pitch: +pitch.toFixed(3) });
  window.__archery = { match: () => match, tour: () => tour, phase: () => phase, auto: (skill = 1) => { if (phase === 'aim' && shooter === 0) loose(botShot(dist(), wind.speed, { skill, r: rng }), 0); return phase; } };
}
main().catch((e) => { console.error('[archery] failed to start', e); const d = document.createElement('pre'); d.style.cssText = 'color:#f66;padding:16px;font:12px monospace'; d.textContent = 'failed to start: ' + (e && e.stack || e); document.body.append(d); });
