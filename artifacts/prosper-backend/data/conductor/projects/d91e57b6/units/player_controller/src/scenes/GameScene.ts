import Phaser from 'phaser';
import { PlayerController } from '../PlayerController'; // Assuming PlayerController.ts exists and is a class

export class GameScene extends Phaser.Scene {
    player!: Phaser.Physics.Arcade.Sprite;
    ground!: Phaser.Physics.Arcade.StaticGroup;
    cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
    playerController!: PlayerController; // Will be instantiated

    constructor() {
        super('GameScene');
    }

    preload() {
        // Generate simple textures if not loaded (for quick testing without external assets)
        // These will be used if actual image files are not provided.
        this.createSquareTexture('player_square', 32, 32, 0xff0000); // Red square
        this.createSquareTexture('ground_square', 32, 32, 0x00ff00); // Green square
    }

    create() {
        // Create ground
        this.ground = this.physics.add.staticGroup();
        // Add ground tiles across the bottom
        const groundTileWidth = 32;
        const gameWidth = this.game.config.width as number;
        const gameHeight = this.game.config.height as number;

        for (let i = 0; i < Math.ceil(gameWidth / groundTileWidth); i++) {
            this.ground.create(i * groundTileWidth + groundTileWidth / 2, gameHeight - groundTileWidth / 2, 'ground_square');
        }

        // Create player
        this.player = this.physics.add.sprite(100, gameHeight - 100, 'player_square');
        this.player.setBounce(0.2);
        this.player.setCollideWorldBounds(true);

        // Add collider between player and ground
        this.physics.add.collider(this.player, this.ground);

        // Input Cursors
        this.cursors = this.input.keyboard!.createCursorKeys();

        // Instantiate PlayerController
        // Assuming PlayerController has a constructor that takes scene and player sprite
        // and an update method that takes time, delta, and cursors.
        // This relies on PlayerController.ts being a valid class in the current environment.
        try {
            this.playerController = new PlayerController(this, this.player);
        } catch (e) {
            console.error("Failed to instantiate PlayerController. Ensure PlayerController.ts is correctly defined.", e);
            // Fallback or error handling if PlayerController is not properly defined yet
            // For now, we'll just log and proceed, update() will check for its existence.
        }

        // Set world bounds
        this.physics.world.setBounds(0, 0, gameWidth, gameHeight);
    }

    update(time: number, delta: number) {
        // Call the player controller's update method if it exists and is a function
        if (this.playerController && typeof this.playerController.update === 'function') {
            this.playerController.update(time, delta, this.cursors);
        } else {
            // Basic fallback movement if PlayerController is not fully functional
            if (this.cursors.left.isDown) {
                this.player.setVelocityX(-160);
            } else if (this.cursors.right.isDown) {
                this.player.setVelocityX(160);
            } else {
                this.player.setVelocityX(0);
            }

            if (this.cursors.up.isDown && this.player.body!.touching.down) {
                this.player.setVelocityY(-330);
            }
        }
    }

    /**
     * Helper to create a simple colored square texture for prototyping.
     * @param key The key to store the texture under.
     * @param width The width of the square.
     * @param height The height of the square.
     * @param color The fill color of the square (e.g., 0xff0000 for red).
     */
    private createSquareTexture(key: string, width: number, height: number, color: number) {
        if (!this.textures.exists(key)) {
            const graphics = this.add.graphics({ fillStyle: { color: color } });
            graphics.fillRect(0, 0, width, height);
            graphics.generateTexture(key, width, height);
            graphics.destroy();
        }
    }
}