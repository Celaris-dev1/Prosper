import Phaser from 'phaser';
import {
  COIN_RADIUS,
  COIN_COLOR,
  COIN_SPAWN_CHANCE,
  COIN_AIR_SPAWN_CHANCE,
  MAX_COINS_PER_PLATFORM,
  MAX_COINS_PER_AIR,
} from './constants';

export interface PlatformData {
  x: number;
  y: number;
  width: number;
  height: number;
}

export interface GapData {
  x: number;
  width: number;
}

export interface ObstacleData {
  x: number;
  y: number;
  width: number;
  height: number;
}

export class CoinSpawner {
  private scene: Phaser.Scene;
  private coins: Phaser.Physics.Arcade.Group;

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
    this.coins = scene.physics.add.group({
      allowGravity: false,
      immovable: true,
    });
  }

  spawnCoins(
    platforms: PlatformData[],
    gaps: GapData[],
    obstacles: ObstacleData[]
  ): Phaser.Physics.Arcade.Group {
    // Clear existing coins
    this.coins.clear(true, true);

    // Spawn coins on platforms
    for (const platform of platforms) {
      if (Math.random() < COIN_SPAWN_CHANCE) {
        const numCoins = Phaser.Math.Between(1, MAX_COINS_PER_PLATFORM);
        for (let i = 0; i < numCoins; i++) {
          const x = platform.x + Phaser.Math.Between(0, platform.width);
          const y = platform.y - COIN_RADIUS - 2; // above platform
          this.trySpawnCoin(x, y, obstacles);
        }
      }
    }

    // Spawn coins in air above gaps
    for (const gap of gaps) {
      if (Math.random() < COIN_AIR_SPAWN_CHANCE) {
        const numCoins = Phaser.Math.Between(1, MAX_COINS_PER_AIR);
        for (let i = 0; i < numCoins; i++) {
          const x = gap.x + Phaser.Math.Between(0, gap.width);
          const y = this.scene.scale.height * 0.3; // some height above ground
          this.trySpawnCoin(x, y, obstacles);
        }
      }
    }

    return this.coins;
  }

  private trySpawnCoin(x: number, y: number, obstacles: ObstacleData[]): void {
    // Check if coin would overlap with any obstacle
    for (const obstacle of obstacles) {
      if (this.isOverlapping(x, y, COIN_RADIUS, obstacle)) {
        return; // skip
      }
    }
    this.spawnCoin(x, y);
  }

  private spawnCoin(x: number, y: number): void {
    const coin = this.coins.create(x, y, 'coin') as Phaser.Physics.Arcade.Image;
    coin.setCircle(COIN_RADIUS);
    coin.setScale(0.5); // adjust size
    coin.setDepth(10);
    coin.body.setAllowGravity(false);
    coin.body.setImmovable(true);
  }

  private isOverlapping(x: number, y: number, radius: number, obstacle: ObstacleData): boolean {
    // Simple AABB vs circle collision
    const closestX = Phaser.Math.Clamp(x, obstacle.x, obstacle.x + obstacle.width);
    const closestY = Phaser.Math.Clamp(y, obstacle.y, obstacle.y + obstacle.height);
    const dx = x - closestX;
    const dy = y - closestY;
    return (dx * dx + dy * dy) < (radius * radius);
  }
}