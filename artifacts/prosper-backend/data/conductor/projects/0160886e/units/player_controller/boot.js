// Boot scene – loads any required assets and transitions to the main scene.
class BootScene extends Phaser.Scene {
    constructor() {
        super('Boot');
    }

    preload() {
        // No assets required for this unit.
    }

    create() {
        this.scene.start('Main');
    }
}

// Expose for potential external use.
window.BootScene = BootScene;