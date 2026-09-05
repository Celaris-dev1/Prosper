import Phaser from 'phaser';

export class GameScene extends Phaser.Scene {  preload() {
    // Tilemap and tileset
    this.load.tilemapTiledJSON(this.levelKey, `assets/${this.levelKey}.json`);
    this.load.image('tiles', 'assets/tileset.png');

    // Simple player sprite (placeholder)
    this.load.image('player', 'assets/player.png');

    // Checkpoint and exit markers (optional graphics)
    this.load.image('checkpoint', 'assets/checkpoint.png');
    this.load.image('exit', 'assets/exit.png');
  }

  create() {
    // Create the tilemap
    const map = this.make.tilemap({ key: this.levelKey });
    const tileset = map.addTilesetImage('tileset', 'tiles');

    // Layers
    const background = map.createLayer('Background', tileset, 0, 0);
    const platforms = map.createLayer('Collision', tileset, 0, 0);
    const objects = map.getObjectLayer('Objects');

    // Enable collisions on the platforms layer
    platforms.setCollisionByProperty({ collides: true });

    // Set world bounds to match the map size
    this.physics.world.setBounds(0, 0, map.widthInPixels, map.heightInPixels);
    this.cameras.main.setBounds(0, 0, map.widthInPixels, map.heightInPixels);

    // Create player at start position (or last checkpoint)
    const startPoint = this.findObjectByName(objects, 'PlayerStart');
    const spawnX = this.checkpoint?.x ?? (startPoint?.x ?? 100);
    const spawnY = this.checkpoint?.y ?? (startPoint?.y ?? 300);
    this.player = this.physics.add.sprite(spawnX, spawnY, 'player');
    this.player.setCollideWorldBounds(true);
    this.player.setBounce(0.1);
    this.physics.add.collider(this.player, platforms);

    // Camera follows player
    this.cameras.main.startFollow(this.player, true, 0.08, 0.08);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();

    // Create checkpoint sprites (optional visual)
    objects?.objects?.forEach(obj => {
      if (obj.type === 'Checkpoint') {
        const cp = this.physics.add.staticSprite(obj.x!, obj.y! - obj.height!, 'checkpoint');
        this.physics.add.overlap(this.player, cp, () => {
          this.checkpoint = new Phaser.Math.Vector2(cp.x, cp.y - cp.height / 2);
        });
      }
      if (obj.type === 'Exit') {
        const exit = this.physics.add.staticSprite(obj.x!, obj.y! - obj.height!, 'exit');
        this.physics.add.overlap(this.player, exit, () => {
          this.handleLevelComplete();
        });
      }
    });

    // Simple UI text
    this.add.text(16, 16, `Score: ${this.score}`, { fontSize: '18px', color: '#fff' }).setScrollFactor(0);
    this.add.text(16, 36, `Lives: ${this.lives}`, { fontSize: '18px', color: '#fff' }).setScrollFactor(0);
  }

  update(_time: number, _delta: number) {
    if (!this.player) return;

    const speed = 200;
    const jumpSpeed = -400;

    // Horizontal movement
    if (this.cursors.left?.isDown) {
      this.player.setVelocityX(-speed);
      this.player.setFlipX(true);
    } else if (this.cursors.right?.isDown) {
      this.player.setVelocityX(speed);
      this.player.setFlipX(false);
    } else {
      this.player.setVelocityX(0);
    }

    // Jumping – only allow when touching down
    if (this.cursors.up?.isDown && this.player.body.blocked.down) {
      this.player.setVelocityY(jumpSpeed);
    }

    // Simple out‑of‑bounds death handling
    if (this.player.y > this.physics.world.bounds.height + 200) {
      this.lives--;
      if (this.lives <= 0) {
        this.scene.restart(); // restart whole scene on game over
      } else {
        // respawn at last checkpoint or start
        const respawnX = this.checkpoint?.x ?? 100;
        const respawnY = this.checkpoint?.y ?? 300;
        this.player.setPosition(respawnX, respawnY);
        this.player.setVelocity(0, 0);
      }
    }
  }

  private player!: Phaser.Types.Physics.Arcade.SpriteWithDynamicBody;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private checkpoint: Phaser.Math.Vector2 | null = null;
  private score = 0;
  private lives = 3;
  private levelKey = 'level1';

  constructor() {
    super('GameScene');
  }

  

  

  

  /** Helper to locate an object by its name property in an object layer */
  private findObjectByName(layer: Phaser.Tilemaps.ObjectLayer | undefined, name: string) {
    return layer?.objects?.find(o => o.name === name);
  }

  /** Called when the player reaches the exit tile */
  private handleLevelComplete() {
    // For demo purposes we simply restart the same level.
    // In a full game you would load the next level key here.
    this.scene.restart();
  }
}