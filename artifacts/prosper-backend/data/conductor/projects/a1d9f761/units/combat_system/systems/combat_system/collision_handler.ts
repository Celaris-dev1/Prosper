import Phaser from 'phaser';
import { Obstacle } from './obstacle_types';
import { INVULNERABILITY_DURATION, NEAR_MISS_DISTANCE } from './constants';

export interface CollisionResult {
  hit: boolean;
  nearMiss: boolean;
}

export function checkCollision(
  player: Phaser.GameObjects.Sprite,
  obstacle: Obstacle,
  playerInvulnerable: boolean
): CollisionResult {
  if (playerInvulnerable || !obstacle.active) {
    return { hit: false, nearMiss: false };
  }

  const playerBounds = player.getBounds();
  const obstacleBounds = obstacle.getHitbox();

  // Check for actual overlap
  if (Phaser.Geom.Intersects.RectangleToRectangle(playerBounds, obstacleBounds)) {
    return { hit: true, nearMiss: false };
  }

  // Check for near-miss: player is within NEAR_MISS_DISTANCE of obstacle bounds
  const expandedObstacle = new Phaser.Geom.Rectangle(
    obstacleBounds.x - NEAR_MISS_DISTANCE,
    obstacleBounds.y - NEAR_MISS_DISTANCE,
    obstacleBounds.width + NEAR_MISS_DISTANCE * 2,
    obstacleBounds.height + NEAR_MISS_DISTANCE * 2
  );
  if (Phaser.Geom.Intersects.RectangleToRectangle(playerBounds, expandedObstacle)) {
    return { hit: false, nearMiss: true };
  }

  return { hit: false, nearMiss: false };
}