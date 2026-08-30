import Phaser from 'phaser';
import Bullet from './Bullet.js';

export default class Player extends Phaser.Physics.Arcade.Sprite {
    constructor(scene, x, y) {
        super(scene, x, y, 'player');
        this.scene = scene;
        this.setScale(0.5);
        this.setCollideWorldBounds(true);
        this.fireCooldown = 0;
    }

    shoot(bullets) {
        if (this.fireCooldown > 0) return;
        const bullet = new Bullet(this.scene, this.x, this.y - 20);
        bullets.add(bullet);
        this.fireCooldown = 200; // ms
        this.scene.time.delayedCall(this.fireCooldown, () => { this.fireCooldown = 0; });
    }
}