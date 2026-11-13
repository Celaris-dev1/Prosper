// SKY HOP: wiring. Levels are data (level_system/LevelData.js); the hero, hazards and HUD are units.
import * as THREE from 'three';
import { Game, ChaseCam, Net, RemoteAvatars, defineKnobs, clamp } from '../runtime/index.js';
import { AddonHost, AddonRunner } from '../addons/host.js';
import { ADDONS } from '../addons/index.js';
import { LEVELS, HERO } from '../level_system/LevelData.js';
import { Level } from '../level_system/Level.js';
import { Hero } from '../player_controller/Hero.js';
import { Hud } from '../hud_ui/Hud.js';

async function main() {
  const CFG = await fetch('asset_manifest/config.json').then((r) => r.json()).catch(() => ({}));
  const K = defineKnobs({ id: 'platformer3d', title: 'SKY HOP', startLevel: 1, lives: 3, difficulty: 'normal', character: 'oobi', accent: '#ffd23f', accent2: '#ff6b6b', ...CFG },
    { startLevel: { min: 1, max: 3, int: true }, lives: { min: 1, max: 9, int: true }, difficulty: { choices: ['easy', 'normal', 'hard'] }, character: { choices: ['oobi', 'oodi', 'ooli', 'oopi', 'oozi'] } });

  const game = new Game({
    title: K.title, subtitle: 'Collect the coins. Reach the flag.',
    help: [['WASD / ARROWS', 'move'], ['SPACE', 'jump (hold = higher)'], ['Q / E or right-drag', 'turn the camera'], ['ESC', 'pause']],
    theme: { accent: K.accent, accent2: K.accent2, bg: '#0a1230' }, bestKey: 'platformer3d', background: LEVELS[0].sky, fog: { color: LEVELS[0].fog, density: 0.006 }, bloom: 0.22,
  });
  game.input.bindings.jump = ['Space', 'Pad0'];
  game.input.setTouchButtons([{ label: 'JUMP', action: 'jump' }]);
  const KIT = 'asset_manifest/assets3d/';
  const names = ['block-grass-large', 'block-snow-large', 'coin-gold', 'coin-silver', 'spring', 'trap-spikes', 'spike-block', 'saw', 'flag', 'tree', 'tree-pine', 'tree-snow', 'tree-pine-snow', 'flowers', 'rocks'];
  const models = {}; for (const n of names) models[n] = KIT + n + '.glb';
  for (const c of ['oobi', 'oodi', 'ooli', 'oopi', 'oozi']) models['character-' + c] = KIT + 'character-' + c + '.glb';
  const AU = 'asset_manifest/audio/', sounds = {
    click: 'click_001', confirm: 'confirmation_001', jump: 'phaseJump1', coin: 'handleCoins', powerup: 'powerUp3', hurt: 'impactPunch_medium_000', land: 'impactSoft_heavy_000', step: 'footstep_grass_000', win: 'jingles_HIT03', lose: 'jingles_HIT00' };
  for (const k of Object.keys(sounds)) sounds[k] = AU + sounds[k] + '.ogg';
await game.boot({ models, sounds });

  const sun = game.addSun({ color: 0xffd6a0, intensity: 3.2, sky: 0x8fc8ff, ground: 0x7a5a3a, size: 28, dir: [-0.9, 0.7, 0.45] });
  const hero = new Hero(game, { model: 'character-' + K.character });
  game.scene.add(hero.object);
  const cam = new ChaseCam(game.camera, { distance: 5.6, height: 2.6, lookHeight: 0.7, stiffness: 9, fov: 50 });
  const hud = new Hud(game);
  let level = null, li = clamp(K.startLevel - 1, 0, LEVELS.length - 1), levelTime = 0, totalScore = 0, coinsAll = 0;

  const params = new URLSearchParams(location.search);
  let net = null;
  const ghosts = new RemoteAvatars(game.scene, () => {
    const g = game.assets.model('character-ooli', { height: 0.9 }); g.userData.body = true;
    g.traverse((o) => { if (o.isMesh) { o.material = o.material.clone(); o.material.transparent = true; o.material.opacity = 0.65; } });
    g.userData.animator = game.assets.animator(g); return g;
  });
  async function goOnline() {
    net = new Net({ room: params.get('room') || 'sky1', name: params.get('guest') || '' });
    try { await net.connect(); game.ui.toast('co-op: room ' + net.room); } catch (e) { net = null; game.ui.setStatus('co-op needs the game server'); }
  }
  if (params.get('online')) goOnline();

  function loadLevel(i) {
    if (level) { game.scene.remove(level.group); }
    li = i; level = new Level(game, LEVELS[i], i);
    game.scene.background = new THREE.Color(LEVELS[i].sky); game.scene.fog.color.set(LEVELS[i].fog);
    hero.attach(level); cam.yaw = 0; cam.pitch = 0.35; levelTime = 0;
    game.ui.banner(`${i + 1}. ${LEVELS[i].name}`, 1600);
    host.emit('levelstart', i);
  }
  // add-ons (weather, performance overlay, ...) reach the game only through this host; the common capabilities come from the runtime
  const host = new AddonHost({}), runner = new AddonRunner(host);
  host.provide(game.addonCaps()); host.provide({ hero, jumpSpeed: HERO.jump, levelIndex: () => li }); runner.installAll(ADDONS); window.__prosperAddonTest = () => runner.selfTestAll();
  game.hooks.start.push(() => host.emit('start')); game.hooks.over.push((won) => host.emit(won ? 'won' : 'lost'));
  game.hooks.update.push((dt) => runner.update(dt)); game.hooks.state.push(() => ({ addons: runner.report() }));

  game.onStart = () => { hero.lives = K.lives; totalScore = 0; coinsAll = 0; loadLevel(clamp(K.startLevel - 1, 0, LEVELS.length - 1)); game.audio.play('confirm'); };

  function finishLevel() {
    host.emit('levelclear', li, levelTime);
    const bonus = Math.max(0, Math.round((LEVELS[li].par - levelTime) * 10));
    totalScore += hero.coins * 100 + bonus; coinsAll += hero.coins;
    const all = hero.coins === level.totalCoins;
    game.audio.play('win');
    if (li + 1 < LEVELS.length) { game.ui.toast(`LEVEL CLEAR  +${hero.coins * 100 + bonus}${all ? '  ALL COINS!' : ''}`, 2200); setTimeout(() => { if (game.mode === 'playing') loadLevel(li + 1); }, 1800); hero.complete = true; }
    else { game.score = totalScore; game.win(`${coinsAll} coins · ${LEVELS.length} levels cleared`, totalScore); }
  }

  game.onUpdate = (dt) => {
    const inp = game.input, mv = inp.axis('move'), look = inp.axis('look');
    if (inp.down('mute')) { /* handled by Game */ }
    cam.look(look.x, look.y * 0.7);
    if (game.input.keys.has('KeyQ')) cam.yaw += dt * 1.8; if (game.input.keys.has('KeyE')) cam.yaw -= dt * 1.8;
    const wish = cam.moveVector(mv, new THREE.Vector3());
    levelTime += dt; level.update(dt);
    hero.update(dt, wish, inp.pressed('jump'), inp.down('jump'));
    for (const [kind, extra] of hero.events.splice(0)) {
      if (kind === 'jump') game.audio.play('jump'); else if (kind === 'coin') game.audio.play('coin', { pitch: 1 + (hero.coins % 8) * 0.04 });
      else if (kind === 'spring') game.audio.play('powerup', { pitch: 1.4 }); else if (kind === 'hurt') { game.audio.play('hurt'); cam.shake.add(0.45); }
      else if (kind === 'fell') { game.audio.play('lose', { volume: 0.6 }); cam.shake.add(0.3); } else if (kind === 'land') game.audio.play('land', { volume: 0.6 });
      else if (kind === 'step') game.audio.play('step', { volume: 0.4 }); else if (kind === 'checkpoint') { game.audio.play('confirm'); game.ui.toast('CHECKPOINT'); }
      else if (kind === 'goal') finishLevel(); else if (kind === 'dead') { game.score = totalScore + hero.coins * 100; game.lose(`reached level ${li + 1}`, game.score); }
    }
    cam.update(dt, hero.pos);
    if (net) { net.sendPose(hero.pos, hero.facing, hero.state, 'lv=' + li); ghosts.update(net); for (const o of ghosts.objs.values()) { const a = o.userData.animator, want = o.userData.remoteAnim || 'idle'; if (a && want !== o.userData.animState) { a.play(want); o.userData.animState = want; } if (a) a.update(dt); }}
    hud.update({ level: li + 1, name: LEVELS[li].name, coins: hero.coins, total: level.totalCoins, lives: hero.lives, time: levelTime });
  };
  game.onRender = (dt) => {
    if (game.mode === 'menu' || game.mode === 'loading') {
      const t = performance.now() / 7000;
      if (!level) { loadLevel(li); }
      const p = level.platforms[3] || level.platforms[0];
      game.camera.position.set(p.x + Math.sin(t) * 9, p.y + 5, p.z + Math.cos(t) * 9); game.camera.lookAt(p.x, p.y + 0.6, p.z);
      level.update(dt); hero.update(dt, new THREE.Vector3(), false, false);
    }
  };
  game.state = () => ({ mode: game.mode, score: game.score, level: li + 1, coins: hero ? hero.coins : 0, lives: hero ? hero.lives : 0, x: hero ? +hero.pos.x.toFixed(2) : 0, y: hero ? +hero.pos.y.toFixed(2) : 0 });
}
main().catch((e) => { console.error('[platformer] failed to start', e); const d = document.createElement('pre'); d.style.cssText = 'color:#f66;padding:16px;font:12px monospace'; d.textContent = 'failed to start: ' + (e && e.stack || e); document.body.append(d); });
