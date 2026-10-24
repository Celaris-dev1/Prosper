// LAKESIDE ANGLER: wiring. The angler logic, species and bot (fishing/Fishing.js) and the lake with its tackle
// (world/Lake.js) are units; this file owns the cast (aim, target distance and the held power stroke with backlash),
// striking, the fight controls (reel and rod side), the angler on the dock, cameras (over the shoulder, following the
// fish, the trophy close-up), the dawn-to-dusk clock, sounds, the HUD and catch log, and the attract mode where a bot
// fishes behind the menu.
import * as THREE from 'three';
import { Game, defineKnobs } from '../runtime/index.js';
import { AddonHost, AddonRunner } from '../addons/host.js';
import { ADDONS } from '../addons/index.js';
import { Angler, botAngler, SPECIES, FISH } from '../fishing/Fishing.js';
import { Lake, LAKE } from '../world/Lake.js';

async function main() {
  const CFG = await fetch('asset_manifest/config.json').then((r) => r.json()).catch(() => ({}));
  const K = defineKnobs({ id: 'fishing3d', title: 'LAKESIDE ANGLER', target: 900, dayLength: 240, powerTime: 1.1, angler: 'character-male-e', water: '#2a6f7a', dock: '#8a6440', bobber: '#e8342a', accent: '#ffd36a', accent2: '#4fd0c0', ...CFG },
    { target: { min: 100, max: 5000, int: true }, dayLength: { min: 60, max: 900, int: true }, powerTime: { min: 0.5, max: 3 }, angler: { choices: ['character-male-e', 'character-female-a', 'character-male-b', 'character-female-c'] } });

  const game = new Game({
    title: K.title, subtitle: `Fish from dawn to dusk. Land ${K.target} points of fish before the sun goes down.`,
    help: [['A / D', 'aim · rod side while fighting'], ['W / S', 'cast distance'], ['HOLD SPACE', 'power, release to cast'], ['SPACE', 'strike on the bite'], ['HOLD SPACE', 'reel in a hooked fish'], ['R', 'reel in the bait'], ['ESC', 'pause']],
    theme: { accent: K.accent, accent2: K.accent2, bg: '#0e1a1c' }, bestKey: 'fishing3d', bloom: 0.3,
  });
  const I = game.input;
  I.bindings.cast = ['Space', 'Mouse0', 'Pad0']; I.bindings.reelin = ['KeyR', 'Pad1'];
  I.setTouchButtons([{ label: 'CAST / REEL', action: 'cast' }, { label: 'BAIT IN', action: 'reelin' }], { stick: true });

  const AU = 'asset_manifest/audio/', sounds = { cast: 'cloth2', plop: 'drop_002', nibble: 'pluck_001', bite: 'pluck_002', strike: 'impactSoft_medium_001', splash: 'impactSoft_heavy_000', reel: 'tick_001', snap: 'impactMetal_light_002', lost: 'error_006', creak: 'creak1', dock: 'impactPlank_medium_000', aim: 'click_002', landed: 'jingles_STEEL03', rare: 'jingles_STEEL09', target: 'confirmation_002', win: 'jingles_HIT02', lose: 'jingles_NES14' };
  for (const k of Object.keys(sounds)) sounds[k] = AU + sounds[k] + '.ogg';
  const models = {}; for (const n of ['character-male-e', 'character-female-a', 'character-male-b', 'character-female-c']) models[n] = 'asset_manifest/assets3d/chars/' + n + '.glb';
  await game.boot({ models, sounds });
  game.applyLook('day', { fog: [0xc8dcf0, 0.0045] });
  game.camera.near = 0.05; game.camera.far = 900; game.camera.updateProjectionMatrix();

  const lake = new Lake(game, { water: K.water, dock: K.dock, bobber: K.bobber });
  const hero = game.assets.model(K.angler, { height: 1.7 }); hero.position.set(0, LAKE.deck, 0.35); hero.rotation.y = Math.PI; game.scene.add(hero);
  const anim = game.assets.animator(hero); anim.play('holding-both');
  lake.marker.userData.body = true;           // the cast target, so the play gate sees aiming move

  let a = null, demo = true, ev = 0, aim = 0, target = 14, power = 0, charging = false, castArc = 0, fightV = { x: 0, z: 0, jump: 0 }, held = null, last = null, rng = Math.random, reelSnd = 0, tenseT = 0;
  const caught = new Set(), log = [];
  function newDay(isDemo) { demo = isDemo; a = new Angler({ dayLength: isDemo ? 120 : K.dayLength, target: K.target, rng }); ev = 0; aim = 0; target = 14; power = 0; charging = false; held = null; last = null; caught.clear(); log.length = 0; }
  newDay(true);

  const hud = { clock: game.ui.chip('tl', 'TIME', '5:00'), score: game.ui.chip('tr', 'CATCH', `0 / ${K.target}`), species: game.ui.chip('tc', 'SPECIES', `0 / ${SPECIES.length}`), bar: game.ui.bar('bottom', 'POWER'), hint: game.ui.chip('bottom', '', 'aim and cast') };
  const logEl = document.createElement('div');
  logEl.style.cssText = 'position:fixed;right:12px;top:64px;font:600 12px/1.5 system-ui,sans-serif;color:#eaf6f2;text-shadow:0 1px 2px #0008;text-align:right;pointer-events:none;max-width:44vw;z-index:5';
  document.body.append(logEl);
  const host = new AddonHost({}), addons = new AddonRunner(host);
  host.provide(game.addonCaps()); host.provide({ angler: () => a, addScore: (n) => { game.score += n; } }); addons.installAll(ADDONS); window.__prosperAddonTest = () => addons.selfTestAll();
  game.hooks.start.push(() => host.emit('start')); game.hooks.over.push((won) => host.emit(won ? 'won' : 'lost'));
  game.hooks.update.push((dt) => addons.update(dt)); game.hooks.state.push(() => ({ addons: addons.report() }));
  game.onStart = () => { newDay(false); game.score = 0; game.audio.play('dock'); game.ui.banner('DAWN · CAST YOUR LINE', 1400); };

  const say = (t, ms = 1400) => { if (!demo) game.ui.banner(t, ms); };
  const tipOf = () => lake._tip;
  function events() {
    for (; ev < a.events.length; ev++) {
      const [k, ...p] = a.events[ev]; last = k;
      if (k === 'cast') { game.audio.play('cast', { volume: 0.6 }); castArc = 0; }
      else if (k === 'splash') { const s = lake.spot(a.dist, a.aim); lake.ripple(s.x, s.z, 1.6); lake.splash(s.x, s.z, 6, 0.4); game.audio.play('plop', { volume: 0.5 }); }
      else if (k === 'nibble') { const s = lake.spot(a.dist, a.aim); lake.ripple(s.x, s.z, 0.9); game.audio.play('nibble', { volume: 0.35 }); }
      else if (k === 'bite') { const s = lake.spot(a.dist, a.aim); lake.ripple(s.x, s.z, 2.2); lake.splash(s.x, s.z, 8, 0.5); game.audio.play('bite', { volume: 0.7 }); say('BITE! STRIKE!', 700); }
      else if (k === 'spooked') { game.audio.play('lost', { volume: 0.3 }); say('Too early · it was only a nibble', 1200); }
      else if (k === 'missed') { say('Missed the bite', 1000); }
      else if (k === 'hooked') { game.audio.play('strike'); game.audio.play('creak', { volume: 0.5 }); const s = SPECIES.find((x) => x.id === p[0]); say(`FISH ON! · ${p[1] > s.kg[0] + (s.kg[1] - s.kg[0]) * 0.6 ? 'a heavy one' : 'reel it in'}`, 1100); anim.play('holding-both-shoot'); }
      else if (k === 'run') { if (a.fish && rng() < 0.35) { fightV.jump = 1e-3; } game.audio.play('creak', { volume: 0.35 }); }
      else if (k === 'snap') { game.audio.play('snap'); say('SNAP! The line broke', 1500); anim.play('emote-no', { loop: false }); setTimeout(() => anim.play('holding-both'), 1300); }
      else if (k === 'thrown' || k === 'spooled') { game.audio.play('lost'); say(k === 'thrown' ? 'Too much slack · it threw the hook' : 'It ran off with all your line', 1500); anim.play('emote-no', { loop: false }); setTimeout(() => anim.play('holding-both'), 1300); }
      else if (k === 'landed') {
        const s = SPECIES.find((x) => x.id === p[0]), first = !caught.has(s.id); caught.add(s.id);
        held = { id: s.id, size: Math.max(0.5, Math.min(1.3, Math.cbrt(p[1]) * 0.5)), pos: new THREE.Vector3(0.3, LAKE.deck + 0.85, -0.3) };
        game.audio.play(s.id === 'koi' || s.id === 'pike' ? 'rare' : 'landed', { volume: 0.7 }); lake.splash(0, -1, 10, 0.6);
        if (!demo) { game.score = a.score; say(`${s.name.split(' ').pop().toUpperCase()} +${p[2]}`, 1600); game.ui.toast(`${s.name} · ${p[1].toFixed(2)} kg${first ? ' · new species!' : ''}`, 2200); log.unshift(`${s.name} ${p[1].toFixed(2)} kg · ${p[2]}`); logEl.textContent = ''; for (const l of log.slice(0, 6)) { const d = document.createElement('div'); d.textContent = l; logEl.append(d); } }
        anim.play('emote-yes', { loop: false });
      } else if (k === 'target') { if (!demo) { game.audio.play('target'); game.ui.toast(`Target reached · ${K.target} points · keep fishing till dusk`); } }
      else if (k === 'dusk') {
        if (demo) { newDay(true); return; }
        game.score = a.score; a.score >= K.target ? game.win(`Dusk · ${a.catch.length} fish · ${a.score} points`, a.score) : game.lose(`Dusk · ${a.score} of ${K.target} points`, a.score);
      }
    }
  }

  function tick(dt, live) {
    if (!a || a.over) return;
    const ph = a.phase, mv = I.axis('move');
    if (demo || game.mode !== 'playing') { botAngler(a, dt, { skill: 0.85, r: rng }); if (a.phase === 'flying' && ph === 'ready') { aim = a.aim; target = a.dist; } }
    else {
      a.input.strike = false;
      if (ph === 'ready') {
        aim = Math.max(-0.7, Math.min(0.7, aim + mv.x * dt * 0.9)); target = Math.max(FISH.minCast, Math.min(FISH.maxCast, target + mv.y * dt * 9));
        if (I.down('cast') && (charging || (live && I.pressed('cast')))) { charging = true; power = Math.min(1.2, power + dt / K.powerTime); }
        else if (charging) {
          // release: the stroke reaches the marker at full power; short of it falls short, over-cranking backlashes
          charging = false; const v = power; power = 0;
          let d = target * Math.min(1, v), e = (rng() - 0.5) * 0.12 * Math.abs(1 - v);
          if (v > 1.08) { d = target * 0.45; e = (rng() - 0.5) * 0.3; say('Backlash! A tangled cast', 1000); }
          a.cast((d - FISH.minCast) / (FISH.maxCast - FISH.minCast), Math.max(-0.75, Math.min(0.75, aim + e)));
        }
      } else if (ph === 'waiting' || ph === 'bite') {
        if (live && I.pressed('cast')) a.input.strike = true;
        if (live && I.pressed('reelin')) { a.reelIn(); game.audio.play('reel', { volume: 0.4 }); }
      } else if (ph === 'fight') { a.input.hold = I.down('cast'); a.input.steer = Math.abs(mv.x) > 0.2 ? Math.sign(mv.x) : 0; }
      else { a.input.hold = false; a.input.steer = 0; }
    }
    a.step(dt); events();
    if (a.phase === 'ready' && held && ph === 'landed') held = null;
    if (a.phase !== 'landed') held = null;
    if (a.phase === 'ready' && ph !== 'ready' && ph !== 'landed') anim.play('holding-both');
  }

  let fresh = true; const camPos = new THREE.Vector3(1.2, LAKE.deck + 2.6, 4.6), camLook = new THREE.Vector3(0, 0, -12), look = camLook.clone(), fishP = new THREE.Vector3(), prevF = new THREE.Vector3();
  game.onUpdate = (dt) => { tick(dt, fresh); fresh = false; };
  game.onRender = (dt) => {
    fresh = true;
    if (game.mode === 'menu' || game.mode === 'loading' || (game.mode === 'over' && demo)) tick(Math.min(dt, 1 / 30), false);
    lake.setHour(a.hour);
    const ph = a.phase, f = a.fish;
    // bobber: flying in an arc from the rod tip, then floating; dips on nibbles, pulled under on the bite
    let bobber = null, fight = null, castPose = charging ? 0.85 + power * 1.2 : 0.85;
    const sp = lake.spot(a.dist, a.aim);
    if (ph === 'flying') { const u = Math.min(1, a.flyT / a.flyDur), tip = tipOf(); bobber = { x: tip.x + (sp.x - tip.x) * u, z: tip.z + (sp.z - tip.z) * u, dip: -(Math.sin(Math.PI * u) * (2 + a.dist * 0.25) + (tip.y) * (1 - u)) / 0.22 }; castPose = 0.85 - Math.min(1, u * 3) * 0.5 + u * 0.5; }
    else if (ph === 'waiting') bobber = { x: sp.x, z: sp.z, dip: last === 'nibble' && a.waitT > 0.3 ? Math.max(0, Math.sin((a.waitT) * 9)) * 0.5 : 0 };
    else if (ph === 'bite') bobber = { x: sp.x, z: sp.z, dip: 1.2 + Math.sin(lake.t * 20) * 0.2 };
    if (ph === 'fight' && f) {
      lake.spot(Math.max(1, a.line), f.x, fishP); const vx = (fishP.x - prevF.x) / Math.max(dt, 1e-3), vz = (fishP.z - prevF.z) / Math.max(dt, 1e-3); prevF.copy(fishP);
      if (fightV.jump > 0) { fightV.jump += dt / 0.8; if (fightV.jump >= 1) { fightV.jump = 0; lake.splash(fishP.x, fishP.z, 16, 0.9); lake.ripple(fishP.x, fishP.z, 2.4); game.audio.play('splash', { volume: 0.6 }); } }
      if (f.burst && rng() < dt * 6) { lake.splash(fishP.x, fishP.z, 3, 0.5); lake.ripple(fishP.x, fishP.z, 1.2); }
      fight = { id: f.s.id, x: fishP.x, z: fishP.z, vx, vz, size: Math.max(0.35, Math.min(1.25, Math.cbrt(f.kg) * 0.42)), jump: fightV.jump, reeling: a.input.hold };
      castPose = 0.95 + a.tension * 0.3;
      if (a.input.hold) { reelSnd -= dt; if (reelSnd <= 0) { reelSnd = 0.11; game.audio.play('reel', { volume: 0.18 }); } }
      if (a.tension > 0.85) { tenseT -= dt; if (tenseT <= 0) { tenseT = 0.35; game.audio.play('creak', { volume: 0.25 }); } }
    } else prevF.copy(sp);
    const shownAim = ph === 'ready' ? aim : ph === 'fight' && f ? f.x * 0.6 + a.aim * 0.4 : a.aim;
    const marker = ph === 'ready' && (!demo && game.mode === 'playing') ? lake.spot(target, aim) : null;
    if (ph === 'ready') lake.marker.position.copy(lake.spot(target, aim)).setY(0.05);
    lake.update(dt, { tension: ph === 'fight' ? a.tension : 0, pull: f ? f.burst : 0, cast: castPose, bobber, aim: shownAim, marker: marker || (ph === 'ready' ? lake.marker.position : null), fight, held });
    // cameras: over the shoulder toward the cast, following the fish while fighting, the trophy shot when landed
    if (ph === 'landed' && held) { camPos.set(1.5, LAKE.deck + 1.9, -3.4); camLook.set(0, LAKE.deck + 0.95, 0.1); }
    else if (ph === 'fight' && f) { camPos.set(1.4 + Math.sin(shownAim) * 2, LAKE.deck + 2.4, 4.0); camLook.set(fishP.x * 0.7, 0, fishP.z * 0.7 - 1); }
    else { const d = ph === 'ready' ? target : a.dist; camPos.set(1.2 + Math.sin(shownAim) * 1.5, LAKE.deck + 2.5 + d * 0.04, 4.4); camLook.set(Math.sin(shownAim) * d * 0.8, 0, LAKE.dockEnd - Math.cos(shownAim) * d * 0.8); }
    const k = Math.min(1, dt * 2.5); game.camera.position.lerp(camPos, k); look.lerp(camLook, k);
    game.camera.fov = innerWidth / innerHeight < 0.8 ? 72 : 55; game.camera.updateProjectionMatrix(); game.camera.lookAt(look);
    hero.rotation.y = Math.PI - shownAim * 0.6;
    if (game.mode === 'playing' && !demo) {
      const h = a.hour, hh = Math.floor(h), mm = Math.floor((h - hh) * 60);
      hud.clock.set(`${hh}:${String(mm).padStart(2, '0')}`); hud.score.set(`${a.score} / ${K.target}`); hud.species.set(`${caught.size} / ${SPECIES.length}`);
      if (ph === 'fight') { hud.bar.el.firstChild && (hud.bar.el.firstChild.textContent = 'TENSION'); hud.bar.set(Math.min(1, a.tension)); hud.hint.set(a.tension > 0.85 ? 'EASE OFF!' : a.slack > 0.6 ? 'REEL! LINE IS SLACK' : `${a.line.toFixed(1)} m · rod ${f && f.dir > 0 ? '◀ left' : 'right ▶'}`); }
      else if (ph === 'ready') { hud.bar.el.firstChild && (hud.bar.el.firstChild.textContent = 'POWER'); hud.bar.set(Math.min(1, power)); hud.hint.set(power > 1 ? 'TOO MUCH! release' : `cast ${target.toFixed(0)} m`); }
      else if (ph === 'waiting') { hud.bar.set(0); hud.hint.set(last === 'nibble' ? 'nibble… wait for the bite' : 'waiting…'); }
      else if (ph === 'bite') hud.hint.set('STRIKE NOW!');
      else if (ph === 'landed') hud.hint.set('nice catch');
    }
    logEl.hidden = demo || game.mode !== 'playing';
  };
  game.state = () => ({ mode: game.mode, score: a.score, phase: a.phase, hour: +a.hour.toFixed(2), tension: +a.tension.toFixed(2), line: +a.line.toFixed(1), caught: a.catch.length, species: caught.size, aim, target, demo });
  window.__fish = { scene: game.scene, angler: () => a, phase: () => a.phase, bot: (secs = 10, skill = 1) => { for (let i = 0; i < secs * 30 && !a.over; i++) { botAngler(a, 1 / 30, { skill, r: rng }); a.step(1 / 30); events(); } return a.phase; } };
}
main().catch((e) => { console.error('[fishing] failed to start', e); const d = document.createElement('pre'); d.style.cssText = 'color:#f66;padding:16px;font:12px monospace'; d.textContent = 'failed to start: ' + (e && e.stack || e); document.body.append(d); });
