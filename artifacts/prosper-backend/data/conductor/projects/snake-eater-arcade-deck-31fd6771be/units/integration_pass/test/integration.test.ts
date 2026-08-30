import { GameConfig } from '../src/config';
import { GameScene } from 'core_gameplay';
import { UIScene } from 'ui_system';
import { LevelScene } from 'levels_progression';
import { PowerUpScene } from 'powerups';
import { ObstacleScene } from 'obstacles';
import { ScoreboardScene } from 'scoreboard';
import { AudioScene } from 'audio_sfx';
import { SettingsScene } from 'settings_menu';
import { PauseScene } from 'pause';

describe('Integration Pass', () => {
  it('should have a valid Phaser game config', () => {
    expect(GameConfig).toBeDefined();
    expect(GameConfig.type).toBeDefined();
    expect(GameConfig.width).toBeGreaterThan(0);
    expect(GameConfig.height).toBeGreaterThan(0);
  });

  it('should register all required scenes', () => {
    const scenes = [
      GameScene,
      UIScene,
      LevelScene,
      PowerUpScene,
      ObstacleScene,
      ScoreboardScene,
      AudioScene,
      SettingsScene,
      PauseScene
    ];
    scenes.forEach(scene => {
      expect(scene).toBeDefined();
      expect(typeof scene).toBe('function');
    });
  });

  it('should read environment variables for API endpoints', () => {
    process.env.API_ENDPOINT = 'https://example.com/api';
    process.env.LEADERBOARD_ENDPOINT = 'https://example.com/leaderboard';
    process.env.ANALYTICS_ENABLED = 'true';
    // Re-import config to pick up env changes (simulate runtime)
    const config = require('../src/config').GameConfig;
    expect(config.apiEndpoint).toBe('https://example.com/api');
    expect(config.leaderboardEndpoint).toBe('https://example.com/leaderboard');
    expect(config.analyticsEnabled).toBe(true);
  });
});