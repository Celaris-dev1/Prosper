import Phaser from 'phaser';

/**
 * Main gameplay scene. Handles menu, playing, and game-over states.
 * Contains all core game logic: player movement, jumping, coin collection,
 * gap death, flag win, score, lives, and UI.
 */
export class PlayerController extends Phaser.Scene {
  private player!: Phaser.Physics.Arcade.Sprite;
  private platforms!: Phaser.Physics.Arcade.StaticGroup;
  private coins!: Phaser.Physics.Arcade.StaticGroup;
  private flag!: Phaser.Physics.Arcade.Sprite;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private spaceKey!: Phaser.Input.Keyboard.Key;
  private scoreText!: Phaser.GameObjects.Text;
  private livesText!: Phaser.GameObjects.Text;
  private stateText!: Phaser.GameObjects.Text;
  private score = 0;
  private lives = 3;
  private state: 'menu' | 'playing' | 'gameover' = 'menu';
  private gameOver = false;
  private win = false;
  private jumpCount = 0;
  private lastJumpTime = 0;
  private readonly jumpCooldown = 300;
  private readonly maxJumpCount = 2;

  // Simple client-side rate limiter for any future network calls.
  private rateLimiter = {
    lastCall: 0,
    minInterval: 1000,
    canCall(): boolean {
      const now = Date.now();
      if (now - this.lastCall >= this.minInterval) {
        this.lastCall = now;
        return true;
      }
      return false;
    }
  };

  constructor() {
    super('PlayerController');
  }

  preload(): void {
    // Generate all textures procedurally to avoid external assets.
    this.textures.generate('player', {
      data: ['.....',
             '..X..',
             '.XXX.',
             'XXXXX',
             '.XXX.',
             '..X..'],
      pixelWidth: 16,
      pixelHeight: 16
    });
    this.textures.generate('platform', {
      data: ['XXXXXXXX',
             'XXXXXXXX'],
      pixelWidth: 16,
      pixelHeight: 16
    });
    this.textures.generate('coin', {
      data: ['..XX..',
             '.XXXX.',
             'XXXXXX',
             'XXXXXX',
             '.XXXX.',
             '..XX..'],
      pixelWidth: 16,
      pixelHeight: 16
    });
    this.textures.generate('flag', {
      data: ['X.....',
             'XX....',
             'XXX...',
             'XXXX..',
             'XXXXX.',
             'XXXXXX'],
      pixelWidth: 16,
      pixelHeight: 16
    });
  }

  create(): void {
    // World bounds
    this.physics.world.setBounds(0, 0, 2400, 600);

    // Platforms (ground with gaps)
    this.platforms = this.physics.add.staticGroup();
    // Ground segments: left, middle, right with gaps
    this.platforms.create(200, 550, 'platform').setScale(8, 2).refreshBody();
    this.platforms.create(600, 550, 'platform').setScale(8, 2).refreshBody();
    this.platforms.create(1000, 550, 'platform').setScale(8, 2).refreshBody();
    this.platforms.create(1400, 550, 'platform').setScale(8, 2).refreshBody();
    this.platforms.create(1800, 550, 'platform').setScale(8, 2).refreshBody();
    this.platforms.create(2200, 550, 'platform').setScale(8, 2).refreshBody();

    // Player
    this.player = this.physics.add.sprite(100, 450, 'player');
    this.player.setCollideWorldBounds(true);
    this.player.setBounce(0.1);
    this.player.setDragX(1000);
    this.player.setMaxVelocity(300, 600);

    // Coins
    this.coins = this.physics.add.staticGroup();
    this.coins.create(300, 480, 'coin');
    this.coins.create(700, 480, 'coin');
    this.coins.create(1100, 480, 'coin');
    this.coins.create(1500, 480, 'coin');
    this.coins.create(1900, 480, 'coin');

    // Flag at end
    this.flag = this.physics.add.sprite(2300, 480, 'flag');
    this.flag.setImmovable(true);

    // Colliders
    this.physics.add.collider(this.player, this.platforms);
    this.physics.add.overlap(this.player, this.coins, this.collectCoin, undefined, this);
    this.physics.add.overlap(this.player, this.flag, this.reachFlag, undefined, this);

    // Input
    this.cursors = this.input.keyboard!.createCursorKeys();
    this.spaceKey = this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.SPACE);

    // UI
    this.scoreText = this.add.text(16, 16, 'Score: 0', { fontSize: '20px', color: '#fff' });
    this.livesText = this.add.text(16, 48, 'Lives: 3', { fontSize: '20px', color: '#fff' });
    this.stateText = this.add.text(800, 300, 'Press SPACE to Start', { fontSize: '32px', color: '#fff' });
    this.stateText.setOrigin(0.5);

    // Camera
    this.cameras.main.setBounds(0, 0, 2400, 600);
    this.cameras.main.startFollow(this.player, true, 0.1, 0.1);

    // Start in menu state
    this.physics.pause();
    this.state = 'menu';
  }

  update(time: number, delta: number): void {
    if (this.state === 'menu') {
      if (Phaser.Input.Keyboard.JustDown(this.spaceKey)) {
        this.state = 'playing';
        this.stateText.setText('');
        this.physics.resume();
      }
      return;
    }

    if (this.state === 'gameover') {
      if (Phaser.Input.Keyboard.JustDown(this.spaceKey)) {
        this.scene.restart();
      }
      return;
    }

    // Playing state
    this.handlePlayerMovement(time);
    this.checkFall();
  }

  private handlePlayerMovement(time: number): void {
    if (this.cursors.left.isDown) {
      this.player.setVelocityX(-250);
    } else if (this.cursors.right.isDown) {
      this.player.setVelocityX(250);
    } else {
      this.player.setVelocityX(0);
    }

    // Jump with double-jump support and cooldown
    if (Phaser.Input.Keyboard.JustDown(this.spaceKey) && time - this.lastJumpTime > this.jumpCooldown) {
      if (this.player.body!.blocked.down || this.jumpCount < this.maxJumpCount) {
        this.player.setVelocityY(-400);
        this.jumpCount++;
        this.lastJumpTime = time;
      }
    }

    // Reset jump count when on ground
    if (this.player.body!.blocked.down) {
      this.jumpCount = 0;
    }
  }

  private checkFall(): void {
    if (this.player.y > 600) {
      this.loseLife();
    }
  }

  private collectCoin(player: Phaser.Physics.Arcade.Sprite, coin: Phaser.Physics.Arcade.Sprite): void {
    coin.disableBody(true, true);
    this.score += 10;
    this.scoreText.setText(`Score: ${this.score}`);
  }

  private reachFlag(player: Phaser.Physics.Arcade.Sprite, flag: Phaser.Physics.Arcade.Sprite): void {
    this.win = true;
    this.state = 'gameover';
    this.stateText.setText('You Win! Press SPACE to restart');
    this.physics.pause();
  }

  private loseLife(): void {
    this.lives--;
    this.livesText.setText(`Lives: ${this.lives}`);
    if (this.lives <= 0) {
      this.state = 'gameover';
      this.stateText.setText('Game Over! Press SPACE to restart');
      this.physics.pause();
    } else {
      // Reset player position
      this.player.setPosition(100, 450);
      this.player.setVelocity(0, 0);
    }
  }
}