import Phaser from 'phaser';

/**
 * BootScene
 *
 * This scene is responsible for preloading initial assets (like a loading bar,
 * background, or UI elements) and then transitioning to the main game scene.
 * It also handles displaying a loading progress bar.
 */
export class BootScene extends Phaser.Scene {
    private progressBar!: Phaser.GameObjects.Graphics;
    private progressBox!: Phaser.GameObjects.Graphics;
    private loadingText!: Phaser.GameObjects.Text;
    private percentText!: Phaser.GameObjects.Text;

    constructor() {
        super('BootScene');
    }

    preload(): void {
        // Display loading bar
        this.createLoadingBar();

        // Register event listeners for loading progress
        this.load.on('progress', this.onLoadProgress, this);
        this.load.on('fileprogress', this.onFileProgress, this);
        this.load.on('complete', this.onLoadComplete, this);

        // --- Load initial assets here ---
        // For now, we'll just simulate some loading time or load a placeholder.
        // In a real game, this would include UI textures, fonts, etc.
        // Example: this.load.image('background', 'assets/background.png');
        // this.load.audio('theme', 'assets/audio/theme.mp3');
        // this.load.atlas('ui_atlas', 'assets/ui/ui_atlas.png', 'assets/ui/ui_atlas.json');

        // Simulate loading a few files to see the progress bar
        for (let i = 0; i < 5; i++) {
            this.load.image(`placeholder_asset_${i}`, `data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=`);
        }
    }

    create(): void {
        // After loading, transition to the next scene.
        // In a full game, this would typically be a 'MenuScene' or 'GameScene'.
        // For now, we'll log and prepare for a future GameScene.
        console.log('BootScene: Assets loaded. Starting GameScene (placeholder).');
        // This will attempt to start a scene named 'GameScene'.
        // 'GameScene' will be defined in a later chunk.
        // For now, if 'GameScene' doesn't exist, Phaser will log an error,
        // but the BootScene itself will have completed successfully.
        this.scene.start('GameScene');
    }

    private createLoadingBar(): void {
        const { width, height } = this.sys.game.canvas;

        this.progressBox = this.add.graphics();
        this.progressBox.fillStyle(0x222222, 0.8);
        this.progressBox.fillRect(width / 2 - 160, height / 2 - 30, 320, 50);

        this.progressBar = this.add.graphics();

        this.loadingText = this.make.text({
            x: width / 2,
            y: height / 2 - 50,
            text: 'Loading Game...',
            style: {
                font: '20px monospace',
                color: '#ffffff'
            }
        });
        this.loadingText.setOrigin(0.5, 0.5);

        this.percentText = this.make.text({
            x: width / 2,
            y: height / 2 - 5,
            text: '0%',
            style: {
                font: '18px monospace',
                color: '#ffffff'
            }
        });
        this.percentText.setOrigin(0.5, 0.5);
    }

    private onLoadProgress(value: number): void {
        this.percentText.setText(`${Math.round(value * 100)}%`);
        this.progressBar.clear();
        this.progressBar.fillStyle(0xffffff, 1);
        this.progressBar.fillRect(this.sys.game.canvas.width / 2 - 150, this.sys.game.canvas.height / 2 - 20, 300 * value, 30);
    }

    private onFileProgress(file: Phaser.Loader.File): void {
        // console.log(`Loading file: ${file.key}`);
    }

    private onLoadComplete(): void {
        console.log('BootScene: Loading complete.');
        // Clean up loading bar elements
        this.progressBar.destroy();
        this.progressBox.destroy();
        this.loadingText.destroy();
        this.percentText.destroy();
    }
}