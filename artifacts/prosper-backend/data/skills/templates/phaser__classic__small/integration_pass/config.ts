import Phaser from 'phaser';
import { GameScene } from './GameScene';
import { TILE_SIZE, GRID_SIZE } from '../asset_manifest';

export const gameConfig: Phaser.Types.Core.GameConfig = {
  type: Phaser.AUTO,
  width: TILE_SIZE * GRID_SIZE,
  height: TILE_SIZE * GRID_SIZE,
  backgroundColor: '#000000',
  scene: [GameScene],
  scale: {
    mode: Phaser.Scale.FIT,
    autoCenter: Phaser.Scale.CENTER_BOTH,
  },
};