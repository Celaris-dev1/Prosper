import Phaser from 'phaser';

export interface GameOverData {
  distance: number;
  coins: number;
}

export function triggerGameOver(scene: Phaser.Scene, distance: number, coins: number): void {
  scene.events.emit('game-over', { distance, coins } as GameOverData);
}