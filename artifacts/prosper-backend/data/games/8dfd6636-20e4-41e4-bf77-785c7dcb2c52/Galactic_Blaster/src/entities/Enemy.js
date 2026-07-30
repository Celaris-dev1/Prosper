import Phaser from 'phaser';

class Enemy extends Phaser.Physics.Arcade.Sprite {
    constructor(scene, x, y) {
        super(scene, x, y, 'enemy');
        scene.physics.add.existing(this);
        this.setCollideWorldBounds(true);
        this.speed = 100;
        this.health = 1;
    }

    update() {
        this.setVelocityX(this.speed);
        if (this.body.x > 800) {
            this.setVelocityX(-this.speed);
        } else if (this.body.x < 0) {
            this.setVelocityX(this.speed);
        }
        if (this.body.touching.down) {
            this.setVelocityY(0);
        }
        if (this.body.touching.up) {
            this.setVelocityY(0);
        }
    }
}