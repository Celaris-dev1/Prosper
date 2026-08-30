import Phaser from 'phaser';

export class Enemy extends Phaser.GameObjects.Sprite {
    constructor(scene, x, y) {
        super(scene, x, y, 'enemy'); // Assume 'enemy' asset is loaded
        scene.add.existing(this);
        this.initAI();
    }

    initAI() {
        // TO BE COMPLETED IN NEXT CHUNK: Patrol, Aggro, Attack Logic
        console.log('Enemy AI Initiated (Placeholder)');
    }
}