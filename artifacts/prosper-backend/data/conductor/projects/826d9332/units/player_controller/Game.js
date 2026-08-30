import Phaser from 'phaser'; // Resolved via import map

export class Game extends Phaser.Game {
    constructor() {
        super({
            type: Phaser.CANVAS,
            parent: 'game',
            width: 800,
            height: 600,
            scale: {
                mode: Phaser.Scale.FIT
            },
            scene: [GameScene] // GameScene to be defined in next chunk
        });
    }
}