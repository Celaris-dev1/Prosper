import Phaser from 'phaser';

export class MainMenuScene extends Phaser.Scene {
  constructor() {
    super('main_menu');
  }

  preload() {}

  create() {
    const { width, height } = this.scale;
    this.cameras.main.setBackgroundColor('#0b0820');
    const bg = this.add.tileSprite(0, 0, width, height, 'background').setOrigin(0, 0);
    this.tweens.add({ targets: bg, tilePositionY: -512, duration: 14000, repeat: -1 });

    const sling = this.add.image(width / 2, height * 0.6, 'slingshot').setScale(1);
    const proj = this.add.image(width / 2 + 12, height * 0.6 - 8, 'projectile').setScale(0.68);
    const trajectory = this.add.tileSprite(width / 2, height * 0.45, 8, 200, 'trajectory_dot').setOrigin(0.5, 0).setAlpha(0.4);
    this.tweens.add({ targets: [sling, proj], y: '-=12', duration: 900, yoyo: true, repeat: -1, ease: 'Sine.inOut' });
    this.tweens.add({ targets: trajectory, height: 260, duration: 1200, yoyo: true, repeat: -1, ease: 'Sine.inOut' });

    this.add.text(width / 2, height * 0.22, ((this.cache.json.get('config') || {}).title || 'CRATE TOPPLER'), {
      fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '60px', color: '#7fd8ff', stroke: '#0b0820', strokeThickness: 10,
    }).setOrigin(0.5);
    this.add.text(width / 2, height * 0.34, 'Drag the ball back from the slingshot and release to topple the structures', {
      fontFamily: 'Arial, sans-serif', fontSize: '18px', color: '#ffffff', stroke: '#0b0820', strokeThickness: 4,
    }).setOrigin(0.5);
    const prompt = this.add.text(width / 2, height * 0.46, 'PRESS SPACE OR CLICK TO LAUNCH', {
      fontFamily: 'Arial, sans-serif', fontSize: '24px', color: '#ffe47a', stroke: '#0b0820', strokeThickness: 5,
    }).setOrigin(0.5);
    this.tweens.add({ targets: prompt, alpha: 0.35, duration: 600, yoyo: true, repeat: -1 });
    this.add.text(width / 2, height - 12, 'Mouse: drag from ball   -   R: restart level   -   5 levels, 3 stars each', {
      fontFamily: 'Arial, sans-serif', fontSize: '14px', color: '#c9d6e8', stroke: '#0b0820', strokeThickness: 3,
    }).setOrigin(0.5, 1);

    this.add.text(width / 2, height * 0.82, 'BEST ' + this.readBest(), {
      fontFamily: 'Arial, sans-serif', fontSize: '16px', color: '#c9d6e8', stroke: '#0b0820', strokeThickness: 3,
    }).setOrigin(0.5);

    let started = false;
    const go = () => {
      if (started) return;
      started = true;
      if (this.cache.audio.exists('sfx_select')) { this.sound.play('sfx_select', { volume: 0.5 }); }
      this.cameras.main.fadeOut(250);
      this.cameras.main.once('camerafadeoutcomplete', () => this.scene.start('game'));
    };
    this.input.keyboard?.once('keydown-SPACE', go);
    this.input.keyboard?.once('keydown-ENTER', go);
    this.input.once('pointerdown', go);
  }

  private readBest(): number {
    try { return Number(localStorage.getItem('crate_toppler_best')) || 0; } catch { return 0; }
  }

  update() {}
}
