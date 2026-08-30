import Phaser from 'phaser';

/**
 * The BootScene is the first scene loaded by the game.
 * Its primary responsibility is to load initial assets (like a loading bar,
 * fonts, or global UI elements) and then transition to the main menu or
 * another initial scene.
 */
export class BootScene extends Phaser.Scene {
    constructor() {
        super('BootScene');
    }

    /**
     * Preload method for loading assets.
     * In this scene, we might load a loading bar image or global assets.
     */
    preload(): void {
        console.log('BootScene: Preloading assets...');
        // Example: Load a simple image for a loading bar background (not implemented yet)
        // this.load.image('loading_bg', 'assets/images/loading_bg.png');

        // Simulate some loading time
        const progressBar = this.add.graphics();
        const progressBox = this.add.graphics();
        progressBox.fillStyle(0x222222, 0.8);
        progressBox.fillRect(this.cameras.main.width / 2 - 160, this.cameras.main.height / 2 - 25, 320, 50);

        const loadingText = this.make.text({
            x: this.cameras.main.width / 2,
            y: this.cameras.main.height / 2 - 50,
            text: 'Loading...',
            style: {
                font: '20px monospace',
                color: '#ffffff'
            }
        });
        loadingText.setOrigin(0.5, 0.5);

        const percentText = this.make.text({
            x: this.cameras.main.width / 2,
            y: this.cameras.main.height / 2,
            text: '0%',
            style: {
                font: '18px monospace',
                color: '#ffffff'
            }
        });
        percentText.setOrigin(0.5, 0.5);

        this.load.on('progress', (value: number) => {
            percentText.setText(Math.floor(value * 100) + '%');
            progressBar.clear();
            progressBar.fillStyle(0xffffff, 1);
            progressBar.fillRect(this.cameras.main.width / 2 - 150, this.cameras.main.height / 2 - 15, 300 * value, 30);
        });

        this.load.on('complete', () => {
            progressBar.destroy();
            progressBox.destroy();
            loadingText.destroy();
            percentText.destroy();
            console.log('BootScene: Preloading complete.');
        });

        // Placeholder for actual asset loading
        // For now, just a dummy load to show progress bar
        for (let i = 0; i < 50; i++) {
            this.load.image('dummy' + i, 'data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw==');
        }
    }

    /**
     * Create method, called once all assets in preload are loaded.
     * Transitions to the next scene (e.g., MenuScene).
     */
    create(): void {
        console.log('BootScene: Creating...');
        // In a real game, this would transition to a MenuScene or similar.
        // For now, we'll just log and indicate where it would go.
        console.log('BootScene: Transitioning to MenuScene (placeholder for now)...');
        // This will be uncommented and point to the actual MenuScene once it's implemented.
        // this.scene.start('MenuScene');
        // For now, just log and stay, or transition to a non-existent scene to show it works.
        this.add.text(this.cameras.main.width / 2, this.cameras.main.height / 2 + 50, 'Boot Complete! (Next: MenuScene)', {
            font: '24px Arial',
            color: '#ffffff'
        }).setOrigin(0.5);
    }
}