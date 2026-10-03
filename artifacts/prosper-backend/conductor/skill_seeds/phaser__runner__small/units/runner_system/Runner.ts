// Auto-runner rules, pure (no Phaser) so a bot can play whole courses headless. The world scrolls left at a speed that ramps with distance; the runner
// jumps (variable height, one double jump, coyote time), slides under bars and picks up coins and shields. Obstacle spacing always leaves room to
// land and react, so a well-timed run is always possible.
export const W = 960, H = 540, GROUND = 430, PX = 200, PW = 34, PH = 58, SLIDE_H = 28, M = 50;   // M pixels per metre
export const GRAV = 2400, JUMP = 840, JUMP2 = 720;
export type Kind = 'block' | 'spikes' | 'bar' | 'pit';
export interface Obstacle { kind: Kind; x: number; w: number; h: number; hit: boolean }
export interface Coin { x: number; y: number; got: boolean }
export interface Pickup { x: number; y: number; got: boolean }
export type Ev = [string, any?];
export interface RunnerOpts { seed?: number; lives?: number; speed?: number; course?: number; shields?: boolean }

export class Runner {
  cam = 0; py = GROUND; vy = 0; sliding = false; held = false; jumps = 0; coyote = 0; buffered = 0;
  obstacles: Obstacle[] = []; coins: Coin[] = []; shieldsOn: Pickup[] = [];
  lives: number; shield = false; invuln = 0; coinCount = 0; best = 0; time = 0; over = false; won = false; events: Ev[] = [];
  readonly mult: number; readonly course: number; readonly hasShields: boolean; readonly totalLives: number;
  private genX = PX + 1000; private r: number; private sinceShield = 0;
  constructor(o: RunnerOpts = {}) {
    this.r = (o.seed ?? 1) >>> 0 || 1; this.mult = o.speed ?? 1; this.course = o.course ?? 1200; this.hasShields = o.shields ?? true;
    this.totalLives = this.lives = Math.max(1, o.lives ?? 3);
    this.generate();
  }
  private rnd() { this.r = (Math.imul(this.r, 1664525) + 1013904223) >>> 0; return this.r / 4294967296; }
  get meters() { return Math.floor(this.cam / M); }
  get score() { return this.meters * 2 + this.coinCount * 10; }
  get speed() { return (380 + Math.min(260, this.meters * 0.25)) * this.mult; }
  get ph() { return this.sliding ? SLIDE_H : PH; }
  get airborne() { return this.py < GROUND - 0.5 || !this.supported(); }
  get cx() { return this.cam + PX; }
  private pitUnder() { const c = this.cx; return this.obstacles.find((o) => o.kind === 'pit' && c > o.x + 10 && c < o.x + o.w - 10); }
  private supported() { return !this.pitUnder(); }

  jump() { this.buffered = 0.12; }
  jumpHeld(b: boolean) { this.held = b; }
  slide(b: boolean) { this.sliding = b && !this.airborne; }

  private doJump(): boolean {
    if (this.over || this.won) return false;
    if (!this.airborne || this.coyote > 0) { this.vy = -JUMP; this.jumps = 1; this.coyote = 0; this.sliding = false; this.events.push(['jump', 1]); return true; }
    if (this.jumps < 2) { this.vy = -JUMP2; this.jumps = 2; this.events.push(['jump', 2]); return true; }
    return false;
  }

  /** Lay out obstacles up to a screen and a half ahead. Spacing is in time (so it stays fair as the speed ramps). */
  private generate() {
    while (this.genX < this.cam + W * 1.6 + PX) {
      const p = Math.min(1, this.cam / (this.course * M)), sp = (380 + Math.min(260, p * this.course * 0.25)) * this.mult, x = this.genX;
      const pool: Kind[] = ['block'];
      if (p > 0.05) pool.push('spikes'); if (p > 0.12) pool.push('bar'); if (p > 0.2) pool.push('pit'); if (p > 0.35) pool.push('block', 'bar');
      const kind = pool[Math.floor(this.rnd() * pool.length)];
      let w = 40, h = 50;
      if (kind === 'spikes') { w = 90 + Math.floor(this.rnd() * 3) * 30; h = 28; }
      else if (kind === 'bar') { w = 110 + Math.floor(this.rnd() * 3) * 40; h = 0; }
      else if (kind === 'pit') { w = Math.min(230, sp * 0.42) * (0.65 + this.rnd() * 0.35); h = 0; }
      else { w = 40 + Math.floor(this.rnd() * 2) * 18; h = 44 + Math.floor(this.rnd() * 3) * 10; }
      this.obstacles.push({ kind, x, w, h, hit: false });
      const gap = sp * (0.85 + this.rnd() * 0.5 - Math.min(0.2, p * 0.3)) + 150;     // time to land, look and react
      this.coinsFor(kind, x, w, gap);
      this.genX = x + w + gap;
    }
    this.obstacles = this.obstacles.filter((o) => o.x + o.w > this.cam - 200);
    this.coins = this.coins.filter((c) => c.x > this.cam - 200);
    this.shieldsOn = this.shieldsOn.filter((c) => c.x > this.cam - 200);
  }
  private coinsFor(kind: Kind, x: number, w: number, gap: number) {
    const arc = kind === 'block' || kind === 'spikes' || kind === 'pit';
    if (arc) { const n = Math.max(3, Math.round((w + 100) / 34)); for (let i = 0; i < n; i++) { const t = i / (n - 1); this.coins.push({ x: x - 50 + t * (w + 100), y: GROUND - 60 - Math.sin(t * Math.PI) * 90, got: false }); } }
    else { for (let i = 0; i < 4; i++) this.coins.push({ x: x + w + 60 + i * 36, y: GROUND - 24, got: false }); }
    this.sinceShield++;
    if (this.hasShields && this.sinceShield >= 9 && this.rnd() < 0.5) { this.sinceShield = 0; this.shieldsOn.push({ x: x + w + gap * 0.5, y: GROUND - 70, got: false }); }
  }

  step(dt: number) {
    if (this.over || this.won) return;
    const n = Math.max(1, Math.ceil(dt / (1 / 120))), h = dt / n;
    for (let i = 0; i < n && !this.over && !this.won; i++) this.sub(h);
  }
  private sub(dt: number) {
    this.time += dt; this.invuln = Math.max(0, this.invuln - dt); this.coyote = Math.max(0, this.coyote - dt); this.buffered = Math.max(0, this.buffered - dt);
    const wasAir = this.airborne;
    this.cam += this.speed * dt;
    if (this.buffered > 0 && this.doJump()) this.buffered = 0;
    // vertical motion
    if (this.vy < -330 && !this.held) this.vy = -330;                    // letting go early makes a short hop
    if (this.airborne || this.vy < 0) {
      this.vy += GRAV * dt * (this.vy < 0 && this.held ? 0.78 : 1); this.py += this.vy * dt;
      if (this.py >= GROUND && this.supported() && this.vy >= 0) { this.py = GROUND; this.vy = 0; this.jumps = 0; this.events.push(['land']); }
    }
    if (!wasAir && this.airborne && this.vy >= 0) this.coyote = 0.1;      // walked off a ledge
    if (this.airborne) this.sliding = false;
    if (this.py > H + 60) return this.fall();
    this.collide();
    if (this.cam / M >= this.course) { this.won = true; this.events.push(['finish']); }
    this.generate();
  }
  private box() { const c = this.cx; return { l: c - PW / 2 + 3, r: c + PW / 2 - 3, t: this.py - this.ph + 4, b: this.py }; }
  private collide() {
    const b = this.box();
    for (const c of this.coins) if (!c.got && Math.abs(c.x - this.cx) < 28 && c.y > b.t - 14 && c.y < b.b + 14) { c.got = true; this.coinCount++; this.events.push(['coin']); }
    for (const s of this.shieldsOn) if (!s.got && Math.abs(s.x - this.cx) < 30 && s.y > b.t - 18 && s.y < b.b + 18) { s.got = true; this.shield = true; this.events.push(['shield']); }
    for (const o of this.obstacles) {
      if (o.hit || o.kind === 'pit' || b.r < o.x || b.l > o.x + o.w) continue;
      const top = o.kind === 'bar' ? GROUND - 84 : GROUND - o.h, bottom = o.kind === 'bar' ? GROUND - 42 : GROUND;
      if (b.b > top && b.t < bottom) this.hurt(o);
    }
  }
  private hurt(o: Obstacle) {
    o.hit = true;
    if (this.invuln > 0) return;
    if (this.shield) { this.shield = false; this.invuln = 0.9; this.events.push(['shieldbreak']); return; }
    this.lives--; this.invuln = 1.6; this.events.push(['hit', this.lives]);
    if (this.lives <= 0) { this.over = true; this.events.push(['over']); }
  }
  private fall() {
    const pit = this.pitUnder();
    this.lives--; this.events.push(['fall', this.lives]);
    if (this.lives <= 0) { this.over = true; this.events.push(['over']); return; }
    if (pit) { this.cam = pit.x + pit.w - PX + 40; pit.hit = true; }          // put the runner back on the far side
    this.py = GROUND; this.vy = 0; this.jumps = 0; this.invuln = 1.6; this.sliding = false;
  }
  /** The next thing ahead of the runner's front edge (for a bot or a hint): {o, dx}. */
  nextAhead() {
    const front = this.cx + PW / 2;
    let best: Obstacle | null = null;
    for (const o of this.obstacles) if (o.x + o.w > front - PW && !o.hit && (!best || o.x < best.x)) best = o;
    return best ? { o: best, dx: best.x - front } : null;
  }
}
