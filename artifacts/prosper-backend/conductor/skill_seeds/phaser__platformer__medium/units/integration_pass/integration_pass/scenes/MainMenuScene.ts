import Phaser from 'phaser';

export class MainMenuScene extends Phaser.Scene {
  constructor() {
    super('main_menu');
  }

  preload() {}

  create() {
    const { width, height } = this.scale;
    this.cameras.main.setBackgroundColor('#8fd3ff');
    const bg = this.add.tileSprite(0, 0, width, height, 'background').setOrigin(0, 0).setTint(0xd6efff);
    const s = height / this.textures.get('background').getSourceImage().height;
    bg.setTileScale(s, s);
    this.tweens.add({ targets: bg, tilePositionX: 256, duration: 12000, repeat: -1 });

    for (let x = 0; x < width + 64; x += 64) {
      this.add.image(x + 32, height - 32, 'ground_top');
    }
    const hero = this.add.image(width * 0.22, height - 64 - 34, 'player_idle').setScale(0.55);
    this.tweens.add({ targets: hero, y: hero.y - 18, duration: 520, yoyo: true, repeat: -1, ease: 'Sine.out' });
    const enemy = this.add.image(width * 0.78, height - 64 - 22, 'enemy_walk_a').setScale(0.8).setFlipX(true);
    this.time.addEvent({ delay: 220, loop: true, callback: () => enemy.setTexture(enemy.texture.key === 'enemy_walk_a' ? 'enemy_walk_b' : 'enemy_walk_a') });
    [0.36, 0.5, 0.64].forEach((f, i) => {
      const c = this.add.image(width * f, height * 0.56, 'coin').setScale(0.7);
      this.tweens.add({ targets: c, y: c.y - 10, duration: 700, delay: i * 150, yoyo: true, repeat: -1, ease: 'Sine.inOut' });
    });

    this.add.text(width / 2, height * 0.24, ((this.cache.json.get('config') || {}).title || 'CRYSTAL CAVERNS'), {
      fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '56px', color: '#ffe47a',
      stroke: '#3b2a6b', strokeThickness: 10,
    }).setOrigin(0.5);
    this.add.text(width / 2, height * 0.36, 'Surface  -  Cave  -  Lava Fortress', {
      fontFamily: 'Arial, sans-serif', fontSize: '20px', color: '#ffffff', stroke: '#3b2a6b', strokeThickness: 4,
    }).setOrigin(0.5);
    const prompt = this.add.text(width / 2, height * 0.46, 'PRESS SPACE OR CLICK TO PLAY', {
      fontFamily: 'Arial, sans-serif', fontSize: '24px', color: '#ffffff', stroke: '#1d2b53', strokeThickness: 5,
    }).setOrigin(0.5);
    this.tweens.add({ targets: prompt, alpha: 0.35, duration: 600, yoyo: true, repeat: -1 });
    this.add.text(width / 2, height - 14, 'Arrows / WASD to move   -   Up / W / Space to jump (twice for a double jump)   -   Stomp enemies', {
      fontFamily: 'Arial, sans-serif', fontSize: '14px', color: '#ffffff', stroke: '#1d2b53', strokeThickness: 3,
    }).setOrigin(0.5, 1);

    let started = false;
    const go = () => {
      if (started) return;
      started = true;
      if (this.cache.audio.exists('sfx_select')) this.sound.play('sfx_select', { volume: 0.5 });
      this.registry.remove('cc_carry');
      this.cameras.main.fadeOut(250);
      this.cameras.main.once('camerafadeoutcomplete', () => this.scene.start('game'));
    };
    this.input.keyboard?.once('keydown-SPACE', go);
    this.input.keyboard?.once('keydown-ENTER', go);
    this.input.once('pointerdown', go);
  }

  update() {}
}
