// STARLANE: wiring. The shell (renderer, bloom, loop, menu, pause, game-over, input incl. touch, audio, probe) is the shared runtime; the units hold the
// economy (pure), the world, the ship, the pirates and the trade screen. Knobs come from asset_manifest/config.json (and ?name=value).
import * as THREE from 'three';
import { Game, ChaseCam, defineKnobs, difficulty, clamp } from '../runtime/index.js';
import { AddonHost, AddonRunner } from '../addons/host.js';
import { ADDONS } from '../addons/index.js';
import { Market, Hold, STATIONS, GOODS, GOOD_IDS, FUEL_PRICE, REPAIR_PRICE } from '../economy_system/Market.js';
import { buildWorld, DOCK_RADIUS, FIELDS } from '../world_system/Starlane.js';
import { Ship, EDGE } from '../ship_controller/Ship.js';
import { Pirates } from '../enemy_ai/Pirates.js';
import { Hud } from '../hud_ui/Hud.js';

async function main() {
  const CFG = await fetch('asset_manifest/config.json').then((r) => r.json()).catch(() => ({}));
  const K = defineKnobs({ id: 'starlane', title: 'STARLANE', goal: 6000, difficulty: 'normal', startCredits: 500, pirates: true, seed: 1, accent: '#ffb347', accent2: '#6be3ff', ...CFG },
    { goal: { min: 1000, max: 50000, int: true }, difficulty: { choices: ['easy', 'normal', 'hard'] }, startCredits: { min: 100, max: 5000, int: true }, seed: { min: 1, max: 9999, int: true } });
  const MARKET = { easy: { margin: 1.25, volatility: 1 }, normal: { margin: 1, volatility: 1 }, hard: { margin: 0.8, volatility: 1.5 } }[K.difficulty] || { margin: 1, volatility: 1 };
  const D = difficulty(K);

  const game = new Game({
    title: K.title, subtitle: `Buy low, sell high. Reach ${K.goal.toLocaleString('en-US')} credits.`,
    help: [['W / S', 'throttle / brake'], ['A D / LEFT RIGHT', 'turn'], ['SHIFT', 'boost (burns 3x fuel)'], ['SPACE', 'fire at pirates'], ['E', 'dock at a station'], ['ESC', 'pause']],
    theme: { accent: K.accent, accent2: K.accent2, bg: '#02030a' }, bestKey: 'starlane', background: 0x02030a, bloom: 0.3,
  });
  game.input.bindings.boost = ['ShiftLeft', 'ShiftRight', 'Pad1']; game.input.bindings.fire = ['Space', 'Pad7']; game.input.bindings.interact = ['KeyE', 'Pad2'];
  game.input.setTouchButtons([{ label: 'BOOST', action: 'boost' }, { label: 'FIRE', action: 'fire' }, { label: 'DOCK', action: 'interact' }]);
  const KIT = 'asset_manifest/assets3d/', AU = 'asset_manifest/audio/', models = {};
  for (const n of ['craft_cargoA', 'craft_speederA', 'craft_speederB', 'craft_speederC', 'craft_speederD', 'hangar_largeA', 'hangar_roundA', 'hangar_smallA', 'satelliteDish_large', 'rocket_baseA', 'gate_complex', 'meteor', 'meteor_detailed', 'rock_largeA', 'rocks_smallA']) models[n] = KIT + n + '.glb';
  const sounds = { shoot: 'laserSmall_000', boom: 'explosionCrunch_000', hurt: 'impactMetal_000', dock: 'forceField_000', coin: 'handleCoins', click: 'click_001', confirm: 'confirmation_001', deny: 'error_004', powerup: 'maximize_003', pickup: 'drop_001', engine: 'engineCircular_000' };
  for (const k of Object.keys(sounds)) sounds[k] = AU + sounds[k] + '.ogg';
  await game.boot({ models, sounds });

  game.camera.near = 0.5; game.camera.far = 6000; game.camera.updateProjectionMatrix();    // the stars and planets are far away
  const world = buildWorld(game), hold = new Hold({ credits: K.startCredits }), ship = new Ship(game, hold), pirates = new Pirates(game, { hp: K.difficulty === 'hard' ? 4 : 3, damage: 6 * D.enemyDamage });
  const hud = new Hud(game, { goal: K.goal }), cam = new ChaseCam(game.camera, { distance: 17, height: 7, lookHeight: 1.5, stiffness: 6, fov: 60 });
  let market = new Market({ seed: K.seed, ...MARKET }), docked = null, spawnT = 30, bounties = 0, trades = 0, profit = 0, dockedCount = 0, engine = null;
  const nearInfo = (p) => { const n = world.nearestStation(p); if (!n) return null; const a = Math.atan2(n.st.pos.x - p.x, n.st.pos.z - p.z) - ship.heading; let d = a; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI; return { st: n.st, name: n.st.def.name, d: n.d, arrow: Math.abs(d) < 0.35 ? '^' : d > 0 ? '<' : '>' }; };

  // add-ons reach the game only through this host; the common capabilities come from the runtime
  const host = new AddonHost({}), runner = new AddonRunner(host);
  host.provide(game.addonCaps()); host.provide({ ship, hold, market: () => market, stations: world.stations, pirates: () => pirates.list, pirateSystem: pirates, isDocked: () => !!docked, addScore: (n) => { hold.credits += n; } });
  runner.installAll(ADDONS); window.__prosperAddonTest = () => runner.selfTestAll();
  game.hooks.start.push(() => host.emit('start')); game.hooks.over.push((won) => host.emit(won ? 'won' : 'lost'));
  game.hooks.update.push((dt) => runner.update(dt)); game.hooks.state.push(() => ({ addons: runner.report() }));

  const api = {
    buy(g, n) { const r = market.buy(hold, docked.def.id, g, n); if (r.n) { game.audio.play('pickup', { volume: 0.5 }); host.emit('trade', { kind: 'buy', good: g, n: r.n }); } else game.audio.play('deny', { volume: 0.5 }); },
    sell(g, n) { const r = market.sell(hold, docked.def.id, g, n); if (r.n) { trades++; profit += r.profit; game.audio.play('coin', { volume: 0.6 }); host.emit('trade', { kind: 'sell', good: g, n: r.n, gain: r.gain, profit: r.profit }); checkWin(); } else game.audio.play('deny', { volume: 0.5 }); },
    refuel() { const n = hold.refuel(null); if (n) game.audio.play('powerup', { volume: 0.4 }); },
    repair() { const n = hold.repair(); if (n) game.audio.play('powerup', { volume: 0.4 }); },
    upgrade() { if (hold.upgradeCargo()) { game.audio.play('confirm', { volume: 0.6 }); game.ui.toast(`HOLD ${hold.cap}`); } else game.audio.play('deny', { volume: 0.5 }); },
    undock() { undock(); },
  };
  function checkWin() { if (hold.credits >= K.goal && game.mode === 'playing') { hud.close(); docked = null; game.win(`${Math.round(hold.credits).toLocaleString('en-US')} credits in ${Math.round(game.t / 60 * 10) / 10} min`, Math.round(hold.credits)); } }
  function dock(st) { docked = st; ship.speed = 0; dockedCount++; game.audio.play('dock', { volume: 0.6 }); hud.openTrade(st, market, hold, api); host.emit('dock', st.def.id); }
  function undock() {
    if (!docked) return; const st = docked; docked = null; hud.close();
    const a = Math.atan2(ship.pos.x - st.pos.x, ship.pos.z - st.pos.z) || 0; ship.reset(st.pos.x + Math.sin(a) * (DOCK_RADIUS + 8), st.pos.z + Math.cos(a) * (DOCK_RADIUS + 8), a);
    cam.yaw = ship.heading + Math.PI; game.audio.play('click'); host.emit('undock', st.def.id);
  }

  game.onStart = () => {
    market = new Market({ seed: K.seed, ...MARKET }); Object.assign(hold, new Hold({ credits: K.startCredits })); pirates.clear(); docked = null; hud.close();
    spawnT = 30; bounties = trades = profit = dockedCount = 0;
    const st = world.stations[0]; ship.reset(st.pos.x + 6, st.pos.z + DOCK_RADIUS + 12, Math.PI); cam.yaw = ship.heading + Math.PI;
    game.audio.play('confirm'); game.ui.banner('FLY TO A STATION AND PRESS E', 2200);
    if (!engine) engine = game.audio.loop('engine', { base: 55, volume: 0.1 });
  };
  game.onOver = () => { if (engine) { engine.stop(); engine = null; } };

  game.onUpdate = (dt) => {
    market.step(dt); world.update(dt, game.t);
    const inp = game.input, mv = inp.axis('move');
    if (docked) {
      if (inp.pressed('interact') || inp.pressed('pause')) undock();
    } else {
      ship.update(dt, { throttle: mv.y, turn: mv.x, boost: inp.down('boost'), fire: inp.down('fire') }, world, pirates.list);
      if (K.pirates) {
        spawnT -= dt; const nr = world.nearestStation(ship.pos), value = hold.cargoValue(market, nr.st.def.id);
        if (spawnT <= 0) { spawnT = (28 + Math.random() * 18) / D.spawn; if (nr.d > 140 && value >= 200 && pirates.list.length < 2) { pirates.spawn(ship, 1); game.ui.toast('PIRATES!'); game.audio.play('hurt', { volume: 0.5 }); host.emit('pirates'); } }
      }
      pirates.update(dt, ship);
    }
    for (const e of ship.events.splice(0)) { if (e === 'fire') game.audio.play('shoot', { volume: 0.3 }); else if (e === 'bump' || e === 'hurt') { game.audio.play('hurt', { volume: 0.7 }); cam.shake.add(0.4); } }
    for (const e of pirates.events.splice(0)) { if (e === 'laser') game.audio.play('shoot', { volume: 0.25, pitch: 0.7 }); else if (e === 'hit') game.audio.play('hurt', { volume: 0.3 }); else if (Array.isArray(e)) { const b = e[2] || 60; bounties++; hold.credits += b; game.audio.play('boom', { volume: 0.6 }); game.ui.toast(`PIRATE DOWN +${b}`); host.emit('bounty', b); } }
    if (hold.hull <= 0) { game.lose('the freighter was destroyed', Math.round(hold.credits)); return; }
    if (hold.credits >= K.goal) { checkWin(); return; }
    game.score = Math.round(hold.credits);
    const n = nearInfo(ship.pos), canDock = !docked && n && n.d < DOCK_RADIUS && ship.speed < 16;
    if (canDock && inp.pressed('interact')) dock(n.st);
    hud.update({ credits: hold.credits, used: hold.cargoUsed(), cap: hold.cap, fuel: hold.fuel, maxFuel: hold.maxFuel, hull: hold.hull, maxHull: hold.maxHull, near: n, x: ship.pos.x, z: ship.pos.z, heading: ship.heading,
      hint: docked ? '' : canDock ? 'PRESS E TO DOCK' : n && n.d < DOCK_RADIUS ? 'SLOW DOWN TO DOCK' : hold.fuel <= 0.01 ? 'OUT OF FUEL: LIMPING TO THE NEAREST STATION' : Math.hypot(ship.pos.x - EDGE.x, ship.pos.z - EDGE.z) > EDGE.r - 150 ? 'LEAVING THE SYSTEM: TURN BACK' : FIELDS.some((f) => Math.hypot(f.x - ship.pos.x, f.z - ship.pos.z) < f.r + 40) ? 'ASTEROID FIELD: STEER AROUND IT' : '',
      stations: world.stations.map((s) => ({ x: s.pos.x, z: s.pos.z })), pirates: pirates.list.map((p) => ({ x: p.pos.x, z: p.pos.z })) });
    if (engine) engine.set(45 + ship.speed * 1.1, game.mode === 'playing' && !docked ? 0.06 + clamp(ship.speed / 80, 0, 0.1) : 0);
  };
  game.onRender = (dt) => {
    if (game.mode === 'menu' || game.mode === 'loading') {        // the menu orbits the first station
      const t = performance.now() / 7000, st = world.stations[0].pos;
      game.camera.position.set(st.x + Math.sin(t) * 46, 18, st.z + Math.cos(t) * 46); game.camera.lookAt(st.x, 4, st.z); return;
    }
    if (game.mode !== 'playing' && game.mode !== 'over') return;
    cam.update(dt, ship.pos, ship.heading + Math.PI);
    game.camera.fov += (60 + clamp(ship.speed - 40, 0, 40) * 0.3 - game.camera.fov) * Math.min(1, dt * 4); game.camera.updateProjectionMatrix();
  };
  game.state = () => ({ mode: game.mode, score: game.score, credits: Math.round(hold.credits), goal: K.goal, fuel: Math.round(hold.fuel), hull: Math.round(hold.hull), cargo: hold.cargoUsed(), docked: docked ? docked.def.id : null,
    pirates: pirates.list.length, trades, dockings: dockedCount, bounties, speed: Math.round(ship.speed), x: Math.round(ship.pos.x), z: Math.round(ship.pos.z), heading: +ship.heading.toFixed(3) });
  void GOODS; void GOOD_IDS; void FUEL_PRICE; void REPAIR_PRICE; void STATIONS; void THREE;
}
main().catch((e) => { console.error('[starlane] failed to start', e); const d = document.createElement('pre'); d.style.cssText = 'color:#f66;padding:16px;font:12px monospace'; d.textContent = 'failed to start: ' + (e && e.stack || e); document.body.append(d); });
