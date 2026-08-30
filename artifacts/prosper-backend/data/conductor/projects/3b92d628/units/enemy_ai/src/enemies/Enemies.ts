import Phaser from 'phaser';

/**
 * Base enemy class with patrol and aggro behavior.
 * Does NOT extend Phaser.Scene; it is a plain game object wrapper.
 */
export class Enemy {
  protected scene: Phaser.Scene;
  protected sprite: Phaser.GameObjects.Rectangle;
  protected speed: number;
  protected patrolMin: number;
  protected patrolMax: number;
  protected patrolDir: number;
  protected aggroRadius: number;
  protected player: Phaser.GameObjects.Rectangle;

  constructor(
    scene: Phaser.Scene,
    x: number,
    y: number,
    width: number,
    height: number,
    color: number,
    player: Phaser.GameObjects.Rectangle,
    patrolMin: number,
    patrolMax: number,
    speed: number = 60,
    aggroRadius: number = 150
  ) {
    this.scene = scene;
    this.sprite = scene.add.rectangle(x, y, width, height, color);
    this.speed = speed;
    this.patrolMin = patrolMin;
    this.patrolMax = patrolMax;
    this.patrolDir = 1;
    this.aggroRadius = aggroRadius;
    this.player = player;
  }

  /**
   * Called every frame by the scene's update loop.
   * @param delta Time since last frame in ms.
   */
  tick(_time: number, delta: number) {
    const dx = this.player.x - this.sprite.x;
    const dy = this.player.y - this.sprite.y;
    const dist = Math.sqrt(dx * dx + dy * dy);

    if (dist < this.aggroRadius) {
      // Chase player
      const norm = dist || 1;
      this.sprite.x += (dx / norm) * this.speed * (delta / 1000);
      this.sprite.y += (dy / norm) * this.speed * (delta / 1000);
    } else {
      // Patrol between min and max
      this.sprite.x += this.patrolDir * this.speed * (delta / 1000);
      if (this.sprite.x <= this.patrolMin) {
        this.sprite.x = this.patrolMin;
        this.patrolDir = 1;
      } else if (this.sprite.x >= this.patrolMax) {
        this.sprite.x = this.patrolMax;
        this.patrolDir = -1;
      }
    }
  }

  getX(): number {
    return this.sprite.x;
  }

  getY(): number {
    return this.sprite.y;
  }
}

/**
 * Boss enemy with multiple phases.
 * Phase 1: slow patrol, low aggro.
 * Phase 2: faster, wider aggro.
 * Phase 3: very fast, aggressive.
 */
export class Boss extends Enemy {
  private phase: number;
  private phaseThresholds: number[]; // health thresholds to trigger phase changes
  private health: number;
  private maxHealth: number;

  constructor(
    scene: Phaser.Scene,
    x: number,
    y: number,
    width: number,
    height: number,
    color: number,
    player: Phaser.GameObjects.Rectangle,
    patrolMin: number,
    patrolMax: number,
    maxHealth: number = 100
  ) {
    super(scene, x, y, width, height, color, player, patrolMin, patrolMax, 40, 200);
    this.phase = 1;
    this.maxHealth = maxHealth;
    this.health = maxHealth;
    this.phaseThresholds = [0.66, 0.33]; // phase 2 at 66% health, phase 3 at 33%
  }

  /**
   * Override tick to handle phase transitions.
   */
  tick(time: number, delta: number) {
    // Update phase based on health
    const ratio = this.health / this.maxHealth;
    if (ratio <= this.phaseThresholds[1] && this.phase < 3) {
      this.phase = 3;
      this.speed = 140;
      this.aggroRadius = 350;
    } else if (ratio <= this.phaseThresholds[0] && this.phase < 2) {
      this.phase = 2;
      this.speed = 90;
      this.aggroRadius = 250;
    }
    super.tick(time, delta);
  }

  /**
   * Reduce health when hit.
   */
  takeDamage(amount: number) {
    this.health = Math.max(0, this.health - amount);
  }

  getHealth(): number {
    return this.health;
  }

  getPhase(): number {
    return this.phase;
  }
}