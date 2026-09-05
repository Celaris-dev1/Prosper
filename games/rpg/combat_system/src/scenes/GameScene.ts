import Phaser from 'phaser';

interface Enemy {
  sprite: Phaser.GameObjects.Arc;
  speed: number;
}

interface Projectile {
  sprite: Phaser.GameObjects.Rectangle;
  velocity: Phaser.Math.Vector2;
}

export class GameScene extends Phaser.Scene {  preload() {
    this.load.image('hint_player_sprite', 'asset_manifest/assets/downloaded/hint_player_sprite/Walk_1.gif');
    this.load.image('hint_slime_enemy', 'asset_manifest/assets/downloaded/hint_slime_enemy/spritesheet.png');
    this.load.image('hint_skeleton_enemy', 'asset_manifest/assets/downloaded/hint_skeleton_enemy/skeletonBase.png');
    this.load.image('hint_bat_enemy', 'asset_manifest/assets/downloaded/hint_bat_enemy/bat.32x32.gif');
    this.load.image('hint_dungeon_tileset', 'asset_manifest/assets/downloaded/hint_dungeon_tileset/dungeon_tiles_0.png');
  }

  create() {
    // Player
    this.player = this.add.rectangle(400, 300, 32, 32, 0x66ccff);
    this.physics.add.existing(this.player);
    (this.player.body as Phaser.Physics.Arcade.Body).setCollideWorldBounds(true);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();
    this.spaceKey = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.SPACE);

    // UI
    this.healthText = this.add.text(10, 10, `Health: ${this.health}`, { fontSize: '16px', color: '#fff' });
    this.scoreText = this.add.text(10, 30, `Score: ${this.score}`, { fontSize: '16px', color: '#fff' });

    // Spawn a few enemies
    for (let i = 0; i < 5; i++) {
      this.spawnEnemy();
    }

    // Collision handling
    this.physics.add.overlap(
      this.player,
      [] as unknown as Phaser.GameObjects.GameObject[], // placeholder, will be checked manually
      this.handlePlayerEnemyCollision,
      undefined,
      this
    );
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) return;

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
    if (Phaser.Input.Keyboard.JustDown(this.spaceKey)) {
      this.fireProjectile();
    }

    // Update projectiles
    this.projectiles.forEach((proj, idx) => {
      proj.sprite.x += proj.velocity.x * (_delta / 1000);
      proj.sprite.y += proj.velocity.y * (_delta / 1000);

      // Remove off‑screen projectiles
      if (
        proj.sprite.x < 0 ||
        proj.sprite.x > this.scale.width ||
        proj.sprite.y < 0 ||
        proj.sprite.y > this.scale.height
      ) {
        proj.sprite.destroy();
        this.projectiles.splice(idx, 1);
      }
    });

    // Update enemies
    this.enemies.forEach((enemy) => {
      const enemyBody = enemy.sprite.body as Phaser.Physics.Arcade.Body;
      const direction = new Phaser.Math.Vector2(
        this.player.x - enemy.sprite.x,
        this.player.y - enemy.sprite.y
      ).normalize();

      enemyBody.setVelocity(direction.x * enemy.speed, direction.y * enemy.speed);
    });

    // Check collisions manually (projectile ↔ enemy)
    this.projectiles.forEach((proj, pIdx) => {
      this.enemies.forEach((enemy, eIdx) => {
        if (Phaser.Geom.Intersects.RectangleToCircle(
          proj.sprite.getBounds(),
          new Phaser.Geom.Circle(enemy.sprite.x, enemy.sprite.y, enemy.sprite.radius)
        )) {
          // Destroy both
          proj.sprite.destroy();
          enemy.sprite.destroy();
          this.projectiles.splice(pIdx, 1);
          this.enemies.splice(eIdx, 1);
          this.score += 10;
          this.scoreText.setText(`Score: ${this.score}`);
          // Spawn a new enemy to keep pressure
          this.spawnEnemy();
        }
      });
    });

    // Check player ↔ enemy collisions
    this.enemies.forEach((enemy) => {
      if (Phaser.Geom.Intersects.RectangleToCircle(
        this.player.getBounds(),
        new Phaser.Geom.Circle(enemy.sprite.x, enemy.sprite.y, enemy.sprite.radius)
      )) {
        this.handlePlayerEnemyCollision(this.player, enemy.sprite);
      }
    });
  }

  private player!: Phaser.GameObjects.Rectangle;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private spaceKey!: Phaser.Input.Keyboard.Key;
  private enemies: Enemy[] = [];
  private projectiles: Projectile[] = [];
  private healthText!: Phaser.GameObjects.Text;
  private scoreText!: Phaser.GameObjects.Text;
  private health: number = 3;
  private score: number = 0;
  private gameOver: boolean = false;

  constructor() {
    super('GameScene');
  }

  

  

  

  private fireProjectile() {
    const proj = this.add.rectangle(this.player.x, this.player.y, 8, 8, 0xffff00);
    this.physics.add.existing(proj);
    const angle = Phaser.Math.DegToRad(this.player.rotation);
    const speed = 400;
    const velocity = new Phaser.Math.Vector2(
      Math.cos(angle) * speed,
      Math.sin(angle) * speed
    );
    this.projectiles.push({ sprite: proj, velocity });
  }

  private spawnEnemy() {
    const x = Phaser.Math.Between(0, this.scale.width);
    const y = Phaser.Math.Between(0, this.scale.height);
    const enemyCircle = this.add.circle(x, y, 16, 0xff4444);
    this.physics.add.existing(enemyCircle);
    const body = enemyCircle.body as Phaser.Physics.Arcade.Body;
    body.setCollideWorldBounds(true);
    this.enemies.push({ sprite: enemyCircle, speed: Phaser.Math.Between(50, 100) });
  }

  private handlePlayerEnemyCollision(playerObj: Phaser.GameObjects.GameObject, enemyObj: Phaser.GameObjects.GameObject) {
    if (this.gameOver) return;
    this.health -= 1;
    this.healthText.setText(`Health: ${this.health}`);
    enemyObj.destroy();

    // Remove the enemy from the array
    this.enemies = this.enemies.filter(e => e.sprite !== enemyObj);

    if (this.health <= 0) {
      this.gameOver = true;
      this.add.text(this.scale.width / 2, this.scale.height / 2, 'Game Over', {
        fontSize: '48px',
        color: '#ff0000'
      }).setOrigin(0.5);
    } else {
      // Spawn a replacement enemy
      this.spawnEnemy();
    }
  }
}