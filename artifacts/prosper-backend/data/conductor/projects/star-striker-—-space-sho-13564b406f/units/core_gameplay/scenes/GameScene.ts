import Phaser from 'phaser';

export default class GameScene extends Phaser.Scene {
    constructor() {
        super('GameScene');
    }

    preload() {
        this.load.image('spaceship', 'assets/spaceship.png'); // Placeholder asset path
        this.load.image('enemy', 'assets/enemy.png'); // Placeholder asset path
        this.load.image('asteroid', 'assets/asteroid.png'); // Placeholder asset path
    }

    create() {
        // Initialize game objects and inputs here
        this.input.keyboard.createCursorKeys();
        this.input.keyboard.on('keydown_SPACE', () => {
            console.log('Fire!');
        });
    }

    update(time, delta) {
        // Game loop updates
    }
}