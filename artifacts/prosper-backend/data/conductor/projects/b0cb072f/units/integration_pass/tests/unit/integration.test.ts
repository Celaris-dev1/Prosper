import { GameScene } from '../src/main';
import { Phaser } from 'phaser';

describe('Integration Tests', () => {
  it('Should initialize the game scene without errors', () => {
    const config = {
      type: Phaser.CANVAS,
      scene: [GameScene]
    };
    const game = new Phaser.Game(config);
    expect(game).toBeTruthy();
  });
});