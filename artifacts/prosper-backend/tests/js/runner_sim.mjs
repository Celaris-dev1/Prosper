// Headless runner: a bot plays whole courses against the real rules (no Phaser). Proves a well-timed run always exists, doing nothing loses,
// careless play does not clear the course, the speed ramps and every course is deterministic for its seed.
import { Runner, GROUND, PX, PW } from '../../conductor/skill_seeds/phaser__runner__small/units/runner_system/Runner.ts';

const DT = 1 / 60;
function bot(g, { lead = 0.10, slideLead = 0.14, reaction = 0, jumpOnly = false, idle = false, spam = false } = {}) {
  let t = 0, cool = 0;
  while (!g.over && !g.won && t < 600) {
    t += DT; cool -= DT;
    if (!idle) {
      const nx = g.nextAhead();
      if (spam) { if (cool <= 0) { g.jump(); cool = 0.5; } g.jumpHeld(true); }
      else if (nx) {
        const { o, dx } = nx, v = g.speed, late = reaction * v;
        const inside = dx <= 0 && o.x + o.w > g.cx - PW / 2;
        if (o.kind === 'bar') { g.slide(dx - late < v * slideLead && (inside || dx > -PW)); g.jumpHeld(false); }
        else { g.slide(false); g.jumpHeld(true); if (!g.airborne && dx - late < v * lead && dx > -PW * 0.5 && !jumpOnly) g.jump(); else if (!g.airborne && dx - late < v * lead && jumpOnly) g.jump(); }
      } else { g.slide(false); g.jumpHeld(false); }
    }
    g.step(DT); g.events.length = 0;
  }
  return { won: g.won, over: g.over, lives: g.lives, meters: g.meters, seconds: Math.round(t), coins: g.coinCount, score: g.score };
}
const run = (o, b) => bot(new Runner(o), b);
const seeds = Array.from({ length: 12 }, (_, i) => i + 1);
const rate = (o, b) => { let w = 0, lost = 0, sec = 0; for (const s of seeds) { const r = run({ ...o, seed: s }, b); if (r.won) { w++; sec += r.seconds; } lost += (o.lives ?? 3) - r.lives; } return { winRate: w / seeds.length, avgLivesLost: +(lost / seeds.length).toFixed(2), avgSeconds: w ? Math.round(sec / w) : null }; };

// layout facts
// obstacle spacing (in seconds at the speed of that point) and variety, from a long generated stretch
function layout(seed) {
  const g = new Runner({ seed, course: 1200 }); const seen = new Map();
  for (let i = 0; i < 4000; i++) { g.cam += 40; g.generate(); for (const o of g.obstacles) seen.set(o.x, o); }
  const os = [...seen.values()].sort((a, b) => a.x - b.x);
  let minGapSec = 1e9; const kinds = {};
  for (let i = 1; i < os.length; i++) { const p = Math.min(1, os[i].x / (1200 * 50)); const sp = (380 + Math.min(260, p * 1200 * 0.25)); minGapSec = Math.min(minGapSec, (os[i].x - (os[i - 1].x + os[i - 1].w)) / sp); }
  for (const o of os) kinds[o.kind] = (kinds[o.kind] || 0) + 1;
  return { count: os.length, minGapSec: +minGapSec.toFixed(2), kinds, maxPit: Math.max(0, ...os.filter((o) => o.kind === 'pit').map((o) => o.w)) };
}
const base = { course: 1200 };
const out = {
  layouts: seeds.slice(0, 4).map(layout),
  perfect: { easy: rate({ ...base, speed: 0.85, lives: 5 }, {}), normal: rate(base, {}), hard: rate({ ...base, speed: 1.2, lives: 2 }, {}) },
  idle: seeds.slice(0, 4).map((s) => run({ ...base, seed: s }, { idle: true })),
  spam: rate(base, { spam: true }),
  late: rate(base, { reaction: 0.35 }),
  jumpOnly: rate(base, { jumpOnly: true }),
  ramp: (() => { const g = new Runner({ seed: 1 }); const a = g.speed; g.cam = 1000 * 50; return { start: a, late: g.speed }; })(),
  determinism: (() => { const a = run({ ...base, seed: 7 }, {}), b = run({ ...base, seed: 7 }, {}), c = run({ ...base, seed: 8 }, {}); return { same: JSON.stringify(a) === JSON.stringify(b), differs: JSON.stringify(a) !== JSON.stringify(c) }; })(),
  physics: (() => {
    const g = new Runner({ seed: 2 }); g.jump(); g.jumpHeld(true); let apex = 0, air = 0;
    for (let i = 0; i < 200; i++) { g.step(DT); apex = Math.max(apex, GROUND - g.py); if (g.airborne) air++; if (!g.airborne && i > 5) break; }
    const s = new Runner({ seed: 2 }); s.jump(); s.jumpHeld(false); let apex2 = 0; for (let i = 0; i < 200; i++) { s.step(DT); apex2 = Math.max(apex2, GROUND - s.py); if (!s.airborne && i > 5) break; }
    const d = new Runner({ seed: 2 }); d.jump(); d.jumpHeld(true); d.step(0.2); d.jump(); d.step(0.05); const dbl = d.jumps;
    return { apex: Math.round(apex), airSec: +(air * DT).toFixed(2), shortApex: Math.round(apex2), double: dbl };
  })(),
  shield: (() => { const g = new Runner({ seed: 4, lives: 1 }); g.shield = true; const o = g.obstacles.find((x) => x.kind !== 'pit'); g.cam = o.x - PX - 5; g.invuln = 0; g.step(0.05); const a = { lives: g.lives, over: g.over, shield: g.shield }; return a; })(),
  hit: (() => { const g = new Runner({ seed: 4, lives: 3 }); const o = g.obstacles.find((x) => x.kind === 'block'); g.cam = o ? o.x - PX - 2 : 0; g.step(0.05); return { lives: g.lives, inv: g.invuln > 1 }; })(),
};
console.log(JSON.stringify(out));
