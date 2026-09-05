import Phaser from 'phaser';

export class UIScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    // Score text
    this.scoreText = this.add.text(10, 10, 'Score: 0', {
      fontFamily: 'Arial',
      fontSize: '24px',
      color: '#ffffff'
    }).setDepth(1);

    // Timer text
    this.timerText = this.add.text(650, 10, 'Time: 60', {
      fontFamily: 'Arial',
      fontSize: '24px',
      color: '#ffffff'
    }).setDepth(1);

    // Game over overlay (hidden initially)
    this.gameOverOverlay = this.add.rectangle(400, 300, 800, 600, 0x000000, 0.7)
      .setVisible(false)
      .setDepth(2);
    this.gameOverText = this.add.text(400, 300, 'Game Over', {
      fontFamily: 'Arial',
      fontSize: '48px',
      color: '#ff0000'
    })
      .setOrigin(0.5)
      .setVisible(false)
      .setDepth(2);

    // Listen to events from GameScene
    const gameScene = this.scene.get('GameScene');
    if (gameScene) {
      gameScene.events.on('addScore', (points) => {
        this.score += points;
        this.scoreText.setText(`Score: ${this.score}`);
      });

      gameScene.events.on('gameOver', () => {
        this.timeLeft = 0;
        this.timerText.setText('Time: 0');
        this.showGameOver();
      });
    }

    // Countdown timer
    this.timeEvent = this.time.addEvent({
      delay: 1000,
      callback: this.updateTimer,
      callbackScope: this,
      loop: true
    });
  }

  update(_time: number, _delta: number) {
    // Deterministic scaffold (v1.txt §1.2). Replace with per-frame logic.
    // The body MUST do real work — input polling, movement, collision, scoring,
    // or wired helper calls. An empty body is rejected at merge as a dead stub.
  }

  constructor() {
    super('UIScene');
    this.score = 0;
    this.timeLeft = 60; // seconds
  }

  

  

  updateTimer() {
    if (this.timeLeft > 0) {
      this.timeLeft--;
      this.timerText.setText(`Time: ${this.timeLeft}`);
      if (this.timeLeft === 0) {
        // Notify GameScene that time is up
        const gameScene = this.scene.get('GameScene');
        if (gameScene) {
          gameScene.events.emit('timeUp');
        }
        this.showGameOver();
      }
    }
  }

  showGameOver() {
    this.gameOverOverlay.setVisible(true);
    this.gameOverText.setVisible(true);
    // Stop the timer
    if (this.timeEvent) {
      this.timeEvent.remove(false);
    }
  }

  
}