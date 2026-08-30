import Phaser from 'phaser';

export default class GameScene extends Phaser.Scene {
    constructor() {
        super('GameScene');
    }

    preload() {
        // Load assets here
        this.load.image('coin', 'assets/coin.png'); // Example asset load
    }

    create() {
        // Initialize game objects and setup here
        this.add.image(400, 300, 'coin'); // Example usage
    }

    update(time, delta) {
        // Game logic updates here
    }
}