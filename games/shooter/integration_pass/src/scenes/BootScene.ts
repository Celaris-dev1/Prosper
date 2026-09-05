import Phaser from 'phaser';
import { assetManifest } from '../assets/asset_manifest';

export class BootScene extends Phaser.Scene {  preload() {
    // Load all assets from the manifest
    assetManifest.images.forEach((image) => {
      this.load.image(image.key, image.path);
    });
    assetManifest.audio.forEach((audio) => {
      this.load.audio(audio.key, audio.path);
    });
    assetManifest.spritesheets.forEach((sheet) => {
      this.load.spritesheet(sheet.key, sheet.path, sheet.frameConfig);
    });
  }

  create() {
    this.scene.start('GameScene');
  }

  update(_time: number, _delta: number) {
    // Deterministic scaffold (v1.txt §1.2). Replace with per-frame logic.
    // The body MUST do real work — input polling, movement, collision, scoring,
    // or wired helper calls. An empty body is rejected at merge as a dead stub.
  }

  constructor() {
    super('BootScene');
  }

  

  

  
}