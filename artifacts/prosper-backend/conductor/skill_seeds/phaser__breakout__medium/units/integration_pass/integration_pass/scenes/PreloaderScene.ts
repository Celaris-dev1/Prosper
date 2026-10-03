import Phaser from 'phaser';
import { W, H, makeButtonTexture, label } from '../../../ui_system/Ui';
import { BRICK_W, BRICK_H, BALL_R, PADDLE_H } from '../../../breakout_system/Breakout';

const SOUNDS = ['click_001', 'confirmation_001', 'error_004', 'impactGeneric_light_000', 'impactPlate_light_000', 'impactSoft_heavy_000', 'powerUp3', 'phaserUp1', 'lowDown', 'jingles_HIT03', 'jingles_HIT00'];
export const BRICK_COLORS = [0x5ad1ff, 0x7ee081, 0xffd166, 0xff8fa3];      // 1, 2, 3 hit points, power-up brick

export class PreloaderScene extends Phaser.Scene {
  constructor() { super('Preloader'); }
  preload() {
    const t = label(this, W / 2, H / 2, 'loading…', 18);
    this.load.on('progress', (f: number) => t.setText('loading ' + Math.round(f * 100) + '%'));
    this.load.json('config', 'asset_manifest/config.json');
    for (const s of SOUNDS) this.load.audio(s, 'asset_manifest/assets/' + s + '.ogg');
    this.load.on('loaderror', () => { /* a missing sound must not stop the game */ });
  }
  create() {
    const g = this.add.graphics();
    const make = (key: string, w: number, h: number, draw: () => void) => { if (this.textures.exists(key)) return; g.clear(); draw(); g.generateTexture(key, w, h); };
    BRICK_COLORS.forEach((c, i) => make('brick' + i, BRICK_W, BRICK_H, () => {
      g.fillStyle(c, 1).fillRoundedRect(0, 0, BRICK_W, BRICK_H, 5); g.fillStyle(0xffffff, 0.28).fillRoundedRect(3, 3, BRICK_W - 6, 8, 3); g.lineStyle(2, 0x000000, 0.25).strokeRoundedRect(1, 1, BRICK_W - 2, BRICK_H - 2, 5);
    }));
    make('paddle', 200, PADDLE_H + 6, () => { g.fillStyle(0xe8eefc, 1).fillRoundedRect(0, 0, 200, PADDLE_H + 6, 9); g.fillStyle(0xffb347, 1).fillRoundedRect(0, 0, 18, PADDLE_H + 6, 8).fillRoundedRect(182, 0, 18, PADDLE_H + 6, 8); g.fillStyle(0xffffff, 0.5).fillRoundedRect(20, 2, 160, 5, 3); });
    make('ball', BALL_R * 4, BALL_R * 4, () => { g.fillStyle(0xffffff, 0.12).fillCircle(BALL_R * 2, BALL_R * 2, BALL_R * 2); g.fillStyle(0xffffff, 0.25).fillCircle(BALL_R * 2, BALL_R * 2, BALL_R * 1.4); g.fillStyle(0xffffff, 1).fillCircle(BALL_R * 2, BALL_R * 2, BALL_R); });
    make('spark', 6, 6, () => { g.fillStyle(0xffffff, 1).fillRect(0, 0, 6, 6); });
    ([['wide', 0x5ad1ff], ['multi', 0xff8fa3], ['slow', 0xffd166], ['life', 0x7ee081]] as const).forEach(([k, c]) => make('cap_' + k, 34, 20, () => { g.fillStyle(c, 1).fillRoundedRect(0, 0, 34, 20, 8); g.lineStyle(2, 0xffffff, 0.9).strokeRoundedRect(1, 1, 32, 18, 8); }));
    g.destroy();
    makeButtonTexture(this, 'btn', 150, 38, 0x1c2540, 0xffb347); makeButtonTexture(this, 'btn_big', 260, 56, 0x1c2540, 0xffb347);
    this.scene.start('MainMenu');
  }
}
