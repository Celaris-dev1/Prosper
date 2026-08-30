import Phaser from 'phaser';
import { GameConfig } from './config';
import BootScene from './scenes/BootScene';
import GameScene from './scenes/GameScene';
import UIScene from './scenes/UIScene';
import MenuScene from './scenes/MenuScene';
import SettingsScene from './scenes/SettingsScene';
import PauseScene from './scenes/PauseScene';
import GameOverScene from './scenes/GameOverScene';
import LeaderboardScene from './scenes/LeaderboardScene';

const config: Phaser.Types.Core.GameConfig = {
  ...GameConfig,
  scene: [
    BootScene,
    MenuScene,
    SettingsScene,
    GameScene,
    UIScene,
    PauseScene,
    GameOverScene,
    LeaderboardScene
  ]
};

new Phaser.Game(config);