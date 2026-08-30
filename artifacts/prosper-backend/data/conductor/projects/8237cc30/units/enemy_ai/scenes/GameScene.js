import Phaser from 'phaser';
import Enemy from '../enemies/Enemy.js';

export class Game extends Phaser.Scene {
    constructor() {
        super('Game');
    }

    preload() {
        // Load assets here
    }

    create() {
        const enemy = new Enemy(this, 100, 100);
        this.add.existing(enemy);
    }

    update(time, delta) {
        // Update logic
    }
}