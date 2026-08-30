import Phaser from 'phaser';

const PLAYER_GRAVITY = 1000;
const PLAYER_JUMP_VELOCITY = -400;
const PLAYER_RUN_SPEED = 200;
const INITIAL_GAME_SPEED = 200; // Obstacle/ground scroll speed
const SPEED_INCREASE_RATE = 0.05; // How much speed increases per second
const OBSTACLE_SPAWN_INTERVAL_MIN = 1500; // ms
const OBSTACLE_SPAWN_INTERVAL_MAX = 2500; // ms
const COIN_SPAWN_INTERVAL_MIN = 1000; // ms
const COIN_SPAWN_INTERVAL_MAX = 3000; // ms

class GameScene extends Phaser.Scene {
    private player!: Phaser.Physics.Arcade.Sprite;
    private ground!: Phaser.GameObjects.TileSprite;
    private obstacles!: Phaser.Physics.Arcade.Group;
    private coins!: Phaser.Physics.Arcade.Group;
    private score: number = 0;
    private scoreText!: Phaser.GameObjects.Text;
    private gameOverText!: Phaser.GameObjects.Text;
    private isGameOver: boolean = false;
    private currentGameSpeed: number = INITIAL_GAME_SPEED;
    private obstacleTimer!: Phaser.Time.TimerEvent;
    private coinTimer!: Phaser.Time.TimerEvent;
    private jumpSound!: Phaser.Sound.BaseSound;
    private coinSound!: Phaser.Sound.BaseSound;

    constructor() {
        super('GameScene');
    }

    preload() {
        console.log('GameScene: preload started');
        // Load assets
        this.load.image('player', 'assets/player.png'); // Placeholder player
        this.load.image('ground', 'assets/ground.png'); // Placeholder ground
        this.load.image('obstacle', 'assets/obstacle.png'); // Placeholder obstacle
        this.load.image('coin', 'assets/coin.png'); // Placeholder coin

        // Generate simple placeholder assets if not found (for quick testing)
        this.createPlaceholderAssets();

        // Load sounds
        this.load.audio('jumpSound', 'assets/jump.mp3'); // Placeholder jump sound
        this.load.audio('coinSound', 'assets/coin.mp3'); // Placeholder coin sound
        console.log('GameScene: preload finished');
    }

    createPlaceholderAssets() {
        // Check if assets exist, if not, generate simple ones
        if (!this.textures.exists('player')) {
            this.createRectTexture('player', 32, 64, 0x00ff00); // Green rectangle
        }
        if (!this.textures.exists('ground')) {
            this.createRectTexture('ground', 16, 16, 0x8b4513); // Brown rectangle
        }
        if (!this.textures.exists('obstacle')) {
            this.createRectTexture('obstacle', 32, 32, 0xff0000); // Red rectangle
        }
        if (!this.textures.exists('coin')) {
            this.createCircleTexture('coin', 16, 0xffff00); // Yellow circle
        }
        // Generate placeholder sounds if not found
        if (!this.cache.audio.exists('jumpSound')) {
            // No easy way to generate audio in Phaser without a library,
            // so we'll just log a warning if it's missing.
            console.warn('Jump sound asset not found. Game will run without sound.');
        }
        if (!this.cache.audio.exists('coinSound')) {
            console.warn('Coin sound asset not found. Game will run without sound.');
        }
    }

    createRectTexture(key: string, width: number, height: number, color: number) {
        const graphics = this.add.graphics();
        graphics.fillStyle(color, 1);
        graphics.fillRect(0, 0, width, height);
        graphics.generateTexture(key, width, height);
        graphics.destroy();
    }

    createCircleTexture(key: string, radius: number, color: number) {
        const graphics = this.add.graphics();
        graphics.fillStyle(color, 1);
        graphics.fillCircle(radius, radius, radius);
        graphics.generateTexture(key, radius * 2, radius * 2);
        graphics.destroy();
    }

    create() {
        console.log('GameScene: create started');
        this.isGameOver = false;
        this.score = 0;
        this.currentGameSpeed = INITIAL_GAME_SPEED;

        // Background color
        this.cameras.main.setBackgroundColor('#87ceeb'); // Sky blue

        // Ground
        this.ground = this.add.tileSprite(0, this.sys.game.canvas.height - 32, this.sys.game.canvas.width * 2, 64, 'ground')
            .setOrigin(0, 0);
        this.physics.add.existing(this.ground, true); // Static body

        // Player
        this.player = this.physics.add.sprite(50, this.sys.game.canvas.height - 100, 'player')
            .setCollideWorldBounds(true)
            .setGravityY(PLAYER_GRAVITY);
        this.player.body!.setSize(this.player.width * 0.8, this.player.height * 0.9); // Adjust collider size

        // Collide player with ground
        this.physics.add.collider(this.player, this.ground);

        // Obstacles group
        this.obstacles = this.physics.add.group({
            runChildUpdate: true // Allows children to have their own update logic if needed
        });

        // Coins group
        this.coins = this.physics.add.group({
            runChildUpdate: true
        });

        // Score text
        this.scoreText = this.add.text(16, 16, 'Score: 0', { fontSize: '32px', color: '#000' });

        // Game Over text
        this.gameOverText = this.add.text(this.sys.game.canvas.width / 2, this.sys.game.canvas.height / 2, 'GAME OVER\nPress SPACE to Restart', { fontSize: '48px', color: '#ff0000', align: 'center' })
            .setOrigin(0.5)
            .setDepth(100)
            .setVisible(false);

        // Input
        this.input.keyboard!.on('keydown-SPACE', this.handleSpacebar, this);

        // Colliders
        this.physics.add.collider(this.player, this.obstacles, this.hitObstacle, undefined, this);
        this.physics.add.overlap(this.player, this.coins, this.collectCoin, undefined, this);

        // Timers for spawning
        this.startSpawning();

        // Sounds
        if (this.cache.audio.exists('jumpSound')) {
            this.jumpSound = this.sound.add('jumpSound');
        }
        if (this.cache.audio.exists('coinSound')) {
            this.coinSound = this.sound.add('coinSound');
        }

        console.log('GameScene: create finished');
    }

    private handleSpacebar() {
        if (this.isGameOver) {
            this.scene.restart();
        } else if (this.player.body!.touching.down) {
            this.player.setVelocityY(PLAYER_JUMP_VELOCITY);
            this.jumpSound?.play();
        }
    }

    private startSpawning() {
        this.obstacleTimer = this.time.addEvent({
            delay: Phaser.Math.Between(OBSTACLE_SPAWN_INTERVAL_MIN, OBSTACLE_SPAWN_INTERVAL_MAX),
            callback: this.spawnObstacle,
            callbackScope: this,
            loop: true
        });

        this.coinTimer = this.time.addEvent({
            delay: Phaser.Math.Between(COIN_SPAWN_INTERVAL_MIN, COIN_SPAWN_INTERVAL_MAX),
            callback: this.spawnCoin,
            callbackScope: this,
            loop: true
        });
    }

    private spawnObstacle() {
        if (this.isGameOver) return;

        const obstacleHeight = Phaser.Math.Between(32, 64); // Vary obstacle height
        const obstacle = this.obstacles.create(this.sys.game.canvas.width + 50, this.sys.game.canvas.height - 32 - obstacleHeight / 2, 'obstacle');
        obstacle.setImmovable(true);
        obstacle.setVelocityX(-this.currentGameSpeed);
        obstacle.body!.setSize(obstacle.width, obstacleHeight); // Adjust collider for varied height
        obstacle.setOrigin(0.5, 0.5); // Center origin for easier positioning
        obstacle.displayHeight = obstacleHeight; // Set display height
        obstacle.refreshBody(); // Update physics body after changing size

        // Reset timer for next spawn
        this.obstacleTimer.delay = Phaser.Math.Between(OBSTACLE_SPAWN_INTERVAL_MIN, OBSTACLE_SPAWN_INTERVAL_MAX);
    }

    private spawnCoin() {
        if (this.isGameOver) return;

        const coinY = Phaser.Math.Between(this.sys.game.canvas.height - 150, this.sys.game.canvas.height - 250); // Vary coin height
        const coin = this.coins.create(this.sys.game.canvas.width + 50, coinY, 'coin');
        coin.setImmovable(true);
        coin.setVelocityX(-this.currentGameSpeed);
        coin.body!.setAllowGravity(false); // Coins don't fall
        coin.setCircle(coin.width / 2); // Set circular collider
        coin.setOrigin(0.5, 0.5);

        // Reset timer for next spawn
        this.coinTimer.delay = Phaser.Math.Between(COIN_SPAWN_INTERVAL_MIN, COIN_SPAWN_INTERVAL_MAX);
    }

    private hitObstacle(player: Phaser.GameObjects.GameObject, obstacle: Phaser.GameObjects.GameObject) {
        if (this.isGameOver) return;

        this.isGameOver = true;
        this.physics.pause();
        this.player.setTint(0xff0000); // Red tint on hit
        this.gameOverText.setVisible(true);
        this.obstacleTimer.destroy();
        this.coinTimer.destroy();
        console.log('Game Over!');
    }

    private collectCoin(player: Phaser.GameObjects.GameObject, coin: Phaser.GameObjects.GameObject) {
        if (this.isGameOver) return;

        (coin as Phaser.Physics.Arcade.Sprite).disableBody(true, true); // Hide and disable coin
        this.score += 10;
        this.scoreText.setText('Score: ' + this.score);
        this.coinSound?.play();
    }

    update(time: number, delta: number) {
        if (this.isGameOver) {
            return;
        }

        // Scroll ground
        this.ground.tilePositionX += this.currentGameSpeed * (delta / 1000);

        // Increase game speed over time
        this.currentGameSpeed += SPEED_INCREASE_RATE * (delta / 1000);

        // Update obstacle and coin velocities to match current game speed
        this.obstacles.children.each(child => {
            const obstacle = child as Phaser.Physics.Arcade.Sprite;
            obstacle.setVelocityX(-this.currentGameSpeed);
            if (obstacle.x < -obstacle.width) {
                obstacle.destroy(); // Remove off-screen obstacles
            }
        });

        this.coins.children.each(child => {
            const coin = child as Phaser.Physics.Arcade.Sprite;
            coin.setVelocityX(-this.currentGameSpeed);
            if (coin.x < -coin.width) {
                coin.destroy(); // Remove off-screen coins
            }
        });

        // Player animation (simple running animation if spritesheet was loaded)
        // For now, just ensure player is facing right
        this.player.setFlipX(false);
    }
}

export default GameScene;