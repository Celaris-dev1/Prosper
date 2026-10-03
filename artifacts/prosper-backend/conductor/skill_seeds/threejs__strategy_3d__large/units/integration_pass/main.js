// BASTION RUSH: wiring. Maps, board, towers, waves and HUD are units; this file owns input, the economy and co-op.
import * as THREE from 'three';
import { Game, TopDownCam, Net, defineKnobs, clamp } from '../runtime/index.js';
import { MAPS, CELL } from '../path_system/Maps.js';
import { Board } from '../path_system/Board.js';
import { TowerSystem, TOWERS, upgradeCost, MAX_LEVEL } from '../tower_system/Towers.js';
import { WaveSystem, WAVES } from '../wave_system/Waves.js';
import { Hud } from '../hud_ui/Hud.js';
import { AddonHost, AddonRunner } from '../addons/host.js';
import { ADDONS } from '../addons/index.js';

const DIFF = { easy: { hp: 0.75, gold: 1.3, lives: 1.25 }, normal: { hp: 1, gold: 1, lives: 1 }, hard: { hp: 1.25, gold: 0.85, lives: 0.7 } };

async function main() {
  const CFG = await fetch('asset_manifest/config.json').then((r) => r.json()).catch(() => ({}));
  const K = defineKnobs({ id: 'towerdefense3d', title: 'BASTION RUSH', map: 'meadow', difficulty: 'normal', startGold: 175, lives: 20, waves: 10, accent: '#7cf2c2', accent2: '#ff8a5c', ...CFG },
    { map: { choices: MAPS.map((m) => m.id) }, difficulty: { choices: ['easy', 'normal', 'hard'] }, startGold: { min: 50, max: 1000, int: true }, lives: { min: 1, max: 100, int: true }, waves: { min: 1, max: WAVES.length, int: true } });
  const D = DIFF[K.difficulty] || DIFF.normal, params = new URLSearchParams(location.search);
  const mapDef = MAPS.find((m) => m.id === (params.get('map') || K.map)) || MAPS[0];

  const game = new Game({
    title: K.title, subtitle: 'Stop the UFOs reaching your crystal.',
    help: [['WASD / ARROWS', 'pan the camera'], ['1 / 2 / 3', 'pick a tower'], ['CLICK', 'build on grass / select a tower'], ['U / X', 'upgrade / sell selected'], ['SPACE', 'start next wave'], ['ESC', 'pause']],
    theme: { accent: K.accent, accent2: K.accent2, bg: '#0a1626' }, bestKey: 'td3d', background: mapDef.sky, fog: { color: mapDef.fog, density: 0.004 }, bloom: 0.12,
  });
  game.input.bindings.upgrade = ['KeyU']; game.input.bindings.sell = ['KeyX', 'Delete']; game.input.bindings.wave = ['Space', 'KeyN'];
  game.input.setTouchButtons([], { stick: false });   // played with taps on the board and the build bar
  game.input.bindings.t1 = ['Digit1']; game.input.bindings.t2 = ['Digit2']; game.input.bindings.t3 = ['Digit3'];
  const KIT = 'asset_manifest/assets3d/', AU = 'asset_manifest/audio/';
  const names = ['tile', 'tile-dirt', 'tile-crystal', 'tile-tree', 'tile-rock', 'spawn-round', 'selection-b', 'detail-tree', 'detail-crystal', 'detail-rocks', 'enemy-ufo-a', 'enemy-ufo-b', 'enemy-ufo-c', 'enemy-ufo-d',
    'tower-round-build-a', 'tower-round-build-b', 'tower-round-build-c', 'tower-round-build-d', 'tower-round-build-e', 'tower-round-build-f', 'tower-square-build-a', 'tower-square-build-d', 'tower-square-build-f', 'weapon-ammo-arrow', 'weapon-ammo-boulder'];
  const models = {}; for (const n of names) models[n] = KIT + n + '.glb';
  const sounds = { shoot: 'laserSmall_000', boom: 'explosionCrunch_000', laser: 'forceField_000', pop: 'impactMetal_000', leak: 'lowFrequency_explosion_000', wavestart: 'spaceEngineLow_000', build: 'confirmation_001', upgrade: 'maximize_003', sell: 'drop_001', deny: 'error_004', click: 'click_001' };
  for (const k of Object.keys(sounds)) sounds[k] = AU + sounds[k] + '.ogg';
  await game.boot({ models, sounds });

  game.addSun({ color: 0xfff3dd, intensity: 2.4, sky: 0xcfe6ff, ground: 0x5a7a4a, size: 34, dir: [-0.4, 1, 0.5] });
  const cam = new TopDownCam(game.camera, { height: 27, tilt: 0.98, stiffness: 8, fov: 40 });
  let board = null, towers = null, waves = null, hud = null;
  const host = new AddonHost({}), runner = new AddonRunner(host);
  const pan = new THREE.Vector3();
  const S = { gold: 0, lives: 0, score: 0, picked: null, selected: null, waveWait: 0, over: false };
  const ptr = { x: 0, y: 0, inside: false };
  const dom = game.renderer.domElement;
  dom.addEventListener('pointermove', (e) => { const r = dom.getBoundingClientRect(); ptr.x = ((e.clientX - r.left) / r.width) * 2 - 1; ptr.y = -(((e.clientY - r.top) / r.height) * 2 - 1); ptr.inside = true; });
  dom.addEventListener('pointerleave', () => { ptr.inside = false; });
  dom.addEventListener('pointerdown', (e) => { if (e.button === 0 && game.mode === 'playing') { const r = dom.getBoundingClientRect(); ptr.x = ((e.clientX - r.left) / r.width) * 2 - 1; ptr.y = -(((e.clientY - r.top) / r.height) * 2 - 1); clickBoard(); } });

  // co-op: every build, upgrade and sale is mirrored to the other players (payload is a short string: type,gx,gy)
  let net = null;
  async function goOnline() {
    net = new Net({ room: params.get('room') || 'bastion-' + mapDef.id, name: params.get('guest') || '' });
    try {
      await net.connect(); game.ui.toast('co-op: room ' + net.room);
      net.on('event', ({ kind, payload }) => {
        if (!towers || game.mode !== 'playing') return;
        const [a, gx, gy] = String(payload).split(','), x = +gx, y = +gy;
        if (kind === 'build' && board.buildable(x, y) && TOWERS[a]) { towers.place(a, x, y); }
        else if (kind === 'upgrade' && board.at(x, y) && board.at(x, y).level < MAX_LEVEL) towers.upgrade(board.at(x, y));
        else if (kind === 'sell' && board.at(x, y)) { if (S.selected === board.at(x, y)) select(null); towers.sell(board.at(x, y)); }
        else if (kind === 'wave') startWave(true);
      });
    } catch (e) { net = null; game.ui.setStatus('co-op needs the game server'); }
  }
  if (params.get('online')) goOnline();
  const send = (kind, payload) => net && net.sendEvent(kind, payload);

  function pickTower(id) { S.picked = S.picked === id ? null : id; select(null); game.audio.play('click', { volume: 0.5 }); }
  function select(t) { S.selected = t; board && board.showRange(t ? t.pos : { x: 0, z: 0 }, t ? t.stats.range : 0); }
  function build(type, gx, gy, remote = false) {
    const c = TOWERS[type].cost;
    if (S.gold < c) { game.ui.toast('NOT ENOUGH GOLD'); game.audio.play('deny'); return false; }
    S.gold -= c; const t = towers.place(type, gx, gy); game.audio.play('build'); send('build', `${type},${gx},${gy}`); select(t); return true;
  }
  function upgrade() {
    const t = S.selected; if (!t || t.level >= MAX_LEVEL) return; const c = upgradeCost(t.type, t.level);
    if (S.gold < c) { game.ui.toast('NOT ENOUGH GOLD'); game.audio.play('deny'); return; }
    S.gold -= c; towers.upgrade(t); select(t); game.audio.play('upgrade'); send('upgrade', `${t.type},${t.gx},${t.gy}`);
  }
  function sell() { const t = S.selected; if (!t) return; S.gold += t.sellValue; send('sell', `${t.type},${t.gx},${t.gy}`); select(null); towers.sell(t); game.audio.play('sell'); }
  function startWave(remote = false) {
    if (!waves || waves.running || S.over) return;
    if (waves.startNext()) { if (!remote) { S.gold += Math.floor(Math.max(0, S.waveWait) * 0.5); send('wave', 'x,0,0'); } S.waveWait = 0; host.emit('wave', waves.index); game.audio.play('wavestart', { volume: 0.5 }); game.ui.banner(`WAVE ${waves.index + 1}`, 1400); }
  }
  function cellUnderPointer() {
    const p = cam.groundAt(ptr.x, ptr.y, 0.4); return board.cellAt(p.x, p.z);
  }
  function clickBoard() {
    const [gx, gy] = cellUnderPointer(); if (!board.inside(gx, gy)) return;
    const t = board.at(gx, gy);
    if (t) { S.picked = null; select(t); game.audio.play('click', { volume: 0.5 }); }
    else if (S.picked && board.buildable(gx, gy)) build(S.picked, gx, gy);
    else if (S.picked) { game.ui.toast('CAN\'T BUILD HERE'); game.audio.play('deny'); }
    else select(null);
  }

  // add-ons (extra waves, airstrike, ...) reach the game only through this host; `waves` is a live view so a new game swaps it under them
  const wavesView = new Proxy({}, { get: (_, k) => { const v = waves[k]; return typeof v === 'function' ? v.bind(waves) : v; }, set: (_, k, v) => { waves[k] = v; return true; } });
  host.provide({ scene: game.scene, waves: wavesView, waveData: WAVES, isPlaying: () => game.mode === 'playing', shake: (a) => cam.shake.add(a), toast: (t) => game.ui.toast(t), play: (n, o) => game.audio.play(n, o) });
  host.provide(game.addonCaps()); runner.installAll(ADDONS); window.__prosperAddonTest = () => runner.selfTestAll();

  hud = new Hud(game, { onPick: pickTower, onUpgrade: upgrade, onSell: sell, onWave: () => startWave() });

  function loadMap() {
    if (towers) towers.clear(); if (waves) waves.clear(); if (board) board.dispose();
    board = new Board(game, mapDef); towers = new TowerSystem(game, board); waves = new WaveSystem(game, board, { waves: K.waves, hpScale: D.hp });
    cam.center.set(board.size.x / 2, 0, board.size.z / 2 + 1); pan.copy(cam.center); board.mid = cam.center.clone();
    cam.height = clamp(33 * (1.7 / Math.max(0.6, game.camera.aspect)), 33, 58);
    Object.assign(S, { gold: Math.round(K.startGold * D.gold), lives: Math.round(K.lives * D.lives), score: 0, picked: 'arrow', selected: null, waveWait: 0, over: false });
  }
  game.onStart = () => { loadMap(); host.emit('start'); game.audio.play('confirm'); game.ui.banner(mapDef.name, 1600); };

  game.onUpdate = (dt) => {
    const inp = game.input;
    if (inp.pressed('t1')) pickTower('arrow'); if (inp.pressed('t2')) pickTower('cannon'); if (inp.pressed('t3')) pickTower('frost');
    if (inp.pressed('wave')) startWave(); if (inp.pressed('upgrade')) upgrade(); if (inp.pressed('sell')) sell();
    if (!waves.running) S.waveWait += dt;
    waves.update(dt, game.camera); towers.update(dt, waves.enemies); runner.update(dt);
    for (const [kind, e] of waves.events.splice(0)) {
      if (kind === 'kill') { host.emit('kill', e); S.gold += e.def.reward; S.score += e.def.reward * 10; game.score = S.score; game.audio.play('pop', { volume: 0.5 }); }
      else if (kind === 'leak') { host.emit('leak', e); S.lives -= e.def.leak; game.audio.play('leak', { volume: 0.7 }); cam.shake.add(0.35); if (S.lives <= 0 && !S.over) { S.over = true; host.emit('lost'); game.lose(`fell on wave ${waves.index + 1}`, S.score); } }
      else if (kind === 'cleared') { host.emit('cleared', waves.index); S.score += 100 * (waves.index + 1); game.score = S.score; if (waves.index + 1 >= waves.total && !S.over) { S.over = true; host.emit('won'); game.win(`${S.lives} lives left`, S.score + S.lives * 50); } else game.ui.toast(`WAVE ${waves.index + 1} CLEARED`); }
    }
    for (const [kind] of towers.events.splice(0)) {
      if (kind === 'shot') { /* the shot sound is per tower type below */ }
    }
    for (const s of towers.shots) if (!s.sounded) { s.sounded = true; game.audio.play(TOWERS[s.type].sound, { volume: s.type === 'cannon' ? 0.4 : 0.22, pitch: s.type === 'frost' ? 1.2 : 1 }); }
    // hover cursor and the range preview of the tower about to be built
    if (ptr.inside && game.mode === 'playing') {
      const [gx, gy] = cellUnderPointer(), ok = !!S.picked && board.buildable(gx, gy);
      board.showCursor(gx, gy, ok || (board.at(gx, gy) != null));
      if (S.picked && board.inside(gx, gy) && !S.selected) board.showRange(board.centre(gx, gy), TOWERS[S.picked].range);
      else if (!S.selected) board.showRange({ x: 0, z: 0 }, 0);
    }
    const mv = inp.axis('move'), reach = { x: board.size.x * 0.3, z: board.size.z * 0.3 };
    pan.x = clamp(pan.x + mv.x * dt * 14, board.mid.x - reach.x, board.mid.x + reach.x); pan.z = clamp(pan.z - mv.y * dt * 14, board.mid.z - reach.z, board.mid.z + reach.z);
    cam.update(dt, pan);
    hud.update({ wave: waves.index, waves: waves.total, gold: S.gold, lives: S.lives, score: S.score, picked: S.picked, running: waves.running, waitBonus: Math.floor(Math.max(0, S.waveWait) * 0.5), selected: S.selected });
    board.baseObj.rotation.y += dt * 0.6;
  };
  game.onRender = (dt) => {
    if (game.mode === 'menu' || game.mode === 'loading') {
      if (!board) loadMap();
      const t = performance.now() / 9000; cam.yaw = Math.sin(t) * 0.35; cam.update(dt);
    }
  };
  game.state = () => ({ mode: game.mode, score: game.score, wave: waves ? waves.index + 1 : 0, gold: S.gold, lives: S.lives, towers: towers ? towers.towers.length : 0, enemies: waves ? waves.enemies.length : 0, running: waves ? waves.running : false, addons: runner.report() });
}
main().catch((e) => { console.error('[towerdefense] failed to start', e); const d = document.createElement('pre'); d.style.cssText = 'color:#f66;padding:16px;font:12px monospace'; d.textContent = 'failed to start: ' + (e && e.stack || e); document.body.append(d); });
