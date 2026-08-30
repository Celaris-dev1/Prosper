import Phaser from 'phaser';

export default class GameScene extends Phaser.Scene {
    constructor() {
        super('GameScene');
    }

    preload() {
        // Load any assets needed for the game scene
        // For now, let's just create a simple graphic for a snake segment
        this.load.image('snakeSegment', 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAAAAXNSR0IArs4c6QAAADFJREFUOE9jZGBg+M/A8B9BTAaGgYGBgYGBgYGBgYGBgYGBgYGBgYGBgYGBgYGBgYAAAI/mB0p+6f8AAAAASUVORK5CYII='); // A small green square
    }

    create() {
        // Add a background color or image
        this.cameras.main.setBackgroundColor('#1a1a1a');

        // Display a simple text message
        this.add.text(this.cameras.main.width / 2, this.cameras.main.height / 2, 'Snake Eater Arcade Deck', {
            fontFamily: 'Arial',
            fontSize: '32px',
            color: '#ffffff'
        }).setOrigin(0.5);

        // Add a placeholder snake segment
        const snakeHead = this.add.image(100, 100, 'snakeSegment');
        snakeHead.setScale(2); // Make it a bit larger for visibility
        this.add.text(snakeHead.x + 20, snakeHead.y, 'Snake Head', { fontSize: '12px', color: '#ffffff' });

        console.log('GameScene created');
    }

    update(time: number, delta: number) {
        // Game logic that runs every frame
        // For now, nothing specific to update
    }
}