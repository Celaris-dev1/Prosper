// ION ARENA: wiring. The shell (renderer, bloom, loop, menu, pause, game-over, input incl. touch, audio, probe) is the shared runtime;
// the units hold the arena, the mech, the drones and the online session. Knobs come from asset_manifest/config.json (and ?name=value).
import * as THREE from 'three';
import { Game, defineKnobs, difficulty, el } from '../runtime/index.js';
import { AddonHost, AddonRunner } from '../addons/host.js';
import { ADDONS } from '../addons/index.js';
import { Effects } from '../fx_system/Effects.js';
import { ArenaWorld } from '../arena_world/ArenaWorld.js';
import { PlayerController } from '../player_controller/PlayerController.js';
import { EnemyAI } from '../enemy_ai/EnemyAI.js';
import { Hud } from '../hud_ui/Hud.js';
import { NetSession } from '../net_client/NetSession.js';
import { RemotePlayers } from '../net_client/RemotePlayers.js';

async function main() {
  const CFG = await fetch('asset_manifest/config.json').then((r) => r.json()).catch(() => ({}));
  const K = defineKnobs({ id: 'arena3d', title: 'ION ARENA', waves: 5, difficulty: 'normal', health: 100, accent: '#35e0ff', accent2: '#ff2e9a', ...CFG },
    { waves: { min: 1, max: 12, int: true }, difficulty: { choices: ['easy', 'normal', 'hard'] }, health: { min: 20, max: 500, int: true } });
  const D = difficulty(K), params = new URLSearchParams(location.search);
  let net = null, startingOnline = false;

  const onlineBtn = el('button', { class: 'pr-btn alt', id: 'pr-online', type: 'button', text: 'PLAY ONLINE', onClick: () => startOnline() });
  const game = new Game({
    title: K.title, subtitle: 'Survive the drone waves.',
    help: [['WASD / ARROWS', 'move'], ['E', 'jump'], ['SPACE / click', 'fire (auto-aimed)'], ['Q R or right-drag', 'turn the camera'], ['ESC', 'pause']],
    theme: { accent: K.accent, accent2: K.accent2, bg: '#02030a' }, bestKey: 'arena3d', background: 0x02030a, bloom: 0.42, extraMenu: [onlineBtn],
  });
  game.input.bindings.jump = ['KeyE', 'Pad0']; game.input.bindings.fire = ['Space', 'Mouse0', 'Pad7'];
  game.input.setTouchButtons([{ label: 'FIRE', action: 'fire' }, { label: 'JUMP', action: 'jump' }]);
  const AU = 'asset_manifest/audio/', sounds = { shoot: 'laserSmall_000', boom: 'explosionCrunch_000', hurt: 'impactMetal_000', wave: 'forceField_000', click: 'click_001', confirm: 'confirmation_001' };
  for (const k of Object.keys(sounds)) sounds[k] = AU + sounds[k] + '.ogg';
  await game.boot({ models: {}, sounds });

  const scene = game.scene; scene.name = 'arena';
  const fx = new Effects(scene), world = new ArenaWorld(scene, game.renderer);
  const player = new PlayerController(scene, world, fx), enemies = new EnemyAI(scene, world, fx), remotes = new RemotePlayers(scene);
  const hud = new Hud(game, K.waves);
  enemies.speedMul = D.enemySpeed; enemies.hpAdd = K.difficulty === 'hard' ? 1 : 0;
  let camYaw = 0, waveDelay = 0, lastWave = 0;

  // add-ons reach the game only through this host; the common capabilities come from the runtime
  const host = new AddonHost({}), runner = new AddonRunner(host);
  host.provide(game.addonCaps()); host.provide({ player, enemies: () => enemies.list, wave: () => enemies.wave, maxHealth: K.health, addScore: (n) => { game.score += n; } });
  runner.installAll(ADDONS); window.__prosperAddonTest = () => runner.selfTestAll();
  game.hooks.start.push(() => host.emit('start')); game.hooks.over.push((won) => host.emit(won ? 'won' : 'lost'));
  game.hooks.update.push((dt) => runner.update(dt)); game.hooks.state.push(() => ({ addons: runner.report() }));

  async function startOnline(guest = '', room = 'arena1') {
    if (game.mode === 'playing') return;
    game.ui.setStatus('connecting...');
    try { net = await new NetSession().start(params.get('room') || room, guest); }
    catch (e) { net = null; game.ui.setStatus('online play needs the game server (' + (e.message || 'offline') + ')'); return; }
    startingOnline = true; game.start(); startingOnline = false;
  }
  function leaveOnline() { if (net) { net.close(); net = null; } remotes.clear(); window.__prosperNet = undefined; }

  game.onStart = () => {
    if (!startingOnline) leaveOnline();
    player.reset(); player.health = K.health; enemies.clear(); enemies.spawnWave(); camYaw = 0; waveDelay = 0; lastWave = 1;
    host.emit('wave', 1); game.audio.play('confirm');
  };
  game.onOver = () => { fx.burst(player.position.clone().setY(1.2), 0x27e6ff, 80, 12); };

  game.onUpdate = (dt) => {
    const inp = game.input, mv = inp.axis('move'), look = inp.axis('look');
    camYaw -= look.x * 0.6; if (inp.keys.has('KeyQ')) camYaw += dt * 2; if (inp.keys.has('KeyR')) camYaw -= dt * 2;
    world.update(dt); fx.update(dt);
    if (net) remotes.update(dt, net.remotes, true);
    const hp0 = player.health;
    player.update(dt, camYaw, enemies.list, { x: mv.x, z: -mv.y, jump: inp.down('jump'), fire: inp.down('fire') });
    enemies.update(dt, player);
    const kills = enemies.hit(player.bolts, scene); game.score += kills * 100;
    for (const e of player.events.splice(0)) { if (e === 'fire') game.audio.play('shoot', { volume: 0.35 }); else if (e === 'block') game.audio.play('hurt', { volume: 0.4 }); }
    for (const [kind, pos] of enemies.events.splice(0)) { if (kind === 'kill') { game.audio.play('boom', { volume: 0.5 }); host.emit('kill', pos); } }
    if (player.health < hp0) { game.audio.play('hurt', { volume: 0.7 }); host.emit('hurt', hp0 - player.health); }
    if (!enemies.list.length) {
      waveDelay += dt;
      if (waveDelay > 1.4) {
        waveDelay = 0;
        if (enemies.wave >= K.waves) { game.win(`${K.waves} waves cleared`, game.score); return; }
        enemies.spawnWave(); game.audio.play('wave', { volume: 0.5 }); game.ui.banner(`WAVE ${enemies.wave}`, 1200); lastWave = enemies.wave; host.emit('wave', enemies.wave);
      }
    }
    if (player.health <= 0) { game.lose(`reached wave ${enemies.wave}`, game.score); return; }
    if (net) {
      net.sendInput(player.intent.x, player.intent.z);
      const l = net.local;       // the server is the authority on position: glide to it, snap if far
      if (l) {
        const dx = l.x - player.position.x, dz = l.z - player.position.z;
        if (Math.hypot(dx, dz) > 2.5) { player.position.x = l.x; player.position.z = l.z; }
        else { player.position.x += dx * Math.min(1, dt * 6); player.position.z += dz * Math.min(1, dt * 6); }
      }
    }
    hud.update(game.score, player.health, K.health, enemies.wave);
  };
  game.onIdle = (dt) => { world.update(dt); fx.update(dt); if (net) remotes.update(dt, net.remotes, false); camYaw += dt * 0.12; };   // the menu orbits the arena

  // chase camera: behind and above the player (orbits the centre on the menu and game-over screens), with a little shake
  const camTarget = new THREE.Vector3(), look = new THREE.Vector3();
  game.onRender = (dt) => {
    const cam = game.camera, menu = game.mode !== 'playing' && game.mode !== 'paused';
    const focus = menu ? look.set(0, 1, 0) : player.position;
    camTarget.set(Math.sin(camYaw) * 11 + focus.x, 6.6 + (menu ? 4 : 0), Math.cos(camYaw) * 11 + focus.z);
    cam.position.lerp(camTarget, Math.min(1, dt * 6));
    if (fx.shakeAmt > 0) cam.position.add(new THREE.Vector3((Math.random() - 0.5) * fx.shakeAmt, (Math.random() - 0.5) * fx.shakeAmt, (Math.random() - 0.5) * fx.shakeAmt));
    cam.lookAt(focus.x, 1.4, focus.z);
  };
  game.state = () => ({ mode: game.mode, score: game.score, wave: enemies.wave, health: Math.round(player.health), enemies: enemies.list.length });
  // ?online=1[&guest=NAME][&room=ROOM] joins a room straight away (the multiplayer gate uses this)
  if (params.get('online')) startOnline(params.get('guest') || '', params.get('room') || 'arena1');
}
main().catch((e) => { console.error('[arena] failed to start', e); const d = document.createElement('pre'); d.style.cssText = 'color:#f66;padding:16px;font:12px monospace'; d.textContent = 'failed to start: ' + (e && e.stack || e); document.body.append(d); });
