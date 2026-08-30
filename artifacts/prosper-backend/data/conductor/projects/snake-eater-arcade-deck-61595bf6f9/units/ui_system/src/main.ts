import Phaser from 'phaser';
import MenuScene from './scenes/MenuScene';
import UIScene from './scenes/UI';
import OptionsAudioScene from './scenes/options_audio';
import PauseMenuScene from './scenes/pause_menu';
import SettingsScene from './scenes/settings';
import SettingsLeaderboardScene from './scenes/settings_leaderboard';
import ShopScene from './scenes/shop';

const config: Phaser.Types.Core.GameConfig = {
    type: Phaser.AUTO,
    width: 800,
    height: 600,
    scene: [MenuScene, UIScene, OptionsAudioScene, PauseMenuScene, SettingsScene, SettingsLeaderboardScene, ShopScene],
    // Additional configuration can be added here
};

new Phaser.Game(config);