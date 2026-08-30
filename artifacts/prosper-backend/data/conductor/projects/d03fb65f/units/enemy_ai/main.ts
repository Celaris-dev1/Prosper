import Phaser from 'phaser';
import { EnemyAI } from './enemy_ai/EnemyAI';

const config = {
    type: Phaser.CANVAS,
    width: 800,
    height: 600,
    scale: {
        mode: Phaser.Scale.FIT
    },
    scene: [GameScene]
};

class GameScene extends Phaser.Scene {
    constructor() {
        super('GameScene');
    }

    create() {
        const enemyAI = new EnemyAI(this);
        // TO DO: Implement enemy AI integration with the scene
        console.log('Game Scene Created');
    }
}

const game = new Phaser.Game(config);