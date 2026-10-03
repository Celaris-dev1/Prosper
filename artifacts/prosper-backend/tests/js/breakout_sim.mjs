// Headless Brick Break: a bot plays whole games against the real rules (no Phaser). Proves levels are clearable, idle play loses, the physics does not
// tunnel through bricks at high speed, power-ups work and everything is deterministic for a seed.
import { Breakout, LEVELS, COLS, W, H, BRICK_W, BRICK_H, BALL_R, PADDLE_Y } from '../../conductor/skill_seeds/phaser__breakout__small/units/breakout_system/Breakout.ts';

const DT = 1 / 60;
// where a descending ball will cross the paddle line, folding wall bounces
function landing(b) { const t = (PADDLE_Y - b.y) / b.vy; let x = b.x + b.vx * t; const span = W - 2 * BALL_R; x = ((x - BALL_R) % (2 * span) + 2 * span) % (2 * span); if (x > span) x = 2 * span - x; return x + BALL_R; }
function bot(g, { speedLimit = 1100, lag = 0.05, launchDelay = 0.4, aim = true, move = true, seed = 1 } = {}) {
  let t = 0, since = 0, tx = g.paddleX, target = null, r = seed >>> 0 || 1; const rnd = () => { r = (Math.imul(r, 1664525) + 1013904223) >>> 0; return r / 4294967296; };
  while (!g.over && !g.won && t < 60 * 60) {                       // at most an hour of game time
    t += DT; since += DT;
    if (g.waiting) { if (since > launchDelay) { g.launch(); since = 0; } }
    if (move) {
      const live = g.balls.filter((b) => !b.stuck).sort((a, b) => b.y - a.y)[0] || g.balls[0];
      if (live) {
        let want = live.x;
        if (!live.stuck && live.vy > 0) {
          want = landing(live);
          if (aim) { const alive = g.bricks.filter((k) => k.alive); if (!target || !target.alive) target = alive[Math.floor(rnd() * alive.length)];
            if (target) { const off = Math.max(-0.9, Math.min(0.9, Math.atan((target.x + BRICK_W / 2 - want) / 400))); want = want - off * g.paddleW / 2; } }
        } else target = null;
        tx += (want - tx) * Math.min(1, DT / Math.max(0.001, lag));
      }
      const d = tx - g.paddleX, maxD = speedLimit * DT; g.movePaddle(g.paddleX + Math.max(-maxD, Math.min(maxD, d)));
    }
    g.step(DT); g.events.length = 0;
  }
  return { won: g.won, over: g.over, level: g.level + 1, lives: g.lives, score: g.score, seconds: Math.round(t), bricks: g.remaining };
}
const rate = (opts, bots, n = 12) => { let w = 0, lv = 0, sec = 0; for (let s = 1; s <= n; s++) { const r = bot(new Breakout({ ...opts, seed: s }), { ...bots, seed: s }); if (r.won) { w++; sec += r.seconds; } lv += r.level; } return { winRate: w / n, avgLevel: +(lv / n).toFixed(2), avgSeconds: w ? Math.round(sec / w) : null }; };

const out = {
  layouts: LEVELS.map((rows, i) => ({ level: i + 1, rows: rows.length, widths: rows.every((r) => r.length === COLS), bricks: rows.join('').replace(/\./g, '').length, ok: /^[.123P]+$/.test(rows.join('')) })),
  normal: rate({}, {}), easy: rate({ speed: 0.85, lives: 5 }, {}), hard: rate({ speed: 1.25, lives: 2 }, {}),
  sloppy: rate({}, { lag: 0.6, speedLimit: 450, aim: false }), lazyAimless: rate({}, { aim: false }),
  noLaunch: (() => { const g = new Breakout(); for (let i = 0; i < 60 * 60; i++) { g.movePaddle(480); g.step(DT); } return { over: g.over, lives: g.lives, stuck: g.balls[0].stuck }; })(),
  noMove: (() => { const g = new Breakout(); return bot(g, { move: false }); })(),
  oneLevel: rate({ levels: 1 }, {}),
  deterministic: (() => { const a = bot(new Breakout({ seed: 5 })), b = bot(new Breakout({ seed: 5 })), c = bot(new Breakout({ seed: 6 })); return JSON.stringify(a) === JSON.stringify(b) && JSON.stringify(a) !== JSON.stringify(c); })(),
  tunnel: (() => { let inside = 0, escapes = 0; for (let s = 1; s <= 6; s++) { const g = new Breakout({ speed: 1.6, seed: s }); g.launch(); for (let i = 0; i < 6000 && !g.over && !g.won; i++) { const b = g.balls[0]; if (b && !b.stuck) g.movePaddle(b.x); g.step(DT); g.events.length = 0;
      for (const ball of g.balls) { if (ball.x < -50 || ball.x > W + 50 || ball.y < -50) escapes++; for (const k of g.bricks) if (k.alive && ball.x > k.x + BALL_R && ball.x < k.x + BRICK_W - BALL_R && ball.y > k.y + BALL_R && ball.y < k.y + BRICK_H - BALL_R) inside++; } } } return { inside, escapes }; })(),
  stuckFollows: (() => { const g = new Breakout(); g.movePaddle(200); const a = g.balls[0].x === 200; g.movePaddle(-100); return a && g.balls[0].x === g.paddleW / 2; })(),
  clampedPaddle: (() => { const g = new Breakout(); g.movePaddle(5000); return g.paddleX === W - g.paddleW / 2; })(),
  combo: (() => { const g = new Breakout({ powerups: false }); g.launch(); let max = 1, resets = 0, lastCombo = 1; for (let i = 0; i < 3000 && !g.over; i++) { const b = g.balls[0]; if (b) g.movePaddle(b.x); g.step(DT); max = Math.max(max, g.combo); if (g.combo < lastCombo) resets++; lastCombo = g.combo; g.events.length = 0; } return { max, resets }; })(),
  power: (() => {
    const g = new Breakout({ seed: 3 }); g.launch(); g.step(DT); const kinds = {};
    const give = (kind) => { g.caps.push({ x: g.paddleX, y: PADDLE_Y - 2, kind }); g.step(DT); };
    const w0 = g.paddleW; give('wide'); const wide = g.paddleW > w0; g.time += 20; const wideExpires = g.paddleW === w0;
    const n0 = g.balls.length; give('multi'); const multi = g.balls.length === n0 + 2;
    const sp0 = g.speed; give('slow'); const slow = g.speed < sp0; g.time += 15; const slowExpires = Math.abs(g.speed - sp0) < 1e-9;
    const l0 = g.lives; give('life'); const life = g.lives === l0 + 1;
    const off = new Breakout({ powerups: false }); off.launch(); let capsOff = 0; for (let i = 0; i < 6000 && !off.over; i++) { const b = off.balls[0]; if (b) off.movePaddle(b.x); off.step(DT); capsOff = Math.max(capsOff, off.caps.length); off.events.length = 0; }
    return { wide, wideExpires, multi, slow, slowExpires, life, noCapsWhenOff: capsOff === 0 }; })(),
  lostLifeResets: (() => { const g = new Breakout({ lives: 3 }); g.launch(); g.paddleX = 100; for (let i = 0; i < 600 && g.lives === 3; i++) { g.movePaddle(900); g.step(DT); } return { lives: g.lives, serving: g.waiting, balls: g.balls.length }; })(),
  clearsLevelAdvances: (() => { const g = new Breakout({ powerups: false }); g.launch(); for (const k of g.bricks) k.alive = false; g.bricks[0].alive = true; g.bricks[0].hp = 1; g.bricks[0].x = g.balls[0].x - 20; g.bricks[0].y = g.balls[0].y - 40; for (let i = 0; i < 300 && g.level === 0; i++) { g.step(DT); } return { level: g.level, bricks: g.remaining > 0, serving: g.waiting }; })(),
};
console.log(JSON.stringify(out));
