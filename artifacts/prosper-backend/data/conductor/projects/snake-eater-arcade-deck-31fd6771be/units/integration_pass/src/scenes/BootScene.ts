import Phaser from 'phaser';
import { assetManifest } from '../../asset_manifest/assetManifest';

export class BootScene extends Phaser.Scene {
  constructor() {
    super('BootScene');
  }

  preload() {
    // Load all assets from the manifest
    assetManifest.forEach((asset) => {
      this.load.image(asset.key, asset.url);
    });
  }

  create() {
    // Start the main game scene
    this.scene.start('GameScene');
  }
}