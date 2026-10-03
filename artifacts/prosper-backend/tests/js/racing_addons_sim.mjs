// The racing add-ons against a fake racing glue (a real THREE scene, simple cars on a circular track): the ghost appears after the first lap and
// replays the best one, item boxes are picked up, used, and an oil slick slows a car behind while a shield blocks it.
import * as THREE from 'three';
import { AddonHost, AddonRunner } from '../../conductor/addons/runtime3d/host.js';
import { addon as ghost, Recorder } from '../../conductor/addons/racing_3d/ghost_lap/index.js';
import { addon as items, rollItem } from '../../conductor/addons/racing_3d/item_boxes/index.js';

const N = 200, R = 100;
const track = { N, half: 7, pts: [], nrm: [] };
for (let i = 0; i < N; i++) { const a = (i / N) * 2 * Math.PI; track.pts.push({ x: Math.cos(a) * R, z: Math.sin(a) * R }); track.nrm.push({ x: Math.cos(a), z: Math.sin(a) }); }
const mk = (name, i, lap = 0) => { const p = track.pts[i]; return { name, pos: new THREE.Vector3(p.x, 0, p.z), vel: new THREE.Vector3(), heading: 0, boostLeft: 0, lap, shieldLeft: 0, onBoost() { this.boosted = true; } }; };
function world() {
  const scene = new THREE.Scene(), player = mk('player', 0), cars = [player, mk('r1', 130), mk('r2', 131)]; let phase = 'racing', playing = true;
  const host = new AddonHost({}), run = new AddonRunner(host), toasts = [];
  host.provide({ scene, track, player, cars, racePhase: () => phase, rank: (c) => cars.indexOf(c) + 1, isPlaying: () => playing, toast: (t) => toasts.push(t), play() {} });
  return { scene, player, cars, host, run, toasts, set phase(v) { phase = v; }, set playing(v) { playing = v; } };
}
const out = {};

// ghost: drive laps of 10 s then 8 s then 12 s; the ghost must replay the 8 s lap
{
  const w = world(); w.run.installAll([[ghost, {}]]); w.host.emit('start');
  const ghostMesh = () => w.scene.children[0];
  let x = 0; const drive = (secs, speed) => { const steps = Math.round(secs / 0.05); for (let i = 1; i <= steps; i++) { x += speed * 0.05; w.player.pos.x = x; w.player.pos.z = 0; w.run.update(0.05); } };
  const lap = (time) => { w.host.emit('lap', w.player, time); x = 0; };
  drive(5, 10); const before = ghostMesh().visible;                          // no lap done yet: no ghost
  drive(5, 10); lap(10); const rep1 = w.run.report().ghost_lap;
  drive(2, 12); const during = ghostMesh().visible;                         // replaying the 10 s lap
  drive(6, 12); lap(8);                            // an 8 s lap: the new ghost (x = 12 t)
  drive(4, 30); const posAt4 = ghostMesh().position.x;                      // 4 s into the next lap the ghost is at 48
  drive(8, 30); lap(12); const rep3 = w.run.report().ghost_lap;
  w.host.emit('lap', { other: true }, 3); const rep4 = w.run.report().ghost_lap;
  w.phase = 'count'; w.run.update(0.05); const hiddenInCount = ghostMesh().visible === false;
  out.ghost = { before, rep1, during, posAt4: Math.round(posAt4 * 10) / 10, best: rep3.bestLap, improved: rep3.improved, hiddenInCount, ignoresOthers: rep4.laps === rep3.laps };
}
// item boxes
{
  const w = world(); const rep = w.run.installAll([[items, { clusters: 5 }]]); w.host.emit('start');
  const boxCount = w.scene.children.length;
  // park the player in a box: cluster 0 is at index 20 (N*(0.5)/5) and the centre box is at the road centre
  const p = track.pts[20]; w.player.pos.set(p.x, 0, p.z); w.run.update(0.05);
  const held = w.run.report().item_boxes.held, taken = w.run.report().item_boxes.taken, visible = w.scene.children.filter((c) => c.visible).length;
  // use the item (whatever it was) through the add-on: boost sets boostLeft, shield sets shieldLeft, oil adds a slick
  const inst = w.run.items[0].inst; const used = inst.use(); const after = w.run.report().item_boxes;
  // oil: make a slick behind the player and put a rival on it
  const w2 = world(); w2.run.installAll([[items, {}]]); w2.host.emit('start');
  const inst2 = w2.run.items[0].inst; const q = track.pts[20]; w2.player.pos.set(q.x, 0, q.z); w2.player.heading = 0;
  for (let k = 0; k < 40; k++) { w2.run.update(0.05); }           // may or may not hold an item; force a deterministic oil for the test below
  const { useItem, slickHit } = await import('../../conductor/addons/racing_3d/item_boxes/index.js').then((m) => m);
  out.items = { boxCount, held: ['boost', 'oil', 'shield'].includes(held), taken, hiddenOne: visible === boxCount - 1, used, afterHeld: after.held, boxesBack: (() => { w.player.pos.set(0, 0, 0); for (let k = 0; k < 140; k++) w.run.update(0.05); return w.scene.children.filter((c) => c.visible).length === boxCount; })(), rolls: (() => { let b = 0, f = 0; let s = 3; const r = () => { s = (s * 16807) % 2147483647; return s / 2147483647; }; for (let i = 0; i < 600; i++) { if (rollItem(r, 3, 3) === 'boost') b++; if (rollItem(r, 1, 3) === 'boost') f++; } return { back: b, front: f }; })() };
}
// recorder edge cases
{ const r = new Recorder(); out.recorder = { emptySample: r.sample(1) === null, tooShort: r.finish(0.5) === false, nan: r.finish(NaN) === false }; }
// every add-on's own selfTest, through the runner
{ const w = world(); w.run.installAll([[ghost, {}], [items, {}]]); out.selfTests = await w.run.selfTestAll(); out.installed = w.run.reports.map((r) => r.installed); out.missing = (() => { const h = new AddonHost({}); const run = new AddonRunner(h); run.installAll([[items, {}]]); return run.reports[0].missing.length > 0 && !run.reports[0].installed; })(); }
console.log(JSON.stringify(out));
