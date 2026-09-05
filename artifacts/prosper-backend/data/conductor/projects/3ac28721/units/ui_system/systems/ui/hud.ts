import Phaser from 'phaser';

export class HudScene extends Phaser.Scene {  preload() {
    this.load.image('hint_enemy_hazard', 'assets/downloaded/hint_enemy_hazard/nightraiderfixed.png');
    this.load.image('hint_platform_tile', 'assets/downloaded/hint_platform_tile/platform-fortified.png');
    this.load.image('hint_background_sky', 'assets/downloaded/hint_background_sky/tilesetOpenGameBackground_3.png');
  }

  create() {
    this.scoreText = this.add.text(10, 10, 'Score: 0', {
      fontSize: '20px',
      color: '#ffffff',
    });
    this.livesText = this.add.text(10, 40, 'Lives: 3', {
      fontSize: '20px',
      color: '#ffffff',
    });
  }

  update(_time: number, _delta: number) {
    // Deterministic scaffold (v1.txt §1.2). Replace with per-frame logic.
    // The body MUST do real work — input polling, movement, collision, scoring,
    // or wired helper calls. An empty body is rejected at merge as a dead stub.
  }

  private scoreText?: Phaser.GameObjects.Text;
  private livesText?: Phaser.GameObjects.Text;

  constructor() {
    super('HudScene');
  }

  

  

  updateScore(score: number) {
    if (this.scoreText) {
      this.scoreText.setText(`Score: ${this.sanitize(score.toString())}`);
    }
  }

  updateLives(lives: number) {
    if (this.livesText) {
      this.livesText.setText(`Lives: ${this.sanitize(lives.toString())}`);
    }
  }

  private sanitize(text: string): string {
    // Basic sanitization to prevent script injection (Phaser text is safe, but we enforce hygiene).
    return text.replace(/</g, '&lt;').replace(/>/g, '&gt;');
  }

  
}