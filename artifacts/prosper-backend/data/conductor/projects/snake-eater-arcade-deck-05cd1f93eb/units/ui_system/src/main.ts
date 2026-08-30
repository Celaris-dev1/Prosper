import Phaser from 'phaser';
import { MenuScene } from './scenes/MenuScene';
import { HUDScene } from './scenes/HUDScene';
import { OptionsAudioScene } from './scenes/OptionsAudioScene';
import { PauseMenuScene } from './scenes/PauseMenuScene';
import { SettingsLeaderboardScene } from './scenes/SettingsLeaderboardScene';
import { SettingsScene } from './scenes/SettingsScene';
import { ShopScene } from './scenes/ShopScene';

const config: Phaser.Types.Core.GameConfig = {
  type: Phaser.AUTO,
  width: 800,
  height: 600,
  parent: 'game-container',
  scene: [
    MenuScene,
    HUDScene,
    { key: 'options_audio', scene: OptionsAudioScene },
    { key: 'pause_menu', scene: PauseMenuScene },
    { key: 'settings', scene: SettingsScene },
    { key: 'settings_leaderboard', scene: SettingsLeaderboardScene },
    { key: 'shop', scene: ShopScene }
  ],
  scale: {
    mode: Phaser.Scale.FIT,
    autoCenter: Phaser.Scale.CENTER_BOTH
  }
};

new Phaser.Game(config);