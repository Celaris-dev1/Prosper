import Phaser from 'phaser';

class Results extends Phaser.Scene {
    constructor() {
        super('Results');
    }

    create() {
        const title = this.add.text(400, 200, 'Results', {
            fontSize: 48,
            color: '#FFFFFF',
            fontFamily: 'Rajdhani, Exo 2, sans-serif'
        });
        const lapTime = this.add.text(400, 300, 'Lap Time: 0:00', {
            fontSize: 24,
            color: '#FFFFFF',
            fontFamily: 'Rajdhani, Exo 2, sans-serif'
        });
        const restartButton = this.add.text(400, 400, 'Restart', {
            fontSize: 24,
            color: '#FFFFFF',
            fontFamily: 'Rajdhani, Exo 2, sans-serif'
        });
        restartButton.setInteractive();
        restartButton.on('pointerdown', () => {
            this.scene.start('Menu');
        });
    }
}

export default Results;