import Phaser from 'phaser';

export interface LauncherOptions {
  slingX: number;
  slingY: number;
  projectileKey: string;
  onLaunch?: () => void;
}

export class LauncherSystem {
  readonly scene: Phaser.Scene;
  readonly slingX: number;
  readonly slingY: number;
  readonly projectileKey: string;
  readonly onLaunch?: () => void;

  sling!: Phaser.GameObjects.Image;
  projectile: Phaser.Types.Physics.Matter.Image | null = null;
  slingshotElastic: Phaser.GameObjects.Image | null = null;
  trajectoryDots: Phaser.GameObjects.Image[] = [];

  private dragging = false;
  private maxPower = 30;
  private minPower = 1;
  private power = 0;
  private angle = 0;
  private restPos: { x: number; y: number } = { x: 0, y: 0 };

  constructor(scene: Phaser.Scene, options: LauncherOptions) {
    this.scene = scene;
    this.slingX = options.slingX;
    this.slingY = options.slingY;
    this.projectileKey = options.projectileKey;
    this.onLaunch = options.onLaunch ?? undefined;
    this.createSling();
  }

  private createSling() {
    this.sling = this.scene.add.image(this.slingX, this.slingY, 'slingshot').setDepth(5);
    this.sling.setScale(1);
    this.spawnProjectile();
  }

  private spawnProjectile() {
    this.projectile = this.scene.matter.add.image(this.slingX + 18, this.slingY - 2, this.projectileKey) as Phaser.Types.Physics.Matter.Image;
    if (!this.projectile || !this.projectile.body) { return; }
    const body = this.projectile.body;
    body.restitution = 0.4;
    body.friction = 0.005;
    body.frictionAir = 0.001;
    body.label = 'projectile';
    this.projectile.setScale(0.68);
    this.projectile.setDepth(10);
    this.projectile.setFixedRotation(false);
    (Phaser.Physics.Matter as any).Matter.Body.setInertia(body, Infinity);
    this.restPos = { x: this.slingX + 18, y: this.slingY - 2 };
    this.projectile.setData('isProjectile', true);
    this.projectile.setData('launched', false);

    if (this.scene.input) {
      this.scene.input.on('pointerdown', this.onPointerDown, this);
      this.scene.input.on('pointermove', this.onPointerMove, this);
      this.scene.input.on('pointerup', this.onPointerUp, this);
    }
  }

   private onPointerDown(p: Phaser.Input.Pointer) {
    if (!this.projectile || this.dragging || !this.canDrag()) { return; }
    const cam = this.scene.cameras.main;
    const x = p.x + cam.scrollX;
    const y = p.y + cam.scrollY;
    const dx = this.projectile.x - x;
    const dy = this.projectile.y - y;
    const dist = Math.hypot(dx, dy);
    if (dist > 8 && dist < 220) {
      this.dragging = true;
      this.projectile.body.isSleeping = false;
      this.power = Phaser.Math.Clamp(dist * 0.06, 0, this.maxPower);
      this.angle = Phaser.Math.RadToDeg(Math.atan2(dy, dx));
      this.showTrajectory();
      this.updateElastic();
      if (this.scene.cache.audio.exists('sfx_launch')) {
        this.scene.sound.play('sfx_launch', { volume: 0.25 });
      }
    }
  }

  private onPointerMove(p: Phaser.Input.Pointer) {
    if (!this.dragging || !this.projectile) { return; }
    const cam = this.scene.cameras.main;
    const x = p.x + cam.scrollX;
    const y = p.y + cam.scrollY;
    const dx = this.slingX - x;
    const dy = this.slingY - y;
    this.power = Phaser.Math.Clamp(Math.hypot(dx, dy) * 0.06, 0, this.maxPower);
    this.angle = Phaser.Math.RadToDeg(Math.atan2(dy, dx));
    this.updateElastic();
    this.updateTrajectory();
  }

   private onPointerUp() {
    if (!this.dragging || !this.projectile) { return; }
    this.dragging = false;
    const clamped = Phaser.Math.Clamp(this.power, this.minPower, this.maxPower);
    const radAngle = Phaser.Math.DegToRad(this.angle);
    const vx = Math.cos(radAngle) * clamped * 8;
    const vy = Math.sin(radAngle) * clamped * 8;
    const body = this.projectile.body;
    if (body) { body.isSleeping = false; }
    this.projectile.setVelocity(vx, vy);
    this.projectile.setAngularVelocity((Math.random() - 0.5) * 0.015);
    this.projectile.setData('launched', true);

    if (this.slingshotElastic) { this.slingshotElastic.destroy(); this.slingshotElastic = null; }
    this.clearTrajectory();

    if (this.scene.cache.audio.exists('sfx_release')) {
      this.scene.sound.play('sfx_release', { volume: 0.3 });
    }
    this.onLaunch?.();
  }

  private updateElastic() {
    if (!this.slingshotElastic) {
      this.slingshotElastic = this.scene.add.image(this.slingX, this.slingY, 'wood_plank_med').setDepth(6).setTint(0x8b4513);
    }
    const cam = this.scene.cameras.main;
    const sx = this.slingX - cam.scrollX;
    const sy = this.slingY - cam.scrollY;
    const px = this.projectile!.x - cam.scrollX;
    const py = this.projectile!.y - cam.scrollY;
    const dx = px - sx;
    const dy = py - sy;
    const dist = Math.hypot(dx, dy);
    const angle = Math.atan2(dy, dx);
    this.slingshotElastic.setRotation(angle);
    this.slingshotElastic.setDisplaySize(dist, 12);
    this.slingshotElastic.setOrigin(0, 0.5);
    this.slingshotElastic.setPosition(sx, sy);
    this.slingshotElastic.setAlpha(0.5);
  }

  private showTrajectory() {
    if (this.trajectoryDots.length === 0) {
      this.trajectoryDots = Array.from({ length: 14 }, () =>
        this.scene.add.image(0, 0, 'trajectory_dot').setScale(0.28).setDepth(6).setAlpha(0.45),
      );
    } else {
      this.trajectoryDots.forEach((d) => d.setVisible(true));
    }
  }

  private updateTrajectory() {
    const clamped = Phaser.Math.Clamp(this.power, this.minPower, this.maxPower);
    const radAngle = Phaser.Math.DegToRad(this.angle);
    const vx = Math.cos(radAngle) * clamped * 1.6;
    const vy = Math.sin(radAngle) * clamped * 1.6;
    const cam = this.scene.cameras.main;
    let x = this.slingX - cam.scrollX;
    let y = this.slingY - cam.scrollY;
    for (let i = 0; i < this.trajectoryDots.length; i++) {
      const dot = this.trajectoryDots[i];
      const t = (i + 1) * 0.12;
      const tx = x + vx * t;
      const ty = y + vy * t + 0.5 * 100 * t * t;
      dot.setPosition(tx, ty);
    }
  }

  private clearTrajectory() {
    this.trajectoryDots.forEach((d) => d.destroy());
    this.trajectoryDots = [];
  }

  canDrag(): boolean {
    if (!this.projectile || this.dragging) { return false; }
    const dx = this.projectile.x - this.restPos.x;
    const dy = this.projectile.y - this.restPos.y;
    return Math.hypot(dx, dy) < 30;
  }

  isReady(): boolean {
    return this.canDrag();
  }

  getProjectile(): Phaser.Types.Physics.Matter.Image | null {
    return this.projectile;
  }

  isProjectileNearRest(): boolean {
    if (!this.projectile) { return true; }
    const launched = this.projectile.getData('launched');
    if (!launched) { return true; } /* not launched yet = at rest at sling */
    const dx = this.projectile.x - this.restPos.x;
    const dy = this.projectile.y - this.restPos.y;
    return Math.hypot(dx, dy) < 30 && (this.projectile.body?.speed || 0) < 0.5;
  }

  isProjectileStopped(): boolean {
    if (!this.projectile || !this.projectile.body) { return false; }
    if (!this.projectile.getData('launched')) { return false; } /* not launched yet */
    return this.projectile.body.isSleeping || (this.projectile.body.speed || 0) < 0.3;
  }

   resetProjectile() {
    if (this.projectile) {
      const body = this.projectile.body;
      if (body) { body.isSleeping = false; }
      this.projectile.setVelocity(0, 0);
      this.projectile.setAngularVelocity(0);
      this.projectile.setPosition(this.restPos.x, this.restPos.y);
      this.projectile.setData('launched', false);
    } else {
      this.spawnProjectile();
    }
  }

   launchProjectile(vx: number, vy: number) {
    if (this.projectile) {
    const body = this.projectile.body;
    if (body) { body.isSleeping = false; }
    this.projectile.setVelocity(vx, vy);
    this.projectile.setAngularVelocity((Math.random() - 0.5) * 0.02);
    this.projectile.setData('launched', true);
      if (this.slingshotElastic) { this.slingshotElastic.destroy(); this.slingshotElastic = null; }
      this.clearTrajectory();
      if (this.scene.cache.audio.exists('sfx_release')) {
        this.scene.sound.play('sfx_release', { volume: 0.3 });
      }
    }
  }

   update(_time: number, _delta: number) {
    if (this.projectile && this.projectile.body && !this.dragging) {
      if (!this.projectile.getData('launched')) {
        const body = this.projectile.body as any;
        body.force.x = 0;
        body.force.y = 0;
        body.torque = 0;
        body.velocity.x = 0;
        body.velocity.y = 0;
        body.isSleeping = false;
        this.projectile.setPosition(this.restPos.x, this.restPos.y);
      }
    }
  }

  destroy() {
    if (this.slingshotElastic) { this.slingshotElastic.destroy(); }
    this.clearTrajectory();
    if (this.projectile) { this.projectile.destroy(); this.projectile = null; }
    this.scene.input?.off('pointerdown', this.onPointerDown, this);
    this.scene.input?.off('pointermove', this.onPointerMove, this);
    this.scene.input?.off('pointerup', this.onPointerUp, this);
  }
}
