// src/entities/Player.js
import Phaser from '../../phaser-shim.js';

export default class Player {
    constructor(scene, x, y) {
        this.scene = scene;
        this.sprite = scene.add.sprite(x, y, 'player');
        this.cursors = scene.input.keyboard.createCursorKeys();
    }

    update(delta) {
        const speed = 200;
        const dt = delta / 1000;
        if (this.cursors.left.isDown) {
            this.sprite.x -= speed * dt;
        } else if (this.cursors.right.isDown) {
            this.sprite.x += speed * dt;
        }
        if (this.cursors.up.isDown) {
            this.sprite.y -= speed * dt;
        } else if (this.cursors.down.isDown) {
            this.sprite.y += speed * dt;
        }
    }
}