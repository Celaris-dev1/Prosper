import Phaser from 'phaser';

class Preload extends Phaser.Scene {
    constructor() {
        super('Preload');
    }

    preload() {
        this.load.image('track', 'assets/track.png');
        this.load.image('car', 'assets/car.png');
        this.load.tilemapTiledJSON('track', 'assets/track.json');
    }

    create() {
        this.scene.start('Menu');
    }
}

export default Preload;