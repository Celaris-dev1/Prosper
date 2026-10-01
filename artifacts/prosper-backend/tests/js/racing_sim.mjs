// Headless simulation of the racing template's logic (no DOM, no rendering): AI-driven cars run the real
// TrackPath, Car, AIDriver and Race. Bundled with esbuild by tests/test_threejs_racing_logic.py.
import { TrackPath, TRACKS } from '../../conductor/skill_seeds/threejs__racing_3d__small/units/track_system/TrackPath.js';
import { Car } from '../../conductor/skill_seeds/threejs__racing_3d__small/units/vehicle_controller/Car.js';
import { AIDriver } from '../../conductor/skill_seeds/threejs__racing_3d__small/units/opponent_ai/AIDriver.js';
import { Race } from '../../conductor/skill_seeds/threejs__racing_3d__small/units/race_logic/Race.js';

const fakeGame = { assets: { model: () => ({ rotation: { x: 0, z: 0 }, position: { set() {} }, userData: {}, add() {} }) } };
// Car builds a THREE.Group and adds the model: give it a real Object3D-compatible stub
import * as THREE from 'three';
fakeGame.assets.model = () => new THREE.Group();

function run(trackName, laps, aiCount, seconds = 600) {
  const track = new TrackPath({ name: trackName });
  const cars = [], drivers = [];
  for (let i = 0; i < aiCount + 1; i++) {
    const c = new Car(fakeGame, track, { name: 'c' + i, player: i === 0 });
    cars.push(c);
    drivers.push(new AIDriver(c, track, { skill: 0.9 + i * 0.03, lane: (i % 2 ? 1 : -1) * 2 }));
  }
  const race = new Race(track, cars, { laps, countdown: 0.5 });
  cars.forEach((c, i) => c.reset(track.gridSlot(cars.length - 1 - i)));
  race.reset();
  const events = [];
  const dt = 1 / 60;
  let t = 0, offRoad = 0, maxLat = 0;
  for (; t < seconds && !race.over; t += dt) {
    race.update(dt, (k, a, b) => events.push([k, a && a.name, b]));
    const racing = race.phase === 'racing';
    for (const c of cars) if (!racing) { c.input.throttle = c.input.brake = c.input.steer = 0; }
    drivers.forEach((d) => racing && d.update(dt, cars[0].progress));
    for (const c of cars) { c.update(dt); maxLat = Math.max(maxLat, Math.abs(c.lat)); if (c.surface === 'grass') offRoad += dt; }
  }
  return { time: +t.toFixed(1), over: race.over, phase: race.phase, laps: cars.map((c) => c.lap), finished: cars.map((c) => c.finished),
    order: race.standings().map((c) => c.name), offRoad: +offRoad.toFixed(1), maxLat: +maxLat.toFixed(1),
    counts: events.filter((e) => e[0] === 'count').length, go: events.filter((e) => e[0] === 'go').length,
    lapEvents: events.filter((e) => e[0] === 'lap').length, finishEvents: events.filter((e) => e[0] === 'finish').length,
    best: cars.map((c) => +c.bestLap.toFixed(1)), N: track.N, length: +track.length.toFixed(0) };
}

const out = {};
for (const name of Object.keys(TRACKS)) out[name] = run(name, 2, 3);
// a car that drives backwards must not gain laps; a shortcut straight across the infield must not count
const track = new TrackPath({ name: 'oval' });
const c = new Car(fakeGame, track, { name: 'cheat', player: true }); const race = new Race(track, [c], { laps: 3, countdown: 0.1 });
c.reset(track.gridSlot(0)); race.reset(); race.update(1, () => {});          // past the countdown
const dt = 1 / 60;
c.pos.set(0, 0, 0); c.index = track.nearest(0, 0).i;                          // teleport to the infield: nearest spline point jumps
for (let i = 0; i < 30; i++) { c.update(dt); race.update(dt, () => {}); }
out.cheat = { lap: c.lap, progress: +c.progress.toFixed(2) };
const b = new Car(fakeGame, track, { name: 'back', player: true }); const r2 = new Race(track, [b], { laps: 3, countdown: 0.1 });
b.reset(track.gridSlot(0)); r2.reset(); r2.update(1, () => {});
for (let i = 0; i < 600; i++) { b.heading = Math.atan2(-track.tan[b.index].x, -track.tan[b.index].z); b.input.throttle = 1; b.update(dt); r2.update(dt, () => {}); }
out.backwards = { lap: b.lap, progress: +b.progress.toFixed(2) };
console.log(JSON.stringify(out));
