import Phaser from 'phaser';
import {
  BOSS_LIMITS,
  BOSS_PHASES,
  BOSS_STATS,
  BOSS_TEXTURE,
  BOSS_EXPLOSION_TEXTURE,
  BOSS_EXPLODE_SFX,
  clampFinite,
  phaseIndexForHealth,
} from './constants';
import {
  AttackContext,
  AttackPattern,
  cullOutOfBounds,
  getPattern,
} from './attack_patterns';

export interface MothershipOptions {
  scene: Phaser.Scene;
  x: number;
  y: number;
  /** Group receiving boss projectiles; created if omitted. */
  projectileGroup?: Phaser.Physics.Arcade.Group;
  /** Player/target to aim at. */
  target?: { x: number; y: number } | null;
  maxHealth?: number;
  rng?: () => number;
}

/**
 * The final-wave mothership boss: entry animation, sway movement,
 * phase-based attack patterns, health thresholds, and destruction sequence.
 */
export class Mothership {
  readonly scene: Phaser.Scene;
  readonly sprite: Phaser.Physics.Arcade.Image;
  readonly projectileGroup: Phaser.Physics.Arcade.Group;
  maxHealth: number;
  health: number;
  phaseIndex: number;
  target: { x: number; y: number } | null;
  destroyed: boolean;

  private entryStart: number;
  private entered: boolean;
  private lastFire: number;
  private swayPhase: number;
  private rng: () => number;
  private deathTweens: Phaser.Tweens.Tween[] = [];

  constructor(opts: MothershipOptions) {
    this.scene = opts.scene;
    this.maxHealth = Math.round(clampFinite(
      opts.maxHealth ?? BOSS_STATS.maxHealth,
      1, BOSS_LIMITS.maxHealth, BOSS_STATS.maxHealth,
    ));
    this.health = this.maxHealth;
    this.phaseIndex = 0;
    this.destroyed = false;
    this.entered = false;
    this.entryStart = opts.scene.time.now;
    this.lastFire = -Infinity;
    this.swayPhase = 0;
    this.rng = opts.rng ?? Math.random;
    this.target = opts.target ?? null;

    this.sprite = opts.scene.physics.add.image(opts.x, opts.y, BOSS_TEXTURE) as Phaser.Physics.Arcade.Image;
    const body = this.sprite.body as Phaser.Physics.Arcade.Body;
    if (body) body.allowGravity = false;
    this.sprite.setDepth(6);
    this.sprite.setData('isBoss', true);
    this.sprite.setData('health', this.health);
    this.sprite.setData('maxHealth', this.maxHealth);
    this.sprite.setScale(2);

    this.projectileGroup = opts.projectileGroup ?? opts.scene.physics.add.group({
      allowGravity: false,
      runChildUpdate: false,
    });
  }

  setTarget(target: { x: number; y: number } | null): void {
    this.target = target;
  }

  /** Apply damage; returns true when a phase transition occurred. */
  takeDamage(amount: number): boolean {
    if (this.destroyed) return false;
    const dmg = clampFinite(amount, 0, this.maxHealth, 0);
    this.health = Math.max(0, this.health - dmg);
    this.sprite.setData('health', this.health);
    const newPhase = phaseIndexForHealth(this.health, this.maxHealth);
    const transitioned = newPhase > this.phaseIndex;
    if (transitioned) {
      this.phaseIndex = newPhase;
      this.scene.events.emit('boss:phase', this.phaseIndex);
      this.flash();
    }
    if (this.health <= 0) {
      this.triggerDestruction();
    }
    return transitioned;
  }

  get healthFraction(): number {
    return this.health / Math.max(1, this.maxHealth);
  }

  private flash(): void {
    this.sprite.setTintFill(0xffffff);
    this.scene.time.delayedCall(120, () => {
      if (this.sprite.active) this.sprite.clearTint();
    });
  }

  /** Begin the destruction sequence; emits boss:destroyed when done. */
  triggerDestruction(): void {
    if (this.destroyed) return;
    this.destroyed = true;
    this.sprite.setData('health', 0);
    this.scene.events.emit('boss:dying');
    const sfx = this.scene.sound;
    if (sfx) sfx.play(BOSS_EXPLODE_SFX);

    // Chain of explosion puffs across the hull.
    for (let i = 0; i < 8; i++) {
      const puff = this.scene.add.image(
        this.sprite.x + this.rng() * 120 - 60,
        this.sprite.y + this.rng() * 90 - 45,
        BOSS_EXPLOSION_TEXTURE,
      ).setDepth(7);
      const tween = this.scene.tweens.add({
        targets: puff,
        alpha: 0,
        scale: 2.5,
        duration: 400,
        delay: i * 90,
        onComplete: () => puff.destroy(),
      });
      this.deathTweens.push(tween);
    }
    const fade = this.scene.tweens.add({
      targets: this.sprite,
      alpha: 0,
      scale: 3,
      duration: 900,
      onComplete: () => {
        this.cleanup();
        this.scene.events.emit('boss:destroyed', BOSS_STATS.scoreValue);
      },
    });
    this.deathTweens.push(fade);
  }

  /** Remove boss projectiles and stop tweens (also used on player death). */
  cleanup(): void {
    this.deathTweens.forEach((t) => { if (t && t.isPlaying()) t.stop(); });
    this.deathTweens = [];
    this.projectileGroup.clear(true, true);
    if (this.sprite.active) this.sprite.destroy();
  }

  /** Per-frame update: entry, sway, firing, projectile culling. */
  update(time: number, delta: number): void {
    if (this.destroyed) {
      cullOutOfBounds(this.projectileGroup, this.scene.scale.width, this.scene.scale.height);
      return;
    }
    const dt = clampFinite(delta, 0, 100, 16) / 1000;
    const width = this.scene.scale.width;

    if (!this.entered) {
      const t = (time - this.entryStart) / BOSS_STATS.entryDurationMs;
      if (t >= 1) {
        this.entered = true;
        this.sprite.y = BOSS_STATS.entryY;
      } else {
        this.sprite.y = Phaser.Math.Linear(this.sprite.y, BOSS_STATS.entryY, Math.min(1, t));
      }
      return;
    }

    // Horizontal sway.
    this.swayPhase += (dt * Math.PI * 2 * 1000) / BOSS_STATS.swayPeriodMs;
    const phase = BOSS_PHASES[this.phaseIndex];
    const centerX = width / 2;
    const targetX = centerX + Math.sin(this.swayPhase) * BOSS_STATS.swayAmplitude;
    const dx = Phaser.Math.Clamp(targetX - this.sprite.x, -phase.moveSpeed * dt, phase.moveSpeed * dt);
    this.sprite.x += dx;

    // Firing per phase patterns.
    if (time - this.lastFire >= phase.fireInterval) {
      this.lastFire = time;
      this.firePatterns(phase.patterns);
    }

    cullOutOfBounds(this.projectileGroup, width, this.scene.scale.height);
  }

  private firePatterns(ids: string[]): void {
    const ctx: AttackContext = {
      scene: this.scene,
      x: this.sprite.x,
      y: this.sprite.y + 30,
      target: this.target,
      projectileGroup: this.projectileGroup,
      rng: this.rng,
    };
    for (const id of ids) {
      const pattern: AttackPattern | null = getPattern(id);
      if (!pattern) continue;
      const shots = pattern.fire(ctx);
      if (shots.length > 0 && this.scene.sound) {
        this.scene.sound.play('sfx_enemy_laser');
      }
    }
  }
}