// The survival add-ons against a fake survival glue: a supply crate each dawn that pays out and expires, and blood-moon nights that grow and speed up the horde.
import * as THREE from 'three';
import { AddonHost, AddonRunner } from '../../conductor/addons/runtime3d/host.js';
import { addon as sd, dropFor } from '../../conductor/addons/survival_3d/supply_drops/index.js';
import { addon as bm } from '../../conductor/addons/survival_3d/blood_moon/index.js';

function world() {
  const scene = new THREE.Scene(), me = { pos: new THREE.Vector3(), wood: 0, stone: 0, dead: false }, nights = { zombies: [], plan: 10 }, toasts = []; let score = 0;
  const host = new AddonHost({}), run = new AddonRunner(host);
  host.provide({ scene, me, camp: { x: 0, z: 0 }, nights: () => nights, addScore: (n) => { score += n; }, isPlaying: () => true, toast: (t) => toasts.push(t), play() {} });
  return { scene, me, nights, host, run, toasts, get score() { return score; } };
}
const out = {};
{
  const w = world(); w.run.installAll([[sd, { seed: 5 }]]); w.host.emit('start');
  w.host.emit('dawn', 0); const c1 = w.run.report().supply_drops.crate, objs = w.scene.children.length;
  const d = dropFor(1, { x: 0, z: 0 }, 5, 10, 18); w.me.pos.set(d.x + 5, 0, d.z); w.run.update(0.1); const notYet = w.me.wood;   // too far
  w.me.pos.set(d.x, 0, d.z); w.run.update(0.1); const rep = w.run.report().supply_drops;
  w.host.emit('dawn', 1); const c2 = w.run.report().supply_drops.crate; w.host.emit('dusk', 1); const afterDusk = w.run.report().supply_drops;
  out.drops = { c1: !!c1 && c1.x === +d.x.toFixed(1), objs, notYet, wood: w.me.wood, stone: w.me.stone, claimed: rep.claimed, gone: rep.crate === null, c2wood: c2.wood, expired: afterDusk.expired, scene: w.scene.children.length };
}
{
  const w = world(); w.run.installAll([[bm, { every: 3 }]]); w.host.emit('start');
  const res = [];
  for (let n = 0; n < 6; n++) {
    w.nights.plan = 10; w.nights.zombies = [{ speed: 3, dead: false }]; w.host.emit('dusk', n); w.run.update(0.1);
    res.push({ n: n + 1, plan: w.nights.plan, speed: w.nights.zombies[0].speed, active: w.run.report().blood_moon.active }); w.host.emit('dawn', n);
  }
  w.me.dead = true; w.nights.plan = 10; w.host.emit('dusk', 8); const before = w.score; w.host.emit('dawn', 8);
  out.moon = { res, score: w.score, diedNoBonus: w.score === before, rep: w.run.report().blood_moon };
}
{ const w = world(); w.run.installAll([[sd, {}], [bm, {}]]); out.selfTests = await w.run.selfTestAll(); out.installed = w.run.reports.map((r) => r.installed); }
console.log(JSON.stringify(out));
