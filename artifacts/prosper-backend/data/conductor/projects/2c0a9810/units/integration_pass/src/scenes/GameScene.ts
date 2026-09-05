import Phaser from 'phaser';
import { Maze } from '../core_gameplay/Maze';
import { Player } from '../core_gameplay/Player';
import { HUD } from '../ui_system/HUD';

export class GameScene extends Phaser.Scene {  preload() {
    // Generate simple textures for all game objects
    this.textures.generate('player', { data: ['66ccff'], pixelWidth: 32, pixelHeight: 32 });
    this.textures.generate('wall', { data: ['888888'], pixelWidth: 32, pixelHeight: 32 });
    this.textures.generate('floor', { data: ['222222'], pixelWidth: 32, pixelHeight: 32 });
    this.textures.generate('key', { data: ['ffff00'], pixelWidth: 32, pixelHeight: 32 });
    this.textures.generate('door', { data: ['ff0000'], pixelWidth: 32, pixelHeight: 32 });
  }

  create() {
    // Initialize maze (10x10 grid)
    this.maze = new Maze(10, 10);
    this.maze.generate();

    const tileSize = 32;
    const grid = this.maze.getGrid();

    // Create static physics group for walls
    this.wallGroup = this.physics.add.staticGroup();

    // Draw maze tiles and add walls to physics group
    for (let y = 0; y < grid.length; y++) {
      for (let x = 0; x < grid[y].length; x++) {
        const tile = grid[y][x];
        const color = tile === 1 ? 0x888888 : 0x222222;
        const rect = this.add.rectangle(
          x * tileSize + tileSize / 2,
          y * tileSize + tileSize / 2,
          tileSize,
          tileSize,
          color
        );
        if (tile === 1) {
          this.wallGroup.add(rect);
        }
      }
    }

    // Place player at start (0,0)
    this.player = this.add.rectangle(tileSize / 2, tileSize / 2, tileSize - 4, tileSize - 4, 0x66ccff);
    this.physics.add.existing(this.player);
    const body = this.player.body as Phaser.Physics.Arcade.Body;
    body.setCollideWorldBounds(true);

    // Place key at a fixed location (e.g., bottom-right corner)
    const keyX = (grid[0].length - 2) * tileSize + tileSize / 2;
    const keyY = (grid.length - 2) * tileSize + tileSize / 2;
    this.keySprite = this.add.rectangle(keyX, keyY, tileSize - 8, tileSize - 8, 0xffff00);

    // Place door at exit (top-right corner)
    const doorX = (grid[0].length - 1) * tileSize + tileSize / 2;
    const doorY = 0 * tileSize + tileSize / 2;
    this.doorSprite = this.add.rectangle(doorX, doorY, tileSize - 4, tileSize - 4, 0xff0000);
    this.physics.add.existing(this.doorSprite, true); // static body

    // Set up input
    this.cursors = this.input.keyboard.createCursorKeys();

    // Create HUD
    this.hud = new HUD(this, 0, 0);
    this.hud.setKeys(this.keysCollected, this.totalKeys);
    this.hud.setTimer(this.timer);

    // Timer countdown
    this.time.addEvent({
      delay: 1000,
      callback: () => {
        if (!this.gameOver) {
          this.timer--;
          this.hud.setTimer(this.timer);
          if (this.timer <= 0) {
            this.gameOver = true;
            this.hud.showGameOver(false);
          }
        }
      },
      loop: true
    });

    // Collision detection
    this.physics.add.collider(this.player, this.wallGroup);
    this.physics.add.overlap(this.player, this.keySprite, this.collectKey, undefined, this);
    this.physics.add.overlap(this.player, this.doorSprite, this.openDoor, undefined, this);
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) return;

    const body = this.player.body as Phaser.Physics.Arcade.Body;
    if (!body) return;

    const speed = 200;
    body.setVelocity(0);

    if (this.cursors.left.isDown) {
      body.setVelocityX(-speed);
    } else if (this.cursors.right.isDown) {
      body.setVelocityX(speed);
    }

    if (this.cursors.up.isDown) {
      body.setVelocityY(-speed);
    } else if (this.cursors.down.isDown) {
      body.setVelocityY(speed);
    }
  }

  private player!: Phaser.GameObjects.Rectangle;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private maze!: Maze;
  private hud!: HUD;
  private keysCollected = 0;
  private totalKeys = 1;
  private timer = 30;
  private gameOver = false;
  private keySprite!: Phaser.GameObjects.Rectangle;
  private doorSprite!: Phaser.GameObjects.Rectangle;
  private wallGroup!: Phaser.Physics.Arcade.StaticGroup;

  constructor() {
    super('GameScene');
  }

  

  

  

  private collectKey(player: Phaser.GameObjects.Rectangle, key: Phaser.GameObjects.Rectangle) {
    key.destroy();
    this.keysCollected++;
    this.hud.setKeys(this.keysCollected, this.totalKeys);
  }

  private openDoor(player: Phaser.GameObjects.Rectangle, door: Phaser.GameObjects.Rectangle) {
    if (this.keysCollected >= this.totalKeys) {
      this.gameOver = true;
      this.hud.showGameOver(true);
    }
  }
}