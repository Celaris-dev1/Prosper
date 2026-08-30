import Phaser from 'phaser';

export function bootGame() {
    const config = {
        type: Phaser.CANVAS,
        width: 800,
        height: 600,
        scale: {
            mode: Phaser.Scale.FIT
        },
        scene: [GameScene]
    };

    const game = new Phaser.Game(config);
}

class GameScene extends Phaser.Scene {
    constructor() {
        super('GameScene');
    }

    preload() {
        // Load level tilemap and assets here
        this.load.tilemapTiledJSON('level1', 'assets/levels/level1.json');
        this.load.image('tileset', 'assets/tilesets/tileset.png');
    }

    create() {
        // Initialize level system components here
        const levelSystem = new LevelSystem(this);
        levelSystem.loadLevel('level1');
    }
}