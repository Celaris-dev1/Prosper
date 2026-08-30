import { GameScene } from './GameScene';
import { PlayerController } from '../player_controller/PlayerController';
import { LevelSystem } from '../level_system/LevelSystem';
import { EnemyAI } from '../enemy_ai/EnemyAI';
import Phaser from 'phaser';

jest.mock('../player_controller/PlayerController');
jest.mock('../level_system/LevelSystem');
jest.mock('../enemy_ai/EnemyAI');

describe('GameScene', () => {
  let scene: GameScene;
  let game: Phaser.Game;

  beforeEach(() => {
    game = new Phaser.Game({
      type: Phaser.AUTO,
      scene: [GameScene]
    });
    scene = game.scene.get('GameScene') as GameScene;
  });

  afterEach(() => {
    game.destroy();
  });

  it('initializes with player, level, and enemy AI', () => {
    expect(scene.playerController).toBeInstanceOf(PlayerController);
    expect(scene.levelSystem).toBeInstanceOf(LevelSystem);
    expect(scene.enemyAI).toBeInstanceOf(EnemyAI);
  });

  it('calls update on player and enemy AI', () => {
    const delta = 1000 / 60; // Simulate 60 FPS
    scene.update(0, delta);
    expect(scene.playerController.update).toHaveBeenCalledTimes(1);
    expect(scene.enemyAI.update).toHaveBeenCalledTimes(1);
  });
});