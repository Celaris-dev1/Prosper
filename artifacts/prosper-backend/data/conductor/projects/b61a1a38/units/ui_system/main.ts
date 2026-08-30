import Phaser from 'phaser';
import { fetchHighScores, submitScore } from './api.js';

// ---------------------------------------------------------------------------
// MenuScene
// ---------------------------------------------------------------------------
class MenuScene extends Phaser.Scene {
  constructor() {
    super('MenuScene');
  }

  create() {
    const { width, height } = this.scale;

    this.add.text(width / 2, height / 2 - 140, 'SNAKE EATER REBORN', {
      fontSize: '52px',
      fontFamily: 'Arial, sans-serif',
      color: '#39ff14',
      fontStyle: 'bold'
    }).setOrigin(0.5);

    this.add.text(width / 2, height / 2 - 40, 'Press ENTER to start', {
      fontSize: '26px',
      color: '#ffffff'
    }).setOrigin(0.5);

    this.add.text(width / 2, height / 2 + 10, 'Use arrow keys to move', {
      fontSize: '18px',
      color: '#aaaaaa'
    }).setOrigin(0.5);

    this.highScoreText = this.add.text(width / 2, height / 2 + 70, 'High Score: --', {
      fontSize: '20px',
      color: '#ffd700'
    }).setOrigin(0.5);

    // Load high score from backend (best effort; fall back to local storage).
    this.loadHighScore();

    this.input.keyboard.once('keydown-ENTER', () => {
      this.scene.start('GameScene');
    });
  }

  loadHighScore() {
    const localHigh = Number(localStorage.getItem('snake_high_score') || 0);
    fetchHighScores()
      .then((scores) => {
        const top = scores.length > 0 ? Number(scores[0].score) : 0;
        const best = Math.max(top, localHigh);
        this.highScoreText.setText(`High Score: ${best}`);
      })
      .catch(() => {
        this.highScoreText.setText(localHigh > 0 ? `High Score: ${localHigh}` : 'High Score: offline');
      });
  }
}

// ---------------------------------------------------------------------------
// GameScene (minimal snake logic; UI communicates via events/registry)
// ---------------------------------------------------------------------------
class GameScene extends Phaser.Scene {
  constructor() {
    super('GameScene');
  }

  create() {
    this.gridCols = 20;
    this.gridRows = 20;
    this.cellSize = 20;
    this.boardX = 200;
    this.boardY = 100;

    this.snake = [
      { x: 10, y: 10 },
      { x: 9, y: 10 },
      { x: 8, y: 10 }
    ];
    this.direction = { x: 1, y: 0 };
    this.nextDirection = { x: 1, y: 0 };
    this.score = 0;
    this.speed = 150;
    this.gameOver = false;

    this.registry.set('score', 0);

    this.graphics = this.add.graphics();
    this.spawnFood();
    this.draw();

    this.cursors = this.input.keyboard.createCursorKeys();

    this.moveTimer = this.time.addEvent({
      delay: this.speed,
      callback: this.moveSnake,
      callbackScope: this,
      loop: true
    });

    // Launch the HUD in parallel with the game.
    this.scene.launch('HUDScene');
  }

  spawnFood() {
    let pos;
    do {
      pos = {
        x: Phaser.Math.Between(0, this.gridCols - 1),
        y: Phaser.Math.Between(0, this.gridRows - 1)
      };
    } while (this.snake.some((s) => s.x === pos.x && s.y === pos.y));
    this.food = pos;
  }

  update() {
    if (this.gameOver) return;
    const c = this.cursors;
    if (c.left.isDown && this.direction.x !== 1) this.nextDirection = { x: -1, y: 0 };
    else if (c.right.isDown && this.direction.x !== -1) this.nextDirection = { x: 1, y: 0 };
    else if (c.up.isDown && this.direction.y !== 1) this.nextDirection = { x: 0, y: -1 };
    else if (c.down.isDown && this.direction.y !== -1) this.nextDirection = { x: 0, y: 1 };
  }

  moveSnake() {
    if (this.gameOver) return;
    this.direction = this.nextDirection;

    const head = {
      x: this.snake[0].x + this.direction.x,
      y: this.snake[0].y + this.direction.y
    };

    // Wall collision.
    if (head.x < 0 || head.x >= this.gridCols || head.y < 0 || head.y >= this.gridRows) {
      this.endGame();
      return;
    }

    // Self collision.
    if (this.snake.some((s) => s.x === head.x && s.y === head.y)) {
      this.endGame();
      return;
    }

    this.snake.unshift(head);

    if (head.x === this.food.x && head.y === this.food.y) {
      this.score += 10;
      this.registry.set('score', this.score);
      this.game.events.emit('score-updated', this.score);
      this.spawnFood();
      if (this.speed > 80) {
        this.speed -= 5;
        this.moveTimer.delay = this.speed;
      }
    } else {
      this.snake.pop();
    }

    this.draw();
  }

  draw() {
    this.graphics.clear();

    // Board background.
    this.graphics.fillStyle(0x1a1a2e, 1);
    this.graphics.fillRect(this.boardX, this.boardY, this.gridCols * this.cellSize, this.gridRows * this.cellSize);

    // Food.
    this.graphics.fillStyle(0xff3333, 1);
    this.graphics.fillRect(
      this.boardX + this.food.x * this.cellSize,
      this.boardY + this.food.y * this.cellSize,
      this.cellSize,
      this.cellSize
    );

    // Snake.
    this.snake.forEach((seg, i) => {
      this.graphics.fillStyle(i === 0 ? 0x39ff14 : 0x1fbf00, 1);
      this.graphics.fillRect(
        this.boardX + seg.x * this.cellSize,
        this.boardY + seg.y * this.cellSize,
        this.cellSize,
        this.cellSize
      );
    });
  }

  endGame() {
    this.gameOver = true;
    this.registry.set('finalScore', this.score);
    this.game.events.emit('game-over', this.score);
    this.moveTimer.remove();
    this.scene.stop('HUDScene');
    this.scene.start('GameOverScene');
  }
}

// ---------------------------------------------------------------------------
// HUDScene
// ---------------------------------------------------------------------------
class HUDScene extends Phaser.Scene {
  constructor() {
    super('HUDScene');
  }

  create() {
    this.scoreText = this.add.text(16, 16, 'Score: 0', {
      fontSize: '28px',
      fontFamily: 'Arial, sans-serif',
      color: '#ffffff',
      fontStyle: 'bold'
    });

    this.game.events.on('score-updated', this.updateScore, this);
  }

  updateScore(score) {
    this.scoreText.setText(`Score: ${score}`);
  }
}

// ---------------------------------------------------------------------------
// GameOverScene
// ---------------------------------------------------------------------------
class GameOverScene extends Phaser.Scene {
  constructor() {
    super('GameOverScene');
  }

  create() {
    const { width, height } = this.scale;
    const finalScore = Number(this.registry.get('finalScore') || 0);

    this.add.text(width / 2, height / 2 - 120, 'GAME OVER', {
      fontSize: '56px',
      fontFamily: 'Arial, sans-serif',
      color: '#ff3333',
      fontStyle: 'bold'
    }).setOrigin(0.5);

    this.add.text(width / 2, height / 2 - 20, `Final Score: ${finalScore}`, {
      fontSize: '30px',
      color: '#ffffff'
    }).setOrigin(0.5);

    this.add.text(width / 2, height / 2 + 50, 'Press ENTER to play again', {
      fontSize: '20px',
      color: '#aaaaaa'
    }).setOrigin(0.5);

    // Persist high score locally and try to submit to backend.
    this.saveScore(finalScore);

    this.input.keyboard.once('keydown-ENTER', () => {
      this.scene.start('MenuScene');
    });
  }

  saveScore(score) {
    const localHigh = Number(localStorage.getItem('snake_high_score') || 0);
    if (score > localHigh) {
      localStorage.setItem('snake_high_score', String(score));
    }
    submitScore(score, 'Player').catch(() => {
      // Backend unreachable — local high score is still saved.
    });
  }
}

// ---------------------------------------------------------------------------
// Game configuration
// ---------------------------------------------------------------------------
const config = {
  type: Phaser.AUTO,
  width: 800,
  height: 600,
  parent: 'game-container',
  backgroundColor: '#0f0f1a',
  scale: {
    mode: Phaser.Scale.FIT,
    autoCenter: Phaser.Scale.CENTER_BOTH
  },
  scene: [MenuScene, GameScene, HUDScene, GameOverScene]
};

// eslint-disable-next-line no-new
new Phaser.Game(config);