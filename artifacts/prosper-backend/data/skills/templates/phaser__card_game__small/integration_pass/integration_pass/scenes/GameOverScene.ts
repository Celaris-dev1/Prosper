import Phaser from 'phaser';

export class GameOverScene extends Phaser.Scene {
  constructor() {
    super('game_over');
  }

  preload() {}

  create(data: { score?: number; won?: boolean; message?: string } = {}) {
    const { width, height } = this.scale;
    const won = Boolean(data.won);
    this.cameras.main.setBackgroundColor('#0a1a0a');
    this.add.rectangle(0, 0, width, height, 0x2a4a2a, 0.7).setOrigin(0);

    const head = data.message || (won ? 'Victory!' : 'Game Over');
    this.add.text(width / 2, height * 0.28, head, {
      fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '52px', color: won ? '#7dffb0' : '#ff8a8a',
      stroke: '#0b0820', strokeThickness: 9,
    }).setOrigin(0.5);

    this.add.text(width / 2, height * 0.44, 'Fights Won ' + (data.score ?? 0), {
      fontFamily: 'Arial, sans-serif', fontSize: '30px', color: '#ffe47a', stroke: '#0b0820', strokeThickness: 5,
    }).setOrigin(0.5);

    let best = 0;
    try { best = Number(localStorage.getItem('blade_deck_best')) || 0; } catch { /* storage blocked */ }
    const newBest = Math.max(best, data.score ?? 0);
    if (newBest > best) {
      try { localStorage.setItem('blade_deck_best', String(newBest)); } catch { /* storage blocked */ }
    }
    this.add.text(width / 2, height * 0.52, 'BEST ' + newBest, {
      fontFamily: 'Arial, sans-serif', fontSize: '18px', color: '#c9d6e8', stroke: '#0b0820', strokeThickness: 3,
    }).setOrigin(0.5);

    const prompt = this.add.text(width / 2, height * 0.72, 'PRESS SPACE OR CLICK TO CONTINUE', {
      fontFamily: 'Arial, sans-serif', fontSize: '20px', color: '#ffffff', stroke: '#0b0820', strokeThickness: 4,
    }).setOrigin(0.5);
    this.tweens.add({ targets: prompt, alpha: 0.35, duration: 600, yoyo: true, repeat: -1 });

    // Ignore the key that ended the run so it doesn't skip this screen.
    this.time.delayedCall(600, () => {
      const go = () => this.scene.start('main_menu');
      this.input.keyboard?.once('keydown-SPACE', go);
      this.input.keyboard?.once('keydown-ENTER', go);
      this.input.once('pointerdown', go);
    });
  }

  update() {}
}
