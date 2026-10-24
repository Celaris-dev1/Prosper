// Marble: every level parses with a start, a goal and a path; the bot finishes every level in time; idle never wins.
import { LEVELS, Level, Marble, botTilt, T } from '../../conductor/skill_seeds/threejs__marble_3d__small/units/board/Board.js';

const out = { levels: [], idle: [], rolls: {} };
LEVELS.forEach((def, n) => {
  const L = new Level(def), path = L.path(), m = new Marble(L), st = {}, dt = 1 / 120; let falls = 0, bumps = 0;
  while (!m.done && m.t < def.time * 1.0) {
    m.step(dt, botTilt(m, path, st));
    for (const e of m.events.splice(0)) if (e[0] === 'bump') bumps++;
    if (m.fell) { falls++; if (falls > 3) break; m.reset(L); st.k = 0; }
  }
  out.levels.push({ n, name: def.name, w: L.w, h: L.h, start: !!L.start, goal: !!L.goal, path: path ? path.length : 0, gems: L.gems.length, done: m.done, t: +m.t.toFixed(1), falls, bumps, got: m.gems });
  const idle = new Marble(L); for (let k = 0; k < 120 * 10; k++) idle.step(1 / 120, { x: 0, z: 0 }); out.idle.push(idle.done);
});
// rolling physics: a flat floor at full tilt accelerates; a ramp rolls the marble downhill by itself; it falls off an edge
{ const L = new Level(LEVELS[3]); const m = new Marble(L); for (let k = 0; k < 60; k++) m.step(1 / 120, { x: 0, z: -0.24 }); out.rolls.flatSpeed = +Math.hypot(m.vx, m.vz).toFixed(2); }
{ const L = new Level(LEVELS[4]); const m = new Marble(L); m.x = 2 * T; m.z = 5 * T + 0.4; m.y = L.floorAt(m.x, m.z) + 0.6; for (let k = 0; k < 120; k++) m.step(1 / 120, { x: 0, z: 0 }); out.rolls.rampVz = +m.vz.toFixed(2); }
{ const L = new Level(LEVELS[2]); const m = new Marble(L); for (let k = 0; k < 120 * 4; k++) m.step(1 / 120, { x: 0.24, z: 0 }); out.rolls.edgeFell = m.fell; }
{ const L = new Level(LEVELS[5]); const m = new Marble(L), b = L.bumpers[0]; m.x = b.x; m.z = b.z + 3; m.vz = -6; let bumped = 0;
  for (let k = 0; k < 60; k++) { m.step(1 / 120, { x: 0, z: 0 }); bumped += m.events.splice(0).filter((e) => e[0] === 'bump').length; } out.rolls.bumpVz = +m.vz.toFixed(2); out.rolls.bumped = bumped; }
console.log(JSON.stringify(out));
