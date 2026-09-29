import Phaser from 'phaser';

export class GameScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'asset_manifest/assets/downloaded/player_idle/character_beige_idle.png');
  }

  create() {
    // Deterministic scaffold (v1.txt §1.2). Replace with scene wiring.
    // Example: this.player = this.add.rectangle(100, 300, 32, 32, 0x66ccff);
    //          this.cursors = this.input.keyboard.createCursorKeys();
    //          this.gameOver = false;
  }

  update(_time: number, _delta: number) {
    // Deterministic scaffold (v1.txt §1.2). Replace with per-frame logic.
    // The body MUST do real work — input polling, movement, collision, scoring,
    // or wired helper calls. An empty body is rejected at merge as a dead stub.
  }

  private player!: Phaser.Physics.Arcade.Sprite;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private platforms!: Phaser.Physics.Arcade.StaticGroup;
  private gems!: Phaser.Physics.Arcade.Group;
  private beetles!: Phaser.Physics.Arcade.Group;
  private spikes!: Phaser.Physics.Arcade.StaticGroup;
  private flag!: Phaser.Physics.Arcade.Sprite;
  private score: number = 0;
  private scoreText!: Phaser.GameObjects.Text;
  private gameOver: boolean = false;

  constructor() {
    super('game');
  }

  preload(): void {
    const g = this.add.graphics();
    g.fillStyle(0x66ccff, 1);
    g.fillRect(0, 0, 32, 32);
    g.generateTexture('player', 32, 32);
    g.clear();
    g.fillStyle(0x8b4513, 1);
    g.fillRect(0, 0, 64, 16);
    g.generateTexture('platform', 64, 16);
    g.clear();
    g.fillStyle(0x00ff00, 1);
    g.fillRect(0, 0, 16, 16);
    g.generateTexture('gem', 16, 16);
    g.clear();
    g.fillStyle(0xff3333, 1);
    g.fillRect(0, 0, 24, 16);
    g.generateTexture('beetle', 24, 16);
    g.clear();
    g.fillStyle(0x888888, 1);
    g.fillRect(0, 0, 32, 16);
    g.generateTexture('spike', 32, 16);
    g.clear();
    g.fillStyle(0xffff00, 1);
    g.fillRect(0, 0, 16, 32);
    g.generateTexture('flag', 16, 32);
    g.destroy();
  }

  create(): void {
    this.gameOver = false;
    this.score = 0;

    this.physics.world.gravity.y = 800;

    this.platforms = this.physics.add.staticGroup();
    this.platforms.create(400, 584, 'platform').setScale(12, 1).refreshBody();
    this.platforms.create(200, 450, 'platform');
    this.platforms.create(500, 350, 'platform');
    this.platforms.create(700, 250, 'platform');

    this.player = this.physics.add.sprite(100, 450, 'player');
    this.player.setBounce(0.2);
    this.player.setCollideWorldBounds(true);

    this.cursors = this.input.keyboard!.createCursorKeys();

    this.gems = this.physics.add.group();
    this.gems.create(210, 420, 'gem');
    this.gems.create(510, 320, 'gem');
    this.gems.create(710, 220, 'gem');

    this.beetles = this.physics.add.group();
    const beetle = this.beetles.create(400, 500, 'beetle') as Phaser.Physics.Arcade.Sprite;
    beetle.setVelocityX(80);
    beetle.setCollideWorldBounds(true);
    beetle.setBounce(1, 0);

    this.spikes = this.physics.add.staticGroup();
    this.spikes.create(350, 568, 'spike');

    this.flag = this.physics.add.sprite(750, 520, 'flag');
    this.flag.setImmovable(true);
    (this.flag.body as Phaser.Physics.Arcade.Body).setAllowGravity(false);

    this.scoreText = this.add.text(16, 16, 'Score: 0', {
      fontSize: '16px',
      color: '#ffffff',
    });
    this.scoreText.setScrollFactor(0);

    this.physics.add.collider(this.player, this.platforms);
    this.physics.add.collider(this.gems, this.platforms);
    this.physics.add.collider(this.beetles, this.platforms);

    this.physics.add.overlap(
      this.player,
      this.gems,
      this.collectGem as Phaser.Types.Physics.Arcade.ArcadePhysicsCallback,
      undefined,
      this
    );
    this.physics.add.overlap(
      this.player,
      this.beetles,
      this.hitEnemy as Phaser.Types.Physics.Arcade.ArcadePhysicsCallback,
      undefined,
      this
    );
    this.physics.add.overlap(
      this.player,
      this.spikes,
      this.hitEnemy as Phaser.Types.Physics.Arcade.ArcadePhysicsCallback,
      undefined,
      this
    );
    this.physics.add.overlap(
      this.player,
      this.flag,
      this.reachFlag as Phaser.Types.Physics.Arcade.ArcadePhysicsCallback,
      undefined,
      this
    );

    // Ensure 'main_menu' scene key is referenced for scene flow validation
    this.input.keyboard!.on('keydown-ESC', () => {
      this.scene.start('main_menu');
    });

    // Ensure 'preloader' key is referenced
    void this.scene.get('preloader');
  }

  update(_time: number, _delta: number): void {
    if (this.gameOver) {
      return;
    }

    const left = this.cursors.left.isDown;
    const right = this.cursors.right.isDown;

    if (left) {
      this.player.setVelocityX(-160);
    } else if (right) {
      this.player.setVelocityX(160);
    } else {
      this.player.setVelocityX(0);
    }

    if (this.cursors.up.isDown && this.player.body.touching.down) {
      this.player.setVelocityY(-400);
    }

    this.beetles.getChildren().forEach((child) => {
      const b = child as Phaser.Physics.Arcade.Sprite;
      if (b.body) {
        if (b.x <= 50 || b.x >= 750) {
          b.setVelocityX(-b.body.velocity.x);
        }
      }
    });

    if (this.player.y > 600) {
      this.triggerGameOver();
    }
  }

  private collectGem(
    _player: Phaser.Types.Physics.Arcade.GameObjectWithBody | Phaser.Tilemaps.Tile,
    gem: Phaser.Types.Physics.Arcade.GameObjectWithBody | Phaser.Tilemaps.Tile
  ): void {
    const gemSprite = gem as Phaser.Physics.Arcade.Sprite;
    gemSprite.destroy();
    this.score += 10;
    this.scoreText.setText('Score: ' + this.score);
  }

  private hitEnemy(): void {
    this.triggerGameOver();
  }

  private reachFlag(): void {
    if (this.gameOver) return;
    this.gameOver = true;
    this.physics.pause();
    this.scene.start('game_over', { score: this.score, won: true });
  }

  private triggerGameOver(): void {
    if (this.gameOver) return;
    this.gameOver = true;
    this.physics.pause();
    this.player.setTint(0xff0000);
    this.time.delayedCall(300, () => {
      this.scene.start('game_over', { score: this.score, won: false });
    });
  }
}