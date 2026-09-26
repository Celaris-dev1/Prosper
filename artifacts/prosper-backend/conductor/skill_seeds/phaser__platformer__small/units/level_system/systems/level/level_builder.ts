import Phaser from 'phaser';
import { TILE, DEPTH } from '../../../core_config/systems/core/config';
import { ANIMS } from '../../../asset_system/systems/assets/asset_keys';
import { LevelData, validateLevel } from './level_data';

export interface BuiltLevel {
  data: LevelData;
  solids: Phaser.Physics.Arcade.StaticGroup;     // ground: collide from every side
  oneWay: Phaser.Physics.Arcade.StaticGroup;     // floating platforms: land on top only
  spikes: Phaser.Physics.Arcade.StaticGroup;
  flag: Phaser.Physics.Arcade.Sprite;
  goal: Phaser.GameObjects.Zone;                 // full-height finish trigger at the flag column
  worldWidth: number;
  worldHeight: number;
  spawn: Phaser.Math.Vector2;
}

const cx = (col: number) => col * TILE + TILE / 2;
const cy = (row: number) => row * TILE + TILE / 2;

export function buildLevel(scene: Phaser.Scene, data: LevelData): BuiltLevel {
  validateLevel(data);
  const solids = scene.physics.add.staticGroup();
  const oneWay = scene.physics.add.staticGroup();
  const spikes = scene.physics.add.staticGroup();

  for (const span of data.ground) {
    for (let col = span.from; col < span.to; col++) {
      solids.create(cx(col), cy(data.groundRow), 'ground_top').setDepth(DEPTH.LEVEL);
      for (let row = data.groundRow + 1; row < data.heightTiles; row++) {
        solids.create(cx(col), cy(row), 'ground_fill').setDepth(DEPTH.LEVEL);
      }
    }
  }

  for (const p of data.platforms) {
    for (let i = 0; i < p.len; i++) {
      const key = p.len === 1 ? 'platform_mid'
        : i === 0 ? 'platform_left'
        : i === p.len - 1 ? 'platform_right' : 'platform_mid';
      const tile = oneWay.create(cx(p.col + i), cy(p.row), key) as Phaser.Physics.Arcade.Sprite;
      tile.setDepth(DEPTH.LEVEL);
      // The art is a thin slab in the top half of the tile.
      const body = tile.body as Phaser.Physics.Arcade.StaticBody;
      body.setSize(TILE, TILE * 0.45).setOffset(0, 0);
    }
  }

  for (const col of data.spikes) {
    const s = spikes.create(cx(col), cy(data.groundRow - 1), 'spikes') as Phaser.Physics.Arcade.Sprite;
    s.setDepth(DEPTH.LEVEL);
    // Only the pointed lower part hurts.
    (s.body as Phaser.Physics.Arcade.StaticBody).setSize(TILE * 0.8, TILE * 0.4).setOffset(TILE * 0.1, TILE * 0.6);
  }

  const flag = scene.physics.add.staticSprite(cx(data.flag.col), cy(data.flag.row), 'flag_a');
  flag.play(ANIMS.FLAG_WAVE).setDepth(DEPTH.LEVEL);
  // The flag art is one tile tall; a normal jump would sail over it. The goal
  // is the whole column above the flag, like a finish pole.
  const goalHeight = (data.flag.row + 1) * TILE;
  const goal = scene.add.zone(cx(data.flag.col), goalHeight / 2, TILE * 0.5, goalHeight);
  scene.physics.add.existing(goal, true);

  return {
    data,
    solids,
    oneWay,
    spikes,
    flag,
    goal,
    worldWidth: data.widthTiles * TILE,
    worldHeight: data.heightTiles * TILE,
    spawn: new Phaser.Math.Vector2(cx(data.playerStart.col), cy(data.playerStart.row)),
  };
}

// Collider process callback for one-way platforms: only block a body that is
// falling and was above the platform top on the previous frame.
export function oneWayProcess(
  obj: Phaser.Types.Physics.Arcade.GameObjectWithBody | Phaser.Tilemaps.Tile,
  platform: Phaser.Types.Physics.Arcade.GameObjectWithBody | Phaser.Tilemaps.Tile,
): boolean {
  const body = (obj as Phaser.Types.Physics.Arcade.GameObjectWithBody).body as Phaser.Physics.Arcade.Body;
  const top = ((platform as Phaser.Types.Physics.Arcade.GameObjectWithBody).body as Phaser.Physics.Arcade.StaticBody).top;
  return body.velocity.y >= 0 && body.prev.y + body.height <= top + 4;
}
