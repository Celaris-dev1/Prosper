import { HazardDefinition } from './hazards';

export interface PlayerState {
  x: number;
  y: number;
  width: number;
  height: number;
  invulnerable: boolean;
  lives: number;
}

export interface CollisionResult {
  collided: boolean;
  damage: number;
}

export function checkCollision(player: PlayerState, hazard: HazardDefinition): CollisionResult {
  if (player.invulnerable) {
    return { collided: false, damage: 0 };
  }
  const overlapX = player.x < hazard.x + hazard.width && player.x + player.width > hazard.x;
  const overlapY = player.y < hazard.y + hazard.height && player.y + player.height > hazard.y;
  if (overlapX && overlapY) {
    return { collided: true, damage: hazard.damage ?? 0 };
  }
  return { collided: false, damage: 0 };
}