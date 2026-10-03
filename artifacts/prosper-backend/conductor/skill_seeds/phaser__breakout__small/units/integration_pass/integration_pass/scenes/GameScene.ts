import Phaser from 'phaser';
import { startAddons, runSeed, type AddonLink } from '../addons_glue';
import { W, H, label, cfgOf, hex, sfx, floatText, FONT } from '../../../ui_system/Ui';
import { Breakout, BRICK_W, BRICK_H, BALL_R, PADDLE_Y, PADDLE_H, type Brick } from '../../../breakout_system/Breakout';
import { BRICK_COLORS } from './PreloaderScene';

const SPEED = { easy: 0.85, normal: 1, hard: 1.2 } as const;

export class GameScene extends Phaser.Scene {
  private g!: Breakout;
  private brickImgs = new Map<Brick, Phaser.GameObjects.Image>();
  private ballImgs: Phaser.GameObjects.Image[] = [];
  private capImgs: Phaser.GameObjects.Image[] = [];
  private paddle!: Phaser.GameObjects.Image;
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
    this.brickImgs.clear(); this.ballImgs = []; this.capImgs = []; this.level = -1; this.ended = false;
    this.ad = startAddons(this, cfg.title, () => this.g.score);
    this.add.rectangle(0, 0, W, H, 0x0c1020).setOrigin(0);
    for (let i = 0; i < 60; i++) this.add.rectangle((i * 197) % W, (i * 89) % H, 2, 2, 0xffffff, 0.15);
    this.paddle = this.add.image(W / 2, PADDLE_Y, 'paddle').setDepth(5);
    this.hud = this.add.text(16, 10, '', { ...FONT, fontSize: '16px', color: cfg.accent, stroke: '#000', strokeThickness: 3 }).setDepth(20);
    this.sub = this.add.text(W / 2, H - 20, '', { ...FONT, fontSize: '15px', color: '#cfd8f0', stroke: '#000', strokeThickness: 3 }).setOrigin(0.5).setDepth(20);
    this.bursts = this.add.particles(0, 0, 'spark', { speed: { min: 60, max: 220 }, lifespan: 450, scale: { start: 1, end: 0 }, gravityY: 300, emitting: false }).setDepth(8);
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
    for (const b of this.g.bricks) this.brickImgs.set(b, this.add.image(b.x + BRICK_W / 2, b.y + BRICK_H / 2, 'brick' + (b.power ? 3 : b.maxHp - 1)).setDepth(2));
    this.cameras.main.flash(150, 255, 255, 255, false);
  }

  update(_t: number, delta: number) {
    if (this.ended) return;
    this.ad.update(_t, delta);
    const dt = Math.min(delta, 50) / 1000, k = this.keys, g = this.g;
    if (k.left.isDown || k.a.isDown) g.movePaddle(g.paddleX - 620 * dt); if (k.right.isDown || k.d.isDown) g.movePaddle(g.paddleX + 620 * dt);
    g.step(dt);
    for (const e of g.events.splice(0)) this.handle(e);
    this.render();
    if (g.over || g.won) { this.ended = true; this.ad.end(g.won, g.score); this.time.delayedCall(g.won ? 700 : 900, () => this.scene.start('GameOver', { won: g.won, score: g.score, level: g.level + 1 })); }
  }

  private handle(e: ReturnType<Breakout['step']> extends void ? any : any) {
    const [kind, arg] = e as [string, any];
    if (kind === 'paddle') sfx(this, 'impactGeneric_light_000', 0.5, 1);
    else if (kind === 'wall') sfx(this, 'click_001', 0.25, 1.4);
    else if (kind === 'brick') { sfx(this, 'impactPlate_light_000', 0.45, 1 + this.g.combo * 0.04); const img = this.brickImgs.get(arg as Brick); if (img) { img.setAlpha(0.45 + 0.55 * (arg.hp / arg.maxHp)); this.tweens.add({ targets: img, scale: { from: 1.12, to: 1 }, duration: 90 }); } }
    else if (kind === 'break') { sfx(this, 'impactPlate_light_000', 0.55, 0.9 + this.g.combo * 0.05); const img = this.brickImgs.get(arg as Brick); if (img) { this.bursts.setParticleTint(BRICK_COLORS[arg.power ? 3 : arg.maxHp - 1]); this.bursts.emitParticleAt(img.x, img.y, 10); img.destroy(); this.brickImgs.delete(arg); } floatText(this, arg.x + BRICK_W / 2, arg.y, '+' + 10 * this.g.combo, '#ffffff', 16); }
    else if (kind === 'lost') { sfx(this, 'lowDown', 0.7); this.cameras.main.shake(220, 0.01); }
    else if (kind === 'power') { sfx(this, 'powerUp3', 0.6); floatText(this, this.g.paddleX, PADDLE_Y - 30, String(arg).toUpperCase(), '#ffd166', 20); }
    else if (kind === 'clear') { sfx(this, 'jingles_HIT03', 0.6); this.syncLevel(); label(this, W / 2, H / 2, 'LEVEL ' + arg + ' CLEARED', 40, cfgOf(this).accent).setDepth(30); }
  }

  private render() {
    const g = this.g; this.syncLevel();
    this.paddle.setX(g.paddleX).setScale(g.paddleW / 200, 1).setTint(g.paddleW > g.basePaddleW ? 0xaaf0ff : 0xffffff);
    while (this.ballImgs.length < g.balls.length) this.ballImgs.push(this.add.image(0, 0, 'ball').setDepth(6));
    while (this.ballImgs.length > g.balls.length) this.ballImgs.pop()!.destroy();
    g.balls.forEach((b, i) => this.ballImgs[i].setPosition(b.x, b.y).setTint(g.time < g.slowUntil ? 0xffd166 : 0xffffff));
    while (this.capImgs.length < g.caps.length) this.capImgs.push(this.add.image(0, 0, 'cap_wide').setDepth(4));
    while (this.capImgs.length > g.caps.length) this.capImgs.pop()!.destroy();
    g.caps.forEach((c, i) => this.capImgs[i].setTexture('cap_' + c.kind).setPosition(c.x, c.y));
    this.hud.setText(`SCORE ${g.score}    LEVEL ${g.level + 1}/${g.totalLevels}    LIVES ${'♥'.repeat(Math.max(0, g.lives))}    COMBO x${g.combo}`);
    this.sub.setText(g.waiting ? 'CLICK OR PRESS SPACE TO LAUNCH' : '');
    void hex; void BALL_R; void PADDLE_H;
  }
}
