import Phaser from 'phaser';
import { startAddons, runSeed, type AddonLink } from '../addons_glue';
import { W, H, label, cfgOf, sfx, floatText, FONT } from '../../../ui_system/Ui';
import { Survivors, PR, type Enemy, type Upgrade } from '../../../survivors_system/Survivors';

const SPEED = { easy: 0.8, normal: 1, hard: 1.25 } as const;
const BURST = { grunt: 0xff8a7a, fast: 0xffc070, tank: 0xb88cff } as const;

export class GameScene extends Phaser.Scene {
  private g!: Survivors;
  private hero!: Phaser.GameObjects.Image;
  private heroShadow!: Phaser.GameObjects.Image;
  private light!: Phaser.GameObjects.Image;
  private hurtFx!: Phaser.GameObjects.Rectangle;
  private eImg = new Map<Enemy, Phaser.GameObjects.Image>();
  private sImg: Phaser.GameObjects.Image[] = [];
  private gImg: Phaser.GameObjects.Image[] = [];
  private gGlow: Phaser.GameObjects.Image[] = [];
  private hud!: Phaser.GameObjects.Text;
  private bars!: Phaser.GameObjects.Graphics;
  private bursts!: Phaser.GameObjects.Particles.ParticleEmitter;
  private menu: Phaser.GameObjects.GameObject[] = [];
  private keys!: Record<string, Phaser.Input.Keyboard.Key>;
  private ended = false;
  private ad!: AddonLink;
  private shotSfx = 0;
  constructor() { super('Game'); }

  create() {
    const cfg = cfgOf(this), d = (['easy', 'normal', 'hard'].includes(cfg.difficulty) ? cfg.difficulty : 'normal') as keyof typeof SPEED;
    this.g = new Survivors({ speed: SPEED[d], minutes: Math.max(0.5, cfg.minutes), hp: Math.max(20, cfg.hp), seed: runSeed() });
    this.eImg.clear(); this.sImg = []; this.gImg = []; this.gGlow = []; this.menu = []; this.ended = false;
    this.ad = startAddons(this, cfg.title, () => Math.round(this.g.kills * 10 + this.g.level * 50 + this.g.t * 5));
    this.add.image(0, 0, 'arena').setOrigin(0).setDepth(0);
    this.heroShadow = this.add.image(this.g.px, this.g.py + 13, 'hero_shadow').setDepth(2);
    this.light = this.add.image(this.g.px, this.g.py, 'lightpool').setDepth(20).setBlendMode(Phaser.BlendModes.ADD).setAlpha(0.32);
    this.hero = this.add.image(this.g.px, this.g.py, 'hero').setDepth(10);
    this.bursts = this.add.particles(0, 0, 'spark', { speed: { min: 50, max: 190 }, lifespan: { min: 280, max: 480 }, scale: { start: 0.75, end: 0 }, alpha: { start: 0.9, end: 0 }, blendMode: 'ADD', emitting: false }).setDepth(8);
    this.add.image(0, 0, 'vignette').setOrigin(0).setDepth(25);
    this.hurtFx = this.add.rectangle(0, 0, W, H, 0xff2a2a, 0).setOrigin(0).setDepth(29);
    this.bars = this.add.graphics().setDepth(30);
    this.hud = this.add.text(16, 10, '', { ...FONT, fontSize: '15px', color: cfg.accent, stroke: '#000', strokeThickness: 3 }).setDepth(31);
    this.keys = this.input.keyboard!.addKeys({ left: 'LEFT', right: 'RIGHT', up: 'UP', down: 'DOWN', a: 'A', d: 'D', w: 'W', s: 'S', one: 'ONE', two: 'TWO', three: 'THREE' }) as never;
    this.cameras.main.fadeIn(250);
    (window as any).__survivors = this.g;
  }

  update(_t: number, delta: number) {
    if (this.ended) return;
    this.ad.update(_t, delta);
    const g = this.g, k = this.keys, dt = Math.min(delta, 50) / 1000;
    if (g.pending) { if (!this.menu.length) this.openMenu(g.pending); [k.one, k.two, k.three].forEach((key, i) => { if (Phaser.Input.Keyboard.JustDown(key)) this.choose(i); }); this.render(); return; }
    let dx = (k.right.isDown || k.d.isDown ? 1 : 0) - (k.left.isDown || k.a.isDown ? 1 : 0), dy = (k.down.isDown || k.s.isDown ? 1 : 0) - (k.up.isDown || k.w.isDown ? 1 : 0);
    const p = this.input.activePointer; if (!dx && !dy && p.isDown) { const vx = p.x - g.px, vy = p.y - g.py, l = Math.hypot(vx, vy); if (l > 14) { dx = vx / l; dy = vy / l; } }
    g.move(dx, dy); g.step(dt);
    for (const e of g.events.splice(0)) this.handle(e);
    this.render();
    if (g.over || g.won) { this.ended = true; const score = Math.round(g.kills * 10 + g.level * 50 + (g.won ? 2000 : g.t * 5)); this.ad.end(g.won, score); this.time.delayedCall(g.won ? 800 : 900, () => this.scene.start('GameOver', { won: g.won, score, seconds: g.t, kills: g.kills, level: g.level })); }
  }

  private handle(e: [string, any?]) {
    const [kind, arg] = e;
    if (kind === 'shoot') { if (this.time.now - this.shotSfx > 120) { sfx(this, 'impactGeneric_light_000', 0.12, 1.5); this.shotSfx = this.time.now; } }
    else if (kind === 'kill') {
      const en = arg as Enemy, col = BURST[en.kind], big = en.kind === 'tank';
      this.bursts.setParticleTint(col); this.bursts.emitParticleAt(en.x, en.y, big ? 18 : 8);
      this.bursts.setParticleTint(0xfff3d0); this.bursts.emitParticleAt(en.x, en.y, big ? 4 : 2);
      const ring = this.add.circle(en.x, en.y, 6, col, 0.55).setDepth(8).setBlendMode(Phaser.BlendModes.ADD);
      this.tweens.add({ targets: ring, scale: big ? 4.2 : 2.8, alpha: 0, duration: big ? 360 : 260, ease: 'Cubic.easeOut', onComplete: () => ring.destroy() });
      if (big) sfx(this, 'impactPlate_light_000', 0.4, 0.8);
    }
    else if (kind === 'hurt') {
      sfx(this, 'lowDown', 0.5); this.cameras.main.shake(120, 0.008);
      this.hero.setTint(0xff7070); this.time.delayedCall(110, () => this.hero.clearTint());
      this.tweens.killTweensOf(this.hurtFx); this.hurtFx.setAlpha(0.28); this.tweens.add({ targets: this.hurtFx, alpha: 0, duration: 320, ease: 'Quad.easeOut' });
    }
    else if (kind === 'gem') sfx(this, 'click_001', 0.18, 1.8);
    else if (kind === 'level') { sfx(this, 'powerUp3', 0.6); }
  }

  private openMenu(opts: Upgrade[]) {
    const cfg = cfgOf(this), cx = [W / 2 - 280, W / 2, W / 2 + 280];
    this.menu.push(this.add.rectangle(0, 0, W, H, 0x000000, 0.65).setOrigin(0).setDepth(40), label(this, W / 2, 110, `LEVEL ${this.g.level}`, 40, cfg.accent).setDepth(41), label(this, W / 2, 160, 'choose an upgrade', 16, '#cfd8f0').setDepth(41));
    opts.forEach((u, i) => {
      const card = this.add.image(cx[i], 310, 'card').setDepth(41).setInteractive({ useHandCursor: true });
      card.on('pointerover', () => card.setTint(0xbbd0ff)).on('pointerout', () => card.clearTint()).on('pointerdown', () => this.choose(i));
      this.menu.push(card, label(this, cx[i], 250, `${i + 1}`, 30, cfg.accent).setDepth(42), label(this, cx[i], 305, u.name, 19).setDepth(42),
        this.add.text(cx[i], 350, u.text, { ...FONT, fontSize: '14px', color: '#cfd8f0', align: 'center', wordWrap: { width: 210 } }).setOrigin(0.5).setDepth(42));
    });
  }
  private choose(i: number) { if (!this.g.pick(i)) return; sfx(this, 'confirmation_001', 0.5); this.menu.forEach((o) => o.destroy()); this.menu = []; this.g.events.length = 0; }

  private render() {
    const g = this.g, t = this.time.now / 1000;
    this.hero.setPosition(g.px, g.py).setAlpha(g.invuln > 0 ? (Math.floor(g.t * 18) % 2 ? 0.4 : 1) : 1);
    this.heroShadow.setPosition(g.px + 2, g.py + 13);
    this.light.setPosition(g.px, g.py).setAlpha(0.3 + 0.03 * Math.sin(t * 7));
    const tgt = g.enemies.length ? this.nearestAngle() : null; if (tgt !== null) this.hero.setRotation(tgt);
    for (const e of g.enemies) {
      let im = this.eImg.get(e);
      if (!im) { im = this.add.image(e.x, e.y, 'e_' + e.kind).setDepth(5).setScale(0.3); this.tweens.add({ targets: im, scale: 1, duration: 160, ease: 'Back.easeOut' }); this.eImg.set(e, im); }
      im.setPosition(e.x, e.y).setTexture(e.flash > 0 ? 'f_' + e.kind : 'e_' + e.kind);
    }
    if (this.eImg.size > g.enemies.length) { const live = new Set(g.enemies); for (const [e, im] of this.eImg) if (!live.has(e)) { im.destroy(); this.eImg.delete(e); } }
    while (this.sImg.length < g.shots.length) this.sImg.push(this.add.image(0, 0, 'shot').setDepth(7));
    while (this.sImg.length > g.shots.length) this.sImg.pop()!.destroy();
    g.shots.forEach((s, i) => this.sImg[i].setPosition(s.x, s.y).setRotation(Math.atan2(s.vy, s.vx)));
    while (this.gImg.length < g.gems.length) { this.gGlow.push(this.add.image(0, 0, 'gem_glow').setDepth(3).setBlendMode(Phaser.BlendModes.ADD)); this.gImg.push(this.add.image(0, 0, 'gem').setDepth(4)); }
    while (this.gImg.length > g.gems.length) { this.gGlow.pop()!.destroy(); this.gImg.pop()!.destroy(); }
    g.gems.forEach((m, i) => { const bob = Math.sin(t * 5 + m.x * 0.1) * 1.5; this.gImg[i].setPosition(m.x, m.y + bob); this.gGlow[i].setPosition(m.x, m.y + bob).setAlpha(0.55 + 0.25 * Math.sin(t * 6 + i)); });
    const secs = Math.ceil(g.remaining), bs = this.bars; bs.clear();
    bs.fillStyle(0x000000, 0.6).fillRect(0, 0, W, 6).fillRect(16, H - 22, 240, 12);
    bs.fillStyle(0x0b0f1c, 0.55).fillRoundedRect(8, 8, 300, 30, 6);
    bs.fillStyle(0x6be3ff, 1).fillRect(0, 0, W * Math.min(1, g.xp / g.xpNext), 6);
    bs.fillStyle(g.hp < g.maxHp * 0.3 ? 0xff5a5a : 0x7ee081, 1).fillRect(17, H - 21, 238 * Math.max(0, g.hp) / g.maxHp, 10);
    this.hud.setText(`LV ${g.level}    ${Math.floor(secs / 60)}:${String(secs % 60).padStart(2, '0')}    KILLS ${g.kills}`).setY(14);
    void PR; void floatText; void label;
  }
  private nearestAngle() { const g = this.g; let b: Enemy | null = null, bd = 1e12; for (const e of g.enemies) { const d = (e.x - g.px) ** 2 + (e.y - g.py) ** 2; if (d < bd) { bd = d; b = e; } } return b ? Math.atan2(b.y - g.py, b.x - g.px) : null; }
}
