import Phaser from 'phaser';

export interface SpaceshipConfig {
  scene: Phaser.Scene;
  x: number;
  y: number;
  speed?: number;
  lives?: number;
  shield?: boolean;
  fireRate?: number;
}

export class Spaceship extends Phaser.GameObjects.Container {
  public lives: number;
  public shield: boolean;
  public speed: number;
  public fireRate: number;
  private lastFired: number;
  private sceneRef: Phaser.Scene;
  private shipSprite: Phaser.GameObjects.Rectangle;
  private shieldSprite: Phaser.GameObjects.Arc;

  constructor(config: SpaceshipConfig) {
    super(config.scene, config.x, config.y);
    this.sceneRef = config.scene;
    this.speed = config.speed ?? 300;
    this.lives = config.lives ?? 3;
    this.shield = config.shield ?? false;
    this.fireRate = config.fireRate ?? 200;
    this.lastFired = 0;

    // Ship visual (a green rectangle)
    this.shipSprite = this.sceneRef.add.rectangle(0, 0, 40, 20, 0x00ff00);
    this.add(this.shipSprite);

    // Shield visual (a translucent cyan circle)
    this.shieldSprite = this.sceneRef.add.circle(0, 0, 30, 0x00ffff, 0.3);
    this.shieldSprite.setVisible(this.shield);
    this.add(this.shieldSprite);

    // Add to scene and physics
    this.sceneRef.add.existing(this);
    this.sceneRef.physics.add.existing(this);
    const body = this.body as Phaser.Physics.Arcade.Body;
    body.setSize(40, 20);
    body.setOffset(-20, -10);
  }

  move(direction: { x: number; y: number }, delta: number) {
    // Clamp direction components to [-1, 1]
    const dx = Phaser.Math.Clamp(direction.x, -1, 1);
    const dy = Phaser.Math.Clamp(direction.y, -1, 1);
    this.x += dx * this.speed * delta;
    this.y += dy * this.speed * delta;

    // Keep within world bounds
    const bounds = this.sceneRef.cameras.main.getBounds();
    this.x = Phaser.Math.Clamp(this.x, 0, bounds.width);
    this.y = Phaser.Math.Clamp(this.y, 0, bounds.height);
  }

  canFire(time: number): boolean {
    return time - this.lastFired >= this.fireRate;
  }

  fire(time: number): Phaser.GameObjects.Rectangle | null {
    if (!this.canFire(time)) return null;
    this.lastFired = time;
    // Create a bullet at the ship's nose
    const bullet = this.sceneRef.add.rectangle(this.x, this.y - 20, 5, 10, 0xffff00);
    this.sceneRef.physics.add.existing(bullet);
    (bullet.body as Phaser.Physics.Arcade.Body).setVelocity(0, -500);
    return bullet;
  }

  takeDamage(): boolean {
    if (this.shield) {
      this.shield = false;
      this.shieldSprite.setVisible(false);
      return false;
    }
    this.lives--;
    if (this.lives <= 0) {
      return true;
    }
    return false;
  }

  activateShield() {
    this.shield = true;
    this.shieldSprite.setVisible(true);
  }
}