import { describe, it, expect } from 'vitest';
import { gameConfig } from '../src/config';
import game from '../src/main';

describe('Integration Pass', () => {
  it('game config includes all required scenes', () => {
    const sceneKeys = gameConfig.scene?.map((s: any) => s.name) ?? [];
    expect(sceneKeys).toContain('BootScene');
    expect(sceneKeys).toContain('PreloadScene');
    expect(sceneKeys).toContain('GameScene');
    expect(sceneKeys).toContain('UIScene');
  });

  it('main entry point exports a Phaser.Game instance', () => {
    expect(game).toBeDefined();
    expect(game.constructor.name).toBe('Game');
  });
});