import Phaser from 'phaser';

export interface CarControllerOptions {
  scene: Phaser.Scene;
  x: number;
  y: number;
  texture?: string;
  maxSpeed?: number;
  acceleration?: number;
  braking?: number;
  steering?: number;
  grip?: number;
  offRoadMultiplier?: number;
  isPlayer?: boolean;
}

export class CarController {
  readonly scene: Phaser.Scene;
  readonly sprite: Phaser.Physics.Arcade.Image;
  readonly body: Phaser.Physics.Arcade.Body;
  readonly isPlayer: boolean;
  readonly maxSpeed: number;
  readonly cursors: Phaser.Types.Input.Keyboard.CursorKeys;
  readonly keys: Record<'UP' | 'DOWN' | 'LEFT' | 'RIGHT' | 'W' | 'A' | 'S' | 'D', Phaser.Input.Keyboard.Key>;

  private readonly textureKey: string;
  private readonly acceleration: number;
  private readonly braking: number;
  private readonly steering: number;
  private readonly grip: number;
  private readonly offRoadMultiplier: number;
  private readonly driftParticles: Phaser.GameObjects.ParticleEmitterManager | null = null;
  private driftEmitters: Phaser.GameObjects.Particles.ParticleEmitter[] = [];
  private driftActive = false;
  private driftStartTime = 0;
  private lapComplete = false;
  private speedBoostUntil = 0;
  private destroyed = false;

  constructor(options: CarControllerOptions) {
    const { scene, x, y, texture = 'car_red_1', maxSpeed = 220, acceleration = 180, braking = 220, steering = 160, grip = 0.96, offRoadMultiplier = 0.55, isPlayer = false } = options;
    this.scene = scene;
    this.textureKey = texture;
    this.maxSpeed = maxSpeed;
    this.acceleration = acceleration;
    this.braking = braking;
    this.steering = steering;
    this.grip = grip;
    this.offRoadMultiplier = offRoadMultiplier;
    this.isPlayer = isPlayer;

    if (!scene.textures.exists(texture)) {
      throw new Error(`Texture "${texture}" is not loaded.`);
    }

    this.sprite = scene.physics.add.image(x, y, texture);
    this.sprite.setDepth(5);
    this.sprite.setOrigin(0.5, 0.5);
    this.body = this.sprite.body as Phaser.Physics.Arcade.Body;
    this.body.setCircle(Math.max(this.sprite.width, this.sprite.height) * 0.42, 0, 0);
    this.body.setCollideWorldBounds(false);
    this.body.setDrag(1 - grip, 1 - grip);

    this.cursors = (scene.input.keyboard as any).createCursorKeys();
    this.keys = (scene.input.keyboard as any).addKeys('W,A,S,D,UP,DOWN,LEFT,RIGHT') as any;

    if (scene.textures.exists('dust_particle')) {
      try {
        const mgr = scene.add.particles('dust_particle');
        if (mgr) {
          this.driftParticles = mgr;
          for (let i = 0; i < 2; i++) {
            const em = mgr.createEmitter({
              x: 0, y: 0,
              speed: { min: 20, max: 80 },
              angle: { min: 0, max: 360 },
              scale: { start: 0.5, end: 0 },
              alpha: { start: 0.6, end: 0 },
              lifespan: 200,
              blendMode: 'ADD',
              on: false,
            });
            this.driftEmitters.push(em);
          }
        }
      } catch (e) { /* particles optional */ }
    }

    scene.events.once(Phaser.Scenes.Events.SHUTDOWN, this.destroy, this);
    scene.events.once(Phaser.Scenes.Events.DESTROY, this.destroy, this);
  }

  update(dt: number): void {
    if (this.destroyed || !this.sprite.active) return;
    const elapsed = Math.min(dt, 33);
    const input = this.isPlayer ? this.readInput() : { forward: false, reverse: false, left: false, right: false };

    const onRoad = this.getRoadFactor() >= 0.5;
    const speedMultiplier = onRoad ? 1 : this.offRoadMultiplier;
    const currentSpeed = new Phaser.Math.Vector2(this.body.velocity.x, this.body.velocity.y).length();
    const maxVel = this.maxSpeed * speedMultiplier;
    const angle = this.sprite.rotation - Math.PI / 2;

    if (input.forward) {
      const ax = Math.cos(angle) * this.acceleration * (elapsed / 16.67) * speedMultiplier;
      const ay = Math.sin(angle) * this.acceleration * (elapsed / 16.67) * speedMultiplier;
      this.body.velocity.x = Phaser.Math.Clamp(this.body.velocity.x + ax, -maxVel, maxVel);
      this.body.velocity.y = Phaser.Math.Clamp(this.body.velocity.y + ay, -maxVel, maxVel);
    } else if (input.reverse) {
      const ax = Math.cos(angle) * (-this.acceleration * 0.6) * (elapsed / 16.67);
      const ay = Math.sin(angle) * (-this.acceleration * 0.6) * (elapsed / 16.67);
      this.body.velocity.x = Phaser.Math.Linear(this.body.velocity.x, 0, Math.min(1, this.braking * elapsed / 1667));
      this.body.velocity.y = Phaser.Math.Linear(this.body.velocity.y, 0, Math.min(1, this.braking * elapsed / 1667));
      this.body.velocity.x += ax;
      this.body.velocity.y += ay;
    } else {
      this.body.velocity.x = Phaser.Math.Linear(this.body.velocity.x, 0, Math.min(1, this.braking * elapsed / 1667));
      this.body.velocity.y = Phaser.Math.Linear(this.body.velocity.y, 0, Math.min(1, this.braking * elapsed / 1667));
    }

    this.body.setMaxVelocity(maxVel, maxVel);

    const steerInput = input.left ? -1 : input.right ? 1 : 0;
    if (steerInput !== 0 && currentSpeed > 40) {
      const steerFactor = this.steering * (currentSpeed / this.maxSpeed) * (elapsed / 16.67) * 0.03;
      this.sprite.rotation += steerInput * steerFactor;
      const drift = Math.abs(steerInput) * (currentSpeed / this.maxSpeed) * 0.6;
      this.setDrift(drift > 0.3);
    } else {
      this.body.angularVelocity = 0;
    }

    if (!input.forward && !input.reverse && currentSpeed < 10) {
      if (currentSpeed > 0.01) {
        this.sprite.rotation = new Phaser.Math.Vector2(this.body.velocity.x, this.body.velocity.y).angle() + Math.PI / 2;
      }
    }

    if (this.driftParticles && this.driftEmitters.length) {
      const emitting = this.driftActive && currentSpeed > 60;
      this.driftEmitters.forEach(em => {
        em.setOn(emitting);
        if (emitting) {
          em.setPosition(this.sprite.x, this.sprite.y);
        }
      });
    }

    if (this.scene.time.now < this.speedBoostUntil) {
      this.sprite.setTint(0xffff00);
    } else {
      this.sprite.clearTint();
    }
  }

  private readInput(): { forward: boolean; reverse: boolean; left: boolean; right: boolean } {
    const w = this.cursors.up?.isDown || this.keys.W?.isDown || this.keys.UP?.isDown;
    const a = this.cursors.left?.isDown || this.keys.A.isDown || this.keys.LEFT.isDown;
    const s = this.cursors.down?.isDown || this.keys.S.isDown || this.keys.DOWN.isDown;
    const d = this.cursors.right?.isDown || this.keys.D.isDown || this.keys.RIGHT.isDown;
    return { forward: !!w, reverse: !!s, left: !!a, right: !!d };
  }

  private getRoadFactor(): number {
    const cb = (this as any)._roadFactorCallback as (() => number) | undefined;
    return cb ? cb() : 1;
  }

  private setDrift(active: boolean): void {
    if (active && !this.driftActive) {
      this.driftActive = true;
      this.driftStartTime = this.scene.time.now;
    } else if (!active) {
      this.driftActive = false;
    }
  }

  boostSpeed(durationMs: number): void {
    this.speedBoostUntil = this.scene.time.now + durationMs;
  }

  setRoadFactorCallback(cb: () => number): void {
    // Allow track system to override road factor per-frame
    (this as any)._roadFactorCallback = cb;
  }

  getSpeed(): number {
    return new Phaser.Math.Vector2(this.body.velocity.x, this.body.velocity.y).length();
  }

  destroy(): void {
    if (this.destroyed) return;
    this.destroyed = true;
    this.driftEmitters.forEach(em => em.stop());
    if (this.driftParticles) this.driftParticles.destroy();
    this.sprite.destroy();
  }

  get isDrifting(): boolean {
    return this.driftActive;
  }
  get driftStartTimeMs(): number {
    return this.driftStartTime;
  }
}
