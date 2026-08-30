import Phaser from 'phaser';
import { assetManifest } from '../../../asset_manifest';

interface AssetEntry {
  type: 'image' | 'spritesheet' | 'audio';
  key: string;
  url: string;
  frameConfig?: Phaser.Types.Loader.FileTypes.ImageFrameConfig;
}

export class BootScene extends Phaser.Scene {
  constructor() {
    super('BootScene');
  }

  preload(): void {
    (assetManifest as AssetEntry[]).forEach(asset => {
      switch (asset.type) {
        case 'image':
          this.load.image(asset.key, asset.url);
          break;
        case 'spritesheet':
          this.load.spritesheet(asset.key, asset.url, asset.frameConfig);
          break;
        case 'audio':
          this.load.audio(asset.key, asset.url);
          break;
        default:
          console.warn(`Unsupported asset type: ${asset.type}`);
      }
    });
  }

  create(): void {
    this.scene.start('GameScene');
  }
}