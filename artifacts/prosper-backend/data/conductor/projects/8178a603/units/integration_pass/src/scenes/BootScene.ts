import Phaser from 'phaser';
import { assetManifest } from 'asset_manifest';

export default class BootScene extends Phaser.Scene {
  constructor() {
    super('BootScene');
  }

  preload() {
    assetManifest.forEach((asset: any) => {
      if (asset.type === 'image') {
        this.load.image(asset.key, asset.url);
      } else if (asset.type === 'spritesheet') {
        this.load.spritesheet(asset.key, asset.url, asset.frameConfig);
      } else if (asset.type === 'audio') {
        this.load.audio(asset.key, asset.url);
      }
    });
  }

  create() {
    this.scene.start('GameScene');
  }
}