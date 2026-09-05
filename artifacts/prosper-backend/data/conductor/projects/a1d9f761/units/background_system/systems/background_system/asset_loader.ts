import Phaser from 'phaser';
import { BACKGROUND_LAYER_CONFIGS, BACKGROUND_ASSET_BASE_PATH } from './constants';

export function loadBackgroundAssets(scene: Phaser.Scene): void {
  BACKGROUND_LAYER_CONFIGS.forEach(config => {
    if (!scene.textures.exists(config.assetKey)) {
      scene.load.image(config.assetKey, `${BACKGROUND_ASSET_BASE_PATH}${config.assetKey}.png`);
    }
  });
}

export function getBackgroundAssetKeys(): string[] {
  return BACKGROUND_LAYER_CONFIGS.map(config => config.assetKey);
}