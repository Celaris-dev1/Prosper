// CRATE VAULT: wiring. Puzzle rules and solver (puzzle/Sokoban.js) and the vault view (world/Vault.js) are units; this
// file owns grid input with key repeat, undo / reset / hint, level progression and score, the fixed camera that frames
// each vault, sounds, and the attract mode that replays a solution behind the menu.
import * as THREE from 'three';
import { Game, defineKnobs } from '../runtime/index.js';
import { AddonHost, AddonRunner } from '../addons/host.js';
import { ADDONS } from '../addons/index.js';
import { LEVELS, Puzzle } from '../puzzle/Sokoban.js';
import { Vault, TILE } from '../world/Vault.js';

async function main() {
  const CFG = await fetch('asset_manifest/config.json').then((r) => r.json()).catch(() => ({}));
  const K = defineKnobs({ id: 'puzzle3d', title: 'CRATE VAULT', startLevel: 1, levels: LEVELS.length, hints: 3, moveLimit: 0, hero: 'character-human', look: 'night', plate: '#ffc94a', accent: '#ffc94a', accent2: '#6affd0', ...CFG },
    { startLevel: { min: 1, max: LEVELS.length, int: true }, levels: { min: 1, max: LEVELS.length, int: true }, hints: { min: 0, max: 99, int: true }, moveLimit: { min: 0, max: 999, int: true },
      hero: { choices: ['character-human', 'character-orc'] }, look: { choices: ['night', 'dusk', 'day', 'noir'] } });
  const qLevel = +new URLSearchParams(location.search).get('level') || 0;

  const game = new Game({
    title: K.title, subtitle: `Push every crate onto a glowing plate. ${Math.min(K.levels, LEVELS.length)} vaults.`,
    help: [['WASD / ARROWS / STICK', 'walk and push'], ['Z / U', 'undo'], ['R', 'reset the vault'], ['H', `hint (${K.hints} per game)`], ['ESC', 'pause']],
    theme: { accent: K.accent, accent2: K.accent2, bg: '#120e18' }, bestKey: 'puzzle3d', bloom: 0.4,
  });
  const I = game.input;
  I.bindings.up = ['KeyW', 'ArrowUp', 'Pad12']; I.bindings.down = ['KeyS', 'ArrowDown', 'Pad13']; I.bindings.left = ['KeyA', 'ArrowLeft', 'Pad14']; I.bindings.right = ['KeyD', 'ArrowRight', 'Pad15'];
  I.bindings.undo = ['KeyZ', 'KeyU', 'Backspace', 'Pad2']; I.bindings.reset = ['KeyR', 'Pad3']; I.bindings.hint = ['KeyH', 'Pad1'];
  I.setTouchButtons([{ label: 'UNDO', action: 'undo' }, { label: 'RESET', action: 'reset' }, { label: 'HINT', action: 'hint' }], { stick: true });

  const C = 'asset_manifest/assets3d/', AU = 'asset_manifest/audio/', models = {};
  for (const n of ['floor', 'floor-detail', 'column', 'barrel', 'chest', 'coin', 'rocks', 'stones', 'character-human', 'character-orc', 'pot']) models[n] = C + 'dungeon/' + n + '.glb';
  const sounds = { step: 'footstep00', step2: 'footstep02', push: 'impactWood_medium_000', creak: 'creak2', undo: 'cloth2', bump: 'impactSoft_medium_000', plate: 'powerUp7', sink: 'lowDown', latch: 'metalLatch', solved: 'jingles_NES05' };
  for (const k of Object.keys(sounds)) sounds[k] = AU + sounds[k] + '.ogg';
  await game.boot({ models, sounds });
  game.applyLook(K.look, { fog: 0 });

  const order = LEVELS.slice(Math.max(0, (qLevel || K.startLevel) - 1)).slice(0, Math.max(1, K.levels));
  const vault = new Vault(game, { hero: K.hero, plate: new THREE.Color(K.plate).getHex() });
  let fresh = true, idx = 0, pz = null, demo = true, demoPlan = [], demoT = 0, hintsLeft = K.hints, wait = 0, repeat = 0, lastDir = null, pushing = false, total = 0;
  function load(n) {
    idx = n; pz = new Puzzle(order[n % order.length]); vault.build(pz); frame(); vault.hint(null);
    if (!demo) game.ui.banner(`VAULT ${n + 1} · ${pz.def.name.toUpperCase()}`, 1500);
  }
  function frame() {
    const w = pz.w * TILE, h = pz.h * TILE, aspect = innerWidth / Math.max(1, innerHeight), fit = Math.max(w / aspect, h) * 0.95 + 2;
    game.camera.fov = 45; game.camera.position.set(0, fit * 1.15 + 2, fit * 0.6 + 2.5); game.camera.lookAt(0, 0, 0.5); game.camera.updateProjectionMatrix();
  }
  addEventListener('resize', () => pz && frame());
  function startDemo() { demo = true; load(1); demoPlan = pz.solve(60000) || []; demoT = 0.6; }
  startDemo();

  const hud = { vault: game.ui.chip('tl', 'VAULT', '1'), moves: game.ui.chip('tc', 'MOVES', '0'), pushes: game.ui.chip('tc', 'PUSHES', '0'), hints: game.ui.chip('tr', 'HINTS', String(K.hints)) };
  const host = new AddonHost({}), addons = new AddonRunner(host);
  host.provide(game.addonCaps()); host.provide({ puzzle: () => pz, addScore: (n) => { game.score += n; } }); addons.installAll(ADDONS); window.__prosperAddonTest = () => addons.selfTestAll();
  game.hooks.start.push(() => host.emit('start')); game.hooks.over.push((won) => host.emit(won ? 'won' : 'lost'));
  game.hooks.update.push((dt) => addons.update(dt)); game.hooks.state.push(() => ({ addons: addons.report() }));

  game.onStart = () => { demo = false; hintsLeft = K.hints; total = 0; game.score = 0; load(0); game.audio.play('confirm'); };

  function events(live) {
    for (const e of pz.events.splice(0)) {
      const [k] = e; if (!live && k !== 'push') continue;
      if (k === 'move') game.audio.play(Math.random() < 0.5 ? 'step' : 'step2', { volume: 0.35 });
      else if (k === 'push') { if (live) { game.audio.play('push', { volume: 0.5 }); if (e[2]) game.audio.play('plate', { volume: 0.45, pitch: 1 + pz.boxes.filter((b) => pz.onGoal(b)).length * 0.08 }); } }
      else if (k === 'sink') { game.audio.play('sink'); game.ui.toast('THE PIT IS FILLED', 900); }
      else if (k === 'bump') game.audio.play('bump', { volume: 0.25 });
      else if (k === 'undo' || k === 'reset') game.audio.play('undo', { volume: 0.4 });
      else if (k === 'solved') {
        const bonus = Math.max(0, 100 - pz.moves); total += 100 + bonus; game.score = total; game.audio.play('solved');
        game.ui.banner(`SOLVED · ${pz.moves} MOVES`, 1500); host.emit('solved', idx + 1); wait = 1.7;
      }
    }
  }

  game.onUpdate = (dt) => {
    if (wait > 0) { wait -= dt; if (wait <= 0) { if (idx + 1 >= order.length) game.win(`all ${order.length} vaults · ${total} points`, total); else load(idx + 1); } return; }
    // input is read once per rendered frame: a slow frame runs several fixed steps that all see the same key edge
    if (!fresh) return; fresh = false;
    // one step per press; holding a direction repeats after a short delay
    const mv = I.axis('move'); let dir = I.pressed('up') ? 'up' : I.pressed('down') ? 'down' : I.pressed('left') ? 'left' : I.pressed('right') ? 'right' : null;
    const held = Math.abs(mv.x) > 0.5 || Math.abs(mv.y) > 0.5 ? (Math.abs(mv.x) > Math.abs(mv.y) ? (mv.x > 0 ? 'right' : 'left') : (mv.y > 0 ? 'up' : 'down')) : null;
    if (dir) { repeat = 0.26; lastDir = dir; } else if (held) { if (held !== lastDir) { dir = held; repeat = 0.26; lastDir = held; } else if (repeat <= 0) { dir = held; repeat = 0.14; } } else lastDir = null;
    if (dir) { const r = pz.move(dir); pushing = r === 'push' || r === 'sink'; if (r) vault.hint(null); }
    if (I.pressed('undo')) { pz.undo(); vault.hint(null); }
    if (I.pressed('reset')) { pz.reset(); vault.hint(null); }
    if (I.pressed('hint')) {
      if (hintsLeft <= 0) game.ui.toast('NO HINTS LEFT', 900);
      else { const sol = pz.solve(120000); if (sol && sol.length) { hintsLeft--; vault.hint(sol[0]); game.audio.play('latch', { volume: 0.5 }); game.ui.toast(`${sol.length} MOVES TO GO`, 1200); } else game.ui.toast('STUCK FROM HERE · UNDO OR RESET', 1400); }
    }
    events(true);
    if (K.moveLimit && pz.moves > K.moveLimit && wait <= 0) game.lose(`out of moves in vault ${idx + 1}`, total);
  };

  game.onRender = (dt) => {
    fresh = true; if (repeat > 0) repeat -= dt;
    if (game.mode === 'menu' || game.mode === 'loading' || (game.mode === 'over' && demo)) {
      // attract mode: replay the solver's solution, then loop
      demoT -= dt;
      if (demoT <= 0) { if (demoPlan.length) { const d = demoPlan.shift(); const r = pz.move(d); pushing = r === 'push'; events(false); demoT = 0.32; } else { pz.reset(); pz.events.length = 0; demoPlan = pz.solve(60000) || []; demoT = 1.5; } }
    }
    vault.update(dt, pushing);
    if (game.mode === 'playing') { hud.vault.set(`${idx + 1} / ${order.length}`); hud.moves.set(pz.moves + (K.moveLimit ? ` / ${K.moveLimit}` : '')); hud.pushes.set(pz.pushes); hud.hints.set(hintsLeft); }
  };
  game.state = () => ({ mode: game.mode, score: game.score, vault: idx + 1, vaults: order.length, moves: pz.moves, pushes: pz.pushes, solved: pz.solved(), player: { ...pz.player }, onPlates: pz.boxes.filter((b) => pz.onGoal(b)).length, plates: pz.goals.size });
  window.__puzzle = { puzzle: () => pz, solve: () => pz.solve(), load: (n) => { demo = false; load(n); } };
}
main().catch((e) => { console.error('[puzzle] failed to start', e); const d = document.createElement('pre'); d.style.cssText = 'color:#f66;padding:16px;font:12px monospace'; d.textContent = 'failed to start: ' + (e && e.stack || e); document.body.append(d); });
