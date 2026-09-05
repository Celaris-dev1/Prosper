import Phaser from 'phaser';

export default class GameScene extends Phaser.Scene {  preload() {
    this.load.image('hint_starfield_background', 'asset_manifest/assets/downloaded/hint_starfield_background/bg_1_1.png');
  }

  create() {
        // Create a simple ship as a rectangle
        this.ship = this.add.rectangle(400, 300, 40, 40, 0x00ff00);
        this.cursors = this.input.keyboard.createCursorKeys();
        // Also handle Enter and Space
        this.enterKey = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.ENTER);
        this.spaceKey = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.SPACE);
        // Initialize global step counter
        window.__steps = 0;
    }

  update(_time: number, _delta: number) {
        // Increment step counter
        this.step++;
        window.__steps = this.step;

        // Handle input
        const speed = 200;
        if (this.cursors.left.isDown) {
            this.ship.x -= speed * (_delta / 1000);
        } else if (this.cursors.right.isDown) {
            this.ship.x += speed * (_delta / 1000);
        }
        if (this.cursors.up.isDown) {
            this.ship.y -= speed * (_delta / 1000);
        } else if (this.cursors.down.isDown) {
            this.ship.y += speed * (_delta / 1000);
        }

        // Handle Enter/Space (e.g., fire)
        if (Phaser.Input.Keyboard.JustDown(this.enterKey) || Phaser.Input.Keyboard.JustDown(this.spaceKey)) {
            // Do something, maybe log
            console.log('Fire!');
        }
    }

    constructor() {
        super('GameScene');
        this.step = 0;
    }

    

    
}