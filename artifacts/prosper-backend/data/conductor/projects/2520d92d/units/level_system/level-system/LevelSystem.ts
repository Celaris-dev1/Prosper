import Phaser from 'phaser';

export class LevelSystem {
    private scene: Phaser.Scene;

    constructor(scene: Phaser.Scene) {
        this.scene = scene;
    }

    loadLevel(levelId: string) {
        // Load tilemap and setup collision
        const tilemap = this.scene.make.tilemap({ key: levelId });
        const tileset = tilemap.addTilesetImage('tileset', 'tileset');
        const groundLayer = tilemap.createStaticLayer('Ground', tileset, 0, 0);
        groundLayer.setCollisionByExclusion([-1]); // Assuming -1 is the non-colliding tile index

        // Setup camera bounds
        this.scene.cameras.main.setBounds(0, 0, tilemap.widthInPixels, tilemap.heightInPixels);
    }
}