import Phaser from 'phaser';
import { EnemyManager } from './enemies/EnemyManager.ts';

class GameScene extends Phaser.Scene {  preload() {
    this.load.image('bat', 'asset_manifest/assets/downloaded/hint_bat_enemy/bat.32x32.gif');
    this.load.image('skeleton', 'asset_manifest/assets/downloaded/hint_skeleton_enemy/skeletonBase.png');
    this.load.image('slime', 'asset_manifest/assets/downloaded/hint_slime_enemy/spritesheet.png');
    this.load.image('player', 'asset_manifest/assets/downloaded/hint_player_sprite/Walk_1.gif');
    // Generate simple textures for player and enemies
    const g = this.make.graphics({ x: 0, y: 0, add: false });
    g.fillStyle(0x66ccff, 1);
    g.fillRect(0, 0, 32, 32);
    g/* prosper: placeholder 'player' -> downloaded asset */;

    g.fillStyle(0xff6666, 1);
    g.fillRect(0, 0, 24, 24);
    g/* prosper: placeholder 'slime' -> downloaded asset */;

    g.fillStyle(0xcccccc, 1);
    g.fillRect(0, 0, 20, 20);
    g/* prosper: placeholder 'skeleton' -> downloaded asset */;

    g.fillStyle(0x9966ff, 1);
    g.fillRect(0, 0, 16, 16);
    g/* prosper: placeholder 'bat' -> downloaded asset */;

    g.destroy();
  }

  create() {
    // Player
    this.player = this.add.rectangle(400, 300, 32, 32, 0x66ccff);
    this.player.setTexture('player');
    this.physics.add.existing(this.player);
    (this.player.body as Phaser.Physics.Arcade.Body).setCollideWorldBounds(true);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();

    // Enemy manager
    this.enemyManager = new EnemyManager(this, this.player, {
      patrolRadius: 100,
      aggroRadius: 200,
      attackRange: 40,
      attackCooldown: 1000,
      baseSpeed: 60,
      baseDamage: 10,
      difficultyScale: 1.0 + (this.level - 1) * 0.2
    });

    // Spawn initial enemies
    for (let i = 0; i < 5; i++) {
      const x = Phaser.Math.Between(50, 750);
      const y = Phaser.Math.Between(50, 550);
      const type = ['slime', 'skeleton', 'bat'][i % 3] as 'slime' | 'skeleton' | 'bat';
      this.enemyManager.spawnEnemy(x, y, type);
    }

    // UI text
    this.add.text(16, 16, 'Health: 100', { fontSize: '16px', color: '#fff' }).setDepth(10);
    this.add.text(16, 40, 'Score: 0', { fontSize: '16px', color: '#fff' }).setDepth(10);
    this.add.text(16, 64, 'Level: 1', { fontSize: '16px', color: '#fff' }).setDepth(10);
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) return;

    // Player movement
    const speed = 200;
    const body = this.player.body as Phaser.Physics.Arcade.Body;
    body.setVelocity(0);

    if (this.cursors.left.isDown) body.setVelocityX(-speed);
    else if (this.cursors.right.isDown) body.setVelocityX(speed);
    if (this.cursors.up.isDown) body.setVelocityY(-speed);
    else if (this.cursors.down.isDown) body.setVelocityY(speed);

    // Update enemies
    this.enemyManager.update(_time, _delta);

    // Check collisions with enemies (simple distance check)
    this.enemyManager.getActiveEnemies().forEach(enemy => {
      const dist = Phaser.Math.Distance.Between(
        this.player.x, this.player.y,
        enemy.x, enemy.y
      );
      if (dist < 30 && _time - this.lastAttackTime > 1000) {
        this.lastAttackTime = _time;
        this.playerHealth -= enemy.damage;
        this.updateUI();
        if (this.playerHealth <= 0) {
          this.gameOver = true;
          this.add.text(400, 300, 'GAME OVER', { fontSize: '48px', color: '#ff0000' }).setOrigin(0.5);
        }
      }
    });

    // Score increment (simple)
    this.score += _delta * 0.01;
    this.updateUI();
  }

  private player!: Phaser.GameObjects.Rectangle;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private enemyManager!: EnemyManager;
  private playerHealth: number = 100;
  private score: number = 0;
  private gameOver: boolean = false;
  private level: number = 1;
  private lastAttackTime: number = 0;

  constructor() {
    super('GameScene');
  }

  

  

  

  private updateUI() {
    const texts = this.children.list.filter(c => c instanceof Phaser.GameObjects.Text) as Phaser.GameObjects.Text[];
    texts[0].setText(`Health: ${Math.max(0, Math.floor(this.playerHealth))}`);
    texts[1].setText(`Score: ${Math.floor(this.score)}`);
    texts[2].setText(`Level: ${this.level}`);
  }
}

const config: Phaser.Types.Core.GameConfig = {
  type: Phaser.AUTO,
  width: 800,
  height: 600,
  parent: 'game-container',
  backgroundColor: '#2d2d2d',
  scale: {
    mode: Phaser.Scale.FIT,
    autoCenter: Phaser.Scale.CENTER_BOTH
  },
  physics: {
    default: 'arcade',
    arcade: {
      gravity: { x: 0, y: 0 },
      debug: false
    }
  },
  scene: [GameScene]
};

new Phaser.Game(config);