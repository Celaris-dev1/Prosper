import { describe, it, expect } from 'vitest';
import Phaser from 'phaser';
import { GameScene } from '../src/scenes/GameScene';

describe('GameScene', () => {
  it('should be a Phaser.Scene subclass', () => {
    expect(GameScene.prototype).toBeInstanceOf(Phaser.Scene);
  });

  it('should have preload, create, and update methods', () => {
    const scene = new GameScene();
    expect(typeof scene.preload).toBe('function');
    expect(typeof scene.create).toBe('function');
    expect(typeof scene.update).toBe('function');
  });

  it('should have a valid scene key', () => {
    const scene = new GameScene();
    expect(scene.scene.key).toBe('GameScene');
  });
});