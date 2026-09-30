import { UIScene } from './scenes/UIScene';

declare const Phaser: any;

const config: any = {
    type: Phaser.AUTO,
    width: 800,
    height: 600,
    scene: [UIScene]
};

new Phaser.Game(config);