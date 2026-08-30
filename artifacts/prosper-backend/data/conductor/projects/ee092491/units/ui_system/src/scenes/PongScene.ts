import Phaser from 'phaser';

export class PongScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
        this.gameOver = false;
        this.scoreLeft = 0;
        this.scoreRight = 0;

        const gameWidth = this.sys.game.config.width as number;
        const gameHeight = this.sys.game.config.height as number;

        // Set world bounds
        this.physics.world.setBounds(0, 0, gameWidth, gameHeight);

        // Create paddles
        this.leftPaddle = this.physics.add.sprite(50, gameHeight / 2, 'paddle')
            .setDisplaySize(20, 100)
            .setImmovable(true)
            .setCollideWorldBounds(true)
            .setTint(0x00ff00); // Green paddle
        this.leftPaddle.body!.setOffset(-10, -50); // Adjust physics body if sprite is not centered

        this.rightPaddle = this.physics.add.sprite(gameWidth - 50, gameHeight / 2, 'paddle')
            .setDisplaySize(20, 100)
            .setImmovable(true)
            .setCollideWorldBounds(true)
            .setTint(0xff0000); // Red paddle
        this.rightPaddle.body!.setOffset(-10, -50); // Adjust physics body

        // Create ball
        this.ball = this.physics.add.sprite(gameWidth / 2, gameHeight / 2, 'ball')
            .setDisplaySize(16, 16)
            .setBounce(1, 1) // Perfect bounce
            .setCollideWorldBounds(true); // Collide with top/bottom walls
        this.ball.body!.onWorldBounds = true; // Enable world bounds event for scoring
        this.ball.setTint(0xffffff); // White ball

        // Disable collision with left/right world bounds for the ball, we handle scoring manually
        // The `setCollideWorldBounds(true)` above still makes it trigger the event.
        // We only want it to bounce off top/bottom.
        // Phaser's setCollideWorldBounds(true) applies to all 4 sides.
        // We'll use the worldbounds event to detect left/right hits for scoring.
        // For actual bouncing, we rely on setBounce(1,1) and the default collision.

        // Add colliders
        this.physics.add.collider(this.ball, this.leftPaddle, this.hitPaddle, undefined, this);
        this.physics.add.collider(this.ball, this.rightPaddle, this.hitPaddle, undefined, this);

        // Listen for world bounds events
        this.physics.world.on('worldbounds', this.handleWorldBounds, this);

        // Initialize score text
        this.scoreText = this.add.text(gameWidth / 2, 50, 'Score: 0 - 0', {
            fontSize: '32px',
            color: '#ffffff'
        }).setOrigin(0.5);

        // Input setup
        this.cursors = this.input.keyboard!.createCursorKeys();
        this.leftPaddleKeys = this.input.keyboard!.addKeys({
            W: Phaser.Input.Keyboard.KeyCodes.W,
            S: Phaser.Input.Keyboard.KeyCodes.S
        }) as { W: Phaser.Input.Keyboard.Key, S: Phaser.Input.Keyboard.Key };

        // Start the game
        this.resetBall(true); // Start ball towards right paddle
    }

  update(_time: number, _delta: number) {
        if (this.gameOver) {
            return;
        }

        // Left paddle movement
        if (this.leftPaddleKeys.W.isDown) {
            this.leftPaddle.setVelocityY(-this.paddleSpeed);
        } else if (this.leftPaddleKeys.S.isDown) {
            this.leftPaddle.setVelocityY(this.paddleSpeed);
        } else {
            this.leftPaddle.setVelocityY(0);
        }

        // Right paddle movement
        if (this.cursors.up?.isDown) {
            this.rightPaddle.setVelocityY(-this.paddleSpeed);
        } else if (this.cursors.down?.isDown) {
            this.rightPaddle.setVelocityY(this.paddleSpeed);
        } else {
            this.rightPaddle.setVelocityY(0);
        }
    }

    private ball!: Phaser.Physics.Arcade.Sprite;
    private leftPaddle!: Phaser.Physics.Arcade.Sprite;
    private rightPaddle!: Phaser.Physics.Arcade.Sprite;
    private scoreText!: Phaser.GameObjects.Text;

    private scoreLeft: number = 0;
    private scoreRight: number = 0;
    private paddleSpeed: number = 300;
    private ballSpeed: number = 300;
    private gameOver: boolean = false;

    // Input keys for paddles
    private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
    private leftPaddleKeys!: { W: Phaser.Input.Keyboard.Key, S: Phaser.Input.Keyboard.Key };

    constructor() {
        super('PongScene');
    }

    

    

    

    private resetBall(serveRight: boolean) {
        const gameWidth = this.sys.game.config.width as number;
        const gameHeight = this.sys.game.config.height as number;

        this.ball.setPosition(gameWidth / 2, gameHeight / 2);
        this.ball.setVelocity(0);

        // Give the ball a random initial angle
        let angle = Phaser.Math.Between(-45, 45); // Angle in degrees
        if (!serveRight) {
            angle += 180; // Serve to the left
        }

        this.physics.velocityFromAngle(angle, this.ballSpeed, this.ball.body!.velocity);
    }

    private hitPaddle(ball: Phaser.Physics.Arcade.Sprite, paddle: Phaser.Physics.Arcade.Sprite) {
        // Increase ball speed slightly on hit
        this.ballSpeed += 10;
        this.ball.body!.velocity.normalize().scale(this.ballSpeed);

        // Add spin based on where the ball hit the paddle
        const diff = ball.y - paddle.y;
        if (paddle === this.leftPaddle) {
            this.ball.setVelocityY(this.ball.body!.velocity.y + diff * 10);
        } else {
            this.ball.setVelocityY(this.ball.body!.velocity.y + diff * 10);
        }
    }

    private handleWorldBounds(body: Phaser.Physics.Arcade.Body, up: boolean, down: boolean, left: boolean, right: boolean) {
        if (body === this.ball.body) {
            if (left) {
                this.scoreRight++;
                this.updateScoreDisplay();
                this.checkGameOver();
                if (!this.gameOver) {
                    this.resetBall(true); // Scored on left, reset for right player
                }
            } else if (right) {
                this.scoreLeft++;
                this.updateScoreDisplay();
                this.checkGameOver();
                if (!this.gameOver) {
                    this.resetBall(false); // Scored on right, reset for left player
                }
            }
            // Top and bottom bounds are handled by setBounce(1,1)
        }
    }

    private updateScoreDisplay() {
        this.scoreText.setText(`Score: ${this.scoreLeft} - ${this.scoreRight}`);
    }

    private checkGameOver() {
        const winningScore = 5; // First to 5 points wins
        if (this.scoreLeft >= winningScore || this.scoreRight >= winningScore) {
            this.gameOver = true;
            this.ball.setVelocity(0);
            this.leftPaddle.setVelocityY(0);
            this.rightPaddle.setVelocityY(0);

            const gameWidth = this.sys.game.config.width as number;
            const gameHeight = this.sys.game.config.height as number;

            let winnerText = '';
            if (this.scoreLeft >= winningScore) {
                winnerText = 'Left Player Wins!';
            } else {
                winnerText = 'Right Player Wins!';
            }

            this.add.text(gameWidth / 2, gameHeight / 2 - 50, 'GAME OVER', {
                fontSize: '64px',
                color: '#ffffff'
            }).setOrigin(0.5);
            this.add.text(gameWidth / 2, gameHeight / 2 + 20, winnerText, {
                fontSize: '48px',
                color: '#ffffff'
            }).setOrigin(0.5);

            this.add.text(gameWidth / 2, gameHeight / 2 + 100, 'Press any key to restart', {
                fontSize: '24px',
                color: '#aaaaaa'
            }).setOrigin(0.5);

            this.input.keyboard!.once('keydown', () => {
                this.scene.restart();
            });
        }
    }
}