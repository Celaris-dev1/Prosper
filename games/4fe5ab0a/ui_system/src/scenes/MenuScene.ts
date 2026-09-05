import Phaser from 'phaser';

export default class MenuScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
        this.add.text(400, 250, 'Coin Dash v2', { fontSize: '48px', fill: '#fff' }).setOrigin(0.5);
        this.add.text(400, 350, 'Press SPACE to start', { fontSize: '24px', fill: '#fff' }).setOrigin(0.5);
        this.cursors = this.input.keyboard.createCursorKeys();
        this.started = false;
    }

  update(_time: number, _delta: number) {
        if (this.started) return;
        if (this.cursors.space.isDown) {
            this.started = true;
            this.scene.start('GameScene');
        }
    }

    constructor() {
        super('MenuScene');
    }

    

    

    
}