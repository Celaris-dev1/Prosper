import Phaser from 'phaser';

const GRID_SIZE = 20;
const CELL_SIZE = 32;
const WIDTH = GRID_SIZE * CELL_SIZE;
const HEIGHT = GRID_SIZE * CELL_SIZE;
const INITIAL_SPEED = 200;
const MIN_SPEED = 80;
const SPEED_DECREMENT = 5;

interface Point {
    x: number;
    y: number;
}

export default class GameScene extends Phaser.Scene {
    private snake: Point[] = [];
    private direction: Point = { x: 1, y: 0 };
    private nextDirection: Point = { x: 1, y: 0 };
    private food: Point | null = null;
    private score = 0;
    private speed = INITIAL_SPEED;
    private gameOver = false;
    private moveTimer: Phaser.Time.TimerEvent | null = null;
    private scoreText: Phaser.GameObjects.Text | null = null;
    private gameOverText: Phaser.GameObjects.Text | null = null;
    private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
    private wasdKeys!: {
        W: Phaser.Input.Keyboard.Key;
        A: Phaser.Input.Keyboard.Key;
        S: Phaser.Input.Keyboard.Key;
        D: Phaser.Input.Keyboard.Key;
    };

    constructor() {
        super('GameScene');
    }

    create(): void {
        this.snake = [
            { x: 10, y: 10 },
            { x: 9, y: 10 },
            { x: 8, y: 10 }
        ];
        this.direction = { x: 1, y: 0 };
        this.nextDirection = { x: 1, y: 0 };
        this.score = 0;
        this.speed = INITIAL_SPEED;
        this.gameOver = false;

        this.spawnFood();

        this.scoreText = this.add.text(10, 10, 'Score: 0', {
            fontFamily: 'Arial',
            fontSize: '20px',
            color: '#ffffff'
        });

        this.gameOverText = this.add.text(WIDTH / 2, HEIGHT / 2, '', {
            fontFamily: 'Arial',
            fontSize: '32px',
            color: '#ff0000'
        }).setOrigin(0.5).setVisible(false);

        this.cursors = this.input.keyboard!.createCursorKeys();
        this.wasdKeys = {
            W: this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.W),
            A: this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.A),
            S: this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.S),
            D: this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.D)
        };

        this.input.keyboard!.on('keydown-SPACE', () => {
            if (this.gameOver) {
                this.scene.restart();
            }
        });

        this.startMoveTimer();
    }

    update(): void {
        if (this.gameOver) return;

        // Handle input
        if (this.cursors.left.isDown || this.wasdKeys.A.isDown) {
            this.setDirection(-1, 0);
        } else if (this.cursors.right.isDown || this.wasdKeys.D.isDown) {
            this.setDirection(1, 0);
        } else if (this.cursors.up.isDown || this.wasdKeys.W.isDown) {
            this.setDirection(0, -1);
        } else if (this.cursors.down.isDown || this.wasdKeys.S.isDown) {
            this.setDirection(0, 1);
        }
    }

    private setDirection(x: number, y: number): void {
        // Prevent reversing
        if (this.direction.x === -x && this.direction.y === -y) return;
        this.nextDirection = { x, y };
    }

    private startMoveTimer(): void {
        this.moveTimer = this.time.addEvent({
            delay: this.speed,
            callback: this.moveSnake,
            callbackScope: this,
            loop: true
        });
    }

    private moveSnake(): void {
        if (this.gameOver) return;

        this.direction = { ...this.nextDirection };

        const head = this.snake[0];
        const newHead: Point = {
            x: head.x + this.direction.x,
            y: head.y + this.direction.y
        };

        // Check wall collision
        if (newHead.x < 0 || newHead.x >= GRID_SIZE || newHead.y < 0 || newHead.y >= GRID_SIZE) {
            this.endGame();
            return;
        }

        // Check self collision
        if (this.snake.some(segment => segment.x === newHead.x && segment.y === newHead.y)) {
            this.endGame();
            return;
        }

        this.snake.unshift(newHead);

        // Check food
        if (this.food && newHead.x === this.food.x && newHead.y === this.food.y) {
            this.score += 10;
            this.scoreText?.setText(`Score: ${this.score}`);
            this.spawnFood();
            this.increaseSpeed();
        } else {
            this.snake.pop();
        }

        this.drawSnake();
    }

    private spawnFood(): void {
        let valid = false;
        while (!valid) {
            const x = Phaser.Math.Between(0, GRID_SIZE - 1);
            const y = Phaser.Math.Between(0, GRID_SIZE - 1);
            if (!this.snake.some(segment => segment.x === x && segment.y === y)) {
                this.food = { x, y };
                valid = true;
            }
        }
        this.drawFood();
    }

    private drawSnake(): void {
        this.children.list
            .filter(child => child instanceof Phaser.GameObjects.Rectangle)
            .forEach(child => child.destroy());

        this.snake.forEach((segment, index) => {
            const color = index === 0 ? 0x00ff00 : 0x00aa00;
            this.add.rectangle(
                segment.x * CELL_SIZE + CELL_SIZE / 2,
                segment.y * CELL_SIZE + CELL_SIZE / 2,
                CELL_SIZE - 2,
                CELL_SIZE - 2,
                color
            );
        });
    }

    private drawFood(): void {
        if (!this.food) return;
        this.children.list
            .filter(child => child instanceof Phaser.GameObjects.Arc)
            .forEach(child => child.destroy());

        this.add.circle(
            this.food.x * CELL_SIZE + CELL_SIZE / 2,
            this.food.y * CELL_SIZE + CELL_SIZE / 2,
            CELL_SIZE / 2 - 2,
            0xff0000
        );
    }

    private increaseSpeed(): void {
        this.speed = Math.max(MIN_SPEED, this.speed - SPEED_DECREMENT);
        this.moveTimer?.remove();
        this.startMoveTimer();
    }

    private endGame(): void {
        this.gameOver = true;
        this.moveTimer?.remove();
        this.gameOverText?.setText('GAME OVER\nPress SPACE to restart').setVisible(true);
    }
}