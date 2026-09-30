import Phaser from 'phaser';

export class GameOverScene extends Phaser.Scene {
  constructor() {
    super('game_over');
  }

  preload() {}

  create(data: { score?: number; won?: boolean; message?: string } = {}) {
    const { width, height } = this.scale;
    const won = Boolean(data.won);
    this.cameras.main.setBackgroundColor(won ? '#193b31' : '#2a0d0a');
    const bg = this.add.tileSprite(0, 0, width, height, 'background').setOrigin(0, 0)
      .setTint(won ? 0x5fae8a : 0x8a3020).setAlpha(0.6);
    const s = height / this.textures.get('background').getSourceImage().height;
    bg.setTileScale(s, s);

    const head = data.message || (won ? 'You Win!' : 'Game Over');
    this.add.text(width / 2, height * 0.3, head, {
      fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '48px', color: won ? '#b9f2d0' : '#ffb3a0',
      stroke: '#10102a', strokeThickness: 8,
    }).setOrigin(0.5);
    this.add.image(width / 2 - 70, height * 0.47, won ? 'flag_a' : 'player_hit').setScale(won ? 0.8 : 0.55);
    this.add.text(width / 2 + 10, height * 0.47, 'SCORE ' + (data.score ?? 0), {
      fontFamily: 'Arial, sans-serif', fontSize: '30px', color: '#ffe47a', stroke: '#10102a', strokeThickness: 5,
    }).setOrigin(0, 0.5);
    const prompt = this.add.text(width / 2, height * 0.68, 'PRESS SPACE OR CLICK TO CONTINUE', {
      fontFamily: 'Arial, sans-serif', fontSize: '20px', color: '#ffffff', stroke: '#10102a', strokeThickness: 4,
    }).setOrigin(0.5);
    this.tweens.add({ targets: prompt, alpha: 0.35, duration: 600, yoyo: true, repeat: -1 });
    if (this.cache.audio.exists(won ? 'sfx_select' : 'sfx_hurt')) this.sound.play(won ? 'sfx_select' : 'sfx_hurt', { volume: 0.5 });

    // Ignore the key that ended the run for a moment so it doesn't skip this screen.
    this.time.delayedCall(600, () => {
      const go = () => this.scene.start('main_menu');
      this.input.keyboard?.once('keydown-SPACE', go);
      this.input.once('pointerdown', go);
    });
  }

  update() {}
}
