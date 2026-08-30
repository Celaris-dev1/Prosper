import Phaser from 'phaser';

export class HUD extends Phaser.Scene {
  private scoreText!: Phaser.GameObjects.Text;
  private livesText!: Phaser.GameObjects.Text;
  private score = 0;
  private lives = 3;

  constructor() {
    super('HUD');
  }

  create(): void {
    this.scoreText = this.add.text(16, 16, 'Score: 0', {
      fontSize: '32px',
      fill: '#ffffff',
      fontFamily: 'Arial'
    });
    this.livesText = this.add.text(16, 56, 'Lives: 3', {
      fontSize: '32px',
      fill: '#ffffff',
      fontFamily: 'Arial'
    });

    // Listen to events from the GameScene
    const gameScene = this.scene.get('GameScene');
    if (gameScene) {
      gameScene.events.on('score-updated', this.updateScore, this);
      gameScene.events.on('lives-updated', this.updateLives, this);
      gameScene.events.on('game-over', this.gameOver, this);
    }
  }

  private updateScore(score: number): void {
    this.score = score;
    this.scoreText.setText(`Score: ${score}`);
  }

  private updateLives(lives: number): void {
    this.lives = lives;
    this.livesText.setText(`Lives: ${lives}`);
  }

  private gameOver(finalScore: number): void {
    // Transition to game over scene (will be implemented in next chunk)
    // For now, just log
    console.log(`Game Over! Final score: ${finalScore}`);
    // this.scene.start('GameOver', { score: finalScore });
  }
}