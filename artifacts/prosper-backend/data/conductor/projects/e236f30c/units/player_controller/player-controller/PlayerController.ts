import { Scene } from 'phaser';

export class PlayerController {
    private scene: Scene;
    private player: Phaser.GameObjects.Sprite;
    private cursors: Phaser.Input.Keyboard.CursorKeys;

    constructor(scene: Scene) {
        this.scene = scene;
        this.cursors = this.scene.input.keyboard.createCursorKeys();
    }

    create() {
        this.player = this.scene.physics.add.sprite(100, 100, 'player'); // Assume 'player' texture is loaded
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

        if (this.cursors.up.isDown) {
            this.player.setVelocityY(-200);
        } else if (this.cursors.down.isDown) {
            this.player.setVelocityY(200);
        } else {
            this.player.setVelocityY(0);
        }
    }
}