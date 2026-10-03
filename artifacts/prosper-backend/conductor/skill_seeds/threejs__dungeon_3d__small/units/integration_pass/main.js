// CRYPT DELVE: wiring. Floors come from the seeded generator, the dungeon, hero, orcs and combat are units.
import * as THREE from 'three';
import { Game, ChaseCam, Net, RemoteAvatars, defineKnobs, clamp, rng } from '../runtime/index.js';
import { AddonHost, AddonRunner } from '../addons/host.js';
import { ADDONS } from '../addons/index.js';
import { generate } from '../dungeon_system/Gen.js';
import { Dungeon, S } from '../dungeon_system/Dungeon.js';
import { Hero, HERO } from '../player_controller/Hero.js';
import { Orc } from '../enemy_ai/Orc.js';
import { swingTargets, Floaters } from '../combat_system/Combat.js';
import { Hud } from '../hud_ui/Hud.js';

const DIFF = { easy: { hp: 0.7, dmg: 0.7, n: 0.8 }, normal: { hp: 1, dmg: 1, n: 1 }, hard: { hp: 1.4, dmg: 1.3, n: 1.25 } };

async function main() {
  const CFG = await fetch('asset_manifest/config.json').then((r) => r.json()).catch(() => ({}));
  const K = defineKnobs({ id: 'dungeon3d', title: 'CRYPT DELVE', floors: 3, difficulty: 'normal', seed: 0, hero: 'character-human', accent: '#ffb347', accent2: '#c0392b', ...CFG },
    { floors: { min: 1, max: 8, int: true }, difficulty: { choices: ['easy', 'normal', 'hard'] }, seed: { min: 0, max: 999999, int: true }, hero: { choices: ['character-human', 'character-orc'] } });
  const D = DIFF[K.difficulty] || DIFF.normal;
  const params = new URLSearchParams(location.search);
  const baseSeed = Number(params.get('seed')) || K.seed || Math.floor(Math.random() * 99999) + 1;

  const game = new Game({
    title: K.title, subtitle: 'Find the key. Open the gate. Descend.',
    help: [['WASD / ARROWS', 'move'], ['SPACE / click', 'sword swing'], ['SHIFT', 'dodge roll (i-frames)'], ['E', 'open chest / gate'], ['Q', 'drink potion'], ['ESC', 'pause']],
    theme: { accent: K.accent, accent2: K.accent2, bg: '#07050c' }, bestKey: 'dungeon3d', background: 0x07050c, fog: { color: 0x07050c, density: 0.02 }, bloom: 0.25,
  });
  game.input.bindings.attack = ['Space', 'Mouse0', 'Pad0'];
  game.input.bindings.dodge = ['ShiftLeft', 'ShiftRight', 'Pad1'];
  game.input.setTouchButtons([{ label: 'ATTACK', action: 'attack' }, { label: 'DODGE', action: 'dodge' }, { label: 'POTION', action: 'potion' }, { label: 'USE', action: 'interact' }]);
  game.input.bindings.potion = ['KeyQ', 'Pad3'];
  const KIT = 'asset_manifest/assets3d/';
  const names = ['character-human', 'character-orc', 'floor', 'floor-detail', 'wall', 'column', 'chest', 'key', 'potion', 'coin', 'gate', 'trap', 'barrel', 'pot', 'rocks', 'stones'];
  const models = {}; for (const n of names) models[n] = KIT + n + '.glb';
  const AU = 'asset_manifest/audio/';
  const sounds = { swing: 'knifeSlice.ogg', hit: 'impactPunch_medium_000.ogg', hurt: 'impactSoft_heavy_000.ogg', coin: 'handleCoins.ogg', step: 'footstep00.ogg', gate: 'doorOpen_1.ogg', chest: 'creak2.ogg', clang: 'impactMetal_light_001.ogg', pickup: 'cloth1.ogg', boom: 'impactMetal_heavy_000.ogg' };
  for (const k of Object.keys(sounds)) sounds[k] = AU + sounds[k];
  await game.boot({ models, sounds });

  const hero = new Hero(game, { model: K.hero }); game.scene.add(hero.object);
  const cam = new ChaseCam(game.camera, { distance: 6.5, height: 6.5, lookHeight: 0.8, stiffness: 7, fov: 52, minPitch: 0.4, maxPitch: 1.2 });
  cam.pitch = 0.9;
  const hud = new Hud(game), floaters = new Floaters(game);
  let dungeon = null, orcs = [], fl = 0, kills = 0, time = 0, flow = null, flowT = 0, boss = null;

  // co-op: everyone with the same ?seed sees the same dungeon; poses relayed as ghosts
  let net = null;
  const ghosts = new RemoteAvatars(game.scene, () => {
    const g = game.assets.model('character-human', { scale: S }); g.userData.body = true;
    g.traverse((o) => { if (o.isMesh) { o.material = o.material.clone(); o.material.transparent = true; o.material.opacity = 0.6; } });
    g.userData.animator = game.assets.animator(g); return g;
  });
  async function goOnline() {
    net = new Net({ room: params.get('room') || 'crypt' + baseSeed, name: params.get('guest') || '' });
    try { await net.connect(); game.ui.toast('co-op: room ' + net.room); } catch (e) { net = null; game.ui.setStatus('co-op needs the game server'); }
  }
  if (params.get('online')) goOnline();

  function loadFloor(i) {
    if (dungeon) dungeon.dispose(); for (const o of orcs) game.scene.remove(o.object); orcs = []; boss = null;
    fl = i; const data = generate({ seed: baseSeed + i * 7919, floor: i + 1 });
    dungeon = new Dungeon(game, data);
    hero.place(dungeon.centre(data.start.cx, data.start.cy)); hero.keys = 0; flow = null; flowT = 0;
    const R = rng(data.seed + 5), n = Math.max(1, Math.round(D.n));
    for (const sp of data.spawns.enemies) { if (R() > D.n && D.n < 1) continue; orcs.push(new Orc(game, dungeon.centre(sp.x, sp.y), { hp: 40 * D.hp * (1 + i * 0.2), damage: 10 * D.dmg * (1 + i * 0.1), speed: 2.8 + i * 0.15 })); }
    if (i === K.floors - 1) {
      boss = new Orc(game, dungeon.centre(data.exit.cx, data.exit.cy + (data.exit.h > 3 ? 1 : 0)), { hp: 220 * D.hp, damage: 20 * D.dmg, speed: 3.2, scale: 1.7, boss: true, tint: 0xff8866 }); orcs.push(boss);
    }
    for (const o of orcs) game.scene.add(o.object);
    cam.yaw = 0; cam.pitch = 0.9; dungeon.reveal(hero.pos.x, hero.pos.z, 8); hud.show(true);
    game.ui.banner(i === K.floors - 1 ? `FLOOR ${i + 1} · THE WARDEN` : `FLOOR ${i + 1}`, 1800);
    host.emit('floor', i);
  }
  // add-ons (weather, performance overlay, ...) reach the game only through this host; the common capabilities come from the runtime
  const host = new AddonHost({}), runner = new AddonRunner(host);
  host.provide(game.addonCaps()); host.provide({ hero, enemies: () => orcs, floorIndex: () => fl, floors: K.floors, addScore: (n) => { game.score += n; } }); runner.installAll(ADDONS); window.__prosperAddonTest = () => runner.selfTestAll();
  game.hooks.start.push(() => host.emit('start')); game.hooks.over.push((won) => host.emit(won ? 'won' : 'lost'));
  game.hooks.update.push((dt) => runner.update(dt)); game.hooks.state.push(() => ({ addons: runner.report() }));

  game.onStart = () => { hero.reset(); kills = 0; time = 0; loadFloor(0); game.audio.play('confirm'); };

  function interact() {
    const p = hero.pos;
    for (const c of dungeon.chests) if (!c.open && Math.hypot(c.x - p.x, c.z - p.z) < 2.2) {
      c.open = true; c.anim.play('open', { loop: false }); game.audio.play('chest', { volume: 0.8 });
      const r = Math.random(); if (r < 0.5) { hero.potions++; floaters.add('+POTION', c.obj.position, '#7ef'); } else { hero.coins += 25; floaters.add('+25', c.obj.position, '#fd3'); }
    }
    const g = dungeon.gate;
    if (Math.hypot(g.x - p.x, g.z - p.z) < 3.4) {
      if (!g.open && hero.keys > 0) { hero.keys--; dungeon.openGate(); game.audio.play('gate'); game.ui.toast('GATE UNLOCKED'); }
      else if (!g.open) game.ui.toast('LOCKED – find the key');
    }
  }

  game.onUpdate = (dt) => {
    const inp = game.input; time += dt;
    cam.look(inp.axis('look').x * 0.5, 0);
    const wish = cam.moveVector(inp.axis('move'), new THREE.Vector3());
    hero.update(dt, wish, dungeon, { attack: inp.pressed('attack'), dodge: inp.pressed('dodge'), potion: inp.pressed('potion') });
    if (inp.pressed('interact')) interact();
    flowT -= dt; if (!flow || flowT <= 0) { flow = dungeon.flowFrom(hero.pos.x, hero.pos.z); flowT = 0.25; }
    for (const o of orcs) o.update(dt, hero, dungeon, flow, orcs);
    orcs = orcs.filter((o) => { if (o.gone) { game.scene.remove(o.object); return false; } return true; });
    dungeon.update(dt, time); floaters.update(dt); dungeon.reveal(hero.pos.x, hero.pos.z, 7);

    for (const [kind, v] of hero.events.splice(0)) {
      if (kind === 'swing') game.audio.play('swing', { volume: 0.6 });
      else if (kind === 'strike') {
        for (const e of swingTargets(hero, orcs)) {
          const dmg = Math.round(HERO.damage * (0.9 + Math.random() * 0.2)), dead = e.hurt(dmg, hero.pos, HERO.knockback);
          floaters.add(String(dmg), e.pos, '#ffd23f'); game.audio.play('hit', { volume: 0.8 }); cam.shake.add(e.boss ? 0.12 : 0.18);
          if (dead) { kills++; host.emit('kill', e); game.score += e.boss ? 1000 : 100; hero.coins += e.boss ? 100 : 5; game.audio.play('boom', { volume: 0.7 }); }
        }
      }
      else if (kind === 'roll') game.audio.play('boost', { volume: 0.5 });
      else if (kind === 'hurt') { game.audio.play('hurt'); cam.shake.add(0.4); floaters.add('-' + v, hero.pos, '#f55'); }
      else if (kind === 'potion') { game.audio.play('powerup'); floaters.add('+45', hero.pos, '#6f6'); }
      else if (kind === 'step') game.audio.play('step', { volume: 0.25 });
      else if (kind === 'dead') game.lose(`fell on floor ${fl + 1} · ${kills} orcs slain`, game.score + hero.coins);
    }
    // pickups and traps
    for (const it of dungeon.items) if (!it.taken && Math.hypot(it.x - hero.pos.x, it.z - hero.pos.z) < 1.4) {
      it.taken = true; it.obj.visible = false;
      if (it.kind === 'coin') { hero.coins += 10; game.score += 10; game.audio.play('coin'); }
      else if (it.kind === 'potion') { hero.potions++; game.audio.play('pickup'); floaters.add('+POTION', hero.pos, '#7ef'); }
      else if (it.kind === 'key') { hero.keys++; game.audio.play('clang'); game.ui.toast('KEY FOUND – reach the gate'); }
    }
    for (const t of dungeon.traps) if (t.active && Math.hypot(t.x - hero.pos.x, t.z - hero.pos.z) < 1.0) hero.hurt(12 * D.dmg);
    // gate: stepping onto the open gate descends
    const g = dungeon.gate;
    if (g.open && Math.hypot(g.x - hero.pos.x, g.z - hero.pos.z) < 1.6 && (!boss || boss.dead)) {
      if (fl + 1 < K.floors) { game.audio.play('win'); loadFloor(fl + 1); }
      else game.win(`${kills} orcs slain · ${K.floors} floors`, game.score + hero.coins * 2);
    }
    cam.update(dt, hero.pos);
    if (net) { net.sendPose(hero.pos, hero.facing, hero.state, 'f=' + fl); ghosts.update(net); for (const o of ghosts.objs.values()) { const a = o.userData.animator, want = o.userData.remoteAnim || 'idle'; if (a && want !== o.userData.animState) { a.play(want); o.userData.animState = want; } if (a) a.update(dt); } }
    const alive = boss && !boss.dead ? boss : null;
    hud.update({ hp: hero.hp, hpMax: HERO.hp, stamina: hero.stamina, staminaMax: HERO.stamina, floor: fl + 1, floors: K.floors, coins: hero.coins, keys: hero.keys, potions: hero.potions, boss: alive && alive.alerted ? alive : null });
    hud.minimap(dungeon, hero, orcs);
  };
  game.onRender = (dt) => {
    if (game.mode === 'menu' || game.mode === 'loading') {
      if (!dungeon) loadFloor(0);
      const t = performance.now() / 6000, p = dungeon.centre(dungeon.data.start.cx, dungeon.data.start.cy);
      game.camera.position.set(p.x + Math.sin(t) * 8, 6, p.z + Math.cos(t) * 8); game.camera.lookAt(p.x, 0.8, p.z); dungeon.update(dt, t * 6); hero.update(dt, new THREE.Vector3(), dungeon, {});
    }
  };
  game.state = () => ({ mode: game.mode, score: game.score, floor: fl + 1, hp: hero.hp, keys: hero.keys, coins: hero.coins, kills, enemies: orcs.filter((o) => !o.dead).length, x: +hero.pos.x.toFixed(2), z: +hero.pos.z.toFixed(2), gateOpen: dungeon ? dungeon.gate.open : false });
}
main().catch((e) => { console.error('[dungeon] failed to start', e); const d = document.createElement('pre'); d.style.cssText = 'color:#f66;padding:16px;font:12px monospace'; d.textContent = 'failed to start: ' + (e && e.stack || e); document.body.append(d); });
