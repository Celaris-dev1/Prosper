import Phaser from 'phaser';

/**
 * The main Pong game scene. Handles all game logic, physics, input, and UI.
 */
export class PongScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
        this.gameOver = false;
        this.leftScore = 0;
        this.rightScore = 0;

        // Set world bounds
        this.physics.world.setBoundsCollision(true, true, true, true); // Left, Right, Up, Down

        // Create paddles
        this.leftPaddle = this.physics.add.sprite(50, this.sys.game.canvas.height / 2, 'paddle')
            .setDisplaySize(20, 100)
            .setImmovable(true)
            .setCollideWorldBounds(true)
            .setTint(0x00ff00); // Green paddle
        this.leftPaddle.body!.setOffset(-10, -50); // Adjust physics body to match display size

        this.rightPaddle = this.physics.add.sprite(this.sys.game.canvas.width - 50, this.sys.game.canvas.height / 2, 'paddle')
            .setDisplaySize(20, 100)
            .setImmovable(true)
            .setCollideWorldBounds(true)
            .setTint(0xff0000); // Red paddle
        this.rightPaddle.body!.setOffset(-10, -50); // Adjust physics body to match display size

        // Create ball
        this.ball = this.physics.add.sprite(this.sys.game.canvas.width / 2, this.sys.game.canvas.height / 2, 'ball')
            .setDisplaySize(20, 20) // Make it a 20x20 square for simplicity
            .setBounce(1, 1) // Full bounce
            .setCollideWorldBounds(true)
            .setVelocity(this.getRandomInitialVelocity(), this.getRandomInitialVelocity())
            .setTint(0xffffff); // White ball
        this.ball.body!.setCircle(10); // Set physics body as a circle with radius 10

        // Add colliders
        this.physics.add.collider(this.ball, this.leftPaddle, this.hitPaddle, undefined, this);
        this.physics.add.collider(this.ball, this.rightPaddle, this.hitPaddle, undefined, this);

        // Create score text
        this.leftScoreText = this.add.text(this.sys.game.canvas.width / 4, 50, '0', {
            fontSize: '48px',
            color: '#00ff00'
        }).setOrigin(0.5);

        this.rightScoreText = this.add.text(this.sys.game.canvas.width * 3 / 4, 50, '0', {
            fontSize: '48px',
            color: '#ff0000'
        }).setOrigin(0.5);

        // Create game over text (initially hidden)
        this.gameOverText = this.add.text(this.sys.game.canvas.width / 2, this.sys.game.canvas.height / 2, 'Game Over!', {
            fontSize: '64px',
            color: '#ffff00'
        }).setOrigin(0.5).setVisible(false);

        // Input setup
        this.cursors = this.input.keyboard!.createCursorKeys();
        this.wKey = this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.W);
        this.sKey = this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.S);
    }

  update(_time: number, _delta: number) {
        if (this.gameOver) {
            return;
        }

        // Left paddle movement (W/S)
        if (this.wKey.isDown) {
            this.leftPaddle.setVelocityY(-300);
        } else if (this.sKey.isDown) {
            this.leftPaddle.setVelocityY(300);
        } else {
            this.leftPaddle.setVelocityY(0);
        }

        // Right paddle movement (Up/Down arrow keys)
        if (this.cursors.up.isDown) {
            this.rightPaddle.setVelocityY(-300);
        } else if (this.cursors.down.isDown) {
            this.rightPaddle.setVelocityY(300);
        } else {
            this.rightPaddle.setVelocityY(0);
        }

        // Check for scoring
        if (this.ball.x < 0) {
            this.rightScore++;
            this.rightScoreText.setText(this.rightScore.toString());
            this.resetBall(1); // Ball goes to player 1 (right)
            this.checkGameOver();
        } else if (this.ball.x > this.sys.game.canvas.width) {
            this.leftScore++;
            this.leftScoreText.setText(this.leftScore.toString());
            this.resetBall(-1); // Ball goes to player 2 (left)
            this.checkGameOver();
        }
    }

    // Game objects
    private ball!: Phaser.Physics.Arcade.Sprite;
    private leftPaddle!: Phaser.Physics.Arcade.Sprite;
    private rightPaddle!: Phaser.Physics.Arcade.Sprite;

    // Score
    private leftScore: number = 0;
    private rightScore: number = 0;
    private leftScoreText!: Phaser.GameObjects.Text;
    private rightScoreText!: Phaser.GameObjects.Text;
    private gameOverText!: Phaser.GameObjects.Text;

    // Input
    private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
    private wKey!: Phaser.Input.Keyboard.Key;
    private sKey!: Phaser.Input.Keyboard.Key;

    // Game state
    private gameOver: boolean = false;
    private winningScore: number = 5; // First to 5 points wins

    constructor() {
        super('PongScene');
    }

    

    

    

    /**
     * Generates a random initial velocity for the ball, ensuring it's not too slow.
     * @returns A random velocity value.
     */
    private getRandomInitialVelocity(): number {
        let velocity = Phaser.Math.Between(150, 250);
        return Phaser.Math.Between(0, 1) === 0 ? velocity : -velocity;
    }

    /**
     * Resets the ball to the center and gives it a new random velocity.
     * @param direction -1 for left, 1 for right initial direction.
     */
    private resetBall(direction: number) {
        this.ball.setPosition(this.sys.game.canvas.width / 2, this.sys.game.canvas.height / 2);
        this.ball.setVelocity(direction * this.getRandomInitialVelocity(), this.getRandomInitialVelocity());
    }

    /**
     * Callback when the ball hits a paddle. Adjusts ball velocity for more dynamic play.
     * @param ball The ball sprite.
     * @param paddle The paddle sprite.
     */
    private hitPaddle(ball: Phaser.Physics.Arcade.Sprite, paddle: Phaser.Physics.Arcade.Sprite) {
        const diff = ball.y - paddle.y;
        const newVelocityY = diff * 10; // Adjust vertical velocity based on where it hit the paddle
        ball.setVelocityY(newVelocityY);

        // Increase ball speed slightly after each hit
        const currentSpeedX = Math.abs(ball.body!.velocity.x);
        const newSpeedX = Math.min(currentSpeedX * 1.05, 600); // Cap max speed
        ball.setVelocityX(ball.body!.velocity.x > 0 ? newSpeedX : -newSpeedX);
    }

    /**
     * Checks if either player has reached the winning score and ends the game.
     */
    private checkGameOver() {
        if (this.leftScore >= this.winningScore || this.rightScore >= this.winningScore) {
            this.gameOver = true;
            this.ball.setVelocity(0, 0);
            this.ball.setVisible(false);
            this.leftPaddle.setVelocityY(0);
            this.rightPaddle.setVelocityY(0);

            let winnerText = '';
            if (this.leftScore >= this.winningScore) {
                winnerText = 'Player 1 Wins!';
                this.gameOverText.setColor('#00ff00');
            } else {
                winnerText = 'Player 2 Wins!';
                this.gameOverText.setColor('#ff0000');
            }
            this.gameOverText.setText(winnerText).setVisible(true);

            // Optionally, add a restart mechanism
            this.time.delayedCall(3000, () => {
                this.scene.restart();
            }, [], this);
        }
    }
}