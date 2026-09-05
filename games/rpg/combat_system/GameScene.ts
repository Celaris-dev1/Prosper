import Phaser from 'phaser';

export class GameScene extends Phaser.Scene {  preload() {
    // Simple rectangle textures generated at runtime; no external assets needed.
    this.load.image('player', 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAQAAAC1+jfqAAAAF0lEQVR4AWP8z8DAwMDAwMDAwMDAwAABBgB6XKcK5wAAAABJRU5ErkJggg==');
    this.load.image('enemy', 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAQAAAC1+jfqAAAAF0lEQVR4AWP8z8DAwMDAwMDAwMDAwAABBgB6XKcK5wAAAABJRU5ErkJggg==');
    this.load.image('projectile', 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAA8AAAAPCAQAAADJViUEAAAAGklEQVR42mNgGAWjYBSMglEwCjA0AABkYgJ+KXgZVwAAAABJRU5ErkJggg==');
  }

  create() {
    // Player sprite with arcade physics
    this.player = this.physics.add.sprite(400, 500, 'player');
    this.player.setCollideWorldBounds(true);
    this.player.setSize(16, 16);
    this.player.setOffset(0, 0);
    this.player.setTint(0x66ccff);

    // Input handling
    this.cursors = this.input.keyboard.createCursorKeys();
    this.spaceKey = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.SPACE);

    // Groups for projectiles and enemies
    this.projectiles = this.physics.add.group({
      classType: Phaser.Physics.Arcade.Image,
      maxSize: 10,
      runChildUpdate: true,
    });

    this.enemies = this.physics.add.group({
      classType: Phaser.Physics.Arcade.Sprite,
      maxSize: 20,
      runChildUpdate: true,
    });

    // Spawn a single enemy for demo purposes
    this.spawnEnemy();

    // Collision handling
    this.physics.add.overlap(this.projectiles, this.enemies, this.handleProjectileHit, undefined, this);
    this.physics.add.overlap(this.player, this.enemies, this.handlePlayerHit, undefined, this);

    // Score display
    this.scoreText = this.add.text(10, 10, 'Score: 0', { fontSize: '16px', color: '#ffffff' });
  }

  update(_time: number, _delta: number) {
    // Player movement
    const speed = 200;
    const body = this.player.body as Phaser.Physics.Arcade.Body;
    body.setVelocity(0);

    if (this.cursors.left?.isDown) {
      body.setVelocityX(-speed);
    } else if (this.cursors.right?.isDown) {
      body.setVelocityX(speed);
    }

    if (this.cursors.up?.isDown) {
      body.setVelocityY(-speed);
    } else if (this.cursors.down?.isDown) {
      body.setVelocityY(speed);
    }

    // Fire projectile
    if (Phaser.Input.Keyboard.JustDown(this.spaceKey) && _time > this.lastFired + 300) {
      this.lastFired = _time;
      const proj = this.projectiles.get(this.player.x, this.player.y - 20, 'projectile') as Phaser.Physics.Arcade.Image;
      if (proj) {
        proj.setActive(true);
        proj.setVisible(true);
        proj.body.reset(this.player.x, this.player.y - 20);
        proj.setVelocityY(-400);
        proj.setTint(0xffff00);
      }
    }

    // Simple enemy AI: move toward player
    this.enemies.getChildren().forEach((enemy) => {
      const e = enemy as Phaser.Physics.Arcade.Sprite;
      const dx = this.player.x - e.x;
      const dy = this.player.y - e.y;
      const angle = Math.atan2(dy, dx);
      const enemySpeed = 80;
      e.body.setVelocity(Math.cos(angle) * enemySpeed, Math.sin(angle) * enemySpeed);
    });
  }

  private player!: Phaser.Physics.Arcade.Sprite;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private spaceKey!: Phaser.Input.Keyboard.Key;
  private projectiles!: Phaser.Physics.Arcade.Group;
  private enemies!: Phaser.Physics.Arcade.Group;
  private score = 0;
  private scoreText!: Phaser.GameObjects.Text;
  private lastFired = 0;

  constructor() {
    super('GameScene');
  }

  

  

  

  private spawnEnemy() {
    const x = Phaser.Math.Between(50, 750);
    const y = Phaser.Math.Between(50, 300);
    const enemy = this.enemies.get(x, y, 'enemy') as Phaser.Physics.Arcade.Sprite;
    if (enemy) {
      enemy.setActive(true);
      enemy.setVisible(true);
      enemy.setCollideWorldBounds(true);
      enemy.setSize(16, 16);
      enemy.setOffset(0, 0);
      enemy.setTint(0xff6666);
    }
  }

  private handleProjectileHit(projObj: Phaser.GameObjects.GameObject, enemyObj: Phaser.GameObjects.GameObject) {
    const proj = projObj as Phaser.Physics.Arcade.Image;
    const enemy = enemyObj as Phaser.Physics.Arcade.Sprite;
    proj.disableBody(true, true);
    enemy.disableBody(true, true);
    this.score += 10;
    this.scoreText.setText(`Score: ${this.score}`);

    // Respawn enemy after short delay
    this.time.delayedCall(1000, () => this.spawnEnemy(), [], this);
  }

  private handlePlayerHit(playerObj: Phaser.GameObjects.GameObject, enemyObj: Phaser.GameObjects.GameObject) {
    const player = playerObj as Phaser.Physics.Arcade.Sprite;
    const enemy = enemyObj as Phaser.Physics.Arcade.Sprite;
    // Simple game‑over logic
    player.setTint(0xff0000);
    this.physics.pause();
    this.add.text(300, 250, 'Game Over', { fontSize: '32px', color: '#ff0000' });
    enemy.disableBody(true, true);
  }
}