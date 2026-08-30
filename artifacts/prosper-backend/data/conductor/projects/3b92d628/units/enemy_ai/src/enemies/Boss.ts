import Phaser from 'phaser';
import { Enemy } from './Enemy';

export class Boss extends Enemy {
  phase: number;
  maxPhase: number;
  phaseThresholds: number[];

  constructor(scene: Phaser.Scene, x: number, y: number) {
    super(scene, x, y, 64, 64, 0xff0000);
    this.phase = 1;
    this.maxPhase = 3;
    this.phaseThresholds = [0.7, 0.3];
    this.health = 300;
    this.maxHealth = 300;
    this.speed = 30;
    this.aggroRadius = 200;
  }

  update(time: number, delta: number, player: Phaser.GameObjects.Rectangle) {
    super.update(time, delta, player);
    const healthPercent = this.health / this.maxHealth;
    if (this.phase === 1 && healthPercent <= this.phaseThresholds[0]) {
      this.phase = 2;
      this.speed = 50;
      this.attackCooldown = 500;
      console.log('Boss phase 2');
    } else if (this.phase === 2 && healthPercent <= this.phaseThresholds[1]) {
      this.phase = 3;
      this.speed = 70;
      this.attackCooldown = 250;
      console.log('Boss phase 3');
    }
  }
}