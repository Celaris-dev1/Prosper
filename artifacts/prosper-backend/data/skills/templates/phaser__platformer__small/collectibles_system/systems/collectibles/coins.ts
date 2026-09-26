import Phaser from 'phaser';
import { TILE, DEPTH, SCORE } from '../../../core_config/systems/core/config';
import { ANIMS } from '../../../asset_system/systems/assets/asset_keys';
import { playSfx } from '../../../asset_system/systems/assets/audio';
import type { Point } from '../../../level_system/systems/level/level_data';

// Spinning, bobbing coins. Collecting one awards points through `onCollect`.
export class CoinField {
  readonly group: Phaser.Physics.Arcade.StaticGroup;
  readonly total: number;
  collected = 0;

  constructor(private scene: Phaser.Scene, points: Point[], private onCollect: (points: number) => void) {
    this.group = scene.physics.add.staticGroup();
    points.forEach((p, i) => {
      const coin = this.group.create(p.col * TILE + TILE / 2, p.row * TILE + TILE / 2, 'coin') as Phaser.Physics.Arcade.Sprite;
      coin.setScale(0.75).setDepth(DEPTH.PICKUPS).refreshBody();
      (coin.body as Phaser.Physics.Arcade.StaticBody).setCircle(18, 14, 14);
      coin.play({ key: ANIMS.COIN_SPIN, startFrame: i % 2 });
      scene.tweens.add({ targets: coin, y: coin.y - 6, duration: 700, yoyo: true, repeat: -1, ease: 'Sine.inOut', delay: (i * 90) % 700 });
    });
    this.total = points.length;
  }

  attach(player: Phaser.Physics.Arcade.Sprite): void {
    this.scene.physics.add.overlap(player, this.group, (_p, c) => this.collect(c as Phaser.Physics.Arcade.Sprite));
  }

  private collect(coin: Phaser.Physics.Arcade.Sprite): void {
    if (!coin.active) return;
    (coin.body as Phaser.Physics.Arcade.StaticBody).enable = false;
    this.collected++;
    playSfx(this.scene, 'sfx_coin', 0.5);
    this.onCollect(SCORE.COIN);
    this.scene.tweens.killTweensOf(coin);
    this.scene.tweens.add({
      targets: coin, y: coin.y - 40, alpha: 0, scale: 1.1, duration: 250,
      onComplete: () => coin.destroy(),
    });
  }
}
