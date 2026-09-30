import Phaser from 'phaser';

const GRID_SIZE = 20;
const TILE_SIZE = 32;
const BOARD_PIXELS = GRID_SIZE * TILE_SIZE; // 640

interface Point {
  x: number;
  y: number;
}

export class GameScene extends Phaser.Scene {  preload() {
    this.load.image('hint_snake_head', 'asset_manifest/assets/downloaded/hint_snake_head/WinScreen.png');
    this.load.image('hint_snake_body', 'asset_manifest/assets/downloaded/hint_snake_body/SneckoCreature_0.PNG');
    this.load.image('hint_apple', 'asset_manifest/assets/downloaded/hint_apple/sprite_0.png');
    this.load.image('hint_background_tile', 'asset_manifest/assets/downloaded/hint_background_tile/dirt-tiles.png');
    this.load.image('hint_grid_overlay', 'asset_manifest/assets/downloaded/hint_grid_overlay/gms_16autotile_template.png');
  }

  create() {
    // Board background.
    this.add.rectangle(BOARD_PIXELS / 2, BOARD_PIXELS / 2, BOARD_PIXELS, BOARD_PIXELS, 0x1a1a2e);

    // Faint grid lines.
    const lines = this.add.graphics();
    lines.lineStyle(1, 0x2d2d44, 0.6);
    for (let i = 1; i < GRID_SIZE; i++) {
      lines.lineBetween(i * TILE_SIZE, 0, i * TILE_SIZE, BOARD_PIXELS);
      lines.lineBetween(0, i * TILE_SIZE, BOARD_PIXELS, i * TILE_SIZE);
    }

    // Occupancy grid for collision + apple spawning.
    this.grid = Array.from({ length: GRID_SIZE }, () => Array<boolean>(GRID_SIZE).fill(false));

    // Snake: 3 segments, head at (9,10) moving right.
    const startX = 9;
    const startY = 10;
    this.snake = [];
    for (let i = 0; i < 3; i++) {
      const seg = this.add.rectangle(
        (startX - i) * TILE_SIZE + TILE_SIZE / 2,
        startY * TILE_SIZE + TILE_SIZE / 2,
        TILE_SIZE - 2,
        TILE_SIZE - 2,
        0x66ccff
      );
      this.snake.push(seg);
      this.grid[startY][startX - i] = true;
    }
    this.direction = { x: 1, y: 0 };
    this.directionQueue = [];

    // Input: arrows + WASD, restart keys.
    this.cursors = this.input.keyboard.createCursorKeys();
    this.wasd = {
      w: this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.W),
      a: this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.A),
      s: this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.S),
      d: this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.D),
    };
    this.input.keyboard.on('keydown-R', () => this.restart());
    this.input.keyboard.on('keydown-ENTER', () => this.restart());

    // UI.
    this.scoreText = this.add.text(12, 12, 'Score: 0', {
      fontSize: '18px',
      color: '#ffffff',
      fontFamily: 'monospace',
    });
    this.statusText = this.add
      .text(BOARD_PIXELS / 2, BOARD_PIXELS / 2, '', {
        fontSize: '36px',
        color: '#ff4444',
        fontStyle: 'bold',
        fontFamily: 'monospace',
      })
      .setOrigin(0.5)
      .setVisible(false);

    this.score = 0;
    this.gameOver = false;
    this.won = false;
    this.moveTimer = 0;
    this.moveInterval = 150;

    this.spawnApple();
  }

  update(_time: number, _delta: number) {
    if (this.gameOver || this.won) {
      return;
    }

    this.pollInput();

    this.moveTimer += _delta;
    if (this.moveTimer >= this.moveInterval) {
      this.moveTimer -= this.moveInterval;
      this.step();
    }
  }

  private snake: Phaser.GameObjects.Rectangle[] = [];
  private direction: Point = { x: 1, y: 0 };
  private directionQueue: Point[] = [];
  private apple: Phaser.GameObjects.Rectangle | null = null;
  private appleX = -1;
  private appleY = -1;
  private scoreText: Phaser.GameObjects.Text | null = null;
  private statusText: Phaser.GameObjects.Text | null = null;
  private cursors: Phaser.Types.Input.Keyboard.CursorKeys | null = null;
  private wasd: Record<string, Phaser.Input.Keyboard.Key> = {};
  private grid: boolean[][] = [];
  private score = 0;
  private gameOver = false;
  private won = false;
  private moveTimer = 0;
  private moveInterval = 150; // ms per snake step

  constructor() {
    super('GameScene');
  }

  

  

  

  private pollInput() {
    if (!this.cursors) {
      return;
    }
    const up = this.cursors.up.isDown || this.wasd.w.isDown;
    const down = this.cursors.down.isDown || this.wasd.s.isDown;
    const left = this.cursors.left.isDown || this.wasd.a.isDown;
    const right = this.cursors.right.isDown || this.wasd.d.isDown;

    if (up) {
      this.queueDirection(0, -1);
    } else if (down) {
      this.queueDirection(0, 1);
    } else if (left) {
      this.queueDirection(-1, 0);
    } else if (right) {
      this.queueDirection(1, 0);
    }
  }

  private queueDirection(x: number, y: number) {
    const last = this.directionQueue.length
      ? this.directionQueue[this.directionQueue.length - 1]
      : this.direction;
    // Ignore same direction and 180-degree reversals.
    if ((x === last.x && y === last.y) || (x === -last.x && y === -last.y)) {
      return;
    }
    if (this.directionQueue.length < 3) {
      this.directionQueue.push({ x, y });
    }
  }

  private step() {
    if (this.directionQueue.length) {
      this.direction = this.directionQueue.shift()!;
    }

    const head = this.snake[0];
    const headX = Math.round((head.x - TILE_SIZE / 2) / TILE_SIZE);
    const headY = Math.round((head.y - TILE_SIZE / 2) / TILE_SIZE);
    const newX = headX + this.direction.x;
    const newY = headY + this.direction.y;

    // Wall collision -> lose.
    if (newX < 0 || newX >= GRID_SIZE || newY < 0 || newY >= GRID_SIZE) {
      this.endGame(false);
      return;
    }

    const growing = this.apple !== null && newX === this.appleX && newY === this.appleY;

    // Self collision. The tail cell is only safe when the tail is about to move
    // (i.e. not growing this step).
    const tail = this.snake[this.snake.length - 1];
    const tailX = Math.round((tail.x - TILE_SIZE / 2) / TILE_SIZE);
    const tailY = Math.round((tail.y - TILE_SIZE / 2) / TILE_SIZE);
    const tailWillMove = !growing;
    const hitSelf = this.grid[newY][newX] && !(tailWillMove && newX === tailX && newY === tailY);
    if (hitSelf) {
      this.endGame(false);
      return;
    }

    // Grow a new head.
    const newHead = this.add.rectangle(
      newX * TILE_SIZE + TILE_SIZE / 2,
      newY * TILE_SIZE + TILE_SIZE / 2,
      TILE_SIZE - 2,
      TILE_SIZE - 2,
      0x66ccff
    );
    this.snake.unshift(newHead);
    this.grid[newY][newX] = true;

    if (growing) {
      this.score++;
      this.scoreText?.setText(`Score: ${this.score}`);
      // Speed up as the snake grows.
      this.moveInterval = Math.max(60, 150 - this.score * 2);
      this.apple?.destroy();
      this.apple = null;

      if (this.snake.length === GRID_SIZE * GRID_SIZE) {
        this.endGame(true);
        return;
      }
      this.spawnApple();
    } else {
      // Remove the tail.
      const oldTail = this.snake.pop()!;
      const otX = Math.round((oldTail.x - TILE_SIZE / 2) / TILE_SIZE);
      const otY = Math.round((oldTail.y - TILE_SIZE / 2) / TILE_SIZE);
      this.grid[otY][otX] = false;
      oldTail.destroy();
    }
  }

  private spawnApple() {
    const empty: Point[] = [];
    for (let y = 0; y < GRID_SIZE; y++) {
      for (let x = 0; x < GRID_SIZE; x++) {
        if (!this.grid[y][x]) {
          empty.push({ x, y });
        }
      }
    }
    if (empty.length === 0) {
      this.endGame(true);
      return;
    }
    const cell = empty[Math.floor(Math.random() * empty.length)];
    this.apple = this.add.rectangle(
      cell.x * TILE_SIZE + TILE_SIZE / 2,
      cell.y * TILE_SIZE + TILE_SIZE / 2,
      TILE_SIZE - 4,
      TILE_SIZE - 4,
      0xff4444
    );
    this.appleX = cell.x;
    this.appleY = cell.y;
  }

  private endGame(won: boolean) {
    this.gameOver = true;
    this.won = won;
    this.statusText
      ?.setText(won ? 'YOU WIN!' : 'GAME OVER')
      .setColor(won ? '#66ff66' : '#ff4444')
      .setVisible(true);
  }

  private restart() {
    this.snake.forEach((seg) => seg.destroy());
    this.snake = [];
    this.apple?.destroy();
    this.apple = null;
    this.statusText?.setVisible(false);
    this.create();
  }
}