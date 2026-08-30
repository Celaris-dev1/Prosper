import { Phaser } from 'phaser';

interface CollisionEntity {
  x: number;
  y: number;
  width: number;
  height: number;
}

export function detectCollision(entity1: CollisionEntity, entity2: CollisionEntity, tolerance = 0): boolean {
  const minX = Math.max(entity1.x - entity1.width / 2, entity2.x - entity2.width / 2);
  const maxX = Math.min(entity1.x + entity1.width / 2, entity2.x + entity2.width / 2);
  const minY = Math.max(entity1.y - entity1.height / 2, entity2.y - entity2.height / 2);
  const maxY = Math.min(entity1.y + entity1.height / 2, entity2.y + entity2.height / 2);

  return (maxX - minX > -tolerance && maxY - minY > -tolerance);
}