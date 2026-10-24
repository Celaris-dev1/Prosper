// BROADSIDE: wiring. The battle rules (sea/Sim.js) and the sea view (world/Sea.js) are units; this file owns input
// (rudder, sail, broadsides on keys, pad and touch), the camera, the HUD, sounds and effects for battle events, the
// firing arcs drawn on the water, enemy hull bars, the attract-mode autopilot and the end of the battle.
import * as THREE from 'three';
import { Game, ChaseCam, defineKnobs, damp } from '../runtime/index.js';
import { AddonHost, AddonRunner } from '../addons/host.js';
import { ADDONS } from '../addons/index.js';
import { Battle, playerBot, SEA } from '../sea/Sim.js';
import { SeaView } from '../world/Sea.js';

const SAILS = ['ANCHOR', 'HALF', 'FULL', 'RACE'];

async function main() {
  const CFG = await fetch('asset_manifest/config.json').then((r) => r.json()).catch(() => ({}));
  const K = defineKnobs({ id: 'naval3d', title: 'BROADSIDE', waves: 4, difficulty: 'normal', ship: 'brig', look: 'day', swell: 1, seed: 0, accent: '#ffcf4a', accent2: '#2fd0c4', ...CFG },
    { waves: { min: 2, max: 8, int: true }, difficulty: { choices: ['easy', 'normal', 'hard'] }, ship: { choices: ['sloop', 'brig', 'frigate'] },
      look: { choices: ['day', 'dusk', 'night', 'overcast', 'pastel'] }, swell: { min: 0, max: 2 }, seed: { min: 0, max: 999999, int: true } });
  const night = K.look === 'night';

  const game = new Game({
    title: K.title, subtitle: `Sink ${K.waves} waves of raiders. Mind the forts.`,
    help: [['A / D  or  ARROWS', 'rudder'], ['W / S', 'more / less sail'], ['Q / E', 'fire port / starboard'], ['SPACE', 'fire the beam facing the nearest ship'], ['C', 'camera'], ['ESC', 'pause']],
    theme: { accent: K.accent, accent2: K.accent2, bg: '#06121c' }, bestKey: 'naval3d', bloom: night ? 0.5 : 0.22,
  });
  const I = game.input;
  I.bindings.port = ['KeyQ', 'Pad4']; I.bindings.starboard = ['KeyE', 'Pad5']; I.bindings.fire = ['Space', 'Pad0'];
  I.bindings.sailUp = ['KeyW', 'ArrowUp', 'Pad12']; I.bindings.sailDown = ['KeyS', 'ArrowDown', 'Pad13']; I.bindings.cam = ['KeyC', 'Pad3'];
  I.setTouchButtons([{ label: 'PORT', action: 'port' }, { label: 'STBD', action: 'starboard' }, { label: 'SAIL+', action: 'sailUp' }, { label: 'SAIL−', action: 'sailDown' }], { stick: true });

  const C = 'asset_manifest/assets3d/pirate/', AU = 'asset_manifest/audio/', models = {};
  for (const n of ['ship-small', 'ship-medium', 'ship-large', 'ship-pirate-small', 'ship-pirate-medium', 'ship-pirate-large', 'ship-ghost', 'ship-wreck', 'palm-straight', 'palm-bend', 'palm-detailed-bend',
    'rocks-a', 'rocks-b', 'rocks-sand-a', 'rocks-sand-b', 'tower-complete-small', 'tower-complete-large', 'tower-watch', 'cannon-ball', 'chest', 'barrel', 'crate', 'flag-pirate-high', 'patch-sand-foliage', 'grass-plant',
    'structure-platform-dock', 'boat-row-small']) models[n] = C + n + '.glb';
  const sounds = { cannon: 'lowFrequency_explosion_000', hit: 'impactWood_heavy_001', hit2: 'impactWood_heavy_003', crunch: 'explosionCrunch_000', splash: 'impactSoft_heavy_002',
    plank: 'impactPlank_medium_000', coins: 'handleCoins', creak: 'creak1', victory: 'jingles_STEEL00', wave: 'jingles_PIZZI04' };
  for (const k of Object.keys(sounds)) sounds[k] = AU + sounds[k] + '.ogg';
  await game.boot({ models, sounds });
  game.applyLook(K.look, { fog: [night ? 0x0b1430 : K.look === 'dusk' ? 0x8a6a7a : 0xbcd8ea, 0.0042] });

  const sea = new SeaView(game, { swell: K.swell, water: night ? 0x0f3a5a : K.look === 'pastel' ? 0x5fc7d8 : 0x1d7394, deep: night ? 0x04101e : 0x0a3350 });
  const cam = new ChaseCam(game.camera, { distance: 30, height: 12, lookHeight: 3, stiffness: 3.5, fov: 55, minPitch: 0.1, maxPitch: 1.2 });
  cam.pitch = 0.45; let camMode = 0;      // 0 chase, 1 high tactical view

  // firing arcs on the water: one fan per beam, bright when that battery is loaded
  const arcs = new THREE.Group(); game.scene.add(arcs); const arcMats = [];
  for (const side of [-1, 1]) {
    const r = CFG.arcRange || 40, mat = new THREE.MeshBasicMaterial({ color: new THREE.Color(K.accent), transparent: true, opacity: 0.18, depthWrite: false, side: THREE.DoubleSide });
    // ring sector centred on the beam (+X is the port beam at heading 0: see Ship.side)
    const geo = new THREE.RingGeometry(4, r, 24, 1, -SEA.arc, SEA.arc * 2); geo.rotateX(-Math.PI / 2); if (side > 0) geo.rotateY(Math.PI);
    const m = new THREE.Mesh(geo, mat); m.position.y = 0.6; arcs.add(m); arcMats.push(mat);
  }
  // enemy hull bars: a small canvas sprite over each hostile ship
  const bars = new Map();
  function barSprite() {
    const cv = document.createElement('canvas'); cv.width = 128; cv.height = 18; const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
    const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, depthTest: false, transparent: true })); sp.scale.set(7, 1, 1); sp.renderOrder = 10; game.scene.add(sp);
    return { sp, cv, tex, last: -1 };
  }

  let battle = null, demo = true, gold0 = 0;
  function reset(isDemo) {
    demo = isDemo; sea.clear();
    battle = new Battle({ seed: K.seed || (isDemo ? 5 : Math.floor(Math.random() * 99999) + 1), waves: K.waves, difficulty: K.difficulty, playerClass: K.ship });
    sea.islands(battle.islands, battle.seed); for (const b of bars.values()) game.scene.remove(b.sp); bars.clear();
    cam.yaw = battle.player.heading + Math.PI; gold0 = 0;
  }
  reset(true);

  const hud = { hull: game.ui.bar('tl', 'HULL'), gold: game.ui.chip('tr', 'GOLD', '0'), wave: game.ui.chip('tc', 'WAVE', '1'), sail: game.ui.chip('bottom', 'SAIL', 'ANCHOR'), port: game.ui.bar('bottom', 'PORT'), stbd: game.ui.bar('bottom', 'STARBOARD') };
  const host = new AddonHost({}), addons = new AddonRunner(host);
  host.provide(game.addonCaps()); host.provide({ battle: () => battle, addScore: (n) => { game.score += n; } }); addons.installAll(ADDONS); window.__prosperAddonTest = () => addons.selfTestAll();
  game.hooks.start.push(() => host.emit('start')); game.hooks.over.push((won) => host.emit(won ? 'won' : 'lost'));
  game.hooks.update.push((dt) => addons.update(dt)); game.hooks.state.push(() => ({ addons: addons.report() }));

  game.onStart = () => { reset(false); game.audio.play('confirm'); game.ui.banner('RAISE THE SAILS', 1200); battle.player.sail = 1; };

  // the nearest hostile ship, and which beam it is on (null when it sits fore or aft)
  function nearest() {
    const p = battle.player; let best = null, bd = 1e9;
    for (const s of battle.hostiles()) { const d = Math.hypot(s.x - p.x, s.z - p.z); if (d < bd) { bd = d; best = s; } }
    return best ? { s: best, d: bd } : null;
  }
  function beamOf(p, s) { const rel = Math.atan2(s.x - p.x, s.z - p.z) - p.heading, w = Math.atan2(Math.sin(rel), Math.cos(rel)); return Math.abs(Math.abs(w) - Math.PI / 2) < SEA.arc ? (w > 0 ? -1 : 1) : 0; }
  // the guns of a beam swing onto the nearest enemy on that beam within range (a little aim assist), else fire flat out
  function fireSide(side) {
    const p = battle.player; let aim = null;
    for (const s of battle.hostiles()) if (Math.hypot(s.x - p.x, s.z - p.z) < p.c.range * 1.3 && beamOf(p, s) === side && (!aim || Math.hypot(s.x - p.x, s.z - p.z) < Math.hypot(aim.x - p.x, aim.z - p.z))) aim = s;
    battle.fire(p, side, aim);
  }

  function handleEvents(live) {
    const p = battle.player, near = (x, z) => Math.max(0.12, 1 - Math.hypot(x - p.x, z - p.z) / 160);
    for (const e of battle.events.splice(0)) {
      const [kind] = e;
      if (kind === 'fire') { const s = battle.ships.find((x) => x.id === e[1]); if (s) { sea.broadside(s, e[2]); if (live || Math.random() < 0.5) game.audio.play('cannon', { volume: 0.55 * near(s.x, s.z), pitch: 0.9 + Math.random() * 0.2 }); if (s === p) cam.shake.add(0.25); } }
      else if (kind === 'hit') { sea.boom(e[2], 2.2, e[3]); game.audio.play(Math.random() < 0.5 ? 'hit' : 'hit2', { volume: 0.6 * near(e[2], e[3]) }); if (e[1] === p.id) { cam.shake.add(0.35); } }
      else if (kind === 'splash') { sea.splash(e[1], e[2]); if (Math.random() < 0.35) game.audio.play('splash', { volume: 0.25 * near(e[1], e[2]) }); }
      else if (kind === 'fortfire') { const i = battle.islands[e[1]]; if (i) { sea.boom(i.x, 13, i.z); game.audio.play('cannon', { volume: 0.4 * near(i.x, i.z), pitch: 0.75 }); } }
      else if (kind === 'forthit') sea.boom(e[2], 5, e[3]);
      else if (kind === 'scrape') { if (e[1] === p.id) { game.audio.play('creak', { volume: 0.6 }); cam.shake.add(0.3); } }
      if (!live) continue;
      if (kind === 'sunk' && e[2] === 'enemy') { game.audio.play('crunch', { volume: 0.7 }); game.ui.toast('SHIP SUNK', 1100); }
      else if (kind === 'fortdown') { game.audio.play('crunch'); game.ui.banner('FORT DESTROYED', 1400); }
      else if (kind === 'loot') { game.audio.play('coins', { volume: 0.7 }); game.ui.toast(e[2] ? `REPAIRS +${e[2]}` : `+${e[1]} GOLD`, 900); }
      else if (kind === 'patch') game.ui.toast(`THE CREW PATCH THE HULL +${e[1]}`, 1400);
      else if (kind === 'escaped') game.ui.toast('THE MERCHANT GOT AWAY', 1400);
      else if (kind === 'wave') { game.audio.play('wave', { volume: 0.6 }); game.ui.banner(e[2] ? 'THE GHOST SHIP!' : `WAVE ${e[1]}`, 1600); host.emit('wave', e[1]); }
      else if (kind === 'won') { game.audio.play('victory'); game.win(`${battle.kills} ships sunk · ${p.gold} gold`, game.score + 1000); }
      else if (kind === 'lost') { game.audio.play('crunch'); game.lose(`sunk in wave ${battle.wave} · ${battle.kills} ships taken`, game.score); }
    }
  }

  game.onUpdate = (dt) => {
    const p = battle.player, mv = I.axis('move');
    p.rudder = Math.max(-1, Math.min(1, -mv.x));        // stick/keys right = turn to starboard (heading decreases)
    if (I.pressed('sailUp')) { p.sail = Math.min(3, p.sail + 1); game.audio.play('plank', { volume: 0.4 }); }
    if (I.pressed('sailDown')) { p.sail = Math.max(0, p.sail - 1); game.audio.play('plank', { volume: 0.4 }); }
    if (I.pressed('port')) fireSide(-1);
    if (I.pressed('starboard')) fireSide(1);
    if (I.pressed('fire')) { const n = nearest(); const side = n ? beamOf(p, n.s) || (Math.atan2(Math.sin(Math.atan2(n.s.x - p.x, n.s.z - p.z) - p.heading), Math.cos(Math.atan2(n.s.x - p.x, n.s.z - p.z) - p.heading)) > 0 ? -1 : 1) : 1; fireSide(side); }
    if (I.pressed('cam')) camMode = 1 - camMode;
    battle.step(dt);
    game.score = p.gold + battle.kills * 50;
    handleEvents(true);
  };

  const tmp = new THREE.Vector3();
  game.onRender = (dt) => {
    if (game.mode === 'menu' || game.mode === 'loading' || (game.mode === 'over' && demo)) {
      // attract mode: the autopilot fights behind the menu
      if (!battle.over) { const h = Math.min(dt, 1 / 30); playerBot(battle, h); battle.step(h); handleEvents(false); } else reset(true);
    }
    sea.update(dt, battle);
    const p = battle.player;
    // arcs follow the ship and glow when that battery is ready
    arcs.position.set(p.x, 0, p.z); arcs.rotation.y = p.heading; arcs.visible = !p.sunk && game.mode !== 'menu';
    arcMats[0].opacity = p.reload[0] > 0 ? 0.05 : 0.2; arcMats[1].opacity = p.reload[1] > 0 ? 0.05 : 0.2;
    // enemy hull bars
    const live = new Set();
    for (const s of battle.ships) {
      if (s.team !== 'enemy' || s.sunk) continue; live.add(s);
      let b = bars.get(s); if (!b) { b = barSprite(); bars.set(s, b); }
      const f = s.hp / s.maxHp; if (Math.abs(f - b.last) > 0.004) { const g = b.cv.getContext('2d'); g.clearRect(0, 0, 128, 18); g.fillStyle = 'rgba(0,0,0,0.55)'; g.fillRect(0, 0, 128, 18); g.fillStyle = s.role === 'merchant' ? '#ffd24a' : s.cls === 'ghost' ? '#3affc4' : '#ff5a4a'; g.fillRect(3, 3, 122 * f, 12); b.tex.needsUpdate = true; b.last = f; }
      b.sp.position.set(s.x, 14, s.z);
    }
    for (const [s, b] of bars) if (!live.has(s)) { game.scene.remove(b.sp); bars.delete(s); }
    // camera: chase behind the stern, or a high tactical view
    tmp.set(p.x, 0, p.z);
    cam.distance = damp(cam.distance, camMode ? 70 : 30, 3, dt); cam.height = damp(cam.height, camMode ? 60 : 12, 3, dt);
    cam.update(dt, tmp, p.heading + Math.PI);
    if (game.mode === 'playing') {
      hud.hull.set(p.hp / p.maxHp); hud.gold.set(p.gold); hud.wave.set(`${Math.max(1, battle.wave)} / ${battle.waves}`); hud.sail.set(SAILS[p.sail]);
      hud.port.set(1 - p.reload[0] / SEA.reload); hud.stbd.set(1 - p.reload[1] / SEA.reload);
    }
  };
  game.state = () => {
    const p = battle.player;
    return { mode: game.mode, score: game.score, wave: battle.wave, waves: battle.waves, hp: Math.round(p.hp), gold: p.gold, kills: battle.kills, sail: p.sail, x: +p.x.toFixed(1), z: +p.z.toFixed(1), heading: +p.heading.toFixed(2), foes: battle.hostiles().length, over: battle.over };
  };
  window.__naval = { battle: () => battle, bot: (dt = 1 / 60) => playerBot(battle, dt) };
}
main().catch((e) => { console.error('[naval] failed to start', e); const d = document.createElement('pre'); d.style.cssText = 'color:#f66;padding:16px;font:12px monospace'; d.textContent = 'failed to start: ' + (e && e.stack || e); document.body.append(d); });
