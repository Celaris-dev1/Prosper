export default class HUD {
  constructor(scene) {
    this.scene = scene;
    this.scoreText = scene.add.text(10, 10, 'Score: 0', {
      fontSize: '20px',
      fill: '#ffffff',
      fontFamily: 'Arial'
    });
    this.scoreText.setScrollFactor(0);
  }

  updateScore(score) {
    this.scoreText.setText(`Score: ${score}`);
  }
}