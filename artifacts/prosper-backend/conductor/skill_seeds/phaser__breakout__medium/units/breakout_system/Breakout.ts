// Brick Break rules: paddle, balls, bricks with hit points, falling power-ups, lives, combo and five levels. Pure (no Phaser) so a bot can play
// whole games headless. Coordinates are pixels in a 960x540 field, y down.
export const W = 960, H = 540;
export const PADDLE_Y = 500, PADDLE_H = 14, BALL_R = 8;
export const COLS = 12, BRICK_W = 72, BRICK_H = 26, GAP = 4, TOP = 70, LEFT = (W - COLS * (BRICK_W + GAP) + GAP) / 2;

// '.' empty, '1'..'3' hit points, 'P' one hit that drops a power-up
export const LEVELS: string[][] = [
  ['............', '111111111111', '222222222222', '111111111111', '............'],
  ['.1.1.1.1.1.1', '2.2.2.2.2.2.', '.3.3.3.3.3.3', '2.2.2.2.2.2.', '.1.1.1.1.1.1'],
  ['111111111111', '1..........1', '1.2222222P.1', '1..........1', '111111111111'],
  ['333333333333', '2P2P2P2P2P2P', '111111111111', '..1111111111', '....3333....'],
  ['P1P1P1P1P1P1', '222222222222', '3.3.3.3.3.3.', '222222222222', '1P1P1P1P1P1P'],
];
export type Kind = 'wide' | 'multi' | 'slow' | 'life';
export const POWER_KINDS: Kind[] = ['wide', 'multi', 'slow', 'life'];

export interface Brick { x: number; y: number; hp: number; maxHp: number; power: boolean; alive: boolean }
export interface Ball { x: number; y: number; vx: number; vy: number; stuck: boolean }
export interface Capsule { x: number; y: number; kind: Kind }
export interface Opts { lives?: number; paddleWidth?: number; levels?: number; speed?: number; powerups?: boolean; seed?: number }
export type Event = ['brick', Brick] | ['break', Brick] | ['wall'] | ['paddle'] | ['lost'] | ['power', Kind] | ['clear', number] | ['over'] | ['won'];

const rng = (seed: number) => { let s = (seed >>> 0) || 1; return () => { s = (Math.imul(s, 1664525) + 1013904223) >>> 0; return s / 4294967296; }; };

export class Breakout {
  paddleX = W / 2; padV = 0; private lastPaddleX = W / 2; basePaddleW: number; wideUntil = 0; slowUntil = 0; time = 0;
  balls: Ball[] = []; bricks: Brick[] = []; caps: Capsule[] = [];
  lives: number; score = 0; combo = 1; level = 0; totalLevels: number; baseSpeed: number; powerups: boolean;
  over = false; won = false; events: Event[] = []; private rnd: () => number;
  constructor(o: Opts = {}) {
    this.lives = o.lives ?? 3; this.basePaddleW = o.paddleWidth ?? 110; this.totalLevels = Math.max(1, Math.min(LEVELS.length, o.levels ?? LEVELS.length));
    this.baseSpeed = 360 * (o.speed ?? 1); this.powerups = o.powerups ?? true; this.rnd = rng(o.seed ?? 1);
    this.buildLevel(); this.serve();
  }
  get paddleW() { return this.time < this.wideUntil ? this.basePaddleW * 1.5 : this.basePaddleW; }
  get speed() { const s = this.baseSpeed * (1 + this.level * 0.07); return this.time < this.slowUntil ? s * 0.7 : s; }
  get remaining() { return this.bricks.filter((b) => b.alive).length; }
  private buildLevel() {
    this.bricks = []; this.caps = [];
    LEVELS[this.level].forEach((row, r) => [...row.padEnd(COLS, '.')].slice(0, COLS).forEach((ch, c) => {
      if (ch === '.') return; const hp = ch === 'P' ? 1 : +ch;
      this.bricks.push({ x: LEFT + c * (BRICK_W + GAP), y: TOP + r * (BRICK_H + GAP), hp, maxHp: hp, power: ch === 'P', alive: true });
    }));
  }
  private serve() { this.balls = [{ x: this.paddleX, y: PADDLE_Y - PADDLE_H / 2 - BALL_R - 1, vx: 0, vy: 0, stuck: true }]; this.combo = 1; }
  /** Set the paddle centre (mouse, touch, or the bot). Stuck balls ride on it. */
  movePaddle(x: number) { const h = this.paddleW / 2; this.paddleX = Math.max(h, Math.min(W - h, x)); for (const b of this.balls) if (b.stuck) b.x = this.paddleX; }
  /** Launch every stuck ball upward, a little off vertical so it does not just go straight up and down. */
  launch() {
    for (const b of this.balls) if (b.stuck) { b.stuck = false; const a = (this.rnd() - 0.5) * 0.6; b.vx = Math.sin(a) * this.speed; b.vy = -Math.cos(a) * this.speed; }
  }
  get waiting() { return this.balls.some((b) => b.stuck); }
  step(dt: number) {
    if (this.over || this.won) return;
    this.time += dt; this.padV = (this.paddleX - this.lastPaddleX) / dt; this.lastPaddleX = this.paddleX;
    const sub = Math.max(1, Math.ceil((this.speed * dt) / (BALL_R * 0.5)));       // never move more than half a radius per sub-step: no tunnelling
    for (let i = 0; i < sub; i++) this.moveBalls(dt / sub);
    for (const c of this.caps) c.y += 160 * dt;
    for (const c of this.caps) if (c.y > PADDLE_Y - PADDLE_H / 2 && c.y < PADDLE_Y + PADDLE_H && Math.abs(c.x - this.paddleX) < this.paddleW / 2 + 12) { this.take(c); c.y = H + 100; }
    this.caps = this.caps.filter((c) => c.y < H + 20);
    this.balls = this.balls.filter((b) => b.stuck || b.y - BALL_R <= H);
    if (!this.balls.length) {
      this.lives--; this.events.push(['lost']);
      if (this.lives <= 0) { this.over = true; this.events.push(['over']); } else { this.wideUntil = 0; this.serve(); }
    }
    if (!this.over && this.remaining === 0) {
      this.events.push(['clear', this.level + 1]); this.score += 200 * (this.level + 1);
      if (this.level + 1 >= this.totalLevels) { this.won = true; this.events.push(['won']); } else { this.level++; this.buildLevel(); this.serve(); }
    }
  }
  private take(c: Capsule) {
    this.events.push(['power', c.kind]);
    if (c.kind === 'wide') this.wideUntil = this.time + 14; else if (c.kind === 'slow') this.slowUntil = this.time + 10; else if (c.kind === 'life') this.lives = Math.min(9, this.lives + 1);
    else if (c.kind === 'multi') { const src = this.balls.find((b) => !b.stuck); if (src) for (const da of [-0.35, 0.35]) { const a = Math.atan2(src.vy, src.vx) + da, s = Math.hypot(src.vx, src.vy); this.balls.push({ x: src.x, y: src.y, vx: Math.cos(a) * s, vy: Math.sin(a) * s, stuck: false }); } }
    this.score += 50;
  }
  private moveBalls(dt: number) {
    for (const b of this.balls) {
      if (b.stuck) continue;
      b.x += b.vx * dt; b.y += b.vy * dt;
      if (b.x < BALL_R) { b.x = BALL_R; b.vx = Math.abs(b.vx); this.events.push(['wall']); }
      else if (b.x > W - BALL_R) { b.x = W - BALL_R; b.vx = -Math.abs(b.vx); this.events.push(['wall']); }
      if (b.y < BALL_R) { b.y = BALL_R; b.vy = Math.abs(b.vy); this.events.push(['wall']); }
      const pw = this.paddleW / 2;
      if (b.vy > 0 && b.y + BALL_R >= PADDLE_Y - PADDLE_H / 2 && b.y - BALL_R <= PADDLE_Y + PADDLE_H / 2 && Math.abs(b.x - this.paddleX) <= pw + BALL_R) {
        // the bounce angle follows where the ball met the paddle (up to ~60 degrees), plus the paddle's own motion and a little jitter, so a player who
        // keeps the paddle dead centre under the ball cannot bounce straight up and down forever
        const off = Math.max(-1, Math.min(1, (b.x - this.paddleX) / pw)), s = this.speed;
        const ang = Math.max(-1.1, Math.min(1.1, off * 1.0 + Math.max(-0.35, Math.min(0.35, this.padV / 2500)) + (this.rnd() - 0.5) * 0.2));
        b.vx = Math.sin(ang) * s; b.vy = -Math.cos(ang) * s; b.y = PADDLE_Y - PADDLE_H / 2 - BALL_R; this.combo = 1; this.events.push(['paddle']);
      }
      for (const k of this.bricks) {
        if (!k.alive) continue;
        const nx = Math.max(k.x, Math.min(b.x, k.x + BRICK_W)), ny = Math.max(k.y, Math.min(b.y, k.y + BRICK_H)), dx = b.x - nx, dy = b.y - ny;
        if (dx * dx + dy * dy > BALL_R * BALL_R) continue;
        // reflect on the axis of least penetration
        const overlapX = Math.min(b.x + BALL_R - k.x, k.x + BRICK_W - (b.x - BALL_R)), overlapY = Math.min(b.y + BALL_R - k.y, k.y + BRICK_H - (b.y - BALL_R));
        if (overlapX < overlapY) b.vx = (b.x < k.x + BRICK_W / 2 ? -1 : 1) * Math.abs(b.vx); else b.vy = (b.y < k.y + BRICK_H / 2 ? -1 : 1) * Math.abs(b.vy);
        this.hit(k); break;                                                                    // one brick per sub-step
      }
    }
  }
  private hit(k: Brick) {
    k.hp--; this.score += 10 * this.combo; this.combo = Math.min(8, this.combo + 1);
    if (k.hp > 0) { this.events.push(['brick', k]); return; }
    k.alive = false; this.events.push(['break', k]); this.score += 20;
    if (this.powerups && (k.power || this.rnd() < 0.06)) this.caps.push({ x: k.x + BRICK_W / 2, y: k.y + BRICK_H / 2, kind: POWER_KINDS[Math.floor(this.rnd() * (this.rnd() < 0.15 ? 4 : 3))] });
  }
  save() { return JSON.stringify({ level: this.level, score: this.score, lives: this.lives }); }
}
