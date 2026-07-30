import Phaser from 'phaser';

class Player extends Phaser.Physics.Arcade.Sprite {
    constructor(scene) {
        super(scene, 400, 300, 'player');
        scene.physics.add.existing(this);
        this.setCollideWorldBounds(true);
        this.speed = 200;
        this.laserSpeed = 500;
        this.lives = 3;
        this.score = 0;
        this.wave = 1;
    }

    update() {
        this.setVelocityX(0);
        this.setVelocityY(0);
        if (Phaser.Input.Keyboard.isDown(Phaser.Input.Keyboard.LEFT)) {
            this.setVelocityX(-this.speed);
        } else if (Phaser.Input.Keyboard.isDown(Phaser.Input.Keyboard.RIGHT)) {
            this.setVelocityX(this.speed);
        }
        if (Phaser.Input.Keyboard.isDown(Phaser.Input.Keyboard.UP)) {
            this.setVelocityY(-this.speed);
        } else if (Phaser.Input.Keyboard.isDown(Phaser.Input.Keyboard.DOWN)) {
            this.setVelocityY(this.speed);
        }
        if (this.body.touching.down) {
            this.setVelocityY(0);
        }
        if (Phaser.Input.Keyboard.isDown(Phaser.Input.Keyboard.SPACE)) {
            this.shootLaser();
        }
    }

    shootLaser() {
        const laser = this.scene.physics.add.sprite(this.x, this.y, 'laser');
        laser.setVelocityY(-this.laserSpeed);
        laser.setCollideWorldBounds(true);
        this.scene.physics.add.collider(laser, this.scene.enemies, (laser, enemy) => {
            enemy.destroy();
            laser.destroy();
            this.score++;
        });
    }
}