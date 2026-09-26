import Phaser from 'phaser';
import { GAME_WIDTH, GAME_HEIGHT, DEPTH } from '../../../core_config/systems/core/config';

const TEXT_STYLE: Phaser.Types.GameObjects.Text.TextStyle = {
  fontFamily: 'Arial Black, Arial, sans-serif',
  fontSize: '26px',
  color: '#ffffff',
  stroke: '#2b2b44',
  strokeThickness: 6,
};

// Camera-fixed heads-up display: lives as hearts, score, coin counter and
// transient banners (pause, messages).
export class Hud {
  private hearts: Phaser.GameObjects.Image[] = [];
  private scoreText: Phaser.GameObjects.Text;
  private coinText: Phaser.GameObjects.Text;
  private banner: Phaser.GameObjects.Text;

  constructor(private scene: Phaser.Scene, maxLives: number, private totalCoins: number) {
    for (let i = 0; i < maxLives; i++) {
      this.hearts.push(scene.add.image(36 + i * 44, 36, 'hud_heart').setScale(0.7).setScrollFactor(0).setDepth(DEPTH.HUD));
    }
    scene.add.image(GAME_WIDTH - 180, 36, 'coin').setScale(0.6).setScrollFactor(0).setDepth(DEPTH.HUD);
    this.coinText = scene.add.text(GAME_WIDTH - 156, 36, '', TEXT_STYLE).setOrigin(0, 0.5).setScrollFactor(0).setDepth(DEPTH.HUD);
    this.scoreText = scene.add.text(GAME_WIDTH / 2, 36, '', TEXT_STYLE).setOrigin(0.5).setScrollFactor(0).setDepth(DEPTH.HUD);
    this.banner = scene.add.text(GAME_WIDTH / 2, GAME_HEIGHT / 2, '', { ...TEXT_STYLE, fontSize: '44px', align: 'center' })
      .setOrigin(0.5).setScrollFactor(0).setDepth(DEPTH.HUD).setVisible(false);
    this.setScore(0);
    this.setCoins(0);
  }

  setLives(lives: number): void {
    this.hearts.forEach((h, i) => h.setTexture(i < lives ? 'hud_heart' : 'hud_heart_empty'));
    const lost = this.hearts[lives];
    if (lost) this.scene.tweens.add({ targets: lost, scale: 1, duration: 120, yoyo: true });
  }

  setScore(score: number): void {
    this.scoreText.setText(`SCORE ${score}`);
  }

  setCoins(collected: number): void {
    this.coinText.setText(`${collected}/${this.totalCoins}`);
  }

  showBanner(text: string | null): void {
    this.banner.setText(text ?? '').setVisible(!!text);
  }

  flashBanner(text: string, ms = 1200): void {
    this.showBanner(text);
    this.scene.time.delayedCall(ms, () => this.showBanner(null));
  }
}
