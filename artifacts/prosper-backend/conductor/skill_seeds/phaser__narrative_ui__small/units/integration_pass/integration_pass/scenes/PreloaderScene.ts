import Phaser from 'phaser';
import { W, H, makeButtonTexture, label } from '../../../ui_system/Ui';

const TILES = [84, 97, 99, 108, 109, 110, 111, 112, 120, 121, 122];
const PORTRAITS = ['mara', 'hale', 'singer', 'stranger'];   // generated (conductor/asset_gen), with provenance in portraits/licenses.json
const SOUNDS = ['click_001', 'confirmation_001', 'error_004', 'handleCoins', 'powerUp1', 'jingles_NES00', 'jingles_NES05'];

export class PreloaderScene extends Phaser.Scene {
  constructor() { super('Preloader'); }
  preload() {
    const t = label(this, W / 2, H / 2, 'loading…', 18);
    this.load.on('progress', (f: number) => t.setText('loading ' + Math.round(f * 100) + '%'));
    this.load.json('config', 'asset_manifest/config.json');
    const A = 'asset_manifest/assets/';
    for (const i of TILES) this.load.image('t' + i, A + 'tile_' + String(i).padStart(4, '0') + '.png');
    for (const n of PORTRAITS) this.load.image('p_' + n, A + 'portraits/portrait_' + n + '.png');
    for (const s of SOUNDS) this.load.audio(s, A + s + '.ogg');
    this.load.on('loaderror', () => { /* a missing tile or sound must not stop the game */ });
  }
  create() { makeButtonTexture(this, 'btn', 150, 38, 0x1c2540, 0xf2c46d); makeButtonTexture(this, 'btn_big', 260, 56, 0x1c2540, 0xf2c46d); makeButtonTexture(this, 'choice', 760, 44, 0x1c2540, 0x4a5a8a); this.scene.start('MainMenu'); }
}
