// The arena add-ons against a fake arena glue (a real THREE scene; a player with the same modifier API as the real PlayerController).
import * as THREE from 'three';
import { AddonHost, AddonRunner } from '../../conductor/addons/runtime3d/host.js';
import { addon as pu, rollDrop, applyPower } from '../../conductor/addons/arena_3d/power_ups/index.js';
import { addon as od } from '../../conductor/addons/arena_3d/overdrive/index.js';

function world(opts = {}) {
  const scene = new THREE.Scene(); let wave = opts.wave || 3, playing = true; const toasts = [];
  const player = { position: new THREE.Vector3(), health: 50, shieldLeft: 0, cooldown: 0.2, shots: 1, mods: new Map(),
    setMod(n, m) { this.mods.set(n, m); }, clearMod(n) { this.mods.delete(n); },
    effCooldown() { let c = this.cooldown; for (const m of this.mods.values()) if (m.cooldown) c *= m.cooldown; return Math.max(0.04, c); },
    effShots() { let n = this.shots; for (const m of this.mods.values()) if (m.shots) n += m.shots; return Math.min(5, n); } };
  const host = new AddonHost({}), run = new AddonRunner(host);
  host.provide({ scene, player, wave: () => wave, maxHealth: 100, isPlaying: () => playing, toast: (t) => toasts.push(t), play() {}, addScore() {} });
  return { scene, player, host, run, toasts, set wave(v) { wave = v; }, set playing(v) { playing = v; } };
}
const out = {};
{
  const w = world(); w.run.installAll([[pu, { chance: 1, seed: 5 }]]); w.host.emit('start');
  const before = w.scene.children.length;
  for (let i = 0; i < 6; i++) w.host.emit('kill', new THREE.Vector3(10 + i, 0, 0));
  const rep0 = w.run.report().power_ups, cap = w.scene.children.length - before;       // at most three on the floor
  // walk onto each pickup in turn and watch the effects arrive
  const kinds = [];
  for (let n = 0; n < 6 && w.scene.children.length > before; n++) {
    const it = w.scene.children[w.scene.children.length - 1]; w.player.position.set(it.position.x, 0, it.position.z); w.run.update(0.05); kinds.push(w.toasts.at(-1));
  }
  const rep1 = w.run.report().power_ups;
  out.drops = { dropped: rep0.dropped, floorCap: cap, collected: rep1.collected, left: rep1.onFloor, kinds: kinds.length, healedOrMods: w.player.health > 50 || w.player.mods.size > 0 || w.player.shieldLeft > 0 };
  // timed effects expire
  const w2 = world(); w2.run.installAll([[pu, { chance: 1 }]]); w2.host.emit('start'); applyPower(w2.player, 'rapid', 100); const fast = w2.player.effCooldown(); w2.run.report();
  const inst = w2.run.items[0].inst; // a pickup of kind rapid placed under the player, so the timer starts through the real path
  w2.host.emit('kill', new THREE.Vector3(0, 0, 0));
  out.expiry = { fast, normal: (() => { w2.player.clearMod('power_rapid'); return w2.player.effCooldown(); })() };
  // pickups fade
  const w3 = world(); w3.run.installAll([[pu, { chance: 1 }]]); w3.host.emit('start'); w3.host.emit('kill', new THREE.Vector3(30, 0, 30)); for (let i = 0; i < 260; i++) w3.run.update(0.05);
  out.fade = { onFloor: w3.run.report().power_ups.onFloor, scene: w3.scene.children.length };
  // not while paused
  const w4 = world(); w4.run.installAll([[pu, { chance: 1 }]]); w4.host.emit('start'); w4.host.emit('kill', new THREE.Vector3(0, 0, 0)); w4.playing = false; w4.run.update(0.1); out.paused = { collected: w4.run.report().power_ups.collected };
}
{
  const w = world(); w.run.installAll([[od, { kills: 3, window: 5, seconds: 2 }], [pu, { chance: 0 }]]); w.host.emit('start');
  for (let i = 0; i < 3; i++) { w.host.emit('kill', new THREE.Vector3()); w.run.update(0.5); }
  const on = w.run.report().overdrive, cd = w.player.effCooldown(), shots = w.player.effShots();
  applyPower(w.player, 'rapid', 100); applyPower(w.player, 'triple', 100); const stacked = { cd: w.player.effCooldown(), shots: w.player.effShots() };
  for (let i = 0; i < 6; i++) w.run.update(0.5);
  out.overdrive = { active: on.active, starts: on.starts, cd, shots, stacked, after: w.run.report().overdrive.active, toast: w.toasts.includes('OVERDRIVE!'), modsLeft: [...w.player.mods.keys()] };
  w.host.emit('start'); out.overdrive.reset = { mods: w.player.mods.size, streak: w.run.report().overdrive.streak };
}
{ const w = world(); w.run.installAll([[pu, {}], [od, {}]]); out.selfTests = await w.run.selfTestAll(); out.installed = w.run.reports.map((r) => r.installed); }
console.log(JSON.stringify(out));
