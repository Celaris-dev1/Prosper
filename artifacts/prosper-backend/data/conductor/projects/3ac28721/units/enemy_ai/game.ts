import Phaser from 'phaser';

/**
 * Simple rate‑limited fetch wrapper.
 * Allows max 5 requests per second.
 */
class ApiClient {
  private lastTimestamps: number[] = [];

  private canSend(): boolean {
    const now = Date.now();
    // Remove timestamps older than 1 second
    this.lastTimestamps = this.lastTimestamps.filter(t => now - t < 1000);
    return this.lastTimestamps.length < 5;
  }

  async request(path: string, options: RequestInit = {}): Promise<any> {
    if (!this.canSend()) {
      // Simple back‑off: wait until a slot frees up
      await new Promise(res => setTimeout(res, 200));
    }
    this.lastTimestamps.push(Date.now());

    const url = (window.API_BASE_URL || 'http://localhost:8000') + path;
    const token = (window as any).AUTH_TOKEN; // assume set elsewhere

    const headers = new Headers(options.headers);
    if (token) {
      headers.set('Authorization', `Bearer ${token}`);
    }
    headers.set('Content-Type', 'application/json');

    const resp = await fetch(url, { ...options, headers });
    if (!resp.ok) {
      throw new Error(`API error ${resp.status}`);
    }
    return resp.json();
  }
}

/**
 * Enemy AI component.
 * Patrols between two points, detects player within aggroRadius,
 * and damages the player on contact.
 */
class EnemyAI extends Phaser.Physics.Arcade.Sprite {
  private patrolStartX: number;
  private patrolEndX: number;
  private speed: number = 80;
  private aggroRadius: number = 150;
  private player!: Phaser.GameObjects.GameObject;
  private isAggro: boolean = false;

  constructor(scene: Phaser.Scene, x: number, y: number, texture: string, patrolEndX: number) {
    super(scene, x, y, texture);
    scene.add.existing(this);
    scene.physics.add.existing(this);
    this.setCollideWorldBounds(true);
    this.patrolStartX = x;
    this.patrolEndX = patrolEndX;
    this.setVelocityX(this.speed);
  }

  setPlayer(player: Phaser.GameObjects.GameObject) {
    this.player = player;
  }

  preUpdate(time: number, delta: number) {
    super.preUpdate(time, delta);
    // Patrol logic
    if (!this.isAggro) {
      if (this.x >= this.patrolEndX) {
        this.setVelocityX(-this.speed);
      } else if (this.x <= this.patrolStartX) {
        this.setVelocityX(this.speed);
      }
    }

    // Aggro detection
    if (this.player) {
      const dist = Phaser.Math.Distance.Between(this.x, this.y, (this.player as any).x, (this.player as any).y);
      if (dist < this.aggroRadius) {
        this.isAggro = true;
        // Move towards player
        const direction = (this.player as any).x > this.x ? 1 : -1;
        this.setVelocityX(direction * this.speed * 1.5);
      } else {
        this.isAggro = false;
      }
    }
  }
}

/**
 * Main game scene.
 */
export class GameScene extends Phaser.Scene {  preload() {
    // Simple graphics generated at runtime; no external assets needed.
    this.load.image('player', 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAMAAAAoLQ9TAAAABlBMVEX///+AAABVwtN+AAAAAXRSTlMAQObYZgAAABVJREFUGNNjYIABYGBgYGBg+M8ABBgAAGbAB6cX6ZMAAAAASUVORK5CYII=');
    this.load.image('enemy', 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAMAAAAoLQ9TAAAABlBMVEX///+AAABVwtN+AAAAAXRSTlMAQObYZgAAABVJREFUGNNjYIABYGBgYGBg+M8ABBgAAGbAB6cX6ZMAAAAASUVORK5CYII=');
    this.load.image('platform', 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAAABlBMVEX///+AAABVwtN+AAAAAXRSTlMAQObYZgAAABVJREFUeJztwTEBAAAAwqD1T20ND6AAAAAAAAAAwG8B2gABXgAAAABJRU5ErkJggg==');
  }

  create() {
    // Platforms
    const platforms = this.physics.add.staticGroup();
    platforms.create(400, 568, 'platform').setScale(2).refreshBody();

    // Player
    this.player = this.physics.add.sprite(100, 450, 'player');
    this.player.setBounce(0.2);
    this.player.setCollideWorldBounds(true);
    this.physics.add.collider(this.player, platforms);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();

    // UI
    this.scoreText = this.add.text(16, 16, 'Score: 0', { fontSize: '18px', color: '#fff' });
    this.livesText = this.add.text(16, 40, 'Lives: 3', { fontSize: '18px', color: '#fff' });

    // Enemies group
    this.enemies = this.add.group({ classType: EnemyAI, runChildUpdate: true });

    // Create a few patrolling enemies
    const enemy1 = new EnemyAI(this, 300, 500, 'enemy', 500);
    enemy1.setPlayer(this.player);
    this.enemies.add(enemy1);

    const enemy2 = new EnemyAI(this, 600, 500, 'enemy', 750);
    enemy2.setPlayer(this.player);
    this.enemies.add(enemy2);

    // Collisions
    this.physics.add.collider(this.enemies, platforms);
    this.physics.add.overlap(this.player, this.enemies, this.handlePlayerEnemyCollision, undefined, this);
  }

  update(_time: number, _delta: number) {
    // Horizontal movement
    if (this.cursors.left?.isDown) {
      this.player.setVelocityX(-160);
    } else if (this.cursors.right?.isDown) {
      this.player.setVelocityX(160);
    } else {
      this.player.setVelocityX(0);
    }

    // Jump
    if (this.cursors.up?.isDown && this.player.body.blocked.down) {
      this.player.setVelocityY(-330);
    }

    // Simple scoring: increase over _time
    this.score += _delta * 0.01;
    this.scoreText.setText('Score: ' + Math.floor(this.score));
  }

  private player!: Phaser.Physics.Arcade.Sprite;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private score: number = 0;
  private lives: number = 3;
  private scoreText!: Phaser.GameObjects.Text;
  private livesText!: Phaser.GameObjects.Text;
  private enemies!: Phaser.GameObjects.Group;
  private api = new ApiClient();

  constructor() {
    super('GameScene');
  }

  

  

  private async handlePlayerEnemyCollision(player: Phaser.GameObjects.GameObject, enemy: Phaser.GameObjects.GameObject) {
    // Simple damage logic
    this.lives -= 1;
    this.livesText.setText(`Lives: ${this.lives}`);
    if (this.lives <= 0) {
      this.scene.restart();
    } else {
      // Notify backend (example)
      try {
        await this.api.request('/player/hit', { method: 'POST', body: JSON.stringify({ damage: 1 }) });
      } catch (e) {
        console.warn('Failed to report hit:', e);
      }
    }
  }

  
}

// Game boot configuration
const config: Phaser.Types.Core.GameConfig = {
  type: Phaser.AUTO,
  width: 800,
  height: 600,
  parent: 'game-container',
  physics: {
    default: 'arcade',
    arcade: {
      gravity: { y: 300 },
      debug: false
    }
  },
  scene: [GameScene],
  scale: {
    mode: Phaser.Scale.FIT,
    autoCenter: Phaser.Scale.CENTER_BOTH
  }
};

new Phaser.Game(config);