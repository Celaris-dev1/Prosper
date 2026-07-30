import Phaser from 'phaser';

class AIOpponent extends Phaser.Physics.Arcade.Sprite {
    constructor(scene) {
        super(scene, 700, 300, 'car');
        scene.physics.add.existing(this);
        this.body.setCollideWorldBounds(true);
        this.body.setBounce(0.2);
        this.speed = 0;
        this.gravity = 0;
        this.waypoint = 0;
        this.waypoints = [100, 300, 500, 700];
    }

    update(time, delta) {
        if (this.body.x < this.waypoints[this.waypoint]) {
            this.body.setVelocityX(5);
        } else {
            this.body.setVelocityX(-5);
            this.waypoint++;
            if (this.waypoint >= this.waypoints.length) {
                this.waypoint = 0;
            }
        }
    }
}

export default AIOpponent;