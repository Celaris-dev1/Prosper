// scenes/GameScene.ts
import Phaser from 'phaser';

// Game constants for easy configuration
const PADDLE_SPEED = 400;
const BALL_SPEED = 300;
const BRICK_ROWS = 5;
const BRICK_COLS = 10;
const BRICK_WIDTH = 70;
const BRICK_HEIGHT = 20;
const BRICK_PADDING = 5;
const INITIAL_LIVES = 3;

export class GameScene extends Phaser.Scene {
    paddle!: Phaser.Physics.Arcade.Image;
    ball!: Phaser.Physics.Arcade.Image;
    bricks!: Phaser.Physics.Arcade.StaticGroup;
    cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
    scoreText!: Phaser.GameObjects.Text;
    livesText!: Phaser.GameObjects.Text;
    score: number = 0;
    lives: number = INITIAL_LIVES;
    isBallOnPaddle: boolean = true;

    constructor() {
        super({ key: 'GameScene' });
    }

    preload() {
        // Load placeholder images. If actual assets are provided, these will be overridden.
        // The createPlaceholderAssets method ensures the game runs even without actual image files.
        this.load.image('paddle', 'assets/paddle.png'); 
        this.load.image('ball', 'assets/ball.png');     
        this.load.image('brick', 'assets/brick.png');   
    }

    create() {
        // Create simple geometric textures if the loaded assets don't exist
        this.createPlaceholderAssets();

        // Set world bounds collision, allowing the ball to bounce off left, right, and top walls.
        // The bottom wall is excluded so the ball can fall out of bounds, triggering a life loss.
        this.physics.world.setBoundsCollision(true, true, true, false); 

        // Paddle setup
        this.paddle = this.physics.add.image(this.game.scale.width / 2, this.game.scale.height - 50, 'paddle')
            .setImmovable(true) // Paddle cannot be moved by collisions
            .setScale(0.5, 0.5); // Adjust scale to make it visible and appropriately sized
        this.paddle.body.setCollideWorldBounds(true); // Paddle can't go off screen horizontally

        // Ball setup
        this.ball = this.physics.add.image(this.paddle.x, this.paddle.y - 20, 'ball')
            .setBounce(1) // Ball has perfect bounce
            .setCollideWorldBounds(true) // Ball bounces off world bounds (except bottom)
            .setScale(0.5, 0.5); // Adjust scale
        this.ball.body.onWorldBounds = true; // Enable event for world bounds collision (specifically for bottom)

        // Bricks setup
        this.bricks = this.physics.add.staticGroup(); // Static group for immovable bricks
        this.createBricks(); // Populate the brick grid

        // Physics colliders
        this.physics.add.collider(this.ball, this.paddle, this.hitPaddle, undefined, this);
        this.physics.add.collider(this.ball, this.bricks, this.hitBrick, undefined, this);

        // Input setup
        this.cursors = this.input.keyboard!.createCursorKeys(); // Arrow keys for paddle movement
        this.input.on('pointerdown', this.releaseBall, this); // Mouse click to release ball

        // UI elements
        this.scoreText = this.add.text(16, 16, 'Score: 0', { fontSize: '32px', color: '#fff' });
        this.livesText = this.add.text(this.game.scale.width - 16, 16, `Lives: ${this.lives}`, { fontSize: '32px', color: '#fff' }).setOrigin(1, 0);

        // Listen for the ball hitting the bottom world bound
        this.physics.world.on('worldbounds', (body: Phaser.Physics.Arcade.Body, up: boolean, down: boolean, left: boolean, right: boolean) => {
            if (body.gameObject === this.ball && down) {
                this.loseLife();
            }
        });
    }

    update() {
        // Paddle movement based on arrow keys
        if (this.cursors.left.isDown) {
            this.paddle.setVelocityX(-PADDLE_SPEED);
        } else if (this.cursors.right.isDown) {
            this.paddle.setVelocityX(PADDLE_SPEED);
        } else {
            this.paddle.setVelocityX(0);
        }

        // If the ball is still on the paddle, keep it attached
        if (this.isBallOnPaddle) {
            this.ball.x = this.paddle.x;
        }
    }

    /**
     * Creates simple geometric textures for paddle, ball, and brick if they haven't been loaded.
     * This ensures the game is runnable even without external asset files.
     */
    createPlaceholderAssets() {
        if (!this.textures.exists('paddle')) {
            this.createRectangleTexture('paddle', 100, 20, 0x00ff00); // Green paddle
        }
        if (!this.textures.exists('ball')) {
            this.createCircleTexture('ball', 10, 0xff0000); // Red ball
        }
        if (!this.textures.exists('brick')) {
            this.createRectangleTexture('brick', BRICK_WIDTH, BRICK_HEIGHT, 0x0000ff); // Blue brick
        }
    }

    /**
     * Helper to create a rectangular texture.
     */
    createRectangleTexture(key: string, width: number, height: number, color: number) {
        const graphics = this.add.graphics();
        graphics.fillStyle(color, 1);
        graphics.fillRect(0, 0, width, height);
        graphics.generateTexture(key, width, height);
        graphics.destroy();
    }

    /**
     * Helper to create a circular texture.
     */
    createCircleTexture(key: string, radius: number, color: number) {
        const graphics = this.add.graphics();
        graphics.fillStyle(color, 1);
        graphics.fillCircle(radius, radius, radius);
        graphics.generateTexture(key, radius * 2, radius * 2); // Texture size is diameter
        graphics.destroy();
    }

    /**
     * Releases the ball from the paddle.
     */
    releaseBall() {
        if (this.isBallOnPaddle) {
            this.isBallOnPaddle = false;
            this.ball.setVelocityY(-BALL_SPEED); // Launch ball upwards
            this.ball.setVelocityX(Phaser.Math.Between(-100, 100)); // Give a slight random horizontal push
        }
    }

    /**
     * Handles collision between the ball and the paddle.
     * Adjusts ball's horizontal velocity based on where it hit the paddle.
     */
    hitPaddle(ball: Phaser.Physics.Arcade.Image, paddle: Phaser.Physics.Arcade.Image) {
        let diff = 0;
        if (ball.x < paddle.x) {
            // Ball is on the left of the paddle
            diff = paddle.x - ball.x;
            ball.setVelocityX(-10 * diff); // Send ball left
        } else if (ball.x > paddle.x) {
            // Ball is on the right of the paddle
            diff = ball.x - paddle.x;
            ball.setVelocityX(10 * diff); // Send ball right
        } else {
            // Ball is perfectly in the middle, add a slight random X velocity
            ball.setVelocityX(2 + Math.random() * 8);
        }
    }

    /**
     * Handles collision between the ball and a brick.
     * Destroys the brick, updates score, and checks for win condition.
     */
    hitBrick(ball: Phaser.Physics.Arcade.Image, brick: Phaser.Physics.Arcade.Image) {
        brick.destroy(); // Remove the hit brick
        this.score += 10; // Increment score
        this.scoreText.setText(`Score: ${this.score}`); // Update score display

        // Check if all bricks are destroyed
        if (this.bricks.countActive(true) === 0) {
            this.winGame();
        }
    }

    /**
     * Creates the grid of bricks.
     */
    createBricks() {
        const brickOffset = 50; // Offset from the top of the screen
        const totalBrickWidth = BRICK_COLS * (BRICK_WIDTH + BRICK_PADDING) - BRICK_PADDING;
        const startX = (this.game.scale.width - totalBrickWidth) / 2; // Center the brick grid

        for (let r = 0; r < BRICK_ROWS; r++) {
            for (let c = 0; c < BRICK_COLS; c++) {
                const x = startX + c * (BRICK_WIDTH + BRICK_PADDING) + BRICK_WIDTH / 2;
                const y = brickOffset + r * (BRICK_HEIGHT + BRICK_PADDING) + BRICK_HEIGHT / 2;
                this.bricks.create(x, y, 'brick');
            }
        }
    }

    /**
     * Decrements a life when the ball falls out of bounds.
     */
    loseLife() {
        this.lives--;
        this.livesText.setText(`Lives: ${this.lives}`); // Update lives display

        if (this.lives === 0) {
            this.gameOver(); // No lives left, game over
        } else {
            this.resetBallAndPaddle(); // Reset for next life
        }
    }

    /**
     * Resets the ball to the paddle's position.
     */
    resetBallAndPaddle() {
        this.isBallOnPaddle = true;
        this.ball.setVelocity(0); // Stop ball movement
        this.ball.setPosition(this.paddle.x, this.paddle.y - 20); // Place ball on paddle
    }

    /**
     * Handles the game over state.
     */
    gameOver() {
        this.physics.pause(); // Stop all physics
        this.ball.setVisible(false); // Hide the ball
        this.add.text(this.game.scale.width / 2, this.game.scale.height / 2, 'GAME OVER', { fontSize: '64px', color: '#ff0000' }).setOrigin(0.5);
        // Future: Add a restart button or transition to a Game Over scene
    }

    /**
     * Handles the win state.
     */
    winGame() {
        this.physics.pause(); // Stop all physics
        this.ball.setVisible(false); // Hide the ball
        this.add.text(this.game.scale.width / 2, this.game.scale.height / 2, 'YOU WIN!', { fontSize: '64px', color: '#00ff00' }).setOrigin(0.5);
        // Future: Transition to a Win scene or show final score
    }
}