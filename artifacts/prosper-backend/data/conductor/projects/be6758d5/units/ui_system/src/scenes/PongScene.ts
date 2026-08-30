import Phaser from 'phaser';

export class PongScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
        const { width, height } = this.game.config;
        const gameWidth = width as number;
        const gameHeight = height as number;

        // --- Game Objects (Core Gameplay) ---
        // Walls (using invisible rectangles with physics)
        const wallThickness = 20;
        this.topWall = this.physics.add.existing(this.add.rectangle(gameWidth / 2, wallThickness / 2, gameWidth, wallThickness, 0x000000), true) as Phaser.Physics.Arcade.Image;
        this.bottomWall = this.physics.add.existing(this.add.rectangle(gameWidth / 2, gameHeight - wallThickness / 2, gameWidth, wallThickness, 0x000000), true) as Phaser.Physics.Arcade.Image;
        
        this.topWall.body!.setImmovable(true);
        this.bottomWall.body!.setImmovable(true);
        this.topWall.setVisible(false);
        this.bottomWall.setVisible(false);

        // Paddles (using rectangles with physics)
        const paddleHeight = 100;
        const paddleWidth = 20;
        const paddleColor = 0xffffff;

        this.leftPaddle = this.physics.add.existing(this.add.rectangle(50, gameHeight / 2, paddleWidth, paddleHeight, paddleColor), true) as Phaser.Physics.Arcade.Sprite;
        this.leftPaddle.body!.setImmovable(true);
        this.leftPaddle.setCollideWorldBounds(true);

        this.rightPaddle = this.physics.add.existing(this.add.rectangle(gameWidth - 50, gameHeight / 2, paddleWidth, paddleHeight, paddleColor), true) as Phaser.Physics.Arcade.Sprite;
        this.rightPaddle.body!.setImmovable(true);
        this.rightPaddle.setCollideWorldBounds(true);

        // Ball (using a circle with physics)
        const ballSize = 20;
        const ballColor = 0xffffff;
        this.ball = this.physics.add.existing(this.add.circle(gameWidth / 2, gameHeight / 2, ballSize / 2, ballColor), false) as Phaser.Physics.Arcade.Sprite;
        this.ball.setBounce(1);
        this.ball.setCollideWorldBounds(false); // Ball goes out of bounds for scoring
        this.ball.body!.setCircle(ballSize / 2); // Ensure physics body matches visual circle

        // Collisions
        this.physics.add.collider(this.ball, this.topWall);
        this.physics.add.collider(this.ball, this.bottomWall);
        this.physics.add.collider(this.ball, this.leftPaddle, this.hitPaddle, undefined, this);
        this.physics.add.collider(this.ball, this.rightPaddle, this.hitPaddle, undefined, this);

        // Input
        this.cursors = this.input.keyboard!.createCursorKeys();
        this.keyW = this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.W);
        this.keyS = this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.S);
        this.keyR = this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.R);

        // --- UI Elements ---
        this.player1Score = 0;
        this.player2Score = 0;

        this.player1ScoreText = this.add.text(gameWidth / 4, 50, '0', { fontSize: '48px', color: '#ffffff' }).setOrigin(0.5);
        this.player2ScoreText = this.add.text(gameWidth * 3 / 4, 50, '0', { fontSize: '48px', color: '#ffffff' }).setOrigin(0.5);

        this.gameOverText = this.add.text(gameWidth / 2, gameHeight / 2 - 40, '', { fontSize: '64px', color: '#ff0000' }).setOrigin(0.5).setVisible(false);
        this.restartText = this.add.text(gameWidth / 2, gameHeight / 2 + 40, 'Press R to Restart', { fontSize: '32px', color: '#ffffff' }).setOrigin(0.5).setVisible(false);

        // Start the game
        this.resetBall(true);
    }

  update(_time: number, _delta: number) {
        if (this.isGameOver) {
            if (Phaser.Input.Keyboard.JustDown(this.keyR)) {
                this.restartGame();
            }
            return;
        }

        // Paddle movement
        this.leftPaddle.body!.setVelocityY(0);
        if (this.keyW.isDown) {
            this.leftPaddle.body!.setVelocityY(-300);
        } else if (this.keyS.isDown) {
            this.leftPaddle.body!.setVelocityY(300);
        }

        this.rightPaddle.body!.setVelocityY(0);
        if (this.cursors.up.isDown) {
            this.rightPaddle.body!.setVelocityY(-300);
        } else if (this.cursors.down.isDown) {
            this.rightPaddle.body!.setVelocityY(300);
        }

        // Scoring
        if (this.ball.x < 0) {
            this.player2Score++;
            this.player2ScoreText.setText(this.player2Score.toString());
            this.checkGameOver();
            if (!this.isGameOver) {
                this.resetBall(false);
            }
        } else if (this.ball.x > this.game.config.width as number) {
            this.player1Score++;
            this.player1ScoreText.setText(this.player1Score.toString());
            this.checkGameOver();
            if (!this.isGameOver) {
                this.resetBall(true);
            }
        }
    }

    // Game objects
    private ball!: Phaser.Physics.Arcade.Sprite;
    private leftPaddle!: Phaser.Physics.Arcade.Sprite;
    private rightPaddle!: Phaser.Physics.Arcade.Sprite;
    private topWall!: Phaser.Physics.Arcade.Image;
    private bottomWall!: Phaser.Physics.Arcade.Image;

    // Input
    private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
    private keyW!: Phaser.Input.Keyboard.Key;
    private keyS!: Phaser.Input.Keyboard.Key;
    private keyR!: Phaser.Input.Keyboard.Key; // For restart

    // UI elements
    private player1Score: number = 0;
    private player2Score: number = 0;
    private player1ScoreText!: Phaser.GameObjects.Text;
    private player2ScoreText!: Phaser.GameObjects.Text;
    private gameOverText!: Phaser.GameObjects.Text;
    private restartText!: Phaser.GameObjects.Text;

    // Game state
    private isGameOver: boolean = false;
    private winningScore: number = 5; // First to 5 points wins

    constructor() {
        super('PongScene');
    }

    

    

    

    private resetBall(serveLeft: boolean) {
        const gameWidth = this.game.config.width as number;
        const gameHeight = this.game.config.height as number;

        this.ball.setPosition(gameWidth / 2, gameHeight / 2);
        this.ball.setVelocity(0);

        // Give a slight delay before serving
        this.time.delayedCall(500, () => {
            const initialSpeed = 200;
            const angle = Phaser.Math.Between(-45, 45); // Angle in degrees
            const radians = Phaser.Math.DegToRad(angle);

            let velocityX = Math.cos(radians) * initialSpeed;
            let velocityY = Math.sin(radians) * initialSpeed;

            if (!serveLeft) { // Serve right
                velocityX *= -1;
            }
            this.ball.setVelocity(velocityX, velocityY);
        }, [], this);
    }

    private hitPaddle(ball: Phaser.Physics.Arcade.Sprite, paddle: Phaser.Physics.Arcade.Sprite) {
        let diff = 0;
        if (ball.y < paddle.y) {
            // Ball is above the paddle
            diff = paddle.y - ball.y;
            ball.body!.setVelocityY(-10 * diff);
        } else if (ball.y > paddle.y) {
            // Ball is below the paddle
            diff = ball.y - paddle.y;
            ball.body!.setVelocityY(10 * diff);
        } else {
            // Ball hits the middle of the paddle
            ball.body!.setVelocityY(Phaser.Math.Between(-10, 10));
        }

        // Increase ball speed slightly on hit
        const currentSpeedX = Math.abs(ball.body!.velocity.x);
        const currentSpeedY = Math.abs(ball.body!.velocity.y);
        const newSpeedX = Math.min(currentSpeedX * 1.05, 600); // Max speed 600
        const newSpeedY = Math.min(currentSpeedY * 1.05, 600);

        ball.body!.setVelocityX(ball.body!.velocity.x > 0 ? newSpeedX : -newSpeedX);
        ball.body!.setVelocityY(ball.body!.velocity.y > 0 ? newSpeedY : -newSpeedY);
    }

    private checkGameOver() {
        if (this.player1Score >= this.winningScore) {
            this.endGame('Player 1 Wins!');
        } else if (this.player2Score >= this.winningScore) {
            this.endGame('Player 2 Wins!');
        }
    }

    private endGame(winnerText: string) {
        this.isGameOver = true;
        this.ball.setVelocity(0);
        this.gameOverText.setText(winnerText).setVisible(true);
        this.restartText.setVisible(true);
    }

    private restartGame() {
        this.isGameOver = false;
        this.player1Score = 0;
        this.player2Score = 0;
        this.player1ScoreText.setText('0');
        this.player2ScoreText.setText('0');
        this.gameOverText.setVisible(false);
        this.restartText.setVisible(false);
        this.resetBall(true); // Serve to player 1 after restart
    }
}