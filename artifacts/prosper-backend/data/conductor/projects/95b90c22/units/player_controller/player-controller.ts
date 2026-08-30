import Phaser from 'phaser';

export class PlayerController {
    private scene: Phaser.Scene;
    private player: Phaser.GameObjects.Sprite;
    private cursors: Phaser.Input.Keyboard.CursorKeys;

    constructor(scene: Phaser.Scene) {
        this.scene = scene;
    }

    create() {
        this.player = this.scene.physics.add.sprite(400, 500, 'player'); // Assume 'player' asset is loaded
        this.cursors = this.scene.input.keyboard.createCursorKeys();
        this.scene.camera.startFollow(this.player);
    }

    update(time: number, delta: number) {
        if (this.cursors.left.isDown) {
            this.player.setVelocityX(-200);
        } else if (this.cursors.right.isDown) {
            this.player.setVelocityX(200);
        } else {
            this.player.setVelocityX(0);
        }

        if (this.cursors.space.isDown) {
            this.fireLaser();
        }
    }

    private fireLaser() {
        // TO DO: Implement laser firing logic in next chunk
        console.log('Fire laser!');
    }
}