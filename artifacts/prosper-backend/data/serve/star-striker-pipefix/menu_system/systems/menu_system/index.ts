import { MainMenuScene } from './menu_scene';
import { PhaserConfig } from './transitions';

const config: Phaser.Types.Core.GameConfig = {
  ...PhaserConfig,
  scene: [MainMenuScene]
};

window.onload = () => {
  new Phaser.Game(config);
};