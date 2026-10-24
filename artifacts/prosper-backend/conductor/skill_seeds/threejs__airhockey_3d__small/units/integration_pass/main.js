// NEON PUCK: wiring. The table physics, rules and rival bot (hockey/Hockey.js) and the neon arcade (world/Arena.js)
// are units; this file owns the controls (the mouse or a finger drags your mallet across the table, or WASD/arrows
// drive it), turning the table's events into strike sparks, sounds, goal flashes, confetti and banners, the camera
// behind your end that leans with the play, the HUD (score, puck speed), and the attract mode where two bots play
// behind the menu.
import * as THREE from 'three';
import { Game, defineKnobs } from '../runtime/index.js';
import { AddonHost, AddonRunner } from '../addons/host.js';
import { ADDONS } from '../addons/index.js';
import { T, Table, bot, mulberry } from '../hockey/Hockey.js';
import { Arena, H } from '../world/Arena.js';

async function main() {
  const CFG = await fetch('asset_manifest/config.json').then((r) => r.json()).catch(() => ({}));
  const K = defineKnobs({ id: 'airhockey3d', title: 'NEON PUCK', to: 7, rivalSkill: 0.7, speed: 1, rival: 'CPU', player: 'YOU', c1: '#2ae8ff', c2: '#ff2a9a', puck: '#f4ff4a', accent: '#2ae8ff', accent2: '#ff2a9a', ...CFG },
    { to: { min: 1, max: 21, int: true }, rivalSkill: { min: 0, max: 1 }, speed: { min: 0.6, max: 1.5 } });

  const game = new Game({
    title: K.title, subtitle: `Air hockey under the neon. Drag your mallet, bank it off the rails and slot the puck into the rival's goal. First to ${K.to} wins.`,
    help: [['MOUSE / TOUCH', 'drag your mallet'], ['W A S D / ARROWS', 'drive your mallet'], ['SHIFT', 'faster keyboard mallet'], ['ESC', 'pause']],
    theme: { accent: K.accent, accent2: K.accent2, bg: '#06040e' }, bestKey: 'airhockey3d', bloom: 1.0,
  });
  const I = game.input;
  I.bindings.fast = ['ShiftLeft', 'ShiftRight', 'Pad0'];
  I.setTouchButtons([], { stick: false });

  const AU = 'asset_manifest/audio/', sounds = { hit: 'impactPlate_light_000', hit2: 'impactPlate_light_002', smash: 'impactPlate_heavy_001', rail: 'impactGeneric_light_002', post: 'impactMetal_light_001', faceoff: 'tick_002', goal: 'jingles_HIT03', conceded: 'lowDown', win: 'jingles_NES08', lose: 'jingles_NES14', start: 'confirmation_003' };
  for (const k of Object.keys(sounds)) sounds[k] = AU + sounds[k] + '.ogg';
  await game.boot({ sounds });
  game.scene.traverse((o) => { if (o.name === 'sky_dome' || o.isLight) o.visible = false; });
  game.scene.fog = null; game.scene.background = new THREE.Color(0x05030c);
  game.scene.add(new THREE.HemisphereLight(0x6a5aa0, 0x100818, 0.5));
  game.audio.stopMusic(); game.audio._wantMusic = null;
  const arena = new Arena(game, { c1: K.c1, c2: K.c2, puck: K.puck, title: K.title, names: [K.player, K.rival] });

  let tb = null, demo = true, sts = [{}, {}], rng = mulberry(5), overT = 0, shake = 0;
  function newMatch(isDemo) { demo = isDemo; tb = new Table({ to: isDemo ? 5 : K.to, seed: (Math.random() * 1e6) | 0, speed: K.speed }); sts = [{}, {}]; overT = 0; arena.setScore(tb.score); }
  newMatch(true);
  const snd = (k, o = {}) => game.audio.play(k, { volume: (o.volume ?? 0.5) * (demo ? 0.12 : 1), pitch: o.pitch ?? 1, pan: o.pan ?? 0 });

  // pointer: a ray onto the table surface sets where your mallet wants to be
  const ray = new THREE.Raycaster(), plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), -H), hitP = new THREE.Vector3(), ndc = new THREE.Vector2();
  let pointer = null, pointerT = 0; const kb = { x: 0, z: T.L - 0.2 };
  function onPointer(e) { const r = game.renderer.domElement.getBoundingClientRect(); ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1); ray.setFromCamera(ndc, game.camera); if (ray.ray.intersectPlane(plane, hitP)) { pointer = { x: hitP.x, z: hitP.z }; pointerT = 1.2; } }
  game.renderer.domElement.addEventListener('pointermove', onPointer); game.renderer.domElement.addEventListener('pointerdown', onPointer);
  game.renderer.domElement.style.touchAction = 'none';

  function handleEvents() {
    for (const e of tb.events) {
      const k = e[0];
      if (k === 'hit') { const [, i, s, x, z] = e; arena.spark(x, z, Math.min(40, 6 + s * 3), i === 0 ? K.c1 : K.c2, 0.5 + s * 0.15); snd(s > 6 ? 'smash' : Math.random() < 0.5 ? 'hit' : 'hit2', { volume: Math.min(0.9, 0.2 + s * 0.07), pitch: 0.9 + Math.min(0.4, s * 0.03), pan: x }); if (s > 7) shake = Math.max(shake, 0.25); }
      else if (k === 'rail') { const [, v, x, z] = e; snd('rail', { volume: Math.min(0.6, v * 0.08), pitch: 0.8 + Math.random() * 0.2, pan: x }); if (v > 4) arena.spark(x, z, 8, '#ffffff', 0.6); }
      else if (k === 'post') snd('post', { volume: Math.min(0.6, e[1] * 0.1) });
      else if (k === 'faceoff') snd('faceoff', { volume: 0.3 });
      else if (k === 'goal') {
        const [, scorer, sc] = e; arena.setScore(sc); arena.flash(scorer === 0 ? K.c1 : K.c2); arena.confetti(scorer); shake = 0.6;
        snd(scorer === 0 ? 'goal' : 'conceded', { volume: 0.6 });
        if (!demo && !tb.over) { const lead = sc[0] - sc[1]; game.ui.banner(scorer === 0 ? (sc[0] === K.to - 1 ? 'GOAL! · MATCH POINT' : 'GOAL!') : (sc[1] === K.to - 1 ? `${K.rival} SCORES · MATCH POINT` : `${K.rival} SCORES`), 1100); if (lead === 0 && sc[0] > 1) game.ui.toast('All square', 900); }
      }
      else if (k === 'over') snd(e[1] === 0 ? 'win' : 'lose', { volume: 0.7 });
    }
    tb.events.length = 0;
  }

  const host = new AddonHost({}), addons = new AddonRunner(host);
  host.provide(game.addonCaps()); host.provide({ table: () => tb, addScore: (n) => { game.score += n; } }); addons.installAll(ADDONS); window.__prosperAddonTest = () => addons.selfTestAll();
  game.hooks.start.push(() => host.emit('start')); game.hooks.over.push((won) => host.emit(won ? 'won' : 'lost'));
  game.hooks.update.push((dt) => addons.update(dt)); game.hooks.state.push(() => ({ addons: addons.report() }));
  game.onStart = () => { newMatch(false); game.score = 0; kb.x = 0; kb.z = T.L - 0.2; pointer = null; pointerT = 0; snd('start', { volume: 0.5 }); game.ui.banner(`FIRST TO ${K.to}`, 1100); };
  const hud = { you: game.ui.chip('tl', K.player, '0'), rival: game.ui.chip('tr', K.rival, '0'), speed: game.ui.chip('bottom', 'PUCK', '0 km/h') };

  function tick(dt) {
    if (!tb) return;
    if (tb.over) { overT += dt; if (demo && overT > 3) newMatch(true); else if (!demo && overT > 1.6 && game.mode === 'playing') { const s = tb.stats, msg = `${tb.score[0]} – ${tb.score[1]} · ${s.hits[0]} hits · ${s.saves[0]} saves · top speed ${Math.round(s.maxSpeed * 3.6)} km/h`; game.score = tb.score[0] * 1000 + Math.max(0, tb.score[0] - tb.score[1]) * 500 + s.saves[0] * 50; tb.winner === 0 ? game.win(`You win ${msg}`, game.score) : game.lose(`${K.rival} wins ${msg}`, game.score); } return; }
    // rival
    bot(tb, 1, { skill: demo ? 0.8 : K.rivalSkill, r: rng, state: sts[1], dt });
    // you
    if (demo || window.__hockeyBot) bot(tb, 0, { skill: 0.75, r: rng, state: sts[0], dt });
    else {
      tb.m[0].spd = 1; const mv = I.axis('move'), keys = Math.hypot(mv.x, mv.y) > 0.1; pointerT -= dt;
      if (keys) { const sp = I.down('fast') ? 2.6 : 1.6; kb.x = Math.max(-T.W, Math.min(T.W, kb.x + mv.x * sp * dt)); kb.z = Math.max(0.05, Math.min(T.L, kb.z - mv.y * sp * dt)); tb.aim(0, kb.x, kb.z); pointerT = 0; }
      else if (pointer && pointerT > 0) { tb.aim(0, pointer.x, pointer.z); kb.x = tb.m[0].x; kb.z = tb.m[0].z; }
      else { kb.x = tb.m[0].tx; kb.z = tb.m[0].tz; }
    }
    tb.step(dt); handleEvents();
    if (!demo) game.score = tb.score[0] * 1000;
  }

  const camPos = new THREE.Vector3(), look = new THREE.Vector3();
  game.onUpdate = (dt) => tick(dt);
  game.onRender = (dt) => {
    if (game.mode === 'menu' || game.mode === 'loading' || (game.mode === 'over' && demo)) tick(Math.min(dt, 1 / 30));
    if (!tb) return;
    arena.update(dt, tb, tb.lastHit);
    // camera behind your goal, a little above, leaning toward the puck; the menu shows a slow orbit
    const portrait = innerWidth / innerHeight < 0.8, p = tb.puck; shake = Math.max(0, shake - dt * 2);
    if (game.mode === 'menu' || game.mode === 'loading') { const a = arena.t * 0.12; camPos.set(Math.sin(a) * 2.6, 1.9, Math.cos(a) * 2.6); look.set(0, H, 0); }
    else { camPos.set(p.x * 0.15, portrait ? 2.7 : 1.95, portrait ? 2.3 : 2.35 + p.z * 0.05); look.set(p.x * 0.2, H, portrait ? -0.05 : -0.25 + p.z * 0.1); }
    game.camera.position.lerp(camPos, Math.min(1, dt * 4)); game.camera.position.x += (Math.random() - 0.5) * shake * 0.05; game.camera.position.y += (Math.random() - 0.5) * shake * 0.05;
    game.camera.lookAt(look); const fov = portrait ? 72 : 55; if (Math.abs(game.camera.fov - fov) > 0.1) { game.camera.fov = fov; game.camera.updateProjectionMatrix(); }
    if (game.mode === 'playing' && !demo) { hud.you.set(String(tb.score[0])); hud.rival.set(String(tb.score[1])); hud.speed.set(`${Math.round(Math.hypot(p.vx, p.vz) * 3.6)} km/h · top ${Math.round(tb.stats.maxSpeed * 3.6)}`); }
  };
  game.state = () => ({ mode: game.mode, demo, score: tb && tb.score.slice(), over: tb && tb.over, winner: tb && tb.winner, puck: tb && { x: +tb.puck.x.toFixed(3), z: +tb.puck.z.toFixed(3) }, mallet: tb && { x: +tb.m[0].x.toFixed(3), z: +tb.m[0].z.toFixed(3) } });
  window.__hockey = { table: () => tb, bot: (on = true) => { window.__hockeyBot = on; } };
}
main().catch((e) => { console.error('[hockey] failed to start', e); const d = document.createElement('pre'); d.style.cssText = 'color:#f66;padding:16px;font:12px monospace'; d.textContent = 'failed to start: ' + (e && e.stack || e); document.body.append(d); });
