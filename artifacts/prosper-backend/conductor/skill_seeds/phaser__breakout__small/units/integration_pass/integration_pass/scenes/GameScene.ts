import Phaser from 'phaser';
import { startAddons, runSeed, type AddonLink } from '../addons_glue';
import { W, H, label, cfgOf, hex, sfx, floatText, shade, FONT } from '../../../ui_system/Ui';
import { Breakout, BRICK_W, BRICK_H, BALL_R, PADDLE_Y, PADDLE_H, type Brick } from '../../../breakout_system/Breakout';
import { BRICK_COLORS } from './PreloaderScene';

const SPEED = { easy: 0.85, normal: 1, hard: 1.2 } as const;
const TRAIL = 9;                                   // ball trail length in frames

export class GameScene extends Phaser.Scene {
  private g!: Breakout;
  private brickImgs = new Map<Brick, Phaser.GameObjects.Image>();
  private cracks = new Map<Brick, Phaser.GameObjects.Image>();
  private ballImgs: Phaser.GameObjects.Image[] = [];
  private capImgs: Phaser.GameObjects.Image[] = [];
  private trails: { x: number; y: number }[][] = [];
  private trailG!: Phaser.GameObjects.Graphics;
  private paddle!: Phaser.GameObjects.Graphics;
  private paddleKey = '';
  private stars: Phaser.GameObjects.TileSprite[] = [];
  private hud!: Phaser.GameObjects.Text;
  private sub!: Phaser.GameObjects.Text;
  private keys!: { left: Phaser.Input.Keyboard.Key; right: Phaser.Input.Keyboard.Key; a: Phaser.Input.Keyboard.Key; d: Phaser.Input.Keyboard.Key; space: Phaser.Input.Keyboard.Key };
  private bursts!: Phaser.GameObjects.Particles.ParticleEmitter;
  private level = -1;
  private ended = false;
  private ad!: AddonLink;
  constructor() { super('Game'); }

  create() {
    const cfg = cfgOf(this), d = (['easy', 'normal', 'hard'].includes(cfg.difficulty) ? cfg.difficulty : 'normal') as keyof typeof SPEED;
    this.g = new Breakout({ lives: Math.max(1, cfg.lives + (d === 'easy' ? 2 : d === 'hard' ? -1 : 0)), paddleWidth: cfg.paddleWidth, levels: cfg.levels, speed: SPEED[d], powerups: !!cfg.powerups, seed: runSeed() });
    this.brickImgs.clear(); this.cracks.clear(); this.ballImgs = []; this.capImgs = []; this.trails = []; this.level = -1; this.ended = false; this.paddleKey = '';
    this.ad = startAddons(this, cfg.title, () => this.g.score);

    // Backdrop: gradient and grid, two starfield layers that drift for depth, and a glowing frame around the field.
    this.add.image(0, 0, 'bg_breakout').setOrigin(0).setDepth(-10);
    this.stars = [
      this.add.tileSprite(0, 0, W, H, 'stars_far').setOrigin(0).setDepth(-9),
      this.add.tileSprite(0, 0, W, H, 'stars_near').setOrigin(0).setDepth(-8),
    ];
    const frame = this.add.graphics().setDepth(-6), accent2 = hex(cfg.accent2);
    frame.lineStyle(14, accent2, 0.08).strokeRoundedRect(4, 4, W - 8, H - 8, 16);
    frame.lineStyle(2, accent2, 0.55).strokeRoundedRect(7, 7, W - 14, H - 14, 12);
    frame.lineStyle(1, 0xffffff, 0.12).strokeRoundedRect(10, 10, W - 20, H - 20, 10);

    // Top bar behind the HUD line.
    const bar = this.add.graphics().setDepth(19);
    bar.fillStyle(0x000000, 0.4).fillRect(0, 0, W, 38);
    bar.fillStyle(hex(cfg.accent), 0.7).fillRect(0, 37, W, 2);

    this.trailG = this.add.graphics().setDepth(5.5);
    this.paddle = this.add.graphics().setDepth(5);
    this.hud = this.add.text(18, 9, '', { ...FONT, fontSize: '16px', color: cfg.accent, stroke: '#000', strokeThickness: 3 }).setDepth(20);
    this.sub = this.add.text(W / 2, H - 20, '', { ...FONT, fontSize: '15px', color: '#cfd8f0', stroke: '#000', strokeThickness: 3 }).setOrigin(0.5).setDepth(20);
    this.bursts = this.add.particles(0, 0, 'shard', { speed: { min: 90, max: 280 }, angle: { min: 0, max: 360 }, rotate: { min: 0, max: 360 }, lifespan: 520, scale: { start: 1.1, end: 0 }, gravityY: 520, emitting: false }).setDepth(8);
    this.keys = this.input.keyboard!.addKeys({ left: 'LEFT', right: 'RIGHT', a: 'A', d: 'D', space: 'SPACE' }) as never;
    this.input.on('pointermove', (p: Phaser.Input.Pointer) => this.g.movePaddle(p.x));
    this.input.on('pointerdown', (p: Phaser.Input.Pointer) => { this.g.movePaddle(p.x); this.g.launch(); });
    this.input.keyboard?.on('keydown-SPACE', () => this.g.launch());
    this.syncLevel(); this.cameras.main.fadeIn(250);
    (window as any).__breakout = this.g;
  }

  private syncLevel() {
    if (this.level === this.g.level) return;
    this.level = this.g.level;
    for (const img of this.brickImgs.values()) img.destroy(); this.brickImgs.clear();
    for (const img of this.cracks.values()) img.destroy(); this.cracks.clear();
    for (const b of this.g.bricks) this.brickImgs.set(b, this.add.image(b.x + BRICK_W / 2, b.y + BRICK_H / 2, 'brick' + (b.power ? 3 : b.maxHp - 1)).setDepth(2));
    this.cameras.main.flash(150, 255, 255, 255, false);
  }

  update(_t: number, delta: number) {
    if (this.ended) return;
    this.ad.update(_t, delta);
    const dt = Math.min(delta, 50) / 1000, k = this.keys, g = this.g;
    this.stars[0].tilePositionY += 4 * dt; this.stars[1].tilePositionY += 11 * dt;
    if (k.left.isDown || k.a.isDown) g.movePaddle(g.paddleX - 620 * dt); if (k.right.isDown || k.d.isDown) g.movePaddle(g.paddleX + 620 * dt);
    g.step(dt);
    for (const e of g.events.splice(0)) this.handle(e);
    this.render();
    if (g.over || g.won) { this.ended = true; this.ad.end(g.won, g.score); this.time.delayedCall(g.won ? 700 : 900, () => this.scene.start('GameOver', { won: g.won, score: g.score, level: g.level + 1 })); }
  }

  private handle(e: ReturnType<Breakout['step']> extends void ? any : any) {
    const [kind, arg] = e as [string, any];
    if (kind === 'paddle') {
      sfx(this, 'impactGeneric_light_000', 0.5, 1);
      this.bursts.setParticleTint(0xffffff); this.bursts.emitParticleAt(this.g.paddleX, PADDLE_Y - PADDLE_H, 5);
    } else if (kind === 'wall') sfx(this, 'click_001', 0.25, 1.4);
    else if (kind === 'brick') {
      sfx(this, 'impactPlate_light_000', 0.45, 1 + this.g.combo * 0.04);
      const img = this.brickImgs.get(arg as Brick);
      if (img) {
        img.setTintFill(0xffffff); this.time.delayedCall(70, () => { if (img.active) img.clearTint(); });
        this.tweens.add({ targets: img, scaleY: { from: 1.12, to: 1 }, duration: 110, ease: 'Back.out' });
      }
      let crack = this.cracks.get(arg as Brick);
      if (!crack) { crack = this.add.image(arg.x + BRICK_W / 2, arg.y + BRICK_H / 2, 'crack').setDepth(3); this.cracks.set(arg as Brick, crack); }
    } else if (kind === 'break') {
      sfx(this, 'impactPlate_light_000', 0.55, 0.9 + this.g.combo * 0.05);
      const cx = arg.x + BRICK_W / 2, cy = arg.y + BRICK_H / 2, colour = BRICK_COLORS[arg.power ? 3 : arg.maxHp - 1];
      const img = this.brickImgs.get(arg as Brick);
      if (img) { img.destroy(); this.brickImgs.delete(arg); }
      this.cracks.get(arg as Brick)?.destroy(); this.cracks.delete(arg as Brick);
      this.bursts.setParticleTint(colour); this.bursts.emitParticleAt(cx, cy, 14);
      const pop = this.add.image(cx, cy, 'glow').setTint(colour).setDepth(7).setScale(1.1).setAlpha(0.9);
      this.tweens.add({ targets: pop, scale: 2.6, alpha: 0, duration: 280, ease: 'Quad.out', onComplete: () => pop.destroy() });
      this.cameras.main.shake(90, 0.0035);
      floatText(this, cx, arg.y, '+' + 10 * this.g.combo, '#ffffff', 16);
    }
    else if (kind === 'lost') { sfx(this, 'lowDown', 0.7); this.cameras.main.shake(260, 0.012); }
    else if (kind === 'power') { sfx(this, 'powerUp3', 0.6); floatText(this, this.g.paddleX, PADDLE_Y - 30, String(arg).toUpperCase(), '#ffd166', 20); }
    else if (kind === 'clear') { sfx(this, 'jingles_HIT03', 0.6); this.syncLevel(); label(this, W / 2, H / 2, 'LEVEL ' + arg + ' CLEARED', 40, cfgOf(this).accent).setDepth(30); }
  }

  private drawPaddle(g: Breakout) {
    const wide = g.paddleW > g.basePaddleW, key = g.paddleW.toFixed(1) + (wide ? 'w' : '');
    this.paddle.setPosition(g.paddleX, PADDLE_Y);
    if (key === this.paddleKey) return;
    this.paddleKey = key;
    const w = g.paddleW, x = -w / 2, y = -PADDLE_H / 2, h = PADDLE_H, col = wide ? 0x7fe9ff : 0xffb347;
    const p = this.paddle.clear();
    p.fillStyle(col, 0.22).fillRoundedRect(x - 8, y - 6, w + 16, h + 12, 12);     // glow
    p.fillStyle(0x000000, 0.4).fillRoundedRect(x + 2, y + 4, w, h, 7);            // shadow
    p.fillStyle(shade(col, -0.35), 1).fillRoundedRect(x, y, w, h, 7);             // body edge
    p.fillStyle(0xe8eefc, 1).fillRoundedRect(x + 1, y, w - 2, h - 3, 6);          // face
    p.fillStyle(0xb8c3e0, 1).fillRoundedRect(x + 1, y + h * 0.5, w - 2, h * 0.5 - 2, 5);
    p.fillStyle(0xffffff, 0.9).fillRoundedRect(x + 8, y + 2, w - 16, 2.5, 1.5);   // gloss
    p.fillStyle(col, 1).fillCircle(x + 7, y + h / 2 - 1, h / 2 - 1).fillCircle(x + w - 7, y + h / 2 - 1, h / 2 - 1);
    p.fillStyle(0xffffff, 0.7).fillCircle(x + 6, y + h / 2 - 3, 1.6).fillCircle(x + w - 8, y + h / 2 - 3, 1.6);
  }

  private render() {
    const g = this.g; this.syncLevel();
    this.drawPaddle(g);
    while (this.ballImgs.length < g.balls.length) this.ballImgs.push(this.add.image(0, 0, 'ball').setDepth(6));
    while (this.ballImgs.length > g.balls.length) this.ballImgs.pop()!.destroy();
    this.trails.length = g.balls.length;
    this.trailG.clear();
    g.balls.forEach((b, i) => {
      this.ballImgs[i].setPosition(b.x, b.y).setTint(g.time < g.slowUntil ? 0xffd166 : 0xffffff);
      const tr = (this.trails[i] = this.trails[i] || []);
      if (b.stuck) { tr.length = 0; return; }
      tr.unshift({ x: b.x, y: b.y }); if (tr.length > TRAIL) tr.length = TRAIL;
      const tint = g.time < g.slowUntil ? 0xffd166 : 0x9be7ff;
      tr.forEach((p, j) => {
        const f = 1 - j / TRAIL;
        this.trailG.fillStyle(tint, 0.32 * f).fillCircle(p.x, p.y, BALL_R * (0.35 + 0.65 * f));
      });
    });
    while (this.capImgs.length < g.caps.length) this.capImgs.push(this.add.image(0, 0, 'cap_wide').setDepth(4));
    while (this.capImgs.length > g.caps.length) this.capImgs.pop()!.destroy();
    g.caps.forEach((c, i) => this.capImgs[i].setTexture('cap_' + c.kind).setPosition(c.x, c.y));
    this.hud.setText(`SCORE ${g.score}    LEVEL ${g.level + 1}/${g.totalLevels}    LIVES ${'♥'.repeat(Math.max(0, g.lives))}    COMBO x${g.combo}`);
    this.sub.setText(g.waiting ? 'CLICK OR PRESS SPACE TO LAUNCH' : '');
    void hex; void BALL_R; void PADDLE_H;
  }
}
