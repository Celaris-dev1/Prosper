import Phaser from 'phaser';

// Constants for game elements
const PADDLE_SPEED = 400;
const BALL_SPEED = 300;
const BRICK_ROWS = 5;
const BRICK_COLS = 10;
const BRICK_WIDTH = 70;
const BRICK_HEIGHT = 30;
const BRICK_PADDING = 5;
const PADDLE_WIDTH = 120;
const PADDLE_HEIGHT = 20;
const BALL_RADIUS = 10;
const INITIAL_LIVES = 3;

export default class GameScene extends Phaser.Scene {
    private paddle!: Phaser.Physics.Arcade.Image;
    private ball!: Phaser.Physics.Arcade.Image;
    private bricks!: Phaser.Physics.Arcade.StaticGroup;
    private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
    private score: number = 0;
    private scoreText!: Phaser.GameObjects.Text;
    private lives: number = INITIAL_LIVES;
    private livesText!: Phaser.GameObjects.Text;
    private gameOver: boolean = false;

    constructor() {
        super('GameScene');
    }

    preload() {
        // Load assets. Assuming 'assets' folder is at the unit root.
        this.load.image('paddle', 'assets/paddle.png');
        this.load.image('ball', 'assets/ball.png');
        this.load.image('brick', 'assets/brick.png');
    }

    create() {
        this.gameOver = false;
        this.score = 0;
        this.lives = INITIAL_LIVES;

        // Set up world bounds for physics. Ball will fall out at the bottom.
        this.physics.world.setBoundsCollision(true, true, true, false);

        // Paddle setup
        this.paddle = this.physics.add.image(this.game.scale.width / 2, this.game.scale.height - 50, 'paddle')
            .setImmovable(true) // Paddle doesn't move when hit
            .setScale(PADDLE_WIDTH / 128, PADDLE_HEIGHT / 32) // Scale to desired size (assuming 128x32 original asset)
            .setCollideWorldBounds(true); // Paddle stays within screen bounds

        // Ball setup
        this.ball = this.physics.add.image(this.game.scale.width / 2, this.game.scale.height - 100, 'ball')
            .setBounce(1) // Ball has perfect bounce
            .setCollideWorldBounds(true) // Ball bounces off world edges (except bottom)
            .setScale(BALL_RADIUS * 2 / 32); // Scale to desired size (assuming 32x32 original asset)

        this.resetBall(); // Position and launch the ball

        // Bricks setup
        this.bricks = this.physics.add.staticGroup();
        this.createBricks();

        // Physics Colliders
        this.physics.add.collider(this.ball, this.paddle, this.hitPaddle, undefined, this);
        this.physics.add.collider(this.ball, this.bricks, this.hitBrick, undefined, this);

        // Input setup
        this.cursors = this.input.keyboard!.createCursorKeys();

        // Score display
        this.scoreText = this.add.text(16, 16, 'Score: 0', { fontSize: '32px', color: '#fff' });

        // Lives display
        this.livesText = this.add.text(this.game.scale.width - 16, 16, `Lives: ${this.lives}`, { fontSize: '32px', color: '#fff' }).setOrigin(1, 0);
    }

    update() {
        if (this.gameOver) {
            return;
        }

        // Paddle movement based on arrow keys
        if (this.cursors.left.isDown) {
            this.paddle.setVelocityX(-PADDLE_SPEED);
        } else if (this.cursors.right.isDown) {
            this.paddle.setVelocityX(PADDLE_SPEED);
        } else {
            this.paddle.setVelocityX(0);
        }

        // Check if ball falls below the paddle
        if (this.ball.y > this.paddle.y + 50) {
            this.loseLife();
        }

        // Check for win condition (all bricks destroyed)
        if (this.bricks.countActive(true) === 0) {
            this.winGame();
        }
    }

    private resetBall() {
        this.ball.setPosition(this.game.scale.width / 2, this.game.scale.height - 100);
        this.ball.setVelocity(0);
        this.ball.setActive(false); // Make it inactive briefly
        this.time.delayedCall(1000, () => { // Delay before launching
            this.ball.setActive(true);
            this.ball.setVelocity(BALL_SPEED, -BALL_SPEED); // Launch ball upwards
        }, [], this);
    }

    private hitPaddle(ball: Phaser.Physics.Arcade.Image, paddle: Phaser.Physics.Arcade.Image) {
        let diff = 0;
        if (ball.x < paddle.x) {
            // Ball hit left side of the paddle
            diff = paddle.x - ball.x;
            ball.setVelocityX(-10 * diff); // Angle ball left
        } else if (ball.x > paddle.x) {
            // Ball hit right side of the paddle
            diff = ball.x - paddle.x;
            ball.setVelocityX(10 * diff); // Angle ball right
        } else {
            // Ball hit center of the paddle, add slight random X velocity
            ball.setVelocityX(2 + Math.random() * 8);
        }
    }

    private hitBrick(ball: Phaser.Physics.Arcade.Image, brick: Phaser.Physics.Arcade.Image) {
        brick.disableBody(true, true); // Hide and disable the brick

        this.score += 10; // Increase score
        this.scoreText.setText(`Score: ${this.score}`);
    }

    private createBricks() {
        // Calculate starting position for bricks to center them
        const totalBrickWidth = BRICK_COLS * (BRICK_WIDTH + BRICK_PADDING) - BRICK_PADDING;
        const startX = (this.game.scale.width - totalBrickWidth) / 2 + BRICK_WIDTH / 2;
        const startY = 50;

        for (let r = 0; r < BRICK_ROWS; r++) {
            for (let c = 0; c < BRICK_COLS; c++) {
                const x = startX + c * (BRICK_WIDTH + BRICK_PADDING);
                const y = startY + r * (BRICK_HEIGHT + BRICK_PADDING);
                this.bricks.create(x, y, 'brick')
                    .setImmovable(true) // Bricks don't move
                    .setScale(BRICK_WIDTH / 64, BRICK_HEIGHT / 32); // Scale to desired size (assuming 64x32 original asset)
            }
        }
    }

    private loseLife() {
        this.lives--;
        this.livesText.setText(`Lives: ${this.lives}`);

        if (this.lives <= 0) {
            this.endGame(false); // Game Over
        } else {
            this.resetBall(); // Reset ball for next life
        }
    }

    private winGame() {
        this.endGame(true); // Player wins
    }

    private endGame(win: boolean) {
        this.gameOver = true;
        this.physics.pause(); // Stop all physics
        this.ball.setVelocity(0);
        this.paddle.setVelocity(0);

        let message = win ? 'YOU WIN!' : 'GAME OVER!';
        let color = win ? '#0f0' : '#f00';

        // Display win/lose message
        this.add.text(this.game.scale.width / 2, this.game.scale.height / 2, message, {
            fontSize: '64px',
            color: color,
            backgroundColor: '#000',
            padding: { x: 20, y: 10 }
        }).setOrigin(0.5);

        // Restart game on click
        this.input.once('pointerdown', () => {
            this.scene.restart();
        });
    }
}