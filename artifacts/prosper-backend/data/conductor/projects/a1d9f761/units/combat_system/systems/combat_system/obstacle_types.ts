import Phaser from 'phaser';
import { ObstacleType, OBSTACLE_CONFIG } from './constants';

export class Obstacle {
  readonly type: ObstacleType;
  readonly x: number;
  readonly y: number;
  readonly width: number;
  readonly height: number;
  readonly damage: number;
  readonly isFatal: boolean;
  active: boolean;

  constructor(type: ObstacleType, x: number, y: number) {
    this.type = type;
    this.x = x;
    this.y = y;
    const config = OBSTACLE_CONFIG[type];
    this.width = config.width;
    this.height = config.height;
    this.damage = config.damage;
    this.isFatal = config.isFatal;
    this.active = true;
  }

  getHitbox(): Phaser.Geom.Rectangle {
    return new Phaser.Geom.Rectangle(this.x, this.y, this.width, this.height);
  }
}