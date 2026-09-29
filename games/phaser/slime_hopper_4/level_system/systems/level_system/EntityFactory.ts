import Phaser from 'phaser';
import { LevelData } from './LevelManager';

export interface BuiltEntities {
  solids: Phaser.Physics.Arcade.StaticGroup;
  oneWay: Phaser.Physics.Arcade.StaticGroup;
  spikes: Phaser.Physics.Arcade.StaticGroup;
  gems: Phaser.Physics.Arcade.Group;
  enemies: Phaser.Physics.Arcade.Group;
  flag: Phaser.Physics.Arcade.Sprite;
  goal: Phaser.GameObjects.Zone;
  spawn: Phaser.Math.Vector2;
  worldWidth: number;
  worldHeight: number;
}

/**
 * EntityFactory — instantiates all physics bodies for a level: ground tiles,
 * one-way platforms, spikes, gems, beetles, and the exit flag + goal zone.
 *
 * Gate fix: gems are created with `scene.physics.add.sprite` (dynamic body)
 * and gravity is disabled via the sprite config, never via
 * `body.setAllowGravity` on a possibly-static body. All collidable objects
 * come from the physics factory so they always have real bodies.
 */
export class EntityFactory {
  constructor(
    private scene: Phaser.Scene,
    private tileSize: number = 64,
  ) {}

  private cx(col: number): number { return col * this.tileSize + this.tileSize / 2; }
  private cy(row: number): number { return row * this.tileSize + this.tileSize / 2; }

  build(data: LevelData): BuiltEntities {
    const T = this.tileSize;
    const solids = this.scene.physics.add.staticGroup();
    const oneWay = this.scene.physics.add.staticGroup();
    const spikeGroup = this.scene.physics.add.staticGroup();
    const gems = this.scene.physics.add.group({ allowGravity: false, immovable: true });
    const enemies = this.scene.physics.add.group();

    // Ground: surface tile + fill below.
    for (const span of data.ground) {
      for (let col = span.from; col < span.to; col++) {
        solids.create(this.cx(col), this.cy(data.groundRow), 'ground_top');
        for (let row = data.groundRow + 1; row < data.heightTiles; row++) {
          solids.create(this.cx(col), this.cy(row), 'ground_fill');
        }
      }
    }

    // Floating platforms: one-way (land on top only).
    for (const p of data.platforms) {
      for (let i = 0; i < p.len; i++) {
        const key = p.len === 1 ? 'platform_mid'
          : i === 0 ? 'platform_left'
          : i === p.len - 1 ? 'platform_right' : 'platform_mid';
        const tile = oneWay.create(this.cx(p.col + i), this.cy(p.row), key) as Phaser.Physics.Arcade.Sprite;
        const body = tile.body as Phaser.Physics.Arcade.StaticBody;
        body.setSize(T, Math.floor(T * 0.45)).setOffset(0, 0);
      }
    }

    // Spikes: only the pointed lower part hurts.
    for (const col of data.spikes) {
      const s = spikeGroup.create(this.cx(col), this.cy(data.groundRow - 1), 'spikes') as Phaser.Physics.Arcade.Sprite;
      const body = s.body as Phaser.Physics.Arcade.StaticBody;
      body.setSize(Math.floor(T * 0.8), Math.floor(T * 0.4))
        .setOffset(Math.floor(T * 0.1), Math.floor(T * 0.6));
    }

    // Gems: dynamic sprites with gravity disabled at creation (gate fix).
    for (const g of data.gems) {
      const gem = this.scene.physics.add.sprite(this.cx(g.col), this.cy(g.row), 'coin');
      gem.setDepth(5);
      const body = gem.body as Phaser.Physics.Arcade.Body;
      if (body && typeof body.setAllowGravity === 'function') {
        body.setAllowGravity(false);
      } else if (body) {
        body.allowGravity = false;
      }
      gem.setData('collected', false);
      gems.add(gem);
    }

    // Beetles: dynamic sprites patrolling between minCol and maxCol.
    for (const e of data.enemies) {
      const beetle = this.scene.physics.add.sprite(this.cx(e.col), this.cy(data.groundRow - 1), 'enemy_walk_a');
      beetle.setDepth(5);
      beetle.setData('minX', e.minCol * T);
      beetle.setData('maxX', (e.maxCol + 1) * T);
      beetle.setData('dir', 1);
      beetle.setVelocityX(80);
      beetle.body.setSize(T * 0.8, T * 0.6).setOffset(T * 0.1, T * 0.35);
      enemies.add(beetle);
    }

    // Exit flag + full-height goal zone.
    const flag = this.scene.physics.add.staticSprite(this.cx(data.flag.col), this.cy(data.flag.row), 'flag_a');
    flag.setDepth(5);
    const goalHeight = (data.flag.row + 1) * T;
    const goal = this.scene.add.zone(this.cx(data.flag.col), goalHeight / 2, Math.floor(T * 0.5), goalHeight);
    this.scene.physics.add.existing(goal, true);

    return {
      solids,
      oneWay,
      spikes: spikeGroup,
      gems,
      enemies,
      flag,
      goal,
      spawn: new Phaser.Math.Vector2(this.cx(data.playerStart.col), this.cy(data.playerStart.row)),
      worldWidth: data.widthTiles * T,
      worldHeight: data.heightTiles * T,
    };
  }

  /** Simple patrol update for beetles created by this factory. */
  updateEnemies(enemies: Phaser.Physics.Arcade.Group, delta: number): void {
    const step = (80 * delta) / 1000;
    enemies.getChildren().forEach((obj) => {
      const b = obj as Phaser.Physics.Arcade.Sprite;
      const minX = b.getData('minX') as number;
      const maxX = b.getData('maxX') as number;
      let dir = b.getData('dir') as number;
      if (b.x <= minX) dir = 1;
      else if (b.x >= maxX) dir = -1;
      b.setData('dir', dir);
      b.x += dir * step;
      b.setFlipX(dir < 0);
      const body = b.body as Phaser.Physics.Arcade.Body;
      if (body) body.reset(b.x, b.y);
    });
  }
}