import Phaser from 'phaser';
import Enemy from '../enemies/Enemy';

export default class GameScene extends Phaser.Scene {
    constructor() {
        super('GameScene');
    }

    create() {
        // Example enemy spawn (will be integrated with Enemy AI logic)
        const enemy = new Enemy(this, 100, 100);
        this.add.existing(enemy);
    }
}