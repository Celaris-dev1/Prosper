// Flight: the autopilot finishes every course (clean and with wobble), a hands-off plane never finishes, a dive
// gains speed and a climb loses it, flying into an island crashes, and every ring clears the terrain.
import { FLY, COURSES, Flight, flyBot, ringsOf, height } from '../../conductor/skill_seeds/threejs__flight_3d__small/units/flight/Flight.js';

function mulberry(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const out = { courses: [], rules: {} };
for (const c of COURSES) {
  const clean = flyBot(c), wob = [1, 2, 3].map((s) => flyBot(c, { wobble: 10, r: mulberry(s) }));
  const idle = (() => { const f = new Flight(c); while (!f.crashed && !f.finished && f.t < 200) f.step(1 / 30); return { finished: f.finished, rings: f.next, crashed: f.crashed }; })();
  const clear = Math.min(...ringsOf(c).map((r) => r.y - Math.max(0, height(r.x, r.z))));
  out.courses.push({ name: c.name, clean, wobble: wob, idle, clear, rings: c.rings.length });
}
{ const f = new Flight(COURSES[0]); f.p.y = 200; f.pitch = -0.8; const s0 = f.speed; for (let i = 0; i < 60; i++) f.step(1 / 30); out.rules.dive = f.speed > s0 + 5; }
{ const f = new Flight(COURSES[0]); f.p.y = 100; f.pitch = 0.9; f.throttle = 0; const s0 = f.speed; for (let i = 0; i < 60; i++) f.step(1 / 30); out.rules.climb = f.speed < s0 - 3; }
{ const f = new Flight(COURSES[0]); f.p = { x: 250, y: 60, z: -400 }; f.yaw = 0; f.pitch = 0; for (let i = 0; i < 900 && !f.crashed; i++) f.step(1 / 30); out.rules.crash = f.crashed; }
{ const f = new Flight(COURSES[0]); f.input.roll = 1; for (let i = 0; i < 30; i++) f.step(1 / 30); const y0 = f.yaw; for (let i = 0; i < 30; i++) f.step(1 / 30); out.rules.bankRightTurnsRight = f.yaw < y0; }
console.log(JSON.stringify(out));
