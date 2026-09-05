import Phaser from 'phaser';
import { InputHandler } from './input_handler';
import { StateMachine, PlayerState } from './state_machine';

export class Player extends Phaser.Physics.Arcade.Sprite {
  public speed: number = 200;
  public jumpVelocity: number = 400;
  public maxFallSpeed: number = 600;
  public coyoteTime: number = 100; // ms
  public jumpBufferTime: number = 150; // ms
  private inputHandler: InputHandler;
  private stateMachine: StateMachine;
  private lastGroundedTime: number = 0;
  private isDead: boolean = false;

  constructor(scene: Phaser.Scene, x: number, y: number, texture: string) {
    super(scene, x, y, texture);
    scene.add.existing(this);
    scene.physics.add.existing(this);
    this.setCollideWorldBounds(true);
    this.setGravityY(800);
    this.setMaxVelocity(this.speed, this.maxFallSpeed);
    this.inputHandler = new InputHandler(scene, this.jumpBufferTime);
    this.stateMachine = new StateMachine();
    this.createAnimations(scene);
  }

  private createAnimations(scene: Phaser.Scene) {
    // Assume spritesheet frames: 0-3 idle, 4-7 run, 8 jump, 9 fall, 10 dead
    if (!scene.anims.exists('idle')) {
      scene.anims.create({
        key: 'idle',
        frames: scene.anims.generateFrameNumbers('player', { start: 0, end: 3 }),
        frameRate: 10,
        repeat: -1
      });
    }
    if (!scene.anims.exists('run')) {
      scene.anims.create({
        key: 'run',
        frames: scene.anims.generateFrameNumbers('player', { start: 4, end: 7 }),
        frameRate: 10,
        repeat: -1
      });
    }
    if (!scene.anims.exists('jump')) {
      scene.anims.create({
        key: 'jump',
        frames: scene.anims.generateFrameNumbers('player', { start: 8, end: 8 }),
        frameRate: 10,
        repeat: 0
      });
    }
    if (!scene.anims.exists('fall')) {
      scene.anims.create({
        key: 'fall',
        frames: scene.anims.generateFrameNumbers('player', { start: 9, end: 9 }),
        frameRate: 10,
        repeat: 0
      });
    }
    if (!scene.anims.exists('dead')) {
      scene.anims.create({
        key: 'dead',
        frames: scene.anims.generateFrameNumbers('player', { start: 10, end: 10 }),
        frameRate: 10,
        repeat: 0
      });
    }
  }

  update() {
    if (this.isDead) return;
    // Track grounded time for coyote time
    if (this.body.blocked.down) {
      this.lastGroundedTime = this.scene.time.now;
    }
    // Update state machine
    this.stateMachine.update(this, this.inputHandler);
    // Clamp velocity to prevent exploits
    this.body.velocity.x = Phaser.Math.Clamp(this.body.velocity.x, -this.speed, this.speed);
    this.body.velocity.y = Phaser.Math.Clamp(this.body.velocity.y, -this.jumpVelocity, this.maxFallSpeed);
  }

  canCoyoteJump(): boolean {
    return (this.scene.time.now - this.lastGroundedTime) <= this.coyoteTime;
  }

  die() {
    this.isDead = true;
    this.stateMachine.setState('dead', this, this.inputHandler);
  }

  revive() {
    this.isDead = false;
    this.stateMachine.setState('idle', this, this.inputHandler);
  }

  getState(): PlayerState {
    return this.stateMachine.getCurrentState();
  }

  destroy() {
    this.inputHandler.destroy();
    super.destroy();
  }
}