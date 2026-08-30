import { GameScene } from './main';

describe('GameScene', () => {
  it('should create the player and level', () => {
    const scene = new GameScene();
    // Mock Phaser scene context for testing (simplified for demo)
    const mockScene = {
      load: { image: jest.fn() },
      add: { text: jest.fn(() => ({ setOrigin: jest.fn() })) }
    };
    scene.preload.call(mockScene);
    scene.create.call(mockScene);
    expect(mockScene.load.image).toHaveBeenCalledTimes(1);
    expect(mockScene.add.text).toHaveBeenCalledTimes(1);
  });
});