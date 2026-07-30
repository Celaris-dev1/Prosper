import { Constants } from '../utils/Constants.js';

export class Bird {
    constructor(scene, x, y) {
        this.scene = scene;
        this.sprite = scene.physics.add.sprite(x, y, 'bird');
        
        // Physics setup
        this.sprite.setGravityY(Constants.GRAVITY);
        this.sprite.setCollideWorldBounds(true);
        this.sprite.setSize(Constants.BIRD_SIZE, Constants.BIRD_SIZE);
        
        // Initial velocity
        this.sprite.setVelocityY(0);
        
        // Rotation settings
        this.sprite.setDragY(300);
        
        // State
        this.isDead = false;
        this.rotationSpeed = 0.1;
    }

    flap() {
        if (this.isDead) return;
        
        this.sprite.setVelocityY(Constants.FLAP_STRENGTH);
    }

    update() {
        if (this.isDead) return;
        
        // Rotate based on velocity
        const targetRotation = Math.min(
            Math.max(this.sprite.body.velocity.y * 0.003, -Math.PI / 4), 
            Math.PI / 4
        );
        
        this.sprite.setRotation(targetRotation);
    }

    die() {
        this.isDead = true;
        this.sprite.setVelocityY(-200);
        this.sprite.setAngularVelocity(10);
    }

    reset(x, y) {
        this.isDead = false;
        this.sprite.setPosition(x, y);
        this.sprite.setVelocityY(0);
        this.sprite.setRotation(0);
    }
}