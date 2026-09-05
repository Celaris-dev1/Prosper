import Phaser from 'phaser';
import { BACKGROUND_INTERPOLATION_FACTOR, BACKGROUND_VELOCITY_OFFSET_FACTOR } from './constants';

export class ScrollController {
  private offsets: number[];

  constructor(layerCount: number) {
    this.offsets = new Array(layerCount).fill(0);
  }

  update(cameraScrollX: number, playerVelocityX: number, speeds: number[], delta: number): number[] {
    const alpha = 1 - Math.pow(1 - BACKGROUND_INTERPOLATION_FACTOR, delta / 16.666);
    this.offsets = this.offsets.map((current, i) => {
      const target = cameraScrollX * speeds[i] + playerVelocityX * BACKGROUND_VELOCITY_OFFSET_FACTOR;
      return Phaser.Math.Linear(current, target, alpha);
    });
    return this.offsets;
  }
}