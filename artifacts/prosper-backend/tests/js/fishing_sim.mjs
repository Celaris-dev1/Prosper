// Fishing: whole days through the real angler logic with bots of different skill, plus the bite, spook, snap and
// slack rules on hand-driven fights.
import { Angler, botAngler, mulberry, SPECIES } from '../../conductor/skill_seeds/threejs__fishing_3d__small/units/fishing/Fishing.js';

const DT = 1 / 30, out = { days: [], rules: {} };
const count = (a, k) => a.events.filter((e) => e[0] === k).length;
for (const [name, skill] of [['pro', 1], ['casual', 0.4], ['novice', 0.1]]) for (let d = 0; d < 6; d++) {
  const r = mulberry(300 + d), a = new Angler({ rng: mulberry(900 + d) });
  while (!a.over) { botAngler(a, DT, { skill, r }); a.step(DT); }
  out.days.push({ bot: name, score: a.score, landed: a.catch.length, hooked: count(a, 'hooked'), snapped: a.snapped, lost: a.lost, missed: count(a, 'missed'), species: [...new Set(a.catch.map((c) => c.id))] });
}
{ // idle angler: casts but never strikes, so nothing is ever landed
  const a = new Angler({ rng: mulberry(4) }); while (!a.over) { if (a.phase === 'ready') a.cast(0.5); a.step(DT); }
  out.rules.idle = { landed: a.catch.length, bites: count(a, 'bite'), missed: count(a, 'missed') };
}
{ // striking on a nibble spooks the fish
  const a = new Angler({ rng: mulberry(5) }); a.cast(0.5); let sp = 0;
  for (let i = 0; i < 30 * 60 && !sp; i++) { a.step(DT); if (a.events.at(-1)?.[0] === 'nibble') { a.input.strike = true; a.step(DT); sp = count(a, 'spooked'); } }
  out.rules.spook = sp > 0 && a.phase === 'waiting';
}
const hooked = (seed) => { const a = new Angler({ rng: mulberry(seed) }); a.cast(0.6); while (a.phase !== 'bite') a.step(DT); a.input.strike = true; a.step(DT); return a; };
{ // reeling flat out while pulling with the fish snaps the line on a big fish
  let snaps = 0; for (let s = 0; s < 10; s++) { const a = hooked(20 + s); a.fish.power = 1.2; while (a.phase === 'fight') { a.input.hold = true; a.input.steer = a.fish.dir; a.step(DT); } snaps += a.snapped; }
  out.rules.recklessSnaps = snaps;
}
{ // never reeling lets the fish throw the hook or take the line
  let lost = 0; for (let s = 0; s < 10; s++) { const a = hooked(40 + s); for (let i = 0; i < 30 * 120 && a.phase === 'fight'; i++) { a.input.hold = false; a.step(DT); } lost += a.lost; }
  out.rules.slackLost = lost;
}
{ // species picks follow distance and hour
  const a = new Angler({ rng: mulberry(7) }), near = {}, far = {};
  for (let i = 0; i < 2000; i++) { const s = a.pick(5).id; near[s] = (near[s] || 0) + 1; }
  for (let i = 0; i < 2000; i++) { const s = a.pick(28).id; far[s] = (far[s] || 0) + 1; }
  a.t = a.dayLength * 0.95; const dusk = {}; for (let i = 0; i < 2000; i++) { const s = a.pick(25).id; dusk[s] = (dusk[s] || 0) + 1; }
  out.rules.pick = { near, far, dusk, n: SPECIES.length };
}
console.log(JSON.stringify(out));
