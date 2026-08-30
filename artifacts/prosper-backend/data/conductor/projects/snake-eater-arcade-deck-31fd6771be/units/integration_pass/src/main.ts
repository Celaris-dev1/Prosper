import Phaser from 'phaser';
import { GameConfig } from './config';
import { GameScene } from 'core_gameplay';
import { UIScene } from 'ui_system';
import { LevelScene } from 'levels_progression';
import { PowerUpScene } from 'powerups';
import { ObstacleScene } from 'obstacles';
import { ScoreboardScene } from 'scoreboard';
import { AudioScene } from 'audio_sfx';
import { SettingsScene } from 'settings_menu';
import { PauseScene } from 'pause';

const config: Phaser.Types.Core.GameConfig = {
  ...GameConfig,
  scene: [
    GameScene,
    UIScene,
    LevelScene,
    PowerUpScene,
    ObstacleScene,
    ScoreboardScene,
    AudioScene,
    SettingsScene,
    PauseScene
  ]
};

// Initialize the game when the DOM is ready
window.addEventListener('load', () => {
  new Phaser.Game(config);
});