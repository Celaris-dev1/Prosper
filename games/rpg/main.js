// ../../../../../tmp/tmpugy2nr39/enemy_ai/src/main.ts
import Phaser2 from "phaser";

// ../../../../../tmp/tmpugy2nr39/enemy_ai/src/enemies/EnemyManager.ts
import Phaser from "phaser";
var EnemyManager = class {
  scene;
  player;
  config;
  enemies;
  enemyDataMap = /* @__PURE__ */ new Map();
  constructor(scene, player, config2) {
    this.scene = scene;
    this.player = player;
    this.config = config2;
    this.enemies = scene.add.group({
      classType: Phaser.GameObjects.Rectangle,
      maxSize: 20,
      runChildUpdate: false
    });
  }
  spawnEnemy(x, y, type) {
    let enemy = this.enemies.getFirstDead();
    if (!enemy) {
      if (this.enemies.getLength() >= this.enemies.maxSize) return null;
      enemy = this.scene.physics.add.image(x, y, type);
      enemy.setDisplaySize(24, 24);
      this.enemies.add(enemy);
    } else {
      enemy.setPosition(x, y);
      enemy.setActive(true);
      enemy.setVisible(true);
    }
    if (enemy.texture.key === "__DEFAULT") enemy.setTexture(type);
    const body = enemy.body;
    body.setCollideWorldBounds(true);
    body.setVelocity(0);
    const data = {
      type,
      state: "patrol",
      patrolTarget: new Phaser.Math.Vector2(x, y),
      lastAttackTime: 0,
      speed: this.config.baseSpeed * (type === "bat" ? 1.5 : type === "skeleton" ? 1.2 : 1) * this.config.difficultyScale,
      damage: this.config.baseDamage * (type === "skeleton" ? 1.5 : 1) * this.config.difficultyScale,
      aggroRadius: this.config.aggroRadius,
      attackRange: this.config.attackRange,
      attackCooldown: this.config.attackCooldown
    };
    this.enemyDataMap.set(enemy, data);
    this.setNewPatrolTarget(enemy, data);
    return enemy;
  }
  update(time, delta) {
    this.enemies.getChildren().forEach((child) => {
      const enemy = child;
      if (!enemy.active) return;
      const data = this.enemyDataMap.get(enemy);
      if (!data) return;
      const distToPlayer = Phaser.Math.Distance.Between(
        enemy.x,
        enemy.y,
        this.player.x,
        this.player.y
      );
      if (distToPlayer <= data.aggroRadius) {
        data.state = "chase";
      } else if (data.state === "chase" && distToPlayer > data.aggroRadius * 1.5) {
        data.state = "patrol";
      }
      if (data.state === "chase" && distToPlayer <= data.attackRange) {
        data.state = "attack";
      } else if (data.state === "attack" && distToPlayer > data.attackRange) {
        data.state = "chase";
      }
      switch (data.state) {
        case "patrol":
          this.patrol(enemy, data, delta);
          break;
        case "chase":
          this.chase(enemy, data, delta);
          break;
        case "attack":
          this.attack(enemy, data, time);
          break;
      }
    });
  }
  getActiveEnemies() {
    return this.enemies.getChildren().filter((e) => e.active);
  }
  patrol(enemy, data, delta) {
    const body = enemy.body;
    const dx = data.patrolTarget.x - enemy.x;
    const dy = data.patrolTarget.y - enemy.y;
    const dist = Math.sqrt(dx * dx + dy * dy);
    if (dist < 5) {
      this.setNewPatrolTarget(enemy, data);
      return;
    }
    const speed = data.speed * 0.5;
    const vx = dx / dist * speed;
    const vy = dy / dist * speed;
    body.setVelocity(vx, vy);
  }
  chase(enemy, data, delta) {
    const body = enemy.body;
    const dx = this.player.x - enemy.x;
    const dy = this.player.y - enemy.y;
    const dist = Math.sqrt(dx * dx + dy * dy);
    if (dist === 0) return;
    const vx = dx / dist * data.speed;
    const vy = dy / dist * data.speed;
    body.setVelocity(vx, vy);
  }
  attack(enemy, data, time) {
    const body = enemy.body;
    body.setVelocity(0);
    if (time - data.lastAttackTime > data.attackCooldown) {
      data.lastAttackTime = time;
      this.scene.cameras.main.shake(50, 5e-3);
    }
  }
  setNewPatrolTarget(enemy, data) {
    const angle = Phaser.Math.FloatBetween(0, Math.PI * 2);
    const radius = Phaser.Math.Between(20, this.config.patrolRadius);
    data.patrolTarget.set(
      enemy.x + Math.cos(angle) * radius,
      enemy.y + Math.sin(angle) * radius
    );
    data.patrolTarget.x = Phaser.Math.Clamp(data.patrolTarget.x, 20, 780);
    data.patrolTarget.y = Phaser.Math.Clamp(data.patrolTarget.y, 20, 580);
  }
};

// ../../../../../tmp/tmpugy2nr39/enemy_ai/src/main.ts
var GameScene = class extends Phaser2.Scene {
  preload() {
    this.load.image('bat', 'asset_manifest/assets/downloaded/hint_bat_enemy/bat.32x32.gif');
    this.load.image('skeleton', 'asset_manifest/assets/downloaded/hint_skeleton_enemy/skeletonBase.png');
    this.load.image('slime', 'asset_manifest/assets/downloaded/hint_slime_enemy/spritesheet.png');
    this.load.image('player', 'asset_manifest/assets/downloaded/hint_player_sprite/Walk_1.gif');
    this.load.image('tiles', 'asset_manifest/assets/downloaded/hint_dungeon_tileset/dungeon_tiles_0.png');
    const g = this.make.graphics({ x: 0, y: 0, add: false });
    g.fillStyle(6737151, 1);
    g.fillRect(0, 0, 32, 32);
    g/* prosper: placeholder 'player' -> downloaded asset */;
    g.fillStyle(16737894, 1);
    g.fillRect(0, 0, 24, 24);
    g/* prosper: placeholder 'slime' -> downloaded asset */;
    g.fillStyle(13421772, 1);
    g.fillRect(0, 0, 20, 20);
    g/* prosper: placeholder 'skeleton' -> downloaded asset */;
    g.fillStyle(10053375, 1);
    g.fillRect(0, 0, 16, 16);
    g/* prosper: placeholder 'bat' -> downloaded asset */;
    g.destroy();
  }
  create() {
    this.player = this.physics.add.image(400, 300, "player").setDisplaySize(32, 32);
    this.player.body.setCollideWorldBounds(true);
    this.add.tileSprite(400, 300, 800, 600, 'tiles');
    this.cursors = this.input.keyboard.createCursorKeys();
    this.spaceKey = this.input.keyboard.addKey("SPACE");
    this.lastSwing = 0;
    this.enemyManager = new EnemyManager(this, this.player, {
      patrolRadius: 100,
      aggroRadius: 200,
      attackRange: 40,
      attackCooldown: 1e3,
      baseSpeed: 60,
      baseDamage: 10,
      difficultyScale: 1 + (this.level - 1) * 0.2
    });
    for (let i = 0; i < 5; i++) {
      const x = Phaser2.Math.Between(50, 750);
      const y = Phaser2.Math.Between(50, 550);
      const type = ["slime", "skeleton", "bat"][i % 3];
      this.enemyManager.spawnEnemy(x, y, type);
    }
    this.add.text(16, 16, "Health: 100", { fontSize: "16px", color: "#fff" }).setDepth(10);
    this.add.text(16, 40, "Score: 0", { fontSize: "16px", color: "#fff" }).setDepth(10);
    this.add.text(16, 64, "Level: 1", { fontSize: "16px", color: "#fff" }).setDepth(10);
    this.add.text(16, 88, "Kill all enemies to level up - arrows/WASD move", { fontSize: "14px", color: "#ffd700" }).setDepth(10);
  }
  update(_time, _delta) {
    if (this.gameOver) return;
    const speed = 200;
    const body = this.player.body;
    body.setVelocity(0);
    if (this.cursors.left.isDown) body.setVelocityX(-speed);
    else if (this.cursors.right.isDown) body.setVelocityX(speed);
    if (this.cursors.up.isDown) body.setVelocityY(-speed);
    else if (this.cursors.down.isDown) body.setVelocityY(speed);
    this.enemyManager.update(_time, _delta);
    this.enemyManager.getActiveEnemies().forEach((enemy) => {
      const dist = Phaser2.Math.Distance.Between(
        this.player.x,
        this.player.y,
        enemy.x,
        enemy.y
      );
      if (dist < 30 && _time - this.lastAttackTime > 1e3) {
        this.lastAttackTime = _time;
        this.playerHealth -= enemy.damage;
        this.updateUI();
        if (this.playerHealth <= 0) {
          this.gameOver = true;
          this.add.text(400, 300, "GAME OVER", { fontSize: "48px", color: "#ff0000" }).setOrigin(0.5);
        }
      }
    });
    if (this.spaceKey && this.spaceKey.isDown && _time - this.lastSwing > 400) {
      this.lastSwing = _time;
      const swing = this.add.circle(this.player.x, this.player.y, 34, 0xffffff, 0.35).setDepth(5);
      this.tweens.add({ targets: swing, alpha: 0, duration: 250, onComplete: () => swing.destroy() });
      this.enemies.getChildren().forEach((enemy) => {
        if (!enemy.active) return;
        const d = Phaser.Math.Distance.Between(this.player.x, this.player.y, enemy.x, enemy.y);
        if (d < 50) {
          const data = this.enemyDataMap.get(enemy);
          if (data) {
            data.hp = (data.hp ?? 30) - 15;
            if (data.hp <= 0) {
              enemy.setActive(false).setVisible(false);
              if (enemy.body) enemy.body.enable = false;
              this.score += 100;
            } else {
              enemy.setTint(0xff6666);
              this.time.delayedCall(120, () => enemy.active && enemy.clearTint());
            }
          }
        }
      });
    }
    this.score += _delta * 0.01;
    this.updateUI();
  }
  player;
  cursors;
  enemyManager;
  playerHealth = 100;
  score = 0;
  gameOver = false;
  level = 1;
  lastAttackTime = 0;
  constructor() {
    super("GameScene");
  }
  updateUI() {
    const texts = this.children.list.filter((c) => c instanceof Phaser2.GameObjects.Text);
    texts[0].setText(`Health: ${Math.max(0, Math.floor(this.playerHealth))}`);
    texts[1].setText(`Score: ${Math.floor(this.score)}`);
    texts[2].setText(`Level: ${this.level}`);
  }
};
var config = {
  type: Phaser2.AUTO,
  width: 800,
  height: 600,
  parent: "game-container",
  backgroundColor: "#2d2d2d",
  scale: {
    mode: Phaser2.Scale.FIT,
    autoCenter: Phaser2.Scale.CENTER_BOTH
  },
  physics: {
    default: "arcade",
    arcade: {
      gravity: { x: 0, y: 0 },
      debug: false
    }
  },
  scene: [class _ProsperStep0 extends GameScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }]
};
window.game = new Phaser2.Game(config);
(() => {
  if (!window.game && window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES.length) {
    window.game = window.Phaser.GAMES[window.Phaser.GAMES.length - 1];
  }
  window.focusGame = window.game || window.focusGame;
})();
