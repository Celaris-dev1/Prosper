import Phaser from 'phaser';
import { W, H, makeButtonTexture, label } from '../../../ui_system/Ui';

const TILES = [0, 1, 2, 3, 4, 5, 15, 16, 27, 28, 29, 12, 13, 14, 24, 25, 26, 36, 37, 38, 43, 44, 45, 46, 80, 81, 82, 83, 93, 94, 52, 53, 54, 64, 65, 66, 48, 49, 50, 60, 61, 62, 72, 73, 74, 75, 84, 85, 86, 87, 76, 77, 78, 79, 88, 89, 90, 91, 115, 116, 117, 106, 107];
const SOUNDS = ['handleCoins', 'handleCoins2', 'handleSmallLeather', 'click_001', 'confirmation_001', 'confirmation_002', 'error_004', 'maximize_003', 'powerUp3', 'jingles_NES05'];

export class PreloaderScene extends Phaser.Scene {
  constructor() { super('Preloader'); }
  preload() {
    const t = label(this, W / 2, H / 2, 'loading…', 18);
    this.load.on('progress', (f: number) => t.setText('loading ' + Math.round(f * 100) + '%'));
    this.load.json('config', 'asset_manifest/config.json');
    const A = 'asset_manifest/assets/';
    for (const i of TILES) this.load.image('t' + i, A + 'tile_' + String(i).padStart(4, '0') + '.png');
    for (const s of SOUNDS) this.load.audio(s, A + s + '.ogg');
    this.load.on('loaderror', () => { /* a missing tile or sound must not stop the game */ });
  }
  create() { makeButtonTexture(this, 'btn', 150, 38, 0x2b3a2e, 0xffd23f); makeButtonTexture(this, 'btn_big', 260, 56, 0x2b3a2e, 0xffd23f); makeButtonTexture(this, 'row', 450, 44, 0x1d2b21, 0x4a6b50); this.scene.start('MainMenu'); }
}
