import Phaser from 'phaser';
import { GAME_WIDTH, GAME_HEIGHT, DEPTH } from '../../../core_config/systems/core/config';

const SCALE = GAME_HEIGHT / 256;   // background textures are 256x256

// Screen-fixed sky + hills layers. 'background_hills' is the hills texture
// with its white sky keyed out (built by the preloader), so the blue sky
// layer shows through. Used by gameplay (with parallax) and by the
// menu/result screens.
export function addBackdrop(scene: Phaser.Scene): { sky: Phaser.GameObjects.TileSprite; hills: Phaser.GameObjects.TileSprite } {
  const sky = scene.add.tileSprite(0, 0, GAME_WIDTH, GAME_HEIGHT, 'background_sky')
    .setOrigin(0).setScrollFactor(0).setDepth(DEPTH.BACKGROUND - 1);
  const hillsKey = scene.textures.exists('background_hills') ? 'background_hills' : 'background';
  const hills = scene.add.tileSprite(0, 0, GAME_WIDTH, GAME_HEIGHT, hillsKey)
    .setOrigin(0).setScrollFactor(0).setDepth(DEPTH.BACKGROUND);
  sky.setTileScale(SCALE);
  hills.setTileScale(SCALE);
  return { sky, hills };
}

export class Parallax {
  private hills: Phaser.GameObjects.TileSprite;

  constructor(private scene: Phaser.Scene) {
    this.hills = addBackdrop(scene).hills;
  }

  update(): void {
    // tilePosition is in texture pixels; divide by the tile scale so the
    // hills move at 30% of the camera's world-space scroll.
    this.hills.tilePositionX = (this.scene.cameras.main.scrollX * 0.3) / SCALE;
  }
}
