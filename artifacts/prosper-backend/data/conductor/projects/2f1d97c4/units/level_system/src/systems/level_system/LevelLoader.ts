import Phaser from 'phaser';
import { LevelData, LevelSection, TileType, EnemySpawn, ChecksumData } from './LevelData';
import { SectionManager } from './SectionManager';
import { CameraController } from './CameraController';
import { ObjectPool } from './ObjectPool';

export class LevelLoader extends Phaser.Scene {
  private levelData: LevelData;
  private sectionManager: SectionManager;
  private cameraController: CameraController;
  private objectPool: ObjectPool;
  private player!: Phaser.Physics.Arcade.Sprite;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private currentLevel: number = 1;
  private isLoaded: boolean = false;

  constructor() {
    super({ key: 'LevelLoader' });
    this.levelData = new LevelData();
    this.sectionManager = new SectionManager(this);
    this.cameraController = new CameraController(this);
    this.objectPool = new ObjectPool(this);
  }

  preload(): void {
    // Load assets required for all levels
    this.load.image('tiles', 'https://labs.phaser.io/assets/tilemaps/tiles/drawtiles1.png');
    this.load.image('leaf', 'https://labs.phaser.io/assets/sprites/phaser-dude.png');
    this.load.image('acorn', 'https://labs.phaser.io/assets/sprites/acorn.png');
    this.load.image('enemy', 'https://labs.phaser.io/assets/sprites/alien-monster.png');
    this.load.spritesheet('player', 'https://labs.phaser.io/assets/sprites/phaser-dude.png', { frameWidth: 32, frameHeight: 48 });
  }

  create(): void {
    // Initialize physics and world bounds
    this.physics.world.setBounds(0, 0, 2000, 600);
    this.cursors = this.input.keyboard.createCursorKeys();

    // Load and validate level data
    this.loadLevel(this.currentLevel);

    // Create player
    this.player = this.physics.add.sprite(100, 300, 'player');
    this.player.setCollideWorldBounds(true);
    this.player.setBounce(0.2);
    this.player.setGravityY(300);

    // Initialize systems
    this.sectionManager.init(this.levelData.getLevel(this.currentLevel));
    this.cameraController.init(this.player, this.cursors);
    this.objectPool.init();

    // Set up collision detection
    this.physics.add.collider(this.player, this.sectionManager.getPlatformGroup());
    this.physics.add.overlap(this.player, this.objectPool.getAcornGroup(), this.collectAcorn, undefined, this);
    this.physics.add.overlap(this.player, this.objectPool.getEnemyGroup(), this.hitEnemy, undefined, this);

    this.isLoaded = true;
  }

  update(): void {
    if (!this.isLoaded) return;

    // Handle player movement
    this.handlePlayerInput();

    // Update systems
    this.sectionManager.update(this.player.x);
    this.cameraController.update();
    this.objectPool.update(this.player.x);
  }

  private handlePlayerInput(): void {
    const speed = 200;
    const jumpForce = -350;

    this.player.setVelocityX(0);

    if (this.cursors.left.isDown) {
      this.player.setVelocityX(-speed);
    } else if (this.cursors.right.isDown) {
      this.player.setVelocityX(speed);
    }

    if (this.cursors.up.isDown && this.player.body.touching.down) {
      this.player.setVelocityY(jumpForce);
    }
  }

  private loadLevel(levelNumber: number): void {
    const level = this.levelData.getLevel(levelNumber);
    if (!level) {
      console.error(`Level ${levelNumber} not found`);
      return;
    }

    // Validate level data checksum
    const checksumData: ChecksumData = { levelNumber, sections: level.sections };
    if (!this.levelData.validateChecksum(checksumData)) {
      console.error(`Checksum validation failed for level ${levelNumber}`);
      return;
    }

    this.sectionManager.loadSections(level.sections);
    this.currentLevel = levelNumber;
  }

  private collectAcorn(player: Phaser.Physics.Arcade.Sprite, acorn: Phaser.Physics.Arcade.Sprite): void {
    acorn.destroy();
    // Increment score logic would go here
  }

  private hitEnemy(player: Phaser.Physics.Arcade.Sprite, enemy: Phaser.Physics.Arcade.Sprite): void {
    // Handle enemy collision (e.g., damage player or bounce)
    if (player.body.velocity.y > 0 && player.body.bottom <= enemy.body.top + 10) {
      // Stomp enemy
      enemy.destroy();
      player.setVelocityY(-200); // Bounce
    } else {
      // Take damage
      this.player.setTint(0xff0000);
      this.time.delayedCall(100, () => this.player.clearTint());
    }
  }

  public changeLevel(levelNumber: number): void {
    this.loadLevel(levelNumber);
    this.player.setPosition(100, 300);
    this.cameraController.reset();
  }
}