import Phaser from 'phaser';

const TILE_SIZE = 32;
const PLAYER_SPEED = 220;

/**
 * GameScene — Player Controller unit.
 *
 * Owns the player hero: keyboard input (arrows + WASD), normalized movement,
 * a small animation FSM (idle/walk × facing direction), world-bound collision,
 * and a camera that follows the player.
 *
 * Placeholder textures are generated at runtime so the scene runs without
 * external art assets. In the full game these keys come from the
 * asset_manifest unit; the keys used here ('player', 'floor', 'wall') are
 * intended to match that manifest.
 */
export class GameScene extends Phaser.Scene {  preload() {
    this.load.image('player', 'asset_manifest/assets/downloaded/hint_player_sprite/Walk_1.gif');
    // Generate placeholder textures so the scene runs without external assets.
    // (asset_manifest keys: 'player', 'floor', 'wall')
    const g = this.make.graphics({ x: 0, y: 0, add: false });

    // Player body
    g.fillStyle(0x66ccff, 1);
    g.fillRect(0, 0, TILE_SIZE, TILE_SIZE);
    g.lineStyle(2, 0x2a6f97, 1);
    g.strokeRect(0, 0, TILE_SIZE, TILE_SIZE);
    g/* prosper: placeholder 'player' -> downloaded asset */;
    g.clear();

    // Floor tile
    g.fillStyle(0x2b2f3a, 1);
    g.fillRect(0, 0, TILE_SIZE, TILE_SIZE);
    g.lineStyle(1, 0x3a3f4d, 1);
    g.strokeRect(0, 0, TILE_SIZE, TILE_SIZE);
    g.generateTexture('floor', TILE_SIZE, TILE_SIZE);
    g.clear();

    // Wall tile
    g.fillStyle(0x4a4f5c, 1);
    g.fillRect(0, 0, TILE_SIZE, TILE_SIZE);
    g.lineStyle(2, 0x22252c, 1);
    g.strokeRect(0, 0, TILE_SIZE, TILE_SIZE);
    g.generateTexture('wall', TILE_SIZE, TILE_SIZE);
    g.clear();

    g.destroy();
  }

  create() {
    // Build a simple room so the player has somewhere to walk.
    const worldW = 40 * TILE_SIZE;
    const worldH = 30 * TILE_SIZE;
    this.physics.world.setBounds(0, 0, worldW, worldH);

    // Visual floor (non-colliding).
    this.add.tileSprite(worldW / 2, worldH / 2, worldW, worldH, 'floor');

    // Border walls so the player cannot leave the world.
    const walls = this.physics.add.staticGroup();
    const t = TILE_SIZE;
    walls.create(worldW / 2, -t / 2, 'wall');          // top
    walls.create(worldW / 2, worldH + t / 2, 'wall');  // bottom
    walls.create(-t / 2, worldH / 2, 'wall');          // left
    walls.create(worldW + t / 2, worldH / 2, 'wall');  // right

    // Player hero.
    this.player = this.physics.add.sprite(worldW / 2, worldH / 2, 'player');
    this.player.setCollideWorldBounds(true);
    this.player.setDepth(10);
    this.physics.add.collider(this.player, walls);

    // Input: arrow keys + WASD.
    this.cursors = this.input.keyboard.createCursorKeys();
    this.wasd = this.input.keyboard.addKeys('W,A,S,D');

    // Camera follows the player with gentle lerp.
    this.cameras.main.startFollow(this.player, true, 0.1, 0.1);
    this.cameras.main.setBounds(0, 0, worldW, worldH);

    this.moveState = 'idle';
    this.facing = 'down';
    this.gameOver = false;
  }

  update(_time: number, _delta: number) {
    if (this.gameOver || !this.player) {
      return;
    }

    // Gather input (arrows OR WASD).
    const left = this.cursors.left.isDown || this.wasd.A.isDown;
    const right = this.cursors.right.isDown || this.wasd.D.isDown;
    const up = this.cursors.up.isDown || this.wasd.W.isDown;
    const down = this.cursors.down.isDown || this.wasd.S.isDown;

    let vx = 0;
    let vy = 0;
    if (left) vx -= 1;
    if (right) vx += 1;
    if (up) vy -= 1;
    if (down) vy += 1;

    // Normalize diagonal movement so speed stays constant.
    if (vx !== 0 && vy !== 0) {
      const inv = 1 / Math.sqrt(2);
      vx *= inv;
      vy *= inv;
    }

    this.player.setVelocity(vx * PLAYER_SPEED, vy * PLAYER_SPEED);

    // Animation FSM: pick facing from the dominant axis, then idle vs walk.
    const moving = vx !== 0 || vy !== 0;
    if (moving) {
      if (Math.abs(vx) >= Math.abs(vy)) {
        this.facing = vx > 0 ? 'right' : 'left';
      } else {
        this.facing = vy > 0 ? 'down' : 'up';
      }
      this.moveState = 'walk';
    } else {
      this.moveState = 'idle';
    }

    // Flip the sprite horizontally when facing left (placeholder texture is
    // symmetric, but this wires the FSM for real art later).
    this.player.setFlipX(this.facing === 'left');

    // Expose state for other systems (attacks, AI, HUD).
    this.player.setData('facing', this.facing);
    this.player.setData('moveState', this.moveState);
  }

  constructor() {
    super('GameScene');
    this.player = null;
    this.cursors = null;
    this.wasd = null;
    this.moveState = 'idle'; // 'idle' | 'walk'
    this.facing = 'down';    // 'up' | 'down' | 'left' | 'right'
    this.gameOver = false;
  }

  

  

  
}