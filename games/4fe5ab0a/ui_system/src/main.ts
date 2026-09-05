import Phaser from 'phaser';
import MenuScene from './scenes/MenuScene.ts';

const config = {
    type: Phaser.AUTO,
    width: 800,
    height: 600,
    scale: {
        mode: Phaser.Scale.FIT,
        autoCenter: Phaser.Scale.CENTER_BOTH
    },
    scene: [MenuScene],
    // Additional scenes will be added in later chunks
};

new Phaser.Game(config);