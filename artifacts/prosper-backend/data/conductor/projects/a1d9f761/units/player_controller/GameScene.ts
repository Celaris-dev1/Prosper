import Phaser from 'phaser';

/**
 * PlayerController handles movement mechanics:
 * - run (constant horizontal speed)
 * - jump + double jump
 * - coyote time (grace period after leaving ground)
 * - wall slide
 */
export class PlayerController {
  private sprite: Phaser.Physics.Arcade.Sprite;
  private scene: Phaser.Scene;
  private cursors: Phaser.Types.Input.Keyboard.CursorKeys;
  private jumpKey: Phaser.Input.Keyboard.Key;
  private canDoubleJump = false;
  private jumpsRemaining = 0;
  private coyoteTimer = 0;
  private readonly COYOTE_TIME = 200; // ms
  private readonly JUMP_VELOCITY = -350;
  private readonly RUN_SPEED = 200;
  private readonly WALL_SLIDE_SPEED = 100;

  constructor(scene: Phaser.Scene, sprite: Phaser.Physics.Arcade.Sprite) {
    this.scene = scene;
    this.sprite = sprite;
    this.cursors = scene.input.keyboard.createCursorKeys();
    this.jumpKey = this.scene.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.SPACE);
    this.setupPhysics();
  }

  private setupPhysics() {
    this.sprite.setCollideWorldBounds(true);
    this.sprite.body.setSize(this.sprite.width, this.sprite.height);
    this.sprite.body.setGravityY(800);
  }

  update(delta: number) {
    const onGround = this.sprite.body.blocked.down;
    const touchingWall = this.sprite.body.blocked.left || this.sprite.body.blocked.right;

    // Coyote time handling
    if (onGround) {
      this.coyoteTimer = this.COYOTE_TIME;
      this.jumpsRemaining = 2; // reset jumps when grounded
    } else {
      this.coyoteTimer -= delta;
    }

    // Horizontal movement (auto‑run)
    this.sprite.setVelocityX(this.RUN_SPEED);

    // Jump logic
    if (Phaser.Input.Keyboard.JustDown(this.jumpKey)) {
      if (onGround || this.coyoteTimer > 0) {
        this.sprite.setVelocityY(this.JUMP_VELOCITY);
        this.jumpsRemaining = 1; // allow one more jump
        this.coyoteTimer = 0;
      } else if (this.jumpsRemaining > 0) {
        // Double jump
        this.sprite.setVelocityY(this.JUMP_VELOCITY);
        this.jumpsRemaining--;
      }
    }

    // Wall slide
    if (touchingWall && this.sprite.body.velocity.y > 0) {
      this.sprite.setVelocityY(this.WALL_SLIDE_SPEED);
    }

    // Slide / crouch (down arrow)
    if (this.cursors.down?.isDown) {
      this.sprite.setScale(1, 0.5);
      this.sprite.body.setSize(this.sprite.width, this.sprite.height / 2);
    } else {
      this.sprite.setScale(1, 1);
      this.sprite.body.setSize(this.sprite.width, this.sprite.height);
    }
  }
}

export class GameScene extends Phaser.Scene {  preload() {
    // Simple placeholder graphics
    this.load.image('player', 'https://labs.phaser.io/assets/sprites/phaser-dude.png');
    this.load.image('ground', 'asset_manifest/assets/downloaded/hint_background_layer/template-floor-layer-hole.png');
  }

  create() {
    // World bounds
    this.physics.world.setBounds(0, 0, 2000, 600);

    // Ground platform (repeating)
    const ground = this.physics.add.staticGroup();
    for (let i = 0; i < 20; i++) {
      ground.create(i * 64, 568, 'ground').setScale(2).refreshBody();
    }

    // Player sprite
    this.player = this.physics.add.sprite(100, 450, 'player');
    this.player.setCollideWorldBounds(true);
    this.physics.add.collider(this.player, ground);

    // Controller
    this.controller = new PlayerController(this, this.player);

    // Input (for slide detection)
    this.cursors = this.input.keyboard.createCursorKeys();

    // Score display
    this.scoreText = this.add.text(16, 16, 'Score: 0', {
      fontSize: '20px',
      color: '#ffffff'
    });

    // Simple timer to increase score
    this.time.addEvent({
      delay: 500,
      loop: true,
      callback: () => {
        if (!this.gameOver) {
          this.score += 10;
          this.scoreText.setText('Score: ' + this.score);
        }
      }
    });
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) {
      return;
    }

    // Update player mechanics
    this.controller.update(_delta);

    // Simple game‑over condition: fall below world
    if (this.player.y > 700) {
      this.gameOver = true;
      this.add.text(this.cameras.main.centerX, this.cameras.main.centerY, 'Game Over', {
        fontSize: '48px',
        color: '#ff0000'
      }).setOrigin(0.5);
    }
  }

  private player!: Phaser.Physics.Arcade.Sprite;
  private controller!: PlayerController;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private score = 0;
  private scoreText!: Phaser.GameObjects.Text;
  private gameOver = false;

  constructor() {
    super('GameScene');
  }

  

  

  
}