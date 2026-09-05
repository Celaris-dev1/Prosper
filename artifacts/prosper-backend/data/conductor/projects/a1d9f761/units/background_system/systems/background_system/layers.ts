import Phaser from 'phaser';
import { BACKGROUND_LAYER_CONFIGS, BACKGROUND_DEFAULT_DEPTH, BACKGROUND_DEFAULT_ALPHA } from './constants';

export class BackgroundLayers {
  private scene: Phaser.Scene;
  private layers: Phaser.GameObjects.TileSprite[] = [];

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
    this.createLayers();
  }

  private createLayers(): void {
    const { width, height } = this.scene.scale;
    BACKGROUND_LAYER_CONFIGS.forEach((config) => {
      const tileSprite = this.scene.add.tileSprite(0, 0, width, height, config.assetKey);
      tileSprite.setOrigin(0, 0);
      tileSprite.setScrollFactor(0);
      tileSprite.setDepth(BACKGROUND_DEFAULT_DEPTH);
      tileSprite.setAlpha(BACKGROUND_DEFAULT_ALPHA);
      this.layers.push(tileSprite);
    });
  }

  update(offsets: number[]): void {
    this.layers.forEach((layer, index) => {
      layer.tilePositionX = offsets[index];
    });
  }

  resize(width: number, height: number): void {
    this.layers.forEach(layer => {
      layer.width = width;
      layer.height = height;
    });
  }
}