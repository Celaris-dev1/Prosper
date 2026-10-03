// Headless survivor arena: a kiting bot plays whole runs against the real rules (no Phaser). Proves the run is winnable with sensible play, standing
// still loses, upgrades do what they say, the clock pauses for a level-up pick and everything is deterministic for a seed.
import { Survivors, W, H, UPGRADES } from '../../conductor/skill_seeds/phaser__survivors__small/units/survivors_system/Survivors.ts';

const DT = 1 / 60, PRIORITY = ['multi', 'damage', 'rate', 'vigor', 'speed', 'pierce', 'magnet', 'regen'];
function bot(g, { idle = false, skill = 1, pickWell = true } = {}) {
  let t = 0;
  while (!g.over && !g.won && t < 700) {
    if (g.pending) { const i = pickWell ? g.pending.map((u) => PRIORITY.indexOf(u.id)).reduce((b, v, k, a) => (v < a[b] ? k : b), 0) : 0; g.pick(i); continue; }
    t += DT;
    if (!idle) {
      let fx = 0, fy = 0, near = 0;
      for (const e of g.enemies) { const dx = g.px - e.x, dy = g.py - e.y, d2 = dx * dx + dy * dy + 1, d = Math.sqrt(d2); if (d < 230) { const w = 1 / d2 * 4e4; fx += dx / d * w; fy += dy / d * w; near++; } }
      const mx = 90, wx = (g.px < mx ? 1 : g.px > W - mx ? -1 : 0) * 1.2, wy = (g.py < mx ? 1 : g.py > H - mx ? -1 : 0) * 1.2;
      fx += wx; fy += wy;
      if (near < 3 && g.gems.length) { let b = g.gems[0], bd = 1e9; for (const m of g.gems) { const d = (m.x - g.px) ** 2 + (m.y - g.py) ** 2; if (d < bd) { bd = d; b = m; } } const d = Math.sqrt(bd) || 1; fx += (b.x - g.px) / d * 0.6; fy += (b.y - g.py) / d * 0.6; }
      if (Math.hypot(fx, fy) < 0.15) { fx = (W / 2 - g.px) / W; fy = (H / 2 - g.py) / H; }
      g.move(fx * skill, fy * skill);
    }
    g.step(DT); g.events.length = 0;
  }
  return { won: g.won, over: g.over, hp: Math.round(g.hp), level: g.level, kills: g.kills, seconds: Math.round(g.t) };
}
const seeds = Array.from({ length: 10 }, (_, i) => i + 1);
const run = (o, b) => bot(new Survivors(o), b);
const rate = (o, b) => { let w = 0, hp = 0, lv = 0; for (const s of seeds) { const r = run({ ...o, seed: s }, b); if (r.won) { w++; hp += r.hp; } lv += r.level; } return { winRate: w / seeds.length, avgLevel: +(lv / seeds.length).toFixed(1), avgHpLeft: w ? Math.round(hp / w) : 0 }; };

const base = { minutes: 4 };
const out = {
  normal: rate(base, {}), easy: rate({ ...base, speed: 0.8 }, {}), hard: rate({ ...base, speed: 1.25 }, {}),
  idle: seeds.map((s) => run({ ...base, seed: s }, { idle: true })),
  bad: rate(base, { skill: 0.0001, pickWell: false }),
  pause: (() => { const g = new Survivors({ seed: 2 }); g.xp = g.xpNext; for (let i = 0; i < 3; i++) g.step(DT); const p = g.pending ? g.pending.length : 0, t0 = g.t; for (let i = 0; i < 60; i++) g.step(DT); const frozen = g.t === t0; g.pick(0); g.step(DT); return { offered: p, distinct: g.pending === null, frozen, resumed: g.t > t0, level: g.level }; })(),
  upgrades: (() => {
    const mk = () => new Survivors({ seed: 3 }); const res = {};
    for (const id of UPGRADES.map((u) => u.id)) { const g = mk(); const before = { dps: g.dps, spd: g.spd, hp: g.maxHp, magnet: g.magnet, shots: g.shots_n, pierce: g.pierce, regen: g.regen }; g.pending = [UPGRADES.find((u) => u.id === id)]; g.pick(0); res[id] = { dps: g.dps / before.dps, spd: g.spd / before.spd, hp: g.maxHp - before.hp, magnet: g.magnet / before.magnet, shots: g.shots_n - before.shots, pierce: g.pierce - before.pierce, regen: g.regen - before.regen }; }
    const g = mk(); g.shots_n = 5; const offered = new Set(); for (let i = 0; i < 80; i++) { g.xp = g.xpNext; g.step(DT); g.pending?.forEach((u) => offered.add(u.id)); g.pending = null; g.hp = g.maxHp; } res.maxedNeverOffered = !offered.has('multi');
    return res;
  })(),
  targeting: (() => { const g = new Survivors({ seed: 5 }); g.enemies.push({ id: 90, kind: 'grunt', x: g.px + 300, y: g.py, hp: 14, maxHp: 14, speed: 0, dmg: 0, r: 12, xp: 1, flash: 0 }); g.spawn = 99; for (let i = 0; i < 120 && g.enemies.some((e) => e.id === 90); i++) g.step(DT); return { killed: !g.enemies.some((e) => e.id === 90), gems: g.gems.length }; })(),
  determinism: (() => { const a = run({ ...base, seed: 7 }, {}), b = run({ ...base, seed: 7 }, {}), c = run({ ...base, seed: 8 }, {}); return { same: JSON.stringify(a) === JSON.stringify(b), differs: JSON.stringify(a) !== JSON.stringify(c) }; })(),
  crowd: (() => { const g = new Survivors({ seed: 1, speed: 3 }); g.dmg = 0; g.hp = g.maxHp = 1e9; let peak = 0; for (let i = 0; i < 60 * 120 && !g.over; i++) { if (g.pending) g.pick(0); g.step(DT); g.events.length = 0; peak = Math.max(peak, g.enemies.length); } return { peak }; })(),
};
console.log(JSON.stringify(out));
