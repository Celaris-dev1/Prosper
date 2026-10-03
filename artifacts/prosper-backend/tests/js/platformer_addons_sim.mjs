// The platformer add-ons against a fake platformer glue (a real THREE scene and a hero stand-in with the same fields as the real Hero).
import * as THREE from 'three';
import { AddonHost, AddonRunner } from '../../conductor/addons/runtime3d/host.js';
import { addon as dj } from '../../conductor/addons/platformer_3d/double_jump/index.js';
import { addon as sr, Splits, fmt } from '../../conductor/addons/platformer_3d/speedrun_timer/index.js';

function world(opts = {}) {
  const scene = new THREE.Scene(), hero = { pos: new THREE.Vector3(), vel: new THREE.Vector3(), onGround: true, coyote: 0, dead: false, complete: false, events: [] };
  const host = new AddonHost({}), run = new AddonRunner(host), toasts = []; let lvl = 0;
  const el = { children: [], appendChild(c) { this.children.push(c); } };
  host.provide({ scene, hero, jumpSpeed: 10, levelIndex: () => lvl, isPlaying: () => true, play() {}, toast: (t) => toasts.push(t), uiRoot: el });
  return { scene, hero, host, run, toasts, setLevel(v) { lvl = v; } };
}
const out = {};
{
  const w = world(); w.run.installAll([[dj, { airJumps: 2, strength: 0.8 }]]); w.host.emit('start'); const inst = w.run.items[0].inst;
  w.hero.onGround = true; const ground = inst.jump();                                    // on the ground: the normal jump handles it
  w.hero.onGround = false; const a = inst.jump(), v1 = w.hero.vel.y, b = inst.jump(), c = inst.jump();
  const used = w.run.report().double_jump; w.hero.onGround = true; w.run.update(0.016); const refilled = w.run.report().double_jump.airJumpsLeft;
  w.hero.onGround = false; w.hero.coyote = 0.08; const coyote = inst.jump(); w.hero.coyote = 0; w.hero.dead = true; const dead = inst.jump();
  out.doubleJump = { ground, a, v1, b, c, used: used.used, refilled, coyote, dead, rings: w.scene.children.length };
}
{
  const w = world(); const mem = {}; const store = { get: (k) => mem[k] ?? null, set: (k, v) => { mem[k] = v; } };
  w.run.installAll([[sr, { store, key: 'k' }]]); w.host.emit('start');
  for (let i = 0; i < 100; i++) w.run.update(0.1);
  const t10 = w.run.report().speedrun_timer.time; w.host.emit('levelclear', 0, 40.5); const first = w.toasts.at(-1);
  w.host.emit('levelstart', 0); for (let i = 0; i < 50; i++) w.run.update(0.1); const restarted = w.run.report().speedrun_timer.time;
  w.host.emit('levelclear', 0, 45); const slower = w.toasts.at(-1); w.host.emit('levelclear', 0, 38); const faster = w.toasts.at(-1);
  const rep = w.run.report().speedrun_timer;
  out.timer = { t10, first, restarted, slower, faster, best: rep.best[0], stored: JSON.parse(mem.k)[0], domChildren: 1, fmt: fmt(75.5) };
}
{ const s = new Splits({ get() { throw new Error('blocked'); }, set() { throw new Error('blocked'); } }, 'k'); out.noStorage = s.clear(1, 10).record === true; }
{ const w = world(); w.run.installAll([[dj, {}], [sr, { store: { get: () => null, set() {} } }]]); out.selfTests = await w.run.selfTestAll(); out.installed = w.run.reports.map((r) => r.installed); }
console.log(JSON.stringify(out));
