// Headless twin-stick arena: a bot that aims, kites and dashes plays whole runs against the real rules (no Phaser). Proves the waves are winnable
// with real play, standing still or firing blindly loses, the dash is an escape, drops work and everything is deterministic for a seed.
import { Twinstick, W, H, PR } from '../../conductor/skill_seeds/phaser__twinstick__small/units/twinstick_system/Twinstick.ts';

const DT = 1 / 60;
function bot(g, { idle = false, aimOnly = false, kite = 1, reaction = 0 } = {}) {
  let t = 0;
  while (!g.over && !g.won && t < 900) {
    t += DT;
    if (!idle) {
      let tgt = null, bd = 1e12; for (const e of g.enemies) { const d = (e.x - g.px) ** 2 + (e.y - g.py) ** 2; if (d < bd) { bd = d; tgt = e; } }
      if (tgt) { const d = Math.sqrt(bd), lead = Math.min(0.25, d / 720); g.aimAt(tgt.x + (tgt.vx || 0) * lead, tgt.y + (tgt.vy || 0) * lead); g.fire(true); } else g.fire(false);
      if (!aimOnly) {
        let fx = 0, fy = 0, close = 0;
        for (const e of g.enemies) { const dx = g.px - e.x, dy = g.py - e.y, d = Math.hypot(dx, dy) + 1, rng = e.kind === 'shooter' ? 240 : 190; if (d < rng) { const w = (rng - d) / rng / d * 60; fx += dx * w; fy += dy * w; if (d < 90) close++; } }
        for (const b of g.bolts) if (b.enemy) { const dx = g.px - b.x, dy = g.py - b.y, d = Math.hypot(dx, dy) + 1; if (d < 110) { const px = -b.vy, py = b.vx, s = (dx * px + dy * py) > 0 ? 1 : -1, l = Math.hypot(px, py) || 1; fx += s * px / l * 1.4; fy += s * py / l * 1.4; } }
        const m = 80; fx += (g.px < m ? 1 : g.px > W - m ? -1 : 0) * 1.4; fy += (g.py < m ? 1 : g.py > H - m ? -1 : 0) * 1.4;
        const cx = (W / 2 - g.px) / W * 0.4, cy = (H / 2 - g.py) / H * 0.4; fx += cx; fy += cy;
        g.move(fx * kite, fy * kite);
        if (close >= 2 && t > reaction) g.dash();
        for (const d of g.drops) if ((d.x - g.px) ** 2 + (d.y - g.py) ** 2 < 150 * 150 && close === 0) g.move((d.x - g.px) / 100, (d.y - g.py) / 100);
      }
    }
    g.step(DT); g.events.length = 0;
  }
  return { won: g.won, over: g.over, hp: Math.round(g.hp), wave: g.wave, kills: g.kills, seconds: Math.round(g.t) };
}
const seeds = Array.from({ length: 10 }, (_, i) => i + 1), run = (o, b) => bot(new Twinstick(o), b);
const rate = (o, b) => { let w = 0, wv = 0, hp = 0; for (const s of seeds) { const r = run({ ...o, seed: s }, b); if (r.won) { w++; hp += r.hp; } wv += r.wave; } return { winRate: w / seeds.length, avgWave: +(wv / seeds.length).toFixed(1), avgHpLeft: w ? Math.round(hp / w) : 0 }; };

const out = {
  normal: rate({}, {}), easy: rate({ speed: 0.8 }, {}), hard: rate({ speed: 1.25 }, {}),
  idle: seeds.map((s) => run({ seed: s }, { idle: true })),
  aimOnly: rate({}, { aimOnly: true }),
  dash: (() => { const g = new Twinstick({ seed: 3 }); g.move(1, 0); const x0 = g.px; g.dash(); g.step(0.1); const moved = g.px - x0, inv = g.invuln > 0, cdBlocked = !g.dash(); g.step(0.3); return { moved: Math.round(moved), inv, cdBlocked, ready: g.dashCd > 0 }; })(),
  dashDodges: (() => { const g = new Twinstick({ seed: 3 }); g.enemies.push({ id: 1, kind: 'chaser', x: g.px + 10, y: g.py, vx: 0, vy: 0, hp: 20, maxHp: 20, speed: 0, dmg: 10, r: 12, cool: 9, state: 0, flash: 0 }); g.queue = []; g.wave = 1; g.dash(); g.step(0.05); return { hp: g.hp }; })(),
  drops: (() => {
    const mk = () => { const g = new Twinstick({ seed: 4 }); g.hp = 50; return g; }, res = {};
    for (const k of ['rapid', 'spread', 'shield', 'health']) { const g = mk(); g.drops.push({ x: g.px, y: g.py, kind: k, life: 5 }); g.queue = ['chaser']; g.step(DT); res[k] = { rapid: g.rapid > 0, spread: g.spread > 0, shield: g.shield > 0, hp: g.hp, gone: g.drops.length === 0 }; }
    return res;
  })(),
  shield: (() => { const g = new Twinstick({ seed: 4 }); g.shield = 5; g.enemies.push({ id: 1, kind: 'chaser', x: g.px, y: g.py, vx: 0, vy: 0, hp: 20, maxHp: 20, speed: 0, dmg: 10, r: 12, cool: 9, state: 0, flash: 0 }); g.queue = []; g.wave = 1; g.step(0.05); return { hp: g.hp, shield: g.shield }; })(),
  fireRate: (() => { const a = new Twinstick({ seed: 1 }); a.fire(true); a.queue = ['chaser']; a.wave = 1; let n = 0; for (let i = 0; i < 60; i++) { a.step(DT); n += a.events.filter((e) => e[0] === 'shoot').length; a.events.length = 0; } const b = new Twinstick({ seed: 1 }); b.fire(true); b.rapid = 99; b.queue = ['chaser']; b.wave = 1; let m = 0; for (let i = 0; i < 60; i++) { b.step(DT); m += b.events.filter((e) => e[0] === 'shoot').length; b.events.length = 0; } const c = new Twinstick({ seed: 1 }); c.fire(true); c.spread = 99; c.queue = ['chaser']; c.wave = 1; c.step(DT); return { normal: n, rapid: m, spreadBolts: c.bolts.filter((x) => !x.enemy).length }; })(),
  waves: (() => { const g = new Twinstick({ seed: 2, waves: 6 }); const sizes = []; for (let w = 1; w <= 6; w++) { g.enemies = []; g.queue = []; g.breakT = 0; g.step(DT); sizes.push(g.queue.length + g.enemies.length); } return { sizes, boss: !!g.enemies.concat().some((e) => e.kind === 'boss') || g.queue.includes('boss') }; })(),
  determinism: (() => { const a = run({ seed: 7 }, {}), b = run({ seed: 7 }, {}), c = run({ seed: 8 }, {}); return { same: JSON.stringify(a) === JSON.stringify(b), differs: JSON.stringify(a) !== JSON.stringify(c) }; })(),
};
console.log(JSON.stringify(out));
