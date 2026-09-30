import Phaser from 'phaser';

export class GameOverScene extends Phaser.Scene {
  constructor() {
    super('game_over');
  }

  preload() {}

  create(data: { score?: number; won?: boolean; message?: string } = {}) {
    const { width, height } = this.scale;
    const won = Boolean(data.won);
    this.cameras.main.setBackgroundColor('#0a0a1a');
    const bg = this.add.tileSprite(0, 0, width, height, 'background').setOrigin(0, 0).setDepth(-5);
    bg.setTintFill(0x0a0a1a, 0x0a0a1a, 0x0f0f2a, 0x0f0f2a);
    this.tweens.add({ targets: bg, tilePositionY: -512, duration: 40000, repeat: -1 });
    const head = data.message || (won ? 'Level Cleared!' : 'Game Over');
    this.add.text(width / 2, height * 0.3, head, {
      fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '52px', color: won ? '#7fd8ff' : '#ff8a8a',
      stroke: '#0a0a1a', strokeThickness: 9,
    }).setOrigin(0.5);

    // Decorative gem grid: behind text, bottom corners
    const keys = ['tile_blue', 'tile_green', 'tile_grey', 'tile_purple', 'tile_red', 'tile_yellow'];
    const gw = 5, gh = 2;
    for (let gy = 0; gy < gh; gy++) {
      for (let gx = 0; gx < gw; gx++) {
        this.add.image(40 + gx * 56 + 28, height - 100 + gy * 56 + 28, keys[(gx + gy * 2) % 6]).setScale(1.4).setDepth(-3);
        this.add.image(width - 40 - gx * 56 - 28, height - 100 + gy * 56 + 28, keys[(gx + gy * 2 + 3) % 6]).setScale(1.4).setDepth(-3);
      }
    }

    this.add.text(width / 2, height * 0.62, 'SCORE ' + (data.score ?? 0), {
      fontFamily: 'Arial, sans-serif', fontSize: '30px', color: '#ffd83d', stroke: '#0a0a1a', strokeThickness: 5,
    }).setOrigin(0.5);
    let best = 0;
    try { best = Number(localStorage.getItem('gem_cascade_best')) || 0; } catch { /* storage blocked */ }
    if (data.score) {
      try { if (data.score > best) localStorage.setItem('gem_cascade_best', String(data.score)); } catch { /* blocked */ }
    }
    this.add.text(width / 2, height * 0.7, 'BEST ' + Math.max(best, data.score ?? 0), {
      fontFamily: 'Arial, sans-serif', fontSize: '18px', color: '#8a94b8', stroke: '#0a0a1a', strokeThickness: 3,
    }).setOrigin(0.5);
    const prompt = this.add.text(width / 2, height * 0.82, 'PRESS SPACE OR CLICK TO CONTINUE', {
      fontFamily: 'Arial, sans-serif', fontSize: '20px', color: '#ffffff', stroke: '#0a0a1a', strokeThickness: 4,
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
