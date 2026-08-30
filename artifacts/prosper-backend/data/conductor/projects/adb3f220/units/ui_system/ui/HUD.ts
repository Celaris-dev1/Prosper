import Phaser from 'phaser';

export default class HUD {
  private scene: Phaser.Scene;
  private scoreText!: Phaser.GameObjects.Text;
  private gameOverText!: Phaser.GameObjects.Text;

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
    this.createScoreText();
    this.createGameOverText();
  }

  updateScore(score: number): void {
    this.scoreText.setText(`Score: ${score}`);
  }

  showGameOver(visible: boolean): void {
    this.gameOverText.setVisible(visible);
  }

  private createScoreText(): void {
    this.scoreText = this.scene.add.text(16, 16, 'Score: 0', {
      fontFamily: 'Arial',
      fontSize: '24px',
      color: '#ffffff'
    });
  }

  private createGameOverText(): void {
    this.gameOverText = this.scene.add.text(
      this.scene.scale.width / 2,
      this.scene.scale.height / 2,
      'GAME OVER\nClick to restart',
      {
        fontFamily: 'Arial',
        fontSize: '48px',
        color: '#ff0000',
        align: 'center'
      }
    ).setOrigin(0.5).setVisible(false);

    // Restart on click
    this.scene.input.on('pointerdown', () => {
      if (this.gameOverText.visible) {
        this.scene.scene.restart();
      }
    });
  }
}