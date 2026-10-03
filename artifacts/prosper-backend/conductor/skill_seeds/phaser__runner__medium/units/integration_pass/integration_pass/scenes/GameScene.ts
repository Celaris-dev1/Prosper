import Phaser from 'phaser';
import { startAddons, runSeed, type AddonLink } from '../addons_glue';
import { W, H, label, cfgOf, sfx, floatText, FONT } from '../../../ui_system/Ui';
import { Runner, GROUND, PX, PW, PH, SLIDE_H, M, type Obstacle } from '../../../runner_system/Runner';

const SPEED = { easy: 0.85, normal: 1, hard: 1.2 } as const;

export class GameScene extends Phaser.Scene {
  private g!: Runner;
  private runner!: Phaser.GameObjects.Image;
  private aura!: Phaser.GameObjects.Image;
  private ground!: Phaser.GameObjects.Graphics;
  private sky!: Phaser.GameObjects.Image;
  private far!: Phaser.GameObjects.TileSprite;
  private near!: Phaser.GameObjects.TileSprite;
  private obj = new Map<object, Phaser.GameObjects.GameObject[]>();
  private hud!: Phaser.GameObjects.Text;
  private progress!: Phaser.GameObjects.Graphics;
  private dust!: Phaser.GameObjects.Particles.ParticleEmitter;
  private keys!: Record<string, Phaser.Input.Keyboard.Key>;
  private ended = false;
  private ad!: AddonLink;
  constructor() { super('Game'); }

  create() {
    const cfg = cfgOf(this), d = (['easy', 'normal', 'hard'].includes(cfg.difficulty) ? cfg.difficulty : 'normal') as keyof typeof SPEED;
    this.g = new Runner({ lives: Math.max(1, cfg.lives + (d === 'easy' ? 2 : d === 'hard' ? -1 : 0)), speed: SPEED[d], course: Math.max(200, cfg.course), shields: !!cfg.shields, seed: runSeed() });
    this.obj.clear(); this.ended = false;
    this.ad = startAddons(this, cfg.title, () => this.g.score);
    this.sky = this.add.image(0, 0, 'sky').setOrigin(0).setDisplaySize(W, H);
    this.far = this.add.tileSprite(0, 0, W, H, 'hills_far').setOrigin(0); this.near = this.add.tileSprite(0, 0, W, H, 'hills_near').setOrigin(0);
    this.ground = this.add.graphics().setDepth(3);
    this.aura = this.add.image(PX, GROUND - 30, 'aura').setDepth(5).setVisible(false);
    this.runner = this.add.image(PX, GROUND, 'runner').setOrigin(0.5, 1).setDepth(6);
    this.dust = this.add.particles(0, 0, 'spark', { speed: { min: 20, max: 90 }, lifespan: 380, scale: { start: 1, end: 0 }, alpha: { start: 0.7, end: 0 }, gravityY: -20, emitting: false, tint: 0xd8c9a8 }).setDepth(4);
    this.hud = this.add.text(16, 10, '', { ...FONT, fontSize: '16px', color: cfg.accent, stroke: '#000', strokeThickness: 3 }).setDepth(20);
    this.progress = this.add.graphics().setDepth(20);
    this.keys = this.input.keyboard!.addKeys({ up: 'UP', w: 'W', space: 'SPACE', down: 'DOWN', s: 'S' }) as never;
    const jump = () => { this.g.jump(); }, tap = (p: Phaser.Input.Pointer) => { if (p.y > H * 0.72) this.g.slide(true); else { jump(); this.g.jumpHeld(true); } };
    this.input.on('pointerdown', tap); this.input.on('pointerup', () => { this.g.jumpHeld(false); this.g.slide(false); });
    this.input.keyboard?.on('keydown-SPACE', jump); this.input.keyboard?.on('keydown-UP', jump); this.input.keyboard?.on('keydown-W', jump);
    this.cameras.main.fadeIn(250);
    (window as any).__runner = this.g;
  }

  update(_t: number, delta: number) {
    if (this.ended) return;
    this.ad.update(_t, delta);
    const g = this.g, k = this.keys, dt = Math.min(delta, 50) / 1000;
    const held = k.up.isDown || k.w.isDown || k.space.isDown || this.input.activePointer.isDown && this.input.activePointer.y <= H * 0.72;
    g.jumpHeld(held);
    g.slide(k.down.isDown || k.s.isDown || (this.input.activePointer.isDown && this.input.activePointer.y > H * 0.72));
    g.step(dt);
    for (const e of g.events.splice(0)) this.handle(e);
    this.render();
    if (g.over || g.won) { this.ended = true; this.ad.end(g.won, g.score); this.time.delayedCall(g.won ? 800 : 1000, () => this.scene.start('GameOver', { won: g.won, score: g.score, meters: Math.min(g.meters, g.course), coins: g.coinCount, course: g.course })); }
  }

  private handle(e: [string, any?]) {
    const [kind, arg] = e;
    if (kind === 'jump') { sfx(this, arg === 2 ? 'phaserUp1' : 'impactSoft_heavy_000', 0.35, arg === 2 ? 1.3 : 1.2); this.dust.emitParticleAt(PX, GROUND, 6); }
    else if (kind === 'land') { sfx(this, 'impactSoft_heavy_000', 0.25, 0.9); this.dust.emitParticleAt(PX, GROUND, 5); }
    else if (kind === 'coin') sfx(this, 'click_001', 0.3, 1.6 + Math.min(1, this.g.coinCount % 8 * 0.08));
    else if (kind === 'shield') { sfx(this, 'powerUp3', 0.5); floatText(this, PX, GROUND - 100, 'SHIELD', '#5ad1ff', 20); }
    else if (kind === 'shieldbreak') { sfx(this, 'impactPlate_light_000', 0.6); floatText(this, PX, GROUND - 100, 'BLOCKED!', '#5ad1ff', 20); this.cameras.main.shake(120, 0.006); }
    else if (kind === 'hit' || kind === 'fall') { sfx(this, 'lowDown', 0.7); this.cameras.main.shake(220, 0.012); this.cameras.main.flash(120, 255, 80, 80, false); }
    else if (kind === 'finish') { sfx(this, 'jingles_HIT03', 0.6); label(this, W / 2, H / 2, 'FINISH!', 56, '#ffd166').setDepth(30); }
  }

  private place(o: object, make: () => Phaser.GameObjects.GameObject[], sx: number) {
    let a = this.obj.get(o);
    if (!a) { a = make(); this.obj.set(o, a); }
    for (const x of a) (x as Phaser.GameObjects.Image).setX(sx + ((x as any).__dx || 0));
    return a;
  }

  private render() {
    const g = this.g, cam = g.cam;
    this.far.tilePositionX = cam * 0.12; this.near.tilePositionX = cam * 0.3;
    // ground: solid except under pits
    const gr = this.ground; gr.clear();
    const pits = g.obstacles.filter((o) => o.kind === 'pit').sort((a, b) => a.x - b.x);
    let x0 = 0; const draw = (a: number, b: number) => { if (b > a) { gr.fillStyle(0x3f2f2a, 1).fillRect(a, GROUND, b - a, H - GROUND); gr.fillStyle(0x6bbf59, 1).fillRect(a, GROUND, b - a, 12); gr.fillStyle(0x8fd873, 1).fillRect(a, GROUND, b - a, 4); } };
    for (const p of pits) { const sx = p.x - cam; draw(x0, Math.min(W, sx)); x0 = Math.max(x0, sx + p.w); }
    draw(x0, W);
    // obstacles
    const live = new Set<object>();
    for (const o of g.obstacles) {
      const sx = o.x - cam; if (sx > W + 100 || sx + o.w < -100 || o.kind === 'pit') continue; live.add(o);
      this.place(o, () => this.makeObstacle(o), sx);
    }
    for (const c of g.coins) { const sx = c.x - cam; if (sx > W + 40 || sx < -40) continue; if (c.got) { const a = this.obj.get(c); if (a) { a.forEach((i) => i.destroy()); this.obj.delete(c); } continue; } live.add(c); this.place(c, () => { const i = this.add.image(0, c.y, 'coin').setDepth(4); return [i]; }, sx); }
    for (const c of g.shieldsOn) { const sx = c.x - cam; if (sx > W + 40 || sx < -40) continue; if (c.got) { const a = this.obj.get(c); if (a) { a.forEach((i) => i.destroy()); this.obj.delete(c); } continue; } live.add(c); this.place(c, () => { const i = this.add.image(0, c.y, 'shield').setDepth(4); this.tweens.add({ targets: i, y: c.y - 8, yoyo: true, repeat: -1, duration: 600 }); return [i]; }, sx); }
    for (const [k, a] of this.obj) if (!live.has(k)) { a.forEach((i) => i.destroy()); this.obj.delete(k); }
    // runner
    const r = this.runner, sl = g.sliding;
    r.setY(g.py).setScale(sl ? 1.25 : 1, sl ? SLIDE_H / PH : 1);
    r.setRotation(g.airborne ? Phaser.Math.Clamp(g.vy / 2400, -0.25, 0.3) : Math.sin(g.time * 22) * 0.05);
    r.setAlpha(g.invuln > 0 ? (Math.floor(g.time * 16) % 2 ? 0.35 : 1) : 1);
    this.aura.setVisible(g.shield).setPosition(PX, g.py - g.ph / 2).setScale(g.ph / 58 + 0.3);
    // hud
    this.hud.setText(`SCORE ${g.score}    ${Math.min(g.meters, g.course)}/${g.course} m    LIVES ${'♥'.repeat(Math.max(0, g.lives))}`);
    const pg = this.progress; pg.clear(); pg.fillStyle(0x000000, 0.5).fillRoundedRect(W - 260, 14, 244, 10, 5); pg.fillStyle(0xffd166, 1).fillRoundedRect(W - 260, 14, 244 * Math.min(1, cam / (g.course * M)), 10, 5);
    void PW;
  }

  private makeObstacle(o: Obstacle): Phaser.GameObjects.GameObject[] {
    if (o.kind === 'block') return [this.add.image(0, GROUND, 'block').setOrigin(0, 1).setDisplaySize(o.w, o.h).setDepth(4)];
    if (o.kind === 'spikes') { const out: Phaser.GameObjects.GameObject[] = []; for (let i = 0; i < Math.round(o.w / 30); i++) { const s = this.add.image(i * 30, GROUND, 'spike').setOrigin(0, 1).setDepth(4); (s as any).__dx = i * 30; out.push(s); } return out; }
    const out: Phaser.GameObjects.GameObject[] = []; const n = Math.round(o.w / 40);
    for (let i = 0; i < n; i++) { const s = this.add.image(i * 40, GROUND - 84, 'bar').setOrigin(0, 0).setDepth(4); (s as any).__dx = i * 40; out.push(s); }
    return out;
  }
}
