import Phaser from 'phaser';

class Preload extends Phaser.Scene {
    constructor() {
        super('Preload');
    }

    preload() {
        this.load.image('background', 'assets/background.png');
        this.load.image('player', 'assets/player.png');
        this.load.image('enemy', 'assets/enemy.png');
        this.load.image('power-up', 'assets/power-up.png');
        this.load.audio('laser', 'assets/laser.mp3');
        this.load.audio('explosion', 'assets/explosion.mp3');
    }

    create() {
        this.scene.start('Menu');
    }
}