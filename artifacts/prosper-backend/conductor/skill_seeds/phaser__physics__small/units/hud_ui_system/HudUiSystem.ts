import Phaser from 'phaser';

export interface HudOptions {
  width: number;
  height: number;
}

export class HudUiSystem {
  readonly scene: Phaser.Scene;
  readonly width: number;
  readonly height: number;
  private scoreText: Phaser.GameObjects.Text;
  private shotsText: Phaser.GameObjects.Text;
  private levelText: Phaser.GameObjects.Text;
  private stars: Phaser.GameObjects.Image[] = [];
  private score = 0;
  private shotsLeft = 0;
  private level = 0;
  private starCount = 0;
  private destroyed = false;

  constructor(scene: Phaser.Scene, options: HudOptions) {
    this.scene = scene;
    this.width = options.width;
    this.height = options.height;

    const style = {
      fontFamily: 'Arial Black, Arial, sans-serif',
      fontSize: '22px',
      color: '#ffffff',
      stroke: '#0b0820',
      strokeThickness: 5,
    };

    this.scoreText = scene.add.text(16, 12, 'SCORE 0', style).setDepth(30);
    this.shotsText = scene.add.text(16, 40, 'SHOTS 0', style).setDepth(30);
    this.levelText = scene.add.text(this.width - 16, 12, 'LEVEL 1', style).setOrigin(1, 0).setDepth(30);

    for (let i = 0; i < 3; i++) {
      const star = scene.add.image(this.width / 2 - 30 + i * 30, 12, 'star_empty').setScale(0.9).setDepth(30);
      this.stars.push(star);
    }
  }

  setScore(score: number) {
    if (this.destroyed) return;
    this.score = score;
    this.scoreText.setText('SCORE ' + score);
  }

  setShots(left: number) {
    if (this.destroyed) return;
    this.shotsLeft = left;
    this.shotsText.setText('SHOTS ' + left);
  }

  setLevel(level: number, total: number) {
    if (this.destroyed) return;
    this.level = level;
    this.levelText.setText('LEVEL ' + level + '/' + total);
  }

  setStars(count: number) {
    if (this.destroyed) return;
    this.starCount = count;
    this.stars.forEach((star, i) => {
      star.setTexture(i < count ? 'star_filled' : 'star_empty');
    });
  }

  flashScore(pts: number) {
    if (this.destroyed) return;
    const { width, height } = this.scene.scale;
    const t = this.scene.add.text(width / 2, height * 0.3, '+' + pts, {
      fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '36px', color: '#ffe47a',
      stroke: '#0b0820', strokeThickness: 8,
    }).setOrigin(0.5).setDepth(40);
    this.scene.tweens.add({
      targets: t, y: t.y - 60, alpha: 0, duration: 600, ease: 'Quad.out',
      onComplete: () => t.destroy(),
    });
  }

  destroy() {
    if (this.destroyed) return;
    this.destroyed = true;
    this.scoreText.destroy();
    this.shotsText.destroy();
    this.levelText.destroy();
    this.stars.forEach((s) => s.destroy());
  }
}
