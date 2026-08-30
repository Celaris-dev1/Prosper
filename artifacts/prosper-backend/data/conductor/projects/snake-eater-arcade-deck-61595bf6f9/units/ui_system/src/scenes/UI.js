import Phaser from 'phaser';

export class MenuScene extends Phaser.Scene {
  constructor() {
    super('MenuScene');
  }

  create() {
    this.add.text(400, 200, 'SNAKE EATER', { fontSize: '64px', fill: '#0f0' }).setOrigin(0.5);
    this.add.text(400, 280, 'Arcade Deck', { fontSize: '24px', fill: '#fff' }).setOrigin(0.5);

    const startButton = this.add.text(400, 400, 'START GAME', { fontSize: '32px', fill: '#fff', backgroundColor: '#333', padding: { x: 20, y: 10 } })
      .setOrigin(0.5)
      .setInteractive({ useHandCursor: true });

    startButton.on('pointerdown', () => {
      this.scene.start('GameScene');
      this.scene.launch('UIScene');
    });

    this.add.text(400, 500, 'Use arrow keys to move. Eat food, avoid walls and your tail.', { fontSize: '16px', fill: '#aaa' }).setOrigin(0.5);
  }
}

export class UIScene extends Phaser.Scene {
  constructor() {
    super('UIScene');
  }

  create() {
    this.scoreText = this.add.text(16, 16, 'Score: 0', { fontSize: '24px', fill: '#fff' });
    this.livesText = this.add.text(16, 48, 'Lives: 3', { fontSize: '24px', fill: '#fff' });

    // Listen to events from GameScene
    this.gameScene = this.scene.get('GameScene');
    if (this.gameScene) {
      this.gameScene.events.on('score-update', this.updateScore, this);
      this.gameScene.events.on('lives-update', this.updateLives, this);
      this.gameScene.events.on('game-over', this.showGameOver, this);
    }
  }

  updateScore(score) {
    this.scoreText.setText(`Score: ${score}`);
  }

  updateLives(lives) {
    this.livesText.setText(`Lives: ${lives}`);
  }

  showGameOver(finalScore) {
    this.scene.stop('GameScene');
    this.scene.start('GameOverScene', { score: finalScore });
  }
}

export class GameOverScene extends Phaser.Scene {
  constructor() {
    super('GameOverScene');
  }

  init(data) {
    this.finalScore = data.score || 0;
  }

  create() {
    this.add.text(400, 200, 'GAME OVER', { fontSize: '64px', fill: '#f00' }).setOrigin(0.5);
    this.add.text(400, 300, `Final Score: ${this.finalScore}`, { fontSize: '32px', fill: '#fff' }).setOrigin(0.5);

    const restartButton = this.add.text(400, 400, 'PLAY AGAIN', { fontSize: '32px', fill: '#fff', backgroundColor: '#333', padding: { x: 20, y: 10 } })
      .setOrigin(0.5)
      .setInteractive({ useHandCursor: true });

    restartButton.on('pointerdown', () => {
      this.scene.start('MenuScene');
    });
  }
}