import Phaser from 'phaser';

type Direction = 'up' | 'down' | 'left' | 'right';

export class GameScene extends Phaser.Scene {  preload() {
    this.load.image('hint_snake_head', 'asset_manifest/assets/downloaded/hint_snake_head/WinScreen.png');
    this.load.image('hint_snake_body', 'asset_manifest/assets/downloaded/hint_snake_body/SneckoCreature_0.PNG');
    this.load.image('hint_apple', 'asset_manifest/assets/downloaded/hint_apple/sprite_0.png');
    this.load.image('hint_background_tile', 'asset_manifest/assets/downloaded/hint_background_tile/dirt-tiles.png');
    this.load.image('hint_grid_overlay', 'asset_manifest/assets/downloaded/hint_grid_overlay/gms_16autotile_template.png');
  }

  create() {
    // Create initial snake of length 3
    this.snake = [
      this.add.rectangle(160, 160, 32, 32, 0x66ccff).setOrigin(0),
      this.add.rectangle(128, 160, 32, 32, 0x66ccff).setOrigin(0),
      this.add.rectangle(96, 160, 32, 32, 0x66ccff).setOrigin(0)
    ];

    // Place first apple
    this.spawnApple();

    // Input handling
    this.cursors = this.input.keyboard.createCursorKeys();
    this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.W);
    this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.A);
    this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.S);
    this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.D);

    // Score display
    this.scoreText = this.add.text(10, 10, 'Score: 0', {
      font: '20px Arial',
      color: '#ffffff'
    }).setDepth(1);
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) {
      return;
    }

    // Input polling
    if (Phaser.Input.Keyboard.JustDown(this.cursors.left) || this.input.keyboard.checkDown(this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.A), 0)) {
      if (this.direction !== 'right') this.direction = 'left';
    } else if (Phaser.Input.Keyboard.JustDown(this.cursors.right) || this.input.keyboard.checkDown(this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.D), 0)) {
      if (this.direction !== 'left') this.direction = 'right';
    } else if (Phaser.Input.Keyboard.JustDown(this.cursors.up) || this.input.keyboard.checkDown(this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.W), 0)) {
      if (this.direction !== 'down') this.direction = 'up';
    } else if (Phaser.Input.Keyboard.JustDown(this.cursors.down) || this.input.keyboard.checkDown(this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.S), 0)) {
      if (this.direction !== 'up') this.direction = 'down';
    }

    // Move snake at fixed intervals
    if (_time > this.nextMoveTime) {
      this.nextMoveTime = _time + this.moveDelay;
      this.moveSnake();
    }
  }

  private snake!: Phaser.GameObjects.Rectangle[];
  private apple!: Phaser.GameObjects.Rectangle;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private direction: Direction = 'right';
  private nextMoveTime: number = 0;
  private moveDelay: number = 150; // ms between moves
  private scoreText!: Phaser.GameObjects.Text;
  private score: number = 0;
  private gameOver: boolean = false;

  constructor() {
    super('GameScene');
  }

  

  

  

  private moveSnake() {
    // Compute new head position
    const head = this.snake[0];
    const newX = head.x + (this.direction === 'left' ? -32 : this.direction === 'right' ? 32 : 0);
    const newY = head.y + (this.direction === 'up' ? -32 : this.direction === 'down' ? 32 : 0);

    // Check wall collision
    if (newX < 0 || newY < 0 || newX >= this.scale.width || newY >= this.scale.height) {
      this.endGame();
      return;
    }

    // Check self collision
    for (const segment of this.snake) {
      if (segment.x === newX && segment.y === newY) {
        this.endGame();
        return;
      }
    }

    // Move body
    const tail = this.snake.pop()!;
    tail.setPosition(newX, newY);
    this.snake.unshift(tail);

    // Apple collision
    if (tail.x === this.apple.x && tail.y === this.apple.y) {
      this.score += 10;
      this.scoreText.setText('Score: ' + this.score);
      this.growSnake();
      this.spawnApple();
    }
  }

  private growSnake() {
    const last = this.snake[this.snake.length - 1];
    const newSegment = this.add.rectangle(last.x, last.y, 32, 32, 0x66ccff).setOrigin(0);
    this.snake.push(newSegment);
  }

  private spawnApple() {
    const cols = Math.floor(this.scale.width / 32);
    const rows = Math.floor(this.scale.height / 32);
    let x: number, y: number;
    do {
      x = Phaser.Math.Between(0, cols - 1) * 32;
      y = Phaser.Math.Between(0, rows - 1) * 32;
    } while (this.snake.some(seg => seg.x === x && seg.y === y));

    if (this.apple) {
      this.apple.setPosition(x, y);
    } else {
      this.apple = this.add.rectangle(x, y, 32, 32, 0xff0000).setOrigin(0);
    }
  }

  private endGame() {
    this.gameOver = true;
    this.add.text(this.scale.width / 2, this.scale.height / 2, 'Game Over', {
      font: '48px Arial',
      color: '#ff0000'
    }).setOrigin(0.5);
  }
}