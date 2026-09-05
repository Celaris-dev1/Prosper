import Phaser from 'phaser';

// Enemy class with patrol, aggro, attack, and scaling
class Enemy extends Phaser.GameObjects.Rectangle {
  health: number;
  speed: number;
  fireRate: number;
  lastShot: number;
  patrolDirection: number;
  patrolTimer: number;
  aggroRadius: number;
  isAggro: boolean;
  sceneRef: GameScene;

  constructor(scene: GameScene, x: number, y: number, width: number, height: number, color: number) {
    super(scene, x, y, width, height, color);
    this.sceneRef = scene;
    this.health = 1;
    this.speed = 50;
    this.fireRate = 1000;
    this.lastShot = 0;
    this.patrolDirection = Math.random() > 0.5 ? 1 : -1;
    this.patrolTimer = 0;
    this.aggroRadius = 200;
    this.isAggro = false;
    scene.add.existing(this);
    scene.physics.add.existing(this);
    (this.body as Phaser.Physics.Arcade.Body).setCollideWorldBounds(true);
  }

  update(time: number, delta: number) {
    const body = this.body as Phaser.Physics.Arcade.Body;
    const player = this.sceneRef.player;
    if (!player) return;

    const dist = Phaser.Math.Distance.Between(this.x, this.y, player.x, player.y);
    this.isAggro = dist < this.aggroRadius;

    if (this.isAggro) {
      // Move toward player
      const angle = Phaser.Math.Angle.Between(this.x, this.y, player.x, player.y);
      body.setVelocity(Math.cos(angle) * this.speed, Math.sin(angle) * this.speed);
      // Attack
      if (time > this.lastShot + this.fireRate) {
        this.lastShot = time;
        this.sceneRef.enemyFire(this.x, this.y, player.x, player.y);
      }
    } else {
      // Patrol: move horizontally, change direction periodically
      this.patrolTimer -= delta;
      if (this.patrolTimer <= 0) {
        this.patrolDirection *= -1;
        this.patrolTimer = Phaser.Math.Between(1000, 3000);
      }
      body.setVelocityX(this.patrolDirection * this.speed);
      body.setVelocityY(0);
    }
  }

  takeDamage(amount: number) {
    this.health -= amount;
    if (this.health <= 0) {
      this.sceneRef.enemyKilled(this);
      this.destroy();
    }
  }
}

// EnemyManager handles pooling, spawning, and difficulty scaling
class EnemyManager {
  scene: GameScene;
  group: Phaser.Physics.Arcade.Group;
  spawnTimer: Phaser.Time.TimerEvent;
  difficulty: number;
  spawnInterval: number;
  maxEnemies: number;

  constructor(scene: GameScene) {
    this.scene = scene;
    this.difficulty = 1;
    this.spawnInterval = 2000;
    this.maxEnemies = 10;
    this.group = scene.physics.add.group({
      classType: Enemy,
      maxSize: this.maxEnemies,
      runChildUpdate: true
    });
    this.spawnTimer = scene.time.addEvent({
      delay: this.spawnInterval,
      callback: this.spawnEnemy,
      callbackScope: this,
      loop: true
    });
  }

  spawnEnemy() {
    if (this.group.countActive(true) >= this.maxEnemies) return;
    const x = Phaser.Math.Between(50, 750);
    const y = -20;
    const enemy = this.group.get(x, y, 32, 32, 0xff0000) as Enemy;
    if (enemy) {
      enemy.setActive(true).setVisible(true);
      enemy.health = Math.floor(1 + this.difficulty * 0.5);
      enemy.speed = 50 + this.difficulty * 10;
      enemy.fireRate = Math.max(500, 1000 - this.difficulty * 50);
      enemy.aggroRadius = 150 + this.difficulty * 20;
    }
  }

  update(time: number, delta: number) {
    // Increase difficulty over time
    this.difficulty += delta / 100000; // slow ramp
    this.spawnInterval = Math.max(500, 2000 - this.difficulty * 100);
    this.spawnTimer.delay = this.spawnInterval;
    this.maxEnemies = Math.min(20, 10 + Math.floor(this.difficulty));
    this.group.maxSize = this.maxEnemies;
  }
}

export class GameScene extends Phaser.Scene {  preload() {
    this.load.image('hint_bullet', 'assets/downloaded/hint_bullet/M484BulletCollection1.png');
    this.load.image('hint_starfield_background', 'assets/downloaded/hint_starfield_background/bg_1_1.png');
  }

  create() {
    // Player
    this.player = this.add.rectangle(400, 550, 40, 40, 0x66ccff) as any;
    this.physics.add.existing(this.player);
    (this.player.body as Phaser.Physics.Arcade.Body).setCollideWorldBounds(true);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();

    // Bullet groups
    this.playerBullets = this.physics.add.group({
      defaultKey: 'bullet',
      maxSize: 20
    });
    this.enemyBullets = this.physics.add.group({
      defaultKey: 'bullet',
      maxSize: 50
    });

    // Enemy manager
    this.enemyManager = new EnemyManager(this);

    // UI
    this.scoreText = this.add.text(16, 16, 'Score: 0', { fontSize: '20px', color: '#fff' });
    this.livesText = this.add.text(16, 40, 'Lives: 3', { fontSize: '20px', color: '#fff' });
    this.gameOverText = this.add.text(400, 300, '', { fontSize: '48px', color: '#ff0000' }).setOrigin(0.5);

    // Collisions
    this.physics.add.overlap(this.playerBullets, this.enemyManager.group, this.hitEnemy, undefined, this);
    this.physics.add.overlap(this.enemyBullets, this.player, this.hitPlayer, undefined, this);
    this.physics.add.overlap(this.enemyManager.group, this.player, this.enemyTouchPlayer, undefined, this);
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) return;

    // Player movement
    const speed = 300;
    const body = this.player.body as Phaser.Physics.Arcade.Body;
    body.setVelocity(0);
    if (this.cursors.left.isDown) body.setVelocityX(-speed);
    if (this.cursors.right.isDown) body.setVelocityX(speed);
    if (this.cursors.up.isDown) body.setVelocityY(-speed);
    if (this.cursors.down.isDown) body.setVelocityY(speed);

    // Player shooting
    if (this.cursors.space.isDown && _time > this.lastShot + this.fireRate) {
      this.lastShot = _time;
      this.firePlayerBullet();
    }

    // Update enemy manager
    this.enemyManager.update(_time, _delta);

    // Update UI
    this.scoreText.setText(`Score: ${this.score}`);
    this.livesText.setText(`Lives: ${this.lives}`);
  }

  player!: Phaser.GameObjects.Rectangle & { body: Phaser.Physics.Arcade.Body };
  cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  enemyManager!: EnemyManager;
  playerBullets!: Phaser.Physics.Arcade.Group;
  enemyBullets!: Phaser.Physics.Arcade.Group;
  score: number = 0;
  lives: number = 3;
  gameOver: boolean = false;
  scoreText!: Phaser.GameObjects.Text;
  livesText!: Phaser.GameObjects.Text;
  gameOverText!: Phaser.GameObjects.Text;
  lastShot: number = 0;
  fireRate: number = 300;

  constructor() {
    super('GameScene');
  }

  

  

  

  firePlayerBullet() {
    const bullet = this.playerBullets.get(this.player.x, this.player.y - 20) as Phaser.GameObjects.Rectangle;
    if (bullet) {
      bullet.setActive(true).setVisible(true);
      bullet.setSize(4, 12);
      bullet.setFillStyle(0xffff00);
      (bullet.body as Phaser.Physics.Arcade.Body).setVelocityY(-400);
    }
  }

  enemyFire(x: number, y: number, targetX: number, targetY: number) {
    const bullet = this.enemyBullets.get(x, y) as Phaser.GameObjects.Rectangle;
    if (bullet) {
      bullet.setActive(true).setVisible(true);
      bullet.setSize(4, 12);
      bullet.setFillStyle(0xff00ff);
      const angle = Phaser.Math.Angle.Between(x, y, targetX, targetY);
      const speed = 200;
      (bullet.body as Phaser.Physics.Arcade.Body).setVelocity(
        Math.cos(angle) * speed,
        Math.sin(angle) * speed
      );
    }
  }

  hitEnemy(bullet: Phaser.GameObjects.Rectangle, enemy: Enemy) {
    bullet.destroy();
    enemy.takeDamage(1);
  }

  hitPlayer(bullet: Phaser.GameObjects.Rectangle, player: Phaser.GameObjects.Rectangle) {
    bullet.destroy();
    this.loseLife();
  }

  enemyTouchPlayer(enemy: Enemy, player: Phaser.GameObjects.Rectangle) {
    enemy.destroy();
    this.loseLife();
  }

  enemyKilled(enemy: Enemy) {
    this.score += 10;
  }

  loseLife() {
    this.lives--;
    if (this.lives <= 0) {
      this.gameOver = true;
      this.gameOverText.setText('GAME OVER');
      this.physics.pause();
    }
  }
}