import Phaser from 'phaser';
import { W, H, makeButtonTexture, label } from '../../../ui_system/Ui';

const TILES = [0, 12, 13, 84, 89, 97, 99, 103, 108, 109, 110, 111, 112, 115, 120, 121, 122];
const SOUNDS = ['impactPunch_medium_000', 'impactMetal_heavy_000', 'impactSoft_heavy_000', 'knifeSlice', 'handleCoins', 'powerUp1', 'zap1', 'click_001', 'confirmation_001', 'error_004', 'jingles_NES00', 'jingles_NES05'];

export class PreloaderScene extends Phaser.Scene {
  constructor() { super('Preloader'); }
  preload() {
    const t = label(this, W / 2, H / 2, 'loading…', 18);
    this.load.on('progress', (f: number) => t.setText('loading ' + Math.round(f * 100) + '%'));
    this.load.json('config', 'asset_manifest/config.json');
    const A = 'asset_manifest/assets/';
    for (const i of TILES) this.load.image('t' + i, A + 'tile_' + String(i).padStart(4, '0') + '.png');
    for (const s of SOUNDS) this.load.audio(s, A + s + '.ogg');
    this.load.on('loaderror', () => { /* a missing sound or tile must not stop the game: scenes fall back to text */ });
  }
  create() { makeButtonTexture(this); makeButtonTexture(this, 'btn_big', 260, 56); this.scene.start('MainMenu'); }
}
