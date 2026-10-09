import Phaser from 'phaser';
import { startAddons, runSeed, type AddonLink } from '../addons_glue';
import { W, H, label, cfgOf, sfx, floatText, FONT } from '../../../ui_system/Ui';
import { Twinstick, PR, type Enemy } from '../../../twinstick_system/Twinstick';

const SPEED = { easy: 0.8, normal: 1, hard: 1.25 } as const;
const BURST = { chaser: 0xff8aa6, shooter: 0x8ef0e0, dasher: 0xffc070, boss: 0xe6a8ff } as const;
const DROP = { rapid: 0xffd166, spread: 0xff8fa3, shield: 0x6be3ff, health: 0x7ee081 } as const;

export class GameScene extends Phaser.Scene {
  private g!: Twinstick;
  private hero!: Phaser.GameObjects.Image;
  private heroShadow!: Phaser.GameObjects.Image;
  private light!: Phaser.GameObjects.Image;
  private fx!: Phaser.GameObjects.Image;
  private eImg = new Map<Enemy, Phaser.GameObjects.Image>();
  private bImg: Phaser.GameObjects.Image[] = [];
  private dImg: Phaser.GameObjects.Image[] = [];
  private dGlow: Phaser.GameObjects.Image[] = [];
  private hud!: Phaser.GameObjects.Text;
  private bars!: Phaser.GameObjects.Graphics;
  private bursts!: Phaser.GameObjects.Particles.ParticleEmitter;
  private keys!: Record<string, Phaser.Input.Keyboard.Key>;
  private ended = false;
  private ad!: AddonLink;
  private shotSfx = 0;
  private hurtUntil = 0;
  constructor() { super('Game'); }

  create() {
    const cfg = cfgOf(this), d = (['easy', 'normal', 'hard'].includes(cfg.difficulty) ? cfg.difficulty : 'normal') as keyof typeof SPEED;
    this.g = new Twinstick({ speed: SPEED[d], waves: Math.max(1, cfg.waves), hp: Math.max(20, cfg.hp), seed: runSeed() });
    this.eImg.clear(); this.bImg = []; this.dImg = []; this.dGlow = []; this.ended = false;
    this.ad = startAddons(this, cfg.title, () => Math.round(this.g.kills * 15 + this.g.wave * 100));
    this.add.image(0, 0, 'arena').setOrigin(0).setDepth(0);
    this.heroShadow = this.add.image(this.g.px, this.g.py + 13, 'hero_shadow').setDepth(2);
    this.light = this.add.image(this.g.px, this.g.py, 'lightpool').setDepth(20).setBlendMode(Phaser.BlendModes.ADD).setAlpha(0.28);
    this.hero = this.add.image(this.g.px, this.g.py, 'hero').setDepth(10);
    this.fx = this.add.image(0, 0, 'shieldfx').setDepth(11).setVisible(false);
    this.bursts = this.add.particles(0, 0, 'spark', { speed: { min: 50, max: 190 }, lifespan: { min: 280, max: 460 }, scale: { start: 0.75, end: 0 }, alpha: { start: 0.9, end: 0 }, blendMode: 'ADD', emitting: false }).setDepth(8);
    this.add.image(0, 0, 'vignette').setOrigin(0).setDepth(25);
    this.bars = this.add.graphics().setDepth(30);
    this.hud = this.add.text(16, 14, '', { ...FONT, fontSize: '15px', color: cfg.accent, stroke: '#000', strokeThickness: 3 }).setDepth(31);
    this.keys = this.input.keyboard!.addKeys({ left: 'LEFT', right: 'RIGHT', up: 'UP', down: 'DOWN', a: 'A', d: 'D', w: 'W', s: 'S', j: 'J', space: 'SPACE', shift: 'SHIFT' }) as never;
    this.input.keyboard?.on('keydown-SPACE', () => this.g.dash()); this.input.keyboard?.on('keydown-SHIFT', () => this.g.dash());
    this.input.mouse?.disableContextMenu(); this.input.on('pointerdown', (p: Phaser.Input.Pointer) => { if (p.rightButtonDown()) this.g.dash(); });
    this.cameras.main.fadeIn(250);
    (window as any).__twinstick = this.g;
  }

  update(_t: number, delta: number) {
    if (this.ended) return;
    this.ad.update(_t, delta);
    const g = this.g, k = this.keys, dt = Math.min(delta, 50) / 1000, p = this.input.activePointer;
    g.move((k.right.isDown || k.d.isDown ? 1 : 0) - (k.left.isDown || k.a.isDown ? 1 : 0), (k.down.isDown || k.s.isDown ? 1 : 0) - (k.up.isDown || k.w.isDown ? 1 : 0));
    g.aimAt(p.x, p.y); g.fire(p.leftButtonDown() || k.j.isDown);
    g.step(dt);
    for (const e of g.events.splice(0)) this.handle(e);
    this.render();
    if (g.over || g.won) { this.ended = true; const score = Math.round(g.kills * 15 + g.wave * 100 + (g.won ? 1500 + g.hp * 5 : 0)); this.ad.end(g.won, score); this.time.delayedCall(g.won ? 900 : 1000, () => this.scene.start('GameOver', { won: g.won, score, seconds: g.t, kills: g.kills, wave: g.wave })); }
  }

  private handle(e: [string, any?]) {
    const [kind, arg] = e, cfg = cfgOf(this);
    if (kind === 'shoot') { if (this.time.now - this.shotSfx > 90) { sfx(this, 'impactGeneric_light_000', 0.12, 1.6); this.shotSfx = this.time.now; } }
    else if (kind === 'kill') {
      const en = arg as Enemy, boss = en.kind === 'boss', col = BURST[en.kind];
      this.bursts.setParticleTint(col); this.bursts.emitParticleAt(en.x, en.y, boss ? 40 : 9);
      this.bursts.setParticleTint(0xffffff); this.bursts.emitParticleAt(en.x, en.y, boss ? 8 : 2);
      const ring = this.add.circle(en.x, en.y, 6, col, 0.55).setDepth(8).setBlendMode(Phaser.BlendModes.ADD);
      this.tweens.add({ targets: ring, scale: boss ? 7 : 2.8, alpha: 0, duration: boss ? 500 : 260, ease: 'Cubic.easeOut', onComplete: () => ring.destroy() });
      sfx(this, 'impactPlate_light_000', boss ? 0.7 : 0.25, boss ? 0.6 : 1.1); if (boss) this.cameras.main.shake(400, 0.02);
    }
    else if (kind === 'hurt') { sfx(this, 'lowDown', 0.5); this.cameras.main.shake(130, 0.009); this.cameras.main.flash(90, 255, 60, 90, false); this.hurtUntil = this.time.now + 120; }
    else if (kind === 'block') { sfx(this, 'impactPlate_light_000', 0.6); floatText(this, this.g.px, this.g.py - 30, 'BLOCKED', '#6be3ff', 18); }
    else if (kind === 'dash') { sfx(this, 'phaserUp1', 0.35, 1.5); this.bursts.setParticleTint(0x6be3ff); this.bursts.emitParticleAt(this.g.px, this.g.py, 14); }
    else if (kind === 'pickup') { sfx(this, 'powerUp3', 0.5); floatText(this, this.g.px, this.g.py - 30, String(arg).toUpperCase(), '#ffd166', 18); }
    else if (kind === 'wave') { sfx(this, 'confirmation_001', 0.5); label(this, W / 2, H / 2 - 60, (arg === this.g.waves && this.g.waves >= 3 ? 'FINAL WAVE' : 'WAVE ' + arg), 44, cfg.accent).setDepth(35).setAlpha(1); this.tweens.add({ targets: this.children.list[this.children.list.length - 1], alpha: 0, y: H / 2 - 100, duration: 1500, onComplete: (_t: unknown, o: Phaser.GameObjects.GameObject[]) => o[0]?.destroy() }); }
    else if (kind === 'burst') { sfx(this, 'impactSoft_heavy_000', 0.5, 0.7); }
    else if (kind === 'win') sfx(this, 'jingles_HIT03', 0.6);
  }

  private render() {
    const g = this.g, t = this.time.now / 1000;
    this.hero.setPosition(g.px, g.py).setRotation(g.aim).setAlpha(g.invuln > 0 && !g.dashing ? (Math.floor(g.t * 18) % 2 ? 0.4 : 1) : 1).setTint(this.time.now < this.hurtUntil ? 0xff7070 : g.dashing ? 0x6be3ff : g.rapid > 0 ? 0xffd166 : 0xffffff);
    this.heroShadow.setPosition(g.px + 2, g.py + 13);
    this.light.setPosition(g.px, g.py).setAlpha(0.26 + 0.03 * Math.sin(t * 6));
    this.fx.setVisible(g.shield > 0).setPosition(g.px, g.py).setAlpha(g.shield < 2 ? (Math.floor(g.t * 10) % 2 ? 0.3 : 1) : 1);
    for (const e of g.enemies) {
      let im = this.eImg.get(e);
      if (!im) { im = this.add.image(e.x, e.y, 'e_' + e.kind).setDepth(e.kind === 'boss' ? 6 : 5).setScale(0.3); this.tweens.add({ targets: im, scale: 1, duration: 170, ease: 'Back.easeOut' }); this.eImg.set(e, im); }
      im.setPosition(e.x, e.y).setTexture(e.flash > 0 ? 'f_' + e.kind : 'e_' + e.kind);
      im.setTint(e.kind === 'dasher' && e.state === 1 ? 0xff4040 : 0xffffff); if (e.kind === 'dasher' && e.state >= 1) im.setRotation(Math.atan2(e.vy, e.vx));
    }
    if (this.eImg.size > g.enemies.length) { const live = new Set(g.enemies); for (const [e, im] of this.eImg) if (!live.has(e)) { im.destroy(); this.eImg.delete(e); } }
    while (this.bImg.length < g.bolts.length) this.bImg.push(this.add.image(0, 0, 'shot').setDepth(7));
    while (this.bImg.length > g.bolts.length) this.bImg.pop()!.destroy();
    g.bolts.forEach((b, i) => this.bImg[i].setTexture(b.enemy ? 'ebolt' : 'shot').setPosition(b.x, b.y).setRotation(b.enemy ? 0 : Math.atan2(b.vy, b.vx)));
    while (this.dImg.length < g.drops.length) { this.dGlow.push(this.add.image(0, 0, 'halo').setDepth(3).setBlendMode(Phaser.BlendModes.ADD)); this.dImg.push(this.add.image(0, 0, 'd_rapid').setDepth(4)); }
    while (this.dImg.length > g.drops.length) { this.dGlow.pop()!.destroy(); this.dImg.pop()!.destroy(); }
    g.drops.forEach((d, i) => {
      const y = d.y + Math.sin(g.t * 5 + i) * 3, blink = d.life < 2 ? (Math.floor(g.t * 8) % 2 ? 0.3 : 1) : 1;
      this.dImg[i].setTexture('d_' + d.kind).setPosition(d.x, y).setAlpha(blink);
      this.dGlow[i].setPosition(d.x, y).setTint(DROP[d.kind as keyof typeof DROP] ?? 0xffffff).setAlpha(blink * (0.5 + 0.2 * Math.sin(t * 6 + i)));
    });
    const bs = this.bars; bs.clear();
    bs.fillStyle(0x0b0f1c, 0.55).fillRoundedRect(8, 8, 300, 30, 6);
    bs.fillStyle(0x000000, 0.6).fillRect(16, H - 22, 240, 12).fillRect(16, H - 38, 110, 6); bs.fillStyle(g.hp < g.maxHp * 0.3 ? 0xff5a5a : 0x7ee081, 1).fillRect(17, H - 21, 238 * Math.max(0, g.hp) / g.maxHp, 10);
    bs.fillStyle(g.dashCd > 0 ? 0x557799 : 0x6be3ff, 1).fillRect(17, H - 37, 108 * (g.dashCd > 0 ? 1 - g.dashCd / 1.1 : 1), 4);
    const wv = Math.max(1, g.wave); this.hud.setText(`WAVE ${wv}/${g.waves}    LEFT ${g.alive}    KILLS ${g.kills}`);
    void PR;
  }
}
