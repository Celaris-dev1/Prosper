import Phaser from 'phaser';
import { TILE, DEPTH, ENEMY, SCORE } from '../../../core_config/systems/core/config';
import { ANIMS } from '../../../asset_system/systems/assets/asset_keys';
import { playSfx } from '../../../asset_system/systems/assets/audio';
import type { EnemyDef } from '../../../level_system/systems/level/level_data';
import type { Player } from '../../../player_controller/systems/player/player';

interface Patroller {
  sprite: Phaser.Physics.Arcade.Sprite;
  minX: number;
  maxX: number;
}

export interface CombatHooks {
  onStomp: (points: number) => void;
  onPlayerHurt: () => void;
}

// Patrolling slimes plus the contact rules: landing on an enemy from above
// squashes it (points + bounce); any other contact, or touching spikes,
// hurts the player.
export class EnemySquad {
  readonly group: Phaser.Physics.Arcade.Group;
  private patrollers: Patroller[] = [];
  stomps = 0;

  constructor(private scene: Phaser.Scene, defs: EnemyDef[], groundRow: number) {
    this.group = scene.physics.add.group({ allowGravity: true });
    for (const d of defs) {
      const sprite = this.group.create(d.col * TILE + TILE / 2, (groundRow - 1) * TILE + TILE / 2, 'enemy_walk_a') as Phaser.Physics.Arcade.Sprite;
      sprite.setScale(ENEMY.SCALE).setDepth(DEPTH.ENEMIES);
      const body = sprite.body as Phaser.Physics.Arcade.Body;
      body.setSize(52, 36).setOffset(6, 28);
      sprite.play(ANIMS.ENEMY_WALK);
      body.setVelocityX(-ENEMY.SPEED);
      this.patrollers.push({
        sprite,
        minX: d.minCol * TILE + TILE / 2,
        maxX: d.maxCol * TILE + TILE / 2,
      });
    }
  }

  attach(player: Player, solids: Phaser.Physics.Arcade.StaticGroup, spikes: Phaser.Physics.Arcade.StaticGroup, hooks: CombatHooks): void {
    this.scene.physics.add.collider(this.group, solids);
    this.scene.physics.add.overlap(player.sprite, this.group, (_p, e) => this.resolveContact(player, e as Phaser.Physics.Arcade.Sprite, hooks));
    this.scene.physics.add.overlap(player.sprite, spikes, (_p, s) => {
      if (player.hurt((s as Phaser.Physics.Arcade.Sprite).x)) hooks.onPlayerHurt();
    });
  }

  private resolveContact(player: Player, enemy: Phaser.Physics.Arcade.Sprite, hooks: CombatHooks): void {
    if (!enemy.active || !(enemy.body as Phaser.Physics.Arcade.Body).enable) return;
    const pb = player.body;
    const eb = enemy.body as Phaser.Physics.Arcade.Body;
    const fromAbove = pb.velocity.y > 0 && pb.bottom - eb.top < 22;
    if (fromAbove) {
      this.squash(enemy);
      player.bounce();
      this.stomps++;
      hooks.onStomp(SCORE.STOMP);
    } else if (player.hurt(enemy.x)) {
      hooks.onPlayerHurt();
    }
  }

  private squash(enemy: Phaser.Physics.Arcade.Sprite): void {
    const body = enemy.body as Phaser.Physics.Arcade.Body;
    body.enable = false;
    enemy.anims.stop();
    enemy.setTexture('enemy_flat');
    playSfx(this.scene, 'sfx_bump');
    this.scene.tweens.add({ targets: enemy, alpha: 0, delay: 350, duration: 300, onComplete: () => enemy.destroy() });
  }

  update(): void {
    for (const p of this.patrollers) {
      const s = p.sprite;
      if (!s.active) continue;
      const body = s.body as Phaser.Physics.Arcade.Body;
      if (!body.enable) continue;
      if (s.x <= p.minX || body.blocked.left) body.setVelocityX(ENEMY.SPEED);
      else if (s.x >= p.maxX || body.blocked.right) body.setVelocityX(-ENEMY.SPEED);
      s.setFlipX(body.velocity.x > 0);
    }
  }
}
