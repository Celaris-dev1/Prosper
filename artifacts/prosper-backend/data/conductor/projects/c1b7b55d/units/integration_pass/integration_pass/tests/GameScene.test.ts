import { GameScene } from './index';
import { jestPhaser } from 'jest-phaser';

describe('GameScene', () => {
  beforeEach(() => {
    jestPhaser.init();
  });

  afterEach(() => {
    jestPhaser.clear();
  });

  it('should initialize player and level', () => {
    const scene = new GameScene();
    scene.preload();
    scene.create();
    expect(scene.player).toBeDefined();
    expect(scene.level).toBeDefined();
  });

  // TO DO: Add more tests for update logic and enemy spawning
});