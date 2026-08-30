import Phaser from 'phaser';
import { EnemyAI } from './enemy_ai/EnemyAI.js';

const config = {
    type: Phaser.CANVAS,
    width: 800,
    height: 600,
    scene: [GameScene],
    scale: {
        mode: Phaser.Scale.FIT
    }
};

const game = new Phaser.Game(config);

class GameScene extends Phaser.Scene {
    constructor() {
        super('GameScene');
    }

    create() {
        const enemyAI = new EnemyAI(this);
        // TO DO: Integrate enemyAI into the game scene logic
    }
}