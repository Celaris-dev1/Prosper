import Phaser from 'phaser';

class Menu extends Phaser.Scene {
    constructor() {
        super('Menu');
    }

    create() {
        const title = this.add.text(400, 200, 'Flappy Frenzy', {
            fontSize: 48,
            color: '#FFFFFF',
            fontFamily: 'Rajdhani, Exo 2, sans-serif'
        });
        const startButton = this.add.text(400, 300, 'Start', {
            fontSize: 24,
            color: '#FFFFFF',
            fontFamily: 'Rajdhani, Exo 2, sans-serif'
        });
        startButton.setInteractive();
        startButton.on('pointerdown', () => {
            this.scene.start('Race');
        });
    }
}

export default Menu;