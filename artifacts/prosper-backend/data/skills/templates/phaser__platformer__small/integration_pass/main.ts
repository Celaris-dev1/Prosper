import Phaser from 'phaser';
import { GAME_WIDTH, GAME_HEIGHT, PHYSICS } from '../core_config/systems/core/config';
import { PreloaderScene } from '../asset_system/systems/assets/preloader_scene';
import { MainMenuScene } from './scenes/main_menu_scene';
import { OptionsAudioScene } from './scenes/options_audio_scene';
import { GameScene } from './scenes/game_scene';
import { GameOverScene } from './scenes/game_over_scene';

// Entry point. The first scene in the list (preloader) boots, loads every
// asset and starts the main menu.
const config: Phaser.Types.Core.GameConfig = {
  type: Phaser.AUTO,
  parent: 'game',
  width: GAME_WIDTH,
  height: GAME_HEIGHT,
  backgroundColor: '#8fd3ff',
  pixelArt: false,
  physics: {
    default: 'arcade',
    arcade: { gravity: { x: 0, y: PHYSICS.GRAVITY }, debug: false },
  },
  scale: {
    mode: Phaser.Scale.FIT,
    autoCenter: Phaser.Scale.CENTER_BOTH,
  },
  scene: [PreloaderScene, MainMenuScene, OptionsAudioScene, GameScene, GameOverScene],
};

const game = new Phaser.Game(config);
// Exposed for the play gate / automated tests.
(window as unknown as { game: Phaser.Game }).game = game;
export default game;
