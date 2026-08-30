import Phaser from 'phaser';

export default class UIManager {
  private scene: Phaser.Scene;
  private scoreText!: Phaser.GameObjects.Text;

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
  }

  createScoreText(): void {
    this.scoreText = this.scene.add.text(400, 20, '0 : 0', {
      fontFamily: 'Arial',
      fontSize: '32px',
      color: '#ffffff'
    }).setOrigin(0.5);
  }

  updateScore(left: number, right: number): void {
    this.scoreText.setText(`${left} : ${right}`);
  }
}