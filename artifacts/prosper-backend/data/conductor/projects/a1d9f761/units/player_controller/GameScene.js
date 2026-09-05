import Phaser from 'phaser';

/**
 * Simple finite‑state machine for player animation states.
 * In a full game you would swap textures/animations here.
 */
class AnimationFSM {
  constructor(sprite) {
    this.sprite = sprite;
    this.state = 'idle';
  }

  setState(newState) {
    if (this.state !== newState) {
      this.state = newState;
      // Placeholder: change tint to visualize state changes
      const colors = {
        idle: 0x66ccff,
        run: 0x44aa88,
        jump: 0xffaa00,
        fall: 0xff4444,
        slide: 0x8888ff,
        wallSlide: 0xaaaaaa,
      };
      this.sprite.setFillStyle(colors[newState] || 0xffffff);
    }
  }
}

/**
 * Handles player movement: auto‑run, jump, double‑jump, coyote time,
 * wall‑slide and slide (down key). All physics is Arcade.
 */
class PlayerController {
  constructor(scene, sprite) {
    this.scene = scene;
    this.sprite = sprite;
    this.cursors = scene.input.keyboard.createCursorKeys();

    // Configurable parameters
    this.runSpeed = 200;
    this.jumpVelocity = -400;
    this.doubleJumpVelocity = -350;
    this.coyoteTime = 100; // ms
    this.wallSlideSpeed = 100;
    this.slideDuration = 300; // ms

    // State tracking
    this.canDoubleJump = false;
    this.coyoteTimer = 0;
    this.isSliding = false;
    this.slideTimer = 0;

    this.fsm = new AnimationFSM(sprite);
  }

  update(time, delta) {
    const onGround = this.sprite.body.blocked.down;
    const onWallLeft = this.sprite.body.blocked.left;
    const onWallRight = this.sprite.body.blocked.right;

    // Coyote timer handling
    if (onGround) {
      this.coyoteTimer = this.coyoteTime;
      this.canDoubleJump = true;
    } else {
      this.coyoteTimer -= delta;
    }

    // Horizontal auto‑run
    if (!this.isSliding) {
      this.sprite.setVelocityX(this.runSpeed);
    }

    // Slide (down key)
    if (this.cursors.down.isDown && onGround && !this.isSliding) {
      this.isSliding = true;
      this.slideTimer = this.slideDuration;
      this.sprite.setSize(this.sprite.width, this.sprite.height / 2);
      this.sprite.body.offset.y = this.sprite.height / 2;
    }

    if (this.isSliding) {
      this.slideTimer -= delta;
      if (this.slideTimer <= 0) {
        this.isSliding = false;
        this.sprite.setSize(this.sprite.width, this.sprite.height * 2);
        this.sprite.body.offset.y = 0;
      }
    }

    // Jump / Double‑jump
    if (Phaser.Input.Keyboard.JustDown(this.cursors.up)) {
      if (onGround || this.coyoteTimer > 0) {
        this.sprite.setVelocityY(this.jumpVelocity);
        this.canDoubleJump = true;
        this.fsm.setState('jump');
      } else if (this.canDoubleJump) {
        this.sprite.setVelocityY(this.doubleJumpVelocity);
        this.canDoubleJump = false;
        this.fsm.setState('jump');
      }
    }

    // Wall slide
    if (!onGround && (onWallLeft || onWallRight) && this.sprite.body.velocity.y > 0) {
      this.sprite.setVelocityY(this.wallSlideSpeed);
      this.fsm.setState('wallSlide');
    }

    // Animation state fallback
    if (onGround) {
      if (this.isSliding) {
        this.fsm.setState('slide');
      } else if (this.sprite.body.velocity.x !== 0) {
        this.fsm.setState('run');
      } else {
        this.fsm.setState('idle');
      }
    } else {
      if (this.sprite.body.velocity.y < 0) {
        this.fsm.setState('jump');
      } else {
        this.fsm.setState('fall');
      }
    }
  }
}

export class GameScene extends Phaser.Scene {  preload() {
    // Create a simple rectangle texture for the player
    this.add.graphics()
      .fillStyle(0x66ccff, 1)
      .fillRect(0, 0, 32, 48)
      .generateTexture('player', 32, 48);
  }

  create() {
    // World bounds
    this.physics.world.setBounds(0, 0, 2000, 600);
    this.cameras.main.setBounds(0, 0, 2000, 600);

    // Ground platform
    const ground = this.add.rectangle(1000, 580, 2000, 40, 0x555555);
    this.physics.add.existing(ground, true); // static body

    // Player sprite with physics
    this.player = this.physics.add.sprite(100, 500, 'player');
    this.player.setCollideWorldBounds(true);
    this.player.body.setSize(32, 48);
    this.physics.add.collider(this.player, ground);

    // Simple procedural platforms (gaps)
    for (let i = 400; i < 1800; i += 300) {
      const platform = this.add.rectangle(i, 450 - Phaser.Math.Between(0, 100), 200, 20, 0x888888);
      this.physics.add.existing(platform, true);
      this.physics.add.collider(this.player, platform);
    }

    // Camera follows player
    this.cameras.main.startFollow(this.player, true, 0.05, 0.05);

    // Player controller
    this.playerController = new PlayerController(this, this.player);
  }

  update(_time: number, _delta: number) {
    // Drive player movement and animation
    this.playerController.update(_time, _delta);
  }

  constructor() {
    super('GameScene');
  }

  

  

  
}