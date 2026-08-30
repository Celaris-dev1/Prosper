import Phaser from 'phaser';
import { assetManifest, AssetManifestItem } from '../asset_manifest';

export default class BootScene extends Phaser.Scene {
  constructor() {
    super('BootScene');
  }

  preload() {
    assetManifest.forEach((asset: AssetManifestItem) => {
      switch (asset.type) {
        case 'image':
          this.load.image(asset.key, asset.path);
          break;
        case 'spritesheet':
          this.load.spritesheet(asset.key, asset.path, asset.frameConfig);
          break;
        case 'audio':
          this.load.audio(asset.key, asset.path);
          break;
        default:
          console.warn(`Unknown asset type: ${asset.type}`);
      }
    });
  }

  create() {
    this.scene.start('MenuScene');
  }
}