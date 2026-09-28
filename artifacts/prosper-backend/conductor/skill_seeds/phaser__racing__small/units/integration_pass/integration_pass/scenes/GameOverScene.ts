import Phaser from 'phaser';

export class GameOverScene extends Phaser.Scene {
  constructor() {
    super('game_over');
  }

  preload() {}

  create(data: { score?: number; won?: boolean; message?: string } = {}) {
    const { width, height } = this.scale;
    const won = Boolean(data.won);
    this.cameras.main.setBackgroundColor('#1d3a1d');
    this.add.tileSprite(0, 0, width, height, 'background').setOrigin(0, 0).setScale(0.5).setAlpha(0.7);
    const head = data.message || (won ? 'CHAMPION!' : 'YOU FINISHED');
    this.add.text(width / 2, height * 0.28, head, {
      fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '52px', color: won ? '#7cfc00' : '#ffe47a',
      stroke: '#1d3a1d', strokeThickness: 9,
    }).setOrigin(0.5);
    this.add.image(width / 2 - 80, height * 0.47, 'finish_flag').setScale(0.6);
    this.add.text(width / 2 - 55, height * 0.47, 'LAPS ' + (data.score ?? 3), {
      fontFamily: 'Arial, sans-serif', fontSize: '30px', color: '#ffe47a', stroke: '#1d3a1d', strokeThickness: 5,
    }).setOrigin(0, 0.5);
    let best = 0;
    try { best = Number(localStorage.getItem('turbo_circuit_best')) || 0; } catch { /* storage blocked */ }
    this.add.text(width / 2, height * 0.57, 'BEST ' + Math.max(best, data.score ?? 0), {
      fontFamily: 'Arial, sans-serif', fontSize: '18px', color: '#c9d6e8', stroke: '#1d3a1d', strokeThickness: 3,
    }).setOrigin(0.5);
    const prompt = this.add.text(width / 2, height * 0.72, won ? 'PRESS SPACE OR CLICK TO CONTINUE' : 'PRESS SPACE OR CLICK TO RETRY', {
      fontFamily: 'Arial, sans-serif', fontSize: '20px', color: '#ffffff', stroke: '#1d3a1d', strokeThickness: 4,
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
