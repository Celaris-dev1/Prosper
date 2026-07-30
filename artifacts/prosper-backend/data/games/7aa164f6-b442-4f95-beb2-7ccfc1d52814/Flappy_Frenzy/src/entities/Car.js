import Phaser from 'phaser';

class Car extends Phaser.Physics.Arcade.Sprite {
    constructor(scene) {
        super(scene, 400, 300, 'car');
        scene.physics.add.existing(this);
        this.body.setCollideWorldBounds(true);
        this.body.setBounce(0.2);
        this.speed = 0;
        this.gravity = 0;
        this.flapSpeed = 10;
        this.isFlapping = false;
    }

    flap() {
        if (!this.isFlapping) {
            this.isFlapping = true;
            this.speed = -this.flapSpeed;
            this.gravity = 0;
        }
    }

    update(time, delta) {
        this.body.setVelocityY(this.speed);
        this.speed += this.gravity;
        if (this.speed > 0) {
            this.isFlapping = false;
        }
    }

    isGameOver() {
        return this.body.y > 600;
    }
}

export default Car;