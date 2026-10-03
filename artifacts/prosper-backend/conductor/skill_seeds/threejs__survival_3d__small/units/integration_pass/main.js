// WILDS WATCH: wiring. The world, base, survivor, zombies, night director and HUD are units; this file owns input,
// the day/night look, scoring and co-op.
import * as THREE from 'three';
import { Game, ChaseCam, Net, RemoteAvatars, defineKnobs, clamp, lerp } from '../runtime/index.js';
import { AddonHost, AddonRunner } from '../addons/host.js';
import { ADDONS } from '../addons/index.js';
import { World, makeLayout, clockAt, SIZE, CELL, CAMP } from '../world_system/World.js';
import { Base, KINDS, SHARPEN, canAfford, pay, refund } from '../build_system/Build.js';
import { Survivor, SURV } from '../player_controller/Survivor.js';
import { Nights } from '../enemy_ai/Nights.js';
import { Hud } from '../hud_ui/Hud.js';

const DIFF = { easy: { hp: 0.75, n: 0.75 }, normal: { hp: 1, n: 1 }, hard: { hp: 1.35, n: 1.3 } };
const DAY = new THREE.Color(0x9fd0ff), DUSK = new THREE.Color(0xff9a6a), NIGHT = new THREE.Color(0x070b1c);

async function main() {
  const CFG = await fetch('asset_manifest/config.json').then((r) => r.json()).catch(() => ({}));
  const K = defineKnobs({ id: 'survival3d', title: 'WILDS WATCH', nights: 5, difficulty: 'normal', dayLength: 100, seed: 0, accent: '#ffb347', accent2: '#8bd36b', ...CFG },
    { nights: { min: 1, max: 12, int: true }, difficulty: { choices: ['easy', 'normal', 'hard'] }, dayLength: { min: 40, max: 300, int: true }, seed: { min: 0, max: 999999, int: true } });
  const D = DIFF[K.difficulty] || DIFF.normal, params = new URLSearchParams(location.search);
  const seed = Number(params.get('seed')) || K.seed || Math.floor(Math.random() * 99999) + 1;
  const NIGHT_LEN = 60, DAY_LEN = Number(params.get('day')) || K.dayLength;   // ?day=20 shortens the day for quick tests

  const game = new Game({
    title: K.title, subtitle: `Gather by day. Hold the camp for ${K.nights} nights.`,
    help: [['WASD / ARROWS', 'move'], ['SPACE / click', 'swing: chop, mine, fight'], ['1 / 2 / 3', 'pick wall / campfire / trap'], ['E', 'build in front of you'], ['X', 'tear down (half refund)'], ['4', 'sharpen axe'], ['SHIFT', 'roll'], ['ESC', 'pause']],
    theme: { accent: K.accent, accent2: K.accent2, bg: '#08100a' }, bestKey: 'survival3d', background: 0x9fd0ff, fog: { color: 0x9fd0ff, density: 0.012 }, bloom: 0.22,
  });
  game.input.bindings.attack = ['Space', 'Mouse0', 'Pad0']; game.input.bindings.dodge = ['ShiftLeft', 'ShiftRight', 'Pad1'];
  game.input.bindings.build = ['KeyE', 'Pad2']; game.input.bindings.tear = ['KeyX'];
  game.input.setTouchButtons([{ label: 'ATTACK', action: 'attack' }, { label: 'ROLL', action: 'dodge' }, { label: 'BUILD', action: 'build' }, { label: 'TEAR', action: 'tear' }], { lift: { portrait: 130, landscape: 56 } });   // clear of the build bar
  game.input.bindings.k1 = ['Digit1']; game.input.bindings.k2 = ['Digit2']; game.input.bindings.k3 = ['Digit3']; game.input.bindings.k4 = ['Digit4'];
  const KIT = 'asset_manifest/assets3d/', AU = 'asset_manifest/audio/';
  const names = ['tree', 'tree-tall', 'rock-a', 'rock-b', 'rock-c', 'grass-large', 'tent', 'fence-fortified', 'campfire-pit', 'metal-panel-screws-narrow', 'character-female-a', 'character-male-b', 'character-male-c', 'character-female-c', 'character-male-e'];
  const models = {}; for (const n of names) models[n] = KIT + n + '.glb';
  const sounds = { chop: 'chop', step: 'footstep03', build: 'metalLatch', pickup: 'handleSmallLeather', swing: 'knifeSlice', hit: 'impactPunch_medium_001', hurt: 'impactSoft_heavy_001', crash: 'impactMetal_heavy_001', zdie: 'impactSoft_medium_000', dusk: 'impactBell_heavy_000' };
  for (const k of Object.keys(sounds)) sounds[k] = AU + sounds[k] + '.ogg';
  await game.boot({ models, sounds });

  const sun = new THREE.DirectionalLight(0xfff0d8, 2.4); sun.position.set(-30, 50, 20); sun.castShadow = true; sun.shadow.mapSize.set(1024, 1024);
  const sc = sun.shadow.camera; sc.left = -34; sc.right = 34; sc.top = 34; sc.bottom = -34; sc.near = 1; sc.far = 160; sun.target.position.set(CAMP.x, 0, CAMP.z);
  const hemi = new THREE.HemisphereLight(0xbfdcff, 0x3a4a2a, 0.9); game.scene.add(sun, sun.target, hemi);
  const me = new Survivor(game); game.scene.add(me.object);
  const cam = new ChaseCam(game.camera, { distance: 11, height: 8, lookHeight: 1.2, stiffness: 7, fov: 55, minPitch: 0.1, maxPitch: 0.9 });
  const hud = new Hud(game, { onPick: (k) => pick(k), onSharpen: () => sharpen() });
  let world = null, base = null, nights = null, t = 0, kills = 0, picked = null, ghostCell = null, over = false, trapT = 0, healT = 0;
  const ghost = new THREE.Group(); ghost.visible = false; game.scene.add(ghost);

  let net = null;
  const ghosts = new RemoteAvatars(game.scene, () => {
    const g = game.assets.model('character-male-b', { scale: 3.4 }); g.userData.body = true;
    g.traverse((o) => { if (o.isMesh) { o.material = o.material.clone(); o.material.transparent = true; o.material.opacity = 0.6; } });
    g.userData.animator = game.assets.animator(g); return g;
  });
  async function goOnline() {
    net = new Net({ room: params.get('room') || 'wilds' + seed, name: params.get('guest') || '' });
    try {
      await net.connect(); game.ui.toast('co-op: room ' + net.room);
      net.on('event', ({ kind, payload }) => {
        if (!base || game.mode !== 'playing') return;
        const [a, b, c] = String(payload).split(',');
        if (kind === 'build' && KINDS[a] && base.canPlace(+b, +c)) base.place(a, +b, +c);
        else if (kind === 'tear' && base.at(+b, +c) && base.at(+b, +c) !== base.heart) base.remove(base.at(+b, +c));
        else if (kind === 'gather') { const n = world.nodes[+a]; if (n && n.alive) { n.alive = false; n.obj.visible = false; } }
      });
    } catch (e) { net = null; game.ui.setStatus('co-op needs the game server'); }
  }
  if (params.get('online')) goOnline();
  const send = (kind, payload) => net && net.sendEvent(kind, payload);

  const blocked = (x, z, r) => base.blocked(x, z, r) || world.blocked(x, z, r);
  function pick(k) { picked = picked === k ? null : k; game.audio.play('click', { volume: 0.4 }); rebuildGhost(); }
  function rebuildGhost() {
    while (ghost.children.length) ghost.remove(ghost.children[0]);
    if (!picked) return;
    const d = KINDS[picked], m = game.assets.model(d.model, { scale: d.scale, shadows: false });
    m.traverse((o) => { if (o.isMesh) { o.material = o.material.clone(); o.material.transparent = true; o.material.opacity = 0.55; } }); ghost.add(m); ghost.userData.mats = [];
    m.traverse((o) => { if (o.isMesh) ghost.userData.mats.push(o.material); });
  }
  const front = () => { const f = me.facingVector(), x = me.pos.x + f.x * 2.6, z = me.pos.z + f.z * 2.6; return [Math.floor(x / CELL), Math.floor(z / CELL)]; };
  function tryBuild() {
    if (!picked) return; const [gx, gz] = front(), d = KINDS[picked];
    if (!base.canPlace(gx, gz, [me.pos])) { game.ui.toast('CAN\'T BUILD HERE', 900); return; }
    if (!canAfford(me, d.cost)) { game.ui.toast('NOT ENOUGH RESOURCES', 1100); return; }
    pay(me, d.cost); base.place(picked, gx, gz); game.audio.play('build'); send('build', `${picked},${gx},${gz}`);
  }
  function tear() {
    const [gx, gz] = front(), s = base.at(gx, gz); if (!s || s === base.heart) return;
    refund(me, KINDS[s.kind].cost); base.remove(s); game.audio.play('crash', { volume: 0.4 }); send('tear', `x,${gx},${gz}`);
  }
  function sharpen() { if (me.stone >= SHARPEN.cost && me.sharpen(me.stone)) { me.stone -= SHARPEN.cost; game.audio.play('build'); game.ui.toast(`AXE LEVEL ${me.sharp}`); } }

  function reset() {
    if (world) world.dispose(); if (base) base.dispose(); if (nights) nights.clear();
    world = new World(game, makeLayout(seed)); base = new Base(game); nights = new Nights(game, { seed, hpScale: D.hp, countScale: D.n });
    me.reset(); me.place(new THREE.Vector3(CAMP.x + 3, 0, CAMP.z + 4)); me.wood = 4; me.stone = 0; kills = 0; t = 0; over = false; picked = null; rebuildGhost();
    cam.yaw = 0; cam.pitch = 0.6;
  }
  // add-ons (weather, performance overlay, ...) reach the game only through this host; the common capabilities come from the runtime
  const host = new AddonHost({}), runner = new AddonRunner(host);
  host.provide(game.addonCaps()); host.provide({ me, nights: () => nights, camp: CAMP, addScore: (n) => { game.score += n; } }); runner.installAll(ADDONS); window.__prosperAddonTest = () => runner.selfTestAll();
  game.hooks.start.push(() => host.emit('start')); game.hooks.over.push((won) => host.emit(won ? 'won' : 'lost'));
  game.hooks.update.push((dt) => runner.update(dt)); game.hooks.state.push(() => ({ addons: runner.report() }));

  game.onStart = () => { reset(); game.audio.play('confirm'); game.ui.banner('DAY 1', 1500); };

  function strike() {
    const f = me.facingVector(), cone = (e) => { const d = new THREE.Vector3(e.x - me.pos.x, 0, e.z - me.pos.z), l = d.length(); return l <= SURV.range + 0.8 && (l < 0.9 || Math.acos(clamp(f.dot(d.normalize()), -1, 1)) <= SURV.arc); };
    let node = null, nd = 1e9;
    for (const n of world.nodes) if (n.alive && cone(n)) { const d = Math.hypot(n.x - me.pos.x, n.z - me.pos.z); if (d < nd) { nd = d; node = n; } }
    const hits = nights.zombies.filter((z) => !z.dead && cone({ x: z.pos.x, z: z.pos.z }));
    if (hits.length) {
      for (const z of hits) { const dmg = Math.round(me.damage * (0.9 + Math.random() * 0.2)); if (z.hurt(dmg, me.pos, SURV.knockback)) { kills++; game.score += 10; game.audio.play('zdie', { volume: 0.6 }); } else game.audio.play('hit', { volume: 0.7 }); cam.shake.add(0.12); }
    } else if (node) {
      const res = node.wood ? 'wood' : 'stone'; me[res]++; game.audio.play('chop', { pitch: node.wood ? 1 : 1.5, volume: 0.8 });
      if (world.hit(node)) { me[res] += node.yield; game.audio.play('pickup'); send('gather', String(node.id)); }
    }
  }

  function applyLight(c) {
    const day = 1 - c.dark, sky = new THREE.Color().copy(DAY).lerp(DUSK, c.dark < 0.7 && c.dark > 0 ? Math.sin(c.dark * Math.PI) * 0.8 : 0).lerp(NIGHT, c.dark);
    game.scene.background.copy(sky); game.scene.fog.color.copy(sky); game.scene.fog.density = lerp(0.012, 0.03, c.dark);
    sun.intensity = lerp(2.4, 0.35, c.dark); sun.color.setHex(c.dark > 0.2 && c.dark < 0.8 ? 0xffa56a : c.dark >= 0.8 ? 0x8aa0ff : 0xfff0d8); hemi.intensity = lerp(0.9, 0.35, c.dark);
  }

  game.onUpdate = (dt) => {
    const inp = game.input; t += dt;
    if (inp.pressed('k1')) pick('wall'); if (inp.pressed('k2')) pick('campfire'); if (inp.pressed('k3')) pick('trap'); if (inp.pressed('k4')) sharpen();
    if (inp.pressed('build')) tryBuild(); if (inp.pressed('tear')) tear();
    cam.look(inp.axis('look').x * 0.5, 0);
    const wish = cam.moveVector(inp.axis('move'), new THREE.Vector3());
    me.update(dt, wish, blocked, { attack: inp.pressed('attack'), dodge: inp.pressed('dodge') });
    const c = clockAt(t, DAY_LEN, NIGHT_LEN); nights.update(dt, c); applyLight(c);
    for (const [kind, n] of nights.events.splice(0)) {
      if (kind === 'dusk') { host.emit('dusk', n); game.audio.play('dusk'); game.ui.banner(`NIGHT ${n + 1}`, 1800); }
      else if (kind === 'dawn') { host.emit('dawn', n); if (n + 1 >= K.nights && !over) { over = true; game.win(`${kills} zombies · ${K.nights} nights`, game.score + (n + 1) * 100 + me.hp); } else if (!over) { game.ui.banner(`DAY ${n + 2}`, 1600); game.score += 100; } }
    }
    for (const z of nights.zombies) { z.update(dt, me, base, nights.zombies); if (z.struck) { const [s, dmg] = z.struck; z.struck = null; if (base.damage(s, dmg)) game.audio.play('crash', { volume: 0.6 }); else game.audio.play('hit', { volume: 0.3 }); } }
    nights.zombies = nights.zombies.filter((z) => { if (z.gone) { game.scene.remove(z.object); return false; } return true; });
    // traps hurt zombies that step on them; campfires heal the survivor
    trapT -= dt; if (trapT <= 0) { trapT = 0.5; for (const s of base.list) if (s.kind === 'trap') for (const z of nights.zombies) if (!z.dead && Math.hypot(z.pos.x - s.x, z.pos.z - s.z) < 1.1) { if (z.hurt(14, null)) { kills++; game.score += 10; } s.hp -= 4; if (s.hp <= 0) base.remove(s); } }
    healT -= dt; if (healT <= 0 && !me.dead) { healT = 0.5; for (const s of base.list) if (s.kind === 'campfire' && Math.hypot(s.x - me.pos.x, s.z - me.pos.z) < 6) me.heal(KINDS.campfire.heal * 0.5); }
    for (const [kind, v] of me.events.splice(0)) {
      if (kind === 'swing') { game.audio.play('swing', { volume: 0.5 }); } else if (kind === 'strike') strike();
      else if (kind === 'hurt') { game.audio.play('hurt'); cam.shake.add(0.4); } else if (kind === 'step') game.audio.play('step', { volume: 0.25 });
      else if (kind === 'dead' && !over) { over = true; game.lose(`survived ${Math.min(K.nights, c.night + (c.isNight ? 1 : 0))} night(s)`, game.score); }
    }
    for (const [kind] of base.events.splice(0)) if (kind === 'heart-down' && !over) { over = true; game.lose('the camp fell', game.score); }
    world.update(dt); base.update(dt, t, !c.isNight);
    // build preview in front of the survivor
    ghost.visible = !!picked && game.mode === 'playing';
    if (ghost.visible) { const [gx, gz] = front(), ok = base.canPlace(gx, gz, [me.pos]) && canAfford(me, KINDS[picked].cost); ghost.position.set((gx + 0.5) * CELL, 0, (gz + 0.5) * CELL); for (const m of ghost.userData.mats || []) m.color.set(ok ? 0xffffff : 0xff6666); }
    cam.update(dt, me.pos);
    if (net) { net.sendPose(me.pos, me.facing, me.state); ghosts.update(net); for (const o of ghosts.objs.values()) { const a = o.userData.animator, want = o.userData.remoteAnim || 'idle'; if (a && want !== o.userData.animState) { a.play(want); o.userData.animState = want; } if (a) a.update(dt); } }
    hud.update({ hp: me.hp, hpMax: SURV.hp, stamina: me.stamina, staminaMax: SURV.stamina, day: c.night, night: c.night, isNight: c.isNight, nights: K.nights, wood: me.wood, stone: me.stone, picked, sharp: me.sharp, heartHp: base.heart.hp, heartMax: base.heart.max });
  };
  game.onRender = (dt) => {
    if (game.mode === 'menu' || game.mode === 'loading') {
      if (!world) reset();
      const a = performance.now() / 8000; game.camera.position.set(CAMP.x + Math.sin(a) * 14, 8, CAMP.z + Math.cos(a) * 14); game.camera.lookAt(CAMP.x, 1, CAMP.z + 1); applyLight({ dark: 0 });
    }
  };
  game.state = () => ({ mode: game.mode, score: game.score, night: nights ? nights.lastNight + 1 : 0, zombies: nights ? nights.zombies.filter((z) => !z.dead).length : 0, hp: me.hp, wood: me.wood, stone: me.stone, structures: base ? base.list.length : 0, campHp: base ? base.heart.hp : 0, kills, x: +me.pos.x.toFixed(2), z: +me.pos.z.toFixed(2) });
}
main().catch((e) => { console.error('[survival] failed to start', e); const d = document.createElement('pre'); d.style.cssText = 'color:#f66;padding:16px;font:12px monospace'; d.textContent = 'failed to start: ' + (e && e.stack || e); document.body.append(d); });
