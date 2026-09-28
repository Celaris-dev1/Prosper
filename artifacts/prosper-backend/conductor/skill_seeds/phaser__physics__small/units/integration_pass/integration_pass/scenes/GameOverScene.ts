import Phaser from 'phaser';

export class GameOverScene extends Phaser.Scene {
  constructor() {
    super('game_over');
  }

  preload() {}

  create(data: { score?: number; won?: boolean; message?: string; stars?: number } = {}) {
    const { width, height } = this.scale;
    const won = Boolean(data.won);
    this.cameras.main.setBackgroundColor('#0b0820');
    this.add.tileSprite(0, 0, width, height, 'background').setOrigin(0, 0).setAlpha(0.7);
    const head = data.message || (won ? 'Level Clear!' : 'Game Over');
    this.add.text(width / 2, height * 0.28, head, {
      fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '52px', color: won ? '#7dffb0' : '#ff8a8a',
      stroke: '#0b0820', strokeThickness: 9,
    }).setOrigin(0.5);

    const stars = data.stars ?? (won ? 1 : 0);
    const starY = height * 0.42;
    const starScale = 1.0;
    for (let i = 0; i < 3; i++) {
      const key = i < stars ? 'star_filled' : 'star_empty';
      this.add.image(width / 2 - 60 + i * 50, starY, key).setScale(starScale);
    }

    this.add.text(width / 2 - 55, height * 0.5, 'SCORE ' + (data.score ?? 0), {
      fontFamily: 'Arial, sans-serif', fontSize: '30px', color: '#ffe47a', stroke: '#0b0820', strokeThickness: 5,
    }).setOrigin(0, 0.5);
    let best = 0;
    try { best = Number(localStorage.getItem('crate_toppler_best')) || 0; } catch { /* storage blocked */ }
    const bestScore = Math.max(best, data.score ?? 0);
    try { if ((data.score ?? 0) > best) localStorage.setItem('crate_toppler_best', String(data.score ?? 0)); } catch { /* storage blocked */ }
    this.add.text(width / 2, height * 0.58, 'BEST ' + bestScore, {
      fontFamily: 'Arial, sans-serif', fontSize: '18px', color: '#c9d6e8', stroke: '#0b0820', strokeThickness: 3,
    }).setOrigin(0.5);
    const prompt = this.add.text(width / 2, height * 0.72, 'PRESS SPACE OR CLICK TO CONTINUE', {
      fontFamily: 'Arial, sans-serif', fontSize: '20px', color: '#ffffff', stroke: '#0b0820', strokeThickness: 4,
    }).setOrigin(0.5);
    this.tweens.add({ targets: prompt, alpha: 0.35, duration: 600, yoyo: true, repeat: -1 });

    this.time.delayedCall(600, () => {
      const go = () => this.scene.start('main_menu');
      this.input.keyboard?.once('keydown-SPACE', go);
      this.input.keyboard?.once('keydown-ENTER', go);
      this.input.once('pointerdown', go);
    });
  }

  update() {}
}
