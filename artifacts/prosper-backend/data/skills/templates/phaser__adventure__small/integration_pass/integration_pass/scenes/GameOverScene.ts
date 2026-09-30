import Phaser from 'phaser';

export class GameOverScene extends Phaser.Scene {
  constructor() {
    super('game_over');
  }

  preload() {}

  create(data: { score?: number; won?: boolean; message?: string } = {}) {
    const { width, height } = this.scale;
    const won = Boolean(data.won);
    this.cameras.main.setBackgroundColor('#1a120d');
    this.add.tileSprite(0, 0, width, height, won ? 'floor_floor' : 'floor_floor').setOrigin(0, 0).setAlpha(0.4).setScale(48 / 16);

    const head = data.message || (won ? 'DUNGEON CLEARED!' : 'GAME OVER');
    this.add.text(width / 2, height * 0.28, head, {
      fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '52px', color: won ? '#8bc34a' : '#ff8a8a',
      stroke: '#1a120d', strokeThickness: 9,
    }).setOrigin(0.5);

    this.add.image(width / 2 - 90, height * 0.47, won ? 'stairs' : 'player_character').setScale(2.5);
    this.add.text(width / 2 - 55, height * 0.47, 'SCORE ' + (data.score ?? 0), {
      fontFamily: 'Arial, sans-serif', fontSize: '30px', color: '#ffe47a', stroke: '#1a120d', strokeThickness: 5,
    }).setOrigin(0, 0.5);

    let best = 0;
    try { best = Number(localStorage.getItem('dungeon_delve_best')) || 0; } catch { /* storage blocked */ }
    this.add.text(width / 2, height * 0.57, 'BEST ' + Math.max(best, data.score ?? 0), {
      fontFamily: 'Arial, sans-serif', fontSize: '18px', color: '#c9d6e8', stroke: '#1a120d', strokeThickness: 3,
    }).setOrigin(0.5);

    const prompt = this.add.text(width / 2, height * 0.72, 'PRESS SPACE OR CLICK TO CONTINUE', {
      fontFamily: 'Arial, sans-serif', fontSize: '20px', color: '#ffffff', stroke: '#1a120d', strokeThickness: 4,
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
