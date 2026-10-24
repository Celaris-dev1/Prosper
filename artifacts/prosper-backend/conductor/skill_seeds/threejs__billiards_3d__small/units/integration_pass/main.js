// CUE CLUB: wiring. Table physics, the eight-ball referee and the bot (pool/Pool.js) and the hall (world/Hall.js) are
// units; this file owns aiming (coarse and fine), spin, the held power stroke, ball in hand, the aim prediction
// (ghost ball and both paths), turns against the bot or a friend, cameras (behind the cue, over the table, top
// down), sounds, the HUD, and the attract mode where two bots play behind the menu.
import * as THREE from 'three';
import { Game, defineKnobs } from '../runtime/index.js';
import { AddonHost, AddonRunner } from '../addons/host.js';
import { ADDONS } from '../addons/index.js';
import { TABLE, Shot, Match, botShot, groupOf } from '../pool/Pool.js';
import { Hall } from '../world/Hall.js';

async function main() {
  const CFG = await fetch('asset_manifest/config.json').then((r) => r.json()).catch(() => ({}));
  const K = defineKnobs({ id: 'billiards3d', title: 'CUE CLUB', rival: 'pro', aimHelp: 'full', powerTime: 1.3, felt: '#1f7a4a', wood: '#5a2f17', neon: '#ff4fa0', look: 'night', accent: '#ffcf6a', accent2: '#ff4fa0', ...CFG },
    { rival: { choices: ['rookie', 'pro', 'shark', 'friend'] }, aimHelp: { choices: ['full', 'short', 'off'] }, powerTime: { min: 0.6, max: 3 }, look: { choices: ['night', 'dusk', 'noir'] } });
  const ERR = { rookie: 0.045, pro: 0.012, shark: 0.004 }[K.rival];
  const names = K.rival === 'friend' ? ['PLAYER 1', 'PLAYER 2'] : ['YOU', K.rival.toUpperCase()];

  const game = new Game({
    title: K.title, subtitle: K.rival === 'friend' ? 'Eight-ball for two on one table.' : `Eight-ball against the ${K.rival}. Clear your group, then sink the 8.`,
    help: [['A / D', 'aim'], ['W / S', 'fine aim'], ['Q / E · R / F', 'side spin · follow / draw'], ['HOLD SPACE', 'draw back, release to shoot'], ['C', 'top view'], ['ESC', 'pause']],
    theme: { accent: K.accent, accent2: K.accent2, bg: '#140e0a' }, bestKey: 'billiards3d', bloom: 0.45,
  });
  const I = game.input;
  I.bindings.shoot = ['Space', 'Mouse0', 'Pad0']; I.bindings.fineL = ['KeyW', 'Pad4']; I.bindings.fineR = ['KeyS', 'Pad5'];
  I.bindings.sideL = ['KeyQ']; I.bindings.sideR = ['KeyE']; I.bindings.follow = ['KeyR', 'Pad12']; I.bindings.draw = ['KeyF', 'Pad13']; I.bindings.view = ['KeyC', 'Pad3'];
  I.setTouchButtons([{ label: 'SHOOT', action: 'shoot' }, { label: 'FOLLOW', action: 'follow' }, { label: 'DRAW', action: 'draw' }, { label: 'VIEW', action: 'view' }], { stick: true });

  const AU = 'asset_manifest/audio/', sounds = { click: 'impactGeneric_light_000', click2: 'impactGeneric_light_001', rail: 'impactSoft_medium_000', pot: 'impactWood_light_000', strike: 'impactPunch_medium_000', breakHit: 'impactWood_medium_000', foul: 'error_004', turn: 'click_002', win: 'jingles_HIT02', lose: 'jingles_NES14' };
  for (const k of Object.keys(sounds)) sounds[k] = AU + sounds[k] + '.ogg';
  await game.boot({ models: {}, sounds });
  game.applyLook(K.look, { fog: 0 });
  game.scene.traverse((o) => { if (o.name === 'sky_dome') o.visible = false; });
  game.camera.near = 0.02; game.camera.updateProjectionMatrix();

  const hall = new Hall(game, { felt: K.felt, wood: K.wood, neon: K.neon, name: K.title });
  let m = null, shot = null, phase = 'aim', angle = 0, power = 0, follow = 0, side = 0, phaseT = 0, demo = true, top = false, rng = Math.random, last = null, aimV = 0;
  const camPos = new THREE.Vector3(0, 2.4, 2), camLook = new THREE.Vector3(0, TABLE.r, 0);
  const isBot = (p) => demo || (K.rival !== 'friend' && p === 1);
  const cue = () => m.balls.find((b) => b.n === 0);
  function newGame(isDemo) { demo = isDemo; m = new Match(TABLE, rng); shot = null; phase = 'aim'; phaseT = 0; angle = Math.atan2(-cue().z, TABLE.L / 4 - cue().x); power = 0; follow = 0; side = 0; hall.setBalls(m.balls); last = null; }
  newGame(true);

  const hud = { you: game.ui.chip('tl', names[0], 'OPEN'), them: game.ui.chip('tr', names[1], 'OPEN'), turn: game.ui.chip('tc', 'TURN', names[0]), power: game.ui.bar('bottom', 'POWER'), spin: game.ui.chip('bottom', 'SPIN', 'centre') };
  const host = new AddonHost({}), addons = new AddonRunner(host);
  host.provide(game.addonCaps()); host.provide({ match: () => m, addScore: (n) => { game.score += n; } }); addons.installAll(ADDONS); window.__prosperAddonTest = () => addons.selfTestAll();
  game.hooks.start.push(() => host.emit('start')); game.hooks.over.push((won) => host.emit(won ? 'won' : 'lost'));
  game.hooks.update.push((dt) => addons.update(dt)); game.hooks.state.push(() => ({ addons: addons.report() }));
  game.onStart = () => { newGame(false); game.score = 0; game.audio.play('confirm'); game.ui.banner(`${names[0]} TO BREAK`, 1200); };

  /** Where the aim line meets the first ball (ghost-ball position) or the cushion, and where both balls go after. */
  function predict() {
    const c = cue(), dx = Math.cos(angle), dz = Math.sin(angle), r = TABLE.r; let best = null;
    for (const b of m.balls) {
      if (b.in || b.n === 0) continue;
      const px = b.x - c.x, pz = b.z - c.z, t = px * dx + pz * dz; if (t <= 0) continue;
      const off = Math.abs(px * dz - pz * dx); if (off >= 2 * r) continue;
      const tt = t - Math.sqrt(4 * r * r - off * off); if (!best || tt < best.t) best = { t: tt, b };
    }
    const hx = TABLE.L / 2 - r, hz = TABLE.W / 2 - r, tx = dx > 0 ? (hx - c.x) / dx : dx < 0 ? (-hx - c.x) / dx : 1e9, tz = dz > 0 ? (hz - c.z) / dz : dz < 0 ? (-hz - c.z) / dz : 1e9, tw = Math.min(tx, tz);
    if (!best || best.t > tw) return { gx: c.x + dx * tw, gz: c.z + dz * tw, hit: null };
    const gx = c.x + dx * best.t, gz = c.z + dz * best.t, nx = (best.b.x - gx) / (2 * r), nz = (best.b.z - gz) / (2 * r), dot = dx * nx + dz * nz;
    let cdx = dx - nx * dot, cdz = dz - nz * dot; const cl = Math.hypot(cdx, cdz) || 1; cdx /= cl; cdz /= cl;
    const legal = m.legalTargets(m.turn).includes(best.b.n) || (!m.groups[m.turn] && best.b.n !== 8);
    return { gx, gz, hit: { x: best.b.x, z: best.b.z, dx: nx, dz: nz, n: best.b.n, legal }, cdx, cdz };
  }
  function take(th) { shot = new Shot(m.balls, th); phase = 'rolling'; phaseT = 0; if (!demo) game.audio.play(m.broken ? 'strike' : 'breakHit', { volume: Math.min(1, 0.3 + th.speed * 0.08) }); }
  function shotEvents() {
    for (const e of shot.events.splice(0)) {
      if (demo) continue; const [k] = e;
      if (k === 'click') game.audio.play(Math.random() < 0.5 ? 'click' : 'click2', { volume: Math.min(0.9, e[1] * 0.25), pitch: 0.9 + Math.random() * 0.3 });
      else if (k === 'rail') game.audio.play('rail', { volume: Math.min(0.5, e[1] * 0.12) });
      else if (k === 'pot') { game.audio.play('pot', { volume: 0.7 }); if (e[1] !== 0) game.ui.toast(e[1] === 8 ? 'THE 8!' : `${e[1]} DOWN`, 700); }
    }
  }
  function settle() {
    const p = m.turn, res = m.apply(shot); last = res; shot = null; phase = 'result'; phaseT = 0;
    if (!demo) {
      if (res.foul) { game.audio.play('foul', { volume: 0.5 }); game.ui.banner(`FOUL · ${res.reason.toUpperCase()}`, 1300); host.emit('foul', p, res.reason); }
      else if (res.keep) game.ui.toast(`${names[p]} AGAIN`, 800);
      if (m.groups[0] && res.potted.some((n) => n !== 0 && groupOf(n) === m.groups[0])) game.score += 10 * res.potted.filter((n) => n !== 0 && groupOf(n) === m.groups[0]).length;
    }
  }
  function nextTurn() {
    if (m.winner !== null) {
      if (demo) return newGame(true);
      const won = K.rival === 'friend' ? true : m.winner === 0;
      game.audio.play(won ? 'win' : 'lose'); game.score += won && K.rival !== 'friend' ? 200 + Math.max(0, 60 - m.shots) * 5 : 0;
      return won ? game.win(`${names[m.winner]} wins · ${last.reason}`, game.score) : game.lose(`${names[1]} wins · ${last.reason}`, game.score);
    }
    phase = m.ballInHand && !isBot(m.turn) ? 'place' : 'aim'; phaseT = 0; power = 0; follow = 0; side = 0;
    const c = cue(), tg = m.legalTargets(m.turn).map((n) => m.balls.find((b) => b.n === n)).filter(Boolean)[0]; if (tg) angle = Math.atan2(tg.z - c.z, tg.x - c.x);
    if (!demo) { game.audio.play('turn', { volume: 0.4 }); game.ui.banner(`${names[m.turn]}${m.ballInHand ? ' · BALL IN HAND' : ''}`, 1000); }
  }

  function tick(dt, live) {
    phaseT += dt;
    if (live && I.pressed('view')) top = !top;
    if (phase === 'aim' || phase === 'place') {
      if (isBot(m.turn)) { if (phaseT > (demo ? 0.6 : 1.0)) { const th = botShot(m, { err: demo ? 0.01 : ERR, r: rng }); angle = th.angle; take(th); } return; }
      const mv = I.axis('move');
      if (phase === 'place') {
        const c = cue(); m.placeCue(c.x + mv.x * dt * 0.6, c.z - mv.y * dt * 0.6);
        if (live && I.pressed('shoot') && phaseT > 0.3) { phase = 'aim'; phaseT = 0; game.audio.play('turn', { volume: 0.4 }); }
        return;
      }
      // aim: the stick accelerates while held so big turns are quick and small ones precise
      aimV = Math.abs(mv.x) > 0.2 ? Math.min(2.2, aimV + dt * 2.5) : 0.25;
      angle += mv.x * dt * aimV + (I.down('fineL') ? -0.09 : 0) * dt + (I.down('fineR') ? 0.09 : 0) * dt;
      if (live && I.pressed('sideL')) side = Math.max(-1, side - 0.5); if (live && I.pressed('sideR')) side = Math.min(1, side + 0.5);
      if (live && I.pressed('follow')) follow = Math.min(1, follow + 0.5); if (live && I.pressed('draw')) follow = Math.max(-1, follow - 0.5);
      if (I.down('shoot') && phaseT > 0.25) { power = Math.min(1, power + dt / K.powerTime); }
      else if (power > 0.02) { take({ angle, speed: 0.4 + power * power * (TABLE.maxSpeed - 0.4), follow, side }); power = 0; }
      else power = 0;
    } else if (phase === 'rolling') {
      shot.step(dt); shotEvents(); if (shot.done) settle();
    } else if (phase === 'result') { if (phaseT > (demo ? 0.4 : 0.8)) nextTurn(); }
  }

  let fresh = true;
  game.onUpdate = (dt) => { tick(dt, fresh); fresh = false; };
  game.onRender = (dt) => {
    fresh = true;
    if (game.mode === 'menu' || game.mode === 'loading' || (game.mode === 'over' && demo)) tick(Math.min(dt, 1 / 30), false);
    hall.setBalls(shot ? shot.balls : m.balls, dt); hall.update(dt); hall.lamp.visible = !top;
    const aiming = (phase === 'aim' || phase === 'place') && !isBot(m.turn) && game.mode === 'playing';
    const pred = aiming && K.aimHelp !== 'off' ? predict() : null;
    if (pred && K.aimHelp === 'short' && pred.hit) { pred.cdx *= 0.4; pred.cdz *= 0.4; }
    hall.aim(cue(), angle, power, (phase === 'aim' || phase === 'place') && !cue().in, phase === 'aim' ? pred : null);
    if (!pred) hall.cursor.position.set(cue().x + Math.cos(angle) * 0.4, hall.H, cue().z + Math.sin(angle) * 0.4);
    // cameras: low behind the cue while aiming, over the table while the balls run, top-down on request
    const H = hall.H, c = cue();
    if (top) { camPos.set(0, H + 3.1, 0.01); camLook.set(0, H, 0); }
    else if (aiming && phase === 'aim') { const dx = Math.cos(angle), dz = Math.sin(angle); camPos.set(c.x - dx * 0.9, H + 0.45, c.z - dz * 0.9); camLook.set(c.x + dx * 0.6, H, c.z + dz * 0.6); }
    else { camPos.set(0, H + 1.9, 1.75); camLook.set(0, H - 0.05, 0.05); }
    const k = Math.min(1, dt * (aiming ? 10 : 2.5)); game.camera.position.lerp(camPos, k); hall._look = hall._look || camLook.clone(); hall._look.lerp(camLook, k);
    game.camera.fov = innerWidth / innerHeight < 0.8 ? 70 : 50; game.camera.updateProjectionMatrix(); game.camera.lookAt(hall._look);
    if (game.mode === 'playing') {
      const lab = (p) => (m.groups[p] ? `${m.groups[p].toUpperCase()} ${m.onEight(p) ? '· ON THE 8' : m.left(p)}` : 'OPEN');
      hud.you.set(lab(0)); hud.them.set(lab(1)); hud.turn.set(names[m.turn]); hud.power.set(power);
      hud.spin.set(`${follow > 0 ? 'follow' : follow < 0 ? 'draw' : ''}${side ? (side < 0 ? ' ◀' : ' ▶') + ' side' : ''}`.trim() || 'centre');
    }
  };
  game.state = () => ({ mode: game.mode, score: game.score, phase, turn: m.turn, groups: m.groups, left: [m.left(0), m.left(1)], winner: m.winner, shots: m.shots, onTable: m.balls.filter((b) => !b.in).length, angle });
  window.__pool = { match: () => m, phase: () => phase, auto: (err = 0.004) => { const th = botShot(m, { err }); angle = th.angle; take(th); } };
}
main().catch((e) => { console.error('[pool] failed to start', e); const d = document.createElement('pre'); d.style.cssText = 'color:#f66;padding:16px;font:12px monospace'; d.textContent = 'failed to start: ' + (e && e.stack || e); document.body.append(d); });
