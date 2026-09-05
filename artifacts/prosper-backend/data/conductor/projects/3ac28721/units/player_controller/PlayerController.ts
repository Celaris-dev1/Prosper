// PlayerController.ts
import Phaser from './phaser-shim.js';

export default class PlayerController {
    private player: any;
    private cursors: any;

    constructor(player: any, scene: Phaser.Scene) {
        this.player = player;
        this.cursors = scene.input.keyboard.createCursorKeys();
    }

    update(delta: number) {
        const speed = 200;
        const dt = delta / 1000;
        if (this.cursors.left.isDown) {
            this.player.sprite.x -= speed * dt;
        } else if (this.cursors.right.isDown) {
            this.player.sprite.x += speed * dt;
        }
        if (this.cursors.up.isDown) {
            this.player.sprite.y -= speed * dt;
        } else if (this.cursors.down.isDown) {
            this.player.sprite.y += speed * dt;
        }
    }
}