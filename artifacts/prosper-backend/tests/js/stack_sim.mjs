// Stack: a precise player builds high, sloppy players shrink the slab until they miss, cuts conserve size, it speeds up.
import { Stack, botDrop, STACK } from '../../conductor/skill_seeds/threejs__stack_3d__small/units/tower/Stack.js';

function rng(seed) { let s = seed >>> 0; return () => { s = (s + 0x6d2b79f5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
function play(err, seed, cap = 400) {
  const s = new Stack(), r = rng(seed), dt = 1 / 120; let t = 0, perfect = 0, cuts = 0;
  while (!s.over && s.score < cap && t < 3000) {
    s.step(dt); t += dt;
    // a human-ish player decides once per pass where they will press
    if (botDrop(s, { err, r })) { const res = s.drop(); if (res === 'perfect') perfect++; if (res === 'cut') cuts++; }
  }
  return { err, seed, score: s.score, over: s.over, perfect, cuts, minW: +Math.min(...s.layers.map((l) => Math.min(l.w, l.d))).toFixed(2), speed: +(s.moving ? s.moving.speed : 0).toFixed(2) };
}
const out = { perfect: [], good: [], sloppy: [], rules: {} };
for (const seed of [1, 2, 3]) out.perfect.push(play(0, seed));
for (const seed of [1, 2, 3]) out.good.push(play(0.15, seed));
for (const seed of [1, 2, 3]) out.sloppy.push(play(0.6, seed));
// cutting conserves size: kept + cut = original along the moving axis
{ const s = new Stack(); for (let i = 0; i < 40; i++) s.step(1 / 60); const m = s.moving, before = m.axis === 'x' ? m.w : m.d; const res = s.drop(); const top = s.top(), cut = s.cuts[s.cuts.length - 1];
  out.rules.firstDrop = res; out.rules.conserved = res === 'cut' ? +((s.layers[1][m.axis === 'x' ? 'w' : 'd']) + (cut[m.axis === 'x' ? 'w' : 'd'])).toFixed(4) === before : true; out.rules.topAboveBase = top.y > 0; }
// dropping immediately at the far end misses the tower
{ const s = new Stack(); s.moving[s.moving.axis] = s.target() + STACK.size + 0.5; out.rules.farMiss = s.drop() === 'miss' && s.over; }
console.log(JSON.stringify(out));
