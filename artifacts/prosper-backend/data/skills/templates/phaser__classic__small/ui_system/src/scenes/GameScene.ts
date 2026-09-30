import Phaser from 'phaser';

export class GameScene extends Phaser.Scene {  preload() {
    this.load.image('hint_snake_head', 'asset_manifest/assets/downloaded/hint_snake_head/WinScreen.png');
    this.load.image('hint_snake_body', 'asset_manifest/assets/downloaded/hint_snake_body/SneckoCreature_0.PNG');
    this.load.image('hint_apple', 'asset_manifest/assets/downloaded/hint_apple/sprite_0.png');
    this.load.image('hint_background_tile', 'asset_manifest/assets/downloaded/hint_background_tile/dirt-tiles.png');
    this.load.image('hint_grid_overlay', 'asset_manifest/assets/downloaded/hint_grid_overlay/gms_16autotile_template.png');
  }

  create() {
        this.boardWidth = this.gridSize * this.tileSize;
        this.boardHeight = this.gridSize * this.tileSize;
        this.boardOffsetX = (this.scale.width - this.boardWidth) / 2;
        this.boardOffsetY = (this.scale.height - this.boardHeight) / 2;

        // Draw board background
        this.add.rectangle(this.scale.width / 2, this.scale.height / 2, this.boardWidth, this.boardHeight, 0x0f0f23);

        // Initialize snake
        this.snake = [];
        for (let i = 0; i < 3; i++) {
            const x = this.boardOffsetX + (10 - i) * this.tileSize + this.tileSize / 2;
            const y = this.boardOffsetY + 10 * this.tileSize + this.tileSize / 2;
            const seg = this.add.rectangle(x, y, this.tileSize - 2, this.tileSize - 2, 0x66ccff);
            this.snake.push(seg);
        }

        // Spawn apple
        this.spawnApple();

        // Score text
        this.scoreText = this.add.text(10, 10, 'Score: 0', { fontSize: '20px', color: '#fff' });

        // Game over text (hidden)
        this.gameOverText = this.add.text(this.scale.width / 2, this.scale.height / 2, 'GAME OVER\nPress SPACE to restart', { fontSize: '32px', color: '#ff0000', align: 'center' }).setOrigin(0.5);
        this.gameOverText.setVisible(false);

        // Input
        this.cursors = this.input.keyboard.createCursorKeys();
        this.wasd = {
            W: this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.W),
            A: this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.A),
            S: this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.S),
            D: this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.D),
        };

        // Reset state
        this.score = 0;
        this.gameOver = false;
        this.direction = new Phaser.Math.Vector2(1, 0);
        this.nextDirection = new Phaser.Math.Vector2(1, 0);
        this.moveTimer = 0;
    }

  update(_time: number, _delta: number) {
        if (this.gameOver) {
            if (Phaser.Input.Keyboard.JustDown(this.cursors.space)) {
                this.scene.restart();
            }
            return;
        }

        // Handle input
        if (Phaser.Input.Keyboard.JustDown(this.cursors.up) || Phaser.Input.Keyboard.JustDown(this.wasd.W)) {
            if (this.direction.y !== 1) this.nextDirection = new Phaser.Math.Vector2(0, -1);
        } else if (Phaser.Input.Keyboard.JustDown(this.cursors.down) || Phaser.Input.Keyboard.JustDown(this.wasd.S)) {
            if (this.direction.y !== -1) this.nextDirection = new Phaser.Math.Vector2(0, 1);
        } else if (Phaser.Input.Keyboard.JustDown(this.cursors.left) || Phaser.Input.Keyboard.JustDown(this.wasd.A)) {
            if (this.direction.x !== 1) this.nextDirection = new Phaser.Math.Vector2(-1, 0);
        } else if (Phaser.Input.Keyboard.JustDown(this.cursors.right) || Phaser.Input.Keyboard.JustDown(this.wasd.D)) {
            if (this.direction.x !== -1) this.nextDirection = new Phaser.Math.Vector2(1, 0);
        }

        // Move on timer
        this.moveTimer += _delta;
        if (this.moveTimer >= this.moveInterval) {
            this.moveTimer -= this.moveInterval;
            this.moveSnake();
        }
    }

    private snake: Phaser.GameObjects.Rectangle[] = [];
    private direction: Phaser.Math.Vector2 = new Phaser.Math.Vector2(1, 0);
    private nextDirection: Phaser.Math.Vector2 = new Phaser.Math.Vector2(1, 0);
    private apple: Phaser.GameObjects.Rectangle;
    private scoreText: Phaser.GameObjects.Text;
    private gameOverText: Phaser.GameObjects.Text;
    private score = 0;
    private gameOver = false;
    private moveTimer = 0;
    private moveInterval = 100; // ms
    private gridSize = 20;
    private tileSize = 20;
    private boardWidth: number;
    private boardHeight: number;
    private boardOffsetX: number;
    private boardOffsetY: number;
    private cursors: Phaser.Types.Input.Keyboard.CursorKeys;
    private wasd: { [key: string]: Phaser.Input.Keyboard.Key };

    constructor() {
        super('GameScene');
    }

    

    

    

    private moveSnake() {
        this.direction = this.nextDirection.clone();

        // Compute new head position
        const head = this.snake[0];
        const headX = head.x;
        const headY = head.y;
        const newX = headX + this.direction.x * this.tileSize;
        const newY = headY + this.direction.y * this.tileSize;

        // Check wall collision
        if (newX < this.boardOffsetX || newX >= this.boardOffsetX + this.boardWidth ||
            newY < this.boardOffsetY || newY >= this.boardOffsetY + this.boardHeight) {
            this.endGame();
            return;
        }

        // Check self collision (skip tail if moving, but we'll check all)
        for (let i = 0; i < this.snake.length; i++) {
            const seg = this.snake[i];
            if (seg.x === newX && seg.y === newY) {
                this.endGame();
                return;
            }
        }

        // Add new head
        const newHead = this.add.rectangle(newX, newY, this.tileSize - 2, this.tileSize - 2, 0x66ccff);
        this.snake.unshift(newHead);

        // Check apple
        if (newX === this.apple.x && newY === this.apple.y) {
            this.score++;
            this.scoreText.setText(`Score: ${this.score}`);
            this.apple.destroy();
            this.spawnApple();
            // Don't remove tail (growth)
        } else {
            // Remove tail
            const tail = this.snake.pop();
            tail.destroy();
        }
    }

    private spawnApple() {
        let x, y;
        do {
            const col = Phaser.Math.Between(0, this.gridSize - 1);
            const row = Phaser.Math.Between(0, this.gridSize - 1);
            x = this.boardOffsetX + col * this.tileSize + this.tileSize / 2;
            y = this.boardOffsetY + row * this.tileSize + this.tileSize / 2;
        } while (this.snake.some(seg => seg.x === x && seg.y === y));

        this.apple = this.add.rectangle(x, y, this.tileSize - 2, this.tileSize - 2, 0xff6666);
    }

    private endGame() {
        this.gameOver = true;
        this.gameOverText.setVisible(true);
    }
}