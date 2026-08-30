import Phaser from 'phaser';

export default class GameScene extends Phaser.Scene {
    constructor() {
        super('GameScene');
    }

    create() {
        // Game constants
        this.paddleWidth = 120;
        this.paddleHeight = 20;
        this.ballRadius = 10;
        this.brickRows = 5;
        this.brickCols = 8;
        this.brickWidth = 60;
        this.brickHeight = 20;
        this.brickPadding = 10;
        this.brickOffsetTop = 50;
        this.brickOffsetLeft = (this.scale.width - (this.brickCols * (this.brickWidth + this.brickPadding) - this.brickPadding)) / 2;
        this.score = 0;
        this.lives = 3;
        this.gameOver = false;

        // Create paddle
        this.paddle = this.add.rectangle(this.scale.width / 2, this.scale.height - 30, this.paddleWidth, this.paddleHeight, 0xffffff);
        this.physics.add.existing(this.paddle);
        this.paddle.body.setImmovable(true);
        this.paddle.body.setCollideWorldBounds(true);

        // Create ball
        this.ball = this.add.circle(this.scale.width / 2, this.scale.height - 50, this.ballRadius, 0xff0000);
        this.physics.add.existing(this.ball);
        this.ball.body.setCollideWorldBounds(true);
        this.ball.body.setBounce(1, 1);
        this.ball.body.setVelocity(200, -200);

        // Create bricks
        this.bricks = this.physics.add.staticGroup();
        for (let row = 0; row < this.brickRows; row++) {
            for (let col = 0; col < this.brickCols; col++) {
                const x = this.brickOffsetLeft + col * (this.brickWidth + this.brickPadding) + this.brickWidth / 2;
                const y = this.brickOffsetTop + row * (this.brickHeight + this.brickPadding) + this.brickHeight / 2;
                const brick = this.add.rectangle(x, y, this.brickWidth, this.brickHeight, 0x00ff00);
                this.physics.add.existing(brick, true);
                this.bricks.add(brick);
            }
        }

        // Input
        this.cursors = this.input.keyboard.createCursorKeys();

        // Collisions
        this.physics.add.collider(this.ball, this.paddle, this.hitPaddle, null, this);
        this.physics.add.collider(this.ball, this.bricks, this.hitBrick, null, this);

        // UI
        this.scoreText = this.add.text(10, 10, 'Score: 0', { fontSize: '20px', fill: '#fff' });
        this.livesText = this.add.text(this.scale.width - 100, 10, 'Lives: 3', { fontSize: '20px', fill: '#fff' });

        // Game over text (hidden)
        this.gameOverText = this.add.text(this.scale.width / 2, this.scale.height / 2, '', { fontSize: '48px', fill: '#fff' }).setOrigin(0.5);
        this.gameOverText.setVisible(false);
    }

    update() {
        if (this.gameOver) return;

        // Move paddle
        if (this.cursors.left.isDown) {
            this.paddle.x -= 5;
        } else if (this.cursors.right.isDown) {
            this.paddle.x += 5;
        }

        // Ball out of bounds
        if (this.ball.y > this.scale.height + this.ballRadius) {
            this.loseLife();
        }

        // Win condition
        if (this.bricks.countActive() === 0) {
            this.winGame();
        }
    }

    hitPaddle(ball, paddle) {
        const diff = ball.x - paddle.x;
        const ratio = diff / (this.paddleWidth / 2);
        const angle = ratio * 60 * (Math.PI / 180);
        const speed = Math.sqrt(ball.body.velocity.x ** 2 + ball.body.velocity.y ** 2);
        ball.body.setVelocity(Math.sin(angle) * speed, -Math.cos(angle) * speed);
    }

    hitBrick(ball, brick) {
        brick.destroy();
        this.score += 10;
        this.scoreText.setText('Score: ' + this.score);
    }

    loseLife() {
        this.lives--;
        this.livesText.setText('Lives: ' + this.lives);
        if (this.lives <= 0) {
            this.gameOver = true;
            this.gameOverText.setText('Game Over\nClick to Restart');
            this.gameOverText.setVisible(true);
            this.input.once('pointerdown', () => this.scene.restart());
        } else {
            this.ball.setPosition(this.scale.width / 2, this.scale.height - 50);
            this.ball.body.setVelocity(200, -200);
        }
    }

    winGame() {
        this.gameOver = true;
        this.gameOverText.setText('You Win!\nClick to Restart');
        this.gameOverText.setVisible(true);
        this.input.once('pointerdown', () => this.scene.restart());
    }
}