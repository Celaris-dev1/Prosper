import Phaser from 'phaser';
import { GameScene } from './scenes/GameScene';
import { UIScene } from './scenes/UIScene';
import { assetManifest } from './assets/assetManifest';
import { gameConfig } from './config';

const config: Phaser.Types.Core.GameConfig = {
  type: Phaser.AUTO,
  width: gameConfig.width,
  height: gameConfig.height,
  physics: {
    default: 'arcade',
    arcade: {
      gravity: { y: 0 },
      debug: gameConfig.debug
    }
  },
  scene: [GameScene, UIScene],
  callbacks: {
    preBoot: (game) => {
      // Attach asset manifest to game registry for scenes to use
      game.registry.set('assetManifest', assetManifest);
    }
  }
};

new Phaser.Game(config);