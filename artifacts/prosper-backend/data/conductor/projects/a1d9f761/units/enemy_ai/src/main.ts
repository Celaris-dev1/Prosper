import Phaser from '../phaser-shim';
import { EnemyManager } from '../enemyManager';

export class GameScene extends Phaser.Scene {  preload() {
    this.load.image('hint_background_layer', 'asset_manifest/assets/downloaded/hint_background_layer/template-floor-layer-hole.png');
    this.load.image('hint_platform_tile', 'asset_manifest/assets/downloaded/hint_platform_tile/platform-fortified.png');
  }

  create() {
    this.enemyManager = new EnemyManager(this);
  }

  update(_time: number, _delta: number) {
    this.enemyManager.update();
  }

  enemyManager: EnemyManager;
  constructor() {
    super('GameScene');
  }

  

  
}