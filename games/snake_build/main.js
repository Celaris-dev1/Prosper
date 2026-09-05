// ../../../../../tmp/tmp57p2e3of/ui_system/main.ts
import Phaser2 from "phaser";

// ../../../../../tmp/tmp57p2e3of/ui_system/GameScene.ts
import Phaser from "phaser";
var GameScene = class extends Phaser.Scene {
  preload() {
    this.load.image("hint_snake_head", "asset_manifest/assets/downloaded/hint_snake_head/WinScreen.png");
    this.load.image("hint_snake_body", "asset_manifest/assets/downloaded/hint_snake_body/SneckoCreature_0.PNG");
    this.load.image("hint_apple", "asset_manifest/assets/downloaded/hint_apple/sprite_0.png");
    this.load.image("hint_bg", "asset_manifest/assets/downloaded/hint_background_tile/dirt-tiles.png");
    this.load.image('hint_snake_head', 'asset_manifest/assets/downloaded/hint_snake_head/WinScreen.png');
    this.load.image('hint_snake_body', 'asset_manifest/assets/downloaded/hint_snake_body/SneckoCreature_0.PNG');
    this.load.image('hint_apple', 'asset_manifest/assets/downloaded/hint_apple/sprite_0.png');
    this.load.image('hint_background_tile', 'asset_manifest/assets/downloaded/hint_background_tile/dirt-tiles.png');
    this.load.image('hint_grid_overlay', 'asset_manifest/assets/downloaded/hint_grid_overlay/gms_16autotile_template.png');
  }
  create() {
    this.snake = [
      this.add.image(160, 160, "hint_snake_head").setOrigin(0).setDisplaySize(32, 32),
      this.add.image(128, 160, "hint_snake_body").setOrigin(0).setDisplaySize(32, 32),
      this.add.image(96, 160, "hint_snake_body").setOrigin(0).setDisplaySize(32, 32)
    ];
    this.spawnApple();
    this.cursors = this.input.keyboard.createCursorKeys();
    this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.W);
    this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.A);
    this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.S);
    this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.D);
    this.scoreText = this.add.text(10, 10, "Score: 0", {
      font: "20px Arial",
      color: "#ffffff"
    }).setDepth(1);
  }
  update(_time, _delta) {
    if (this.gameOver) {
      return;
    }
    if (Phaser.Input.Keyboard.JustDown(this.cursors.left) || this.input.keyboard.checkDown(this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.A), 0)) {
      if (this.direction !== "right") this.direction = "left";
    } else if (Phaser.Input.Keyboard.JustDown(this.cursors.right) || this.input.keyboard.checkDown(this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.D), 0)) {
      if (this.direction !== "left") this.direction = "right";
    } else if (Phaser.Input.Keyboard.JustDown(this.cursors.up) || this.input.keyboard.checkDown(this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.W), 0)) {
      if (this.direction !== "down") this.direction = "up";
    } else if (Phaser.Input.Keyboard.JustDown(this.cursors.down) || this.input.keyboard.checkDown(this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.S), 0)) {
      if (this.direction !== "up") this.direction = "down";
    }
    if (_time > this.nextMoveTime) {
      this.nextMoveTime = _time + this.moveDelay;
      this.moveSnake();
    }
  }
  snake;
  apple;
  cursors;
  direction = "right";
  nextMoveTime = 0;
  moveDelay = 150;
  // ms between moves
  scoreText;
  score = 0;
  gameOver = false;
  constructor() {
    super("GameScene");
  }
  moveSnake() {
    const head = this.snake[0];
    const newX = head.x + (this.direction === "left" ? -32 : this.direction === "right" ? 32 : 0);
    const newY = head.y + (this.direction === "up" ? -32 : this.direction === "down" ? 32 : 0);
    if (newX < 0 || newY < 0 || newX >= this.scale.width || newY >= this.scale.height) {
      this.endGame();
      return;
    }
    for (const segment of this.snake) {
      if (segment.x === newX && segment.y === newY) {
        this.endGame();
        return;
      }
    }
    const tail = this.snake.pop();
    tail.setPosition(newX, newY);
    this.snake.unshift(tail);
    if (tail.x === this.apple.x && tail.y === this.apple.y) {
      this.score += 10;
      this.scoreText.setText("Score: " + this.score);
      this.growSnake();
      this.spawnApple();
    }
  }
  growSnake() {
    const last = this.snake[this.snake.length - 1];
    const newSegment = this.add.rectangle(last.x, last.y, 32, 32, 6737151).setOrigin(0);
    this.snake.push(newSegment);
  }
  spawnApple() {
    const cols = Math.floor(this.scale.width / 32);
    const rows = Math.floor(this.scale.height / 32);
    let x, y;
    do {
      x = Phaser.Math.Between(0, cols - 1) * 32;
      y = Phaser.Math.Between(0, rows - 1) * 32;
    } while (this.snake.some((seg) => seg.x === x && seg.y === y));
    if (this.apple) {
      this.apple.setPosition(x, y);
    } else {
      this.apple = this.add.image(x, y, "hint_apple").setOrigin(0).setDisplaySize(32, 32);
    }
  }
  endGame() {
    this.gameOver = true;
    this.add.text(this.scale.width / 2, this.scale.height / 2, "Game Over", {
      font: "48px Arial",
      color: "#ff0000"
    }).setOrigin(0.5);
  }
};

// ../../../../../tmp/tmp57p2e3of/ui_system/main.ts
var config = {
  type: Phaser2.AUTO,
  width: 640,
  height: 640,
  backgroundColor: "#000000",
  parent: "phaser-game",
  physics: {
      default: "arcade",
      arcade: { gravity: { y: 0 }, debug: false }
    },
    scale: {
    mode: Phaser2.Scale.FIT,
    autoCenter: Phaser2.Scale.CENTER_BOTH
  },
  scene: [class _ProsperStep0 extends GameScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }]
};
window.game = new Phaser2.Game(config);
(() => {
  if (!window.game && window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES.length) {
    window.game = window.Phaser.GAMES[window.Phaser.GAMES.length - 1];
  }
  window.focusGame = window.game || window.focusGame;
})();
