// ../../../../../tmp/tmpmbqh1cma/enemy_ai/src/GameScene.ts
import Phaser2 from "phaser";

// ../../../../../tmp/tmpmbqh1cma/enemy_ai/src/EnemyAI.ts
import Phaser from "phaser";
var EnemyAI = class {
  scene;
  config;
  enemies;
  bullets;
  spawnTimer;
  difficultyLevel;
  player = null;
  constructor(scene, config2) {
    this.scene = scene;
    this.config = config2;
    this.enemies = this.scene.physics.add.group({
      classType: Phaser.Physics.Arcade.Sprite,
      maxSize: config2.poolSize,
      runChildUpdate: true
    });
    this.bullets = this.scene.physics.add.group({
      classType: Phaser.Physics.Arcade.Sprite,
      maxSize: 50,
      runChildUpdate: true
    });
    this.spawnTimer = 0;
    this.difficultyLevel = 1;
    this.enemies.createCallback = (enemy) => {
      enemy.setData("speed", this.config.initialSpeed);
      enemy.setData("aggro", false);
      enemy.setData("patrolOffset", Math.random() * Math.PI * 2);
      enemy.setData("fireTimer", 0);
      enemy.setActive(false);
      enemy.setVisible(false);
    };
  }
  setPlayer(player) {
    this.player = player;
  }
  setDifficulty(level) {
    this.difficultyLevel = level;
    this.config.spawnInterval = Math.max(200, 1e3 - (level - 1) * 100);
    this.config.initialSpeed = this.config.initialSpeed + (level - 1) * this.config.speedIncrementPerLevel;
  }
  spawnEnemy() {
    if (this.enemies.countActive(true) >= this.config.poolSize) return;
    const enemy = this.enemies.get(this.scene.scale.width / 2, -50, this.config.textureKey);
    if (enemy) {
      enemy.setActive(true);
      enemy.setVisible(true);
      enemy.setData("speed", this.config.initialSpeed);
      enemy.setData("aggro", false);
      enemy.setData("patrolOffset", Math.random() * Math.PI * 2);
      enemy.setData("fireTimer", 0);
      enemy.setVelocity(0, 0);
      enemy.x = Phaser.Math.Between(50, this.scene.scale.width - 50);
      enemy.y = -50;
    }
  }
  update(time, delta) {
    this.spawnTimer += delta;
    if (this.spawnTimer >= this.config.spawnInterval) {
      this.spawnTimer = 0;
      this.spawnEnemy();
    }
    this.enemies.children.each((enemy) => {
      if (enemy.active) {
        this.updateEnemy(enemy, time, delta);
      }
      return true;
    }, this);
    this.bullets.children.each((bullet) => {
      if (bullet.active && (bullet.y > this.scene.scale.height + 50 || bullet.y < -50)) {
        this.bullets.killAndHide(bullet);
      }
      return true;
    }, this);
  }
  updateEnemy(enemy, time, delta) {
    const speed = enemy.getData("speed");
    const aggro = enemy.getData("aggro");
    const patrolOffset = enemy.getData("patrolOffset");
    const fireTimer = enemy.getData("fireTimer");
    if (this.player) {
      const dist = Phaser.Math.Distance.Between(enemy.x, enemy.y, this.player.x, this.player.y);
      if (dist < this.config.aggroRadius) {
        enemy.setData("aggro", true);
      }
    }
    if (aggro && this.player) {
      const angle = Phaser.Math.Angle.Between(enemy.x, enemy.y, this.player.x, this.player.y);
      const vx = Math.cos(angle) * speed;
      const vy = Math.sin(angle) * speed;
      enemy.setVelocity(vx, vy);
      this.handleAttack(enemy, time, delta);
    } else {
      const vy = speed;
      const vx = Math.sin(time * 1e-3 + patrolOffset) * 50;
      enemy.setVelocity(vx, vy);
    }
    if (enemy.y > this.scene.scale.height + 100) {
      this.enemies.killAndHide(enemy);
    }
  }
  handleAttack(enemy, time, delta) {
    let fireTimer = enemy.getData("fireTimer");
    fireTimer += delta;
    if (fireTimer >= (this.config.fireRate || 1e3)) {
      fireTimer = 0;
      if (this.config.bulletTextureKey) {
        const bullet = this.bullets.get(enemy.x, enemy.y, this.config.bulletTextureKey);
        if (bullet) {
          bullet.setActive(true);
          bullet.setVisible(true);
          bullet.setVelocity(0, this.config.bulletSpeed || 200);
        }
      }
    }
    enemy.setData("fireTimer", fireTimer);
  }
  getEnemyGroup() {
    return this.enemies;
  }
  getBulletGroup() {
    return this.bullets;
  }
};

// ../../../../../tmp/tmpmbqh1cma/enemy_ai/src/GameScene.ts
var GameScene = class extends Phaser2.Scene {
  preload() {
    this.load.image("hint_player_sprite", "asset_manifest/assets/downloaded/hint_player_sprite/Walk_1.gif");
    this.load.image("hint_bullet_sprite", "asset_manifest/assets/downloaded/hint_bullet_sprite/preview.gif");
    this.load.image("hint_bg", "asset_manifest/assets/downloaded/hint_background_starfield/bg_1_1.png");
    const graphics = this.add.graphics();
    graphics.fillStyle(6737151, 1);
    graphics.fillRect(0, 0, 32, 32);
    graphics.generateTexture("player", 32, 32);
    graphics.fillStyle(16737894, 1);
    graphics.fillRect(0, 0, 32, 32);
    graphics.generateTexture("enemy", 32, 32);
    graphics.fillStyle(16776960, 1);
    graphics.fillRect(0, 0, 8, 8);
    graphics.generateTexture("bullet", 8, 8);
    graphics.destroy();
  }
  create() {
    this.add.image(400, 300, "hint_bg").setDisplaySize(800, 600).setDepth(-1);
    this.player = this.physics.add.sprite(400, 550, "hint_player_sprite").setDisplaySize(40, 40);
    this.physics.add.existing(this.player);
    this.player.body.setCollideWorldBounds(true);
    this.cursors = this.input.keyboard.createCursorKeys();
    this.bullets = this.physics.add.group({
      classType: Phaser2.Physics.Arcade.Sprite,
      maxSize: 20,
      runChildUpdate: true
    });
    this.enemyAI = new EnemyAI(this, {
      textureKey: "enemy",
      poolSize: 10,
      spawnInterval: 1e3,
      initialSpeed: 50,
      speedIncrementPerLevel: 10,
      aggroRadius: 200,
      bulletTextureKey: "bullet",
      bulletSpeed: 200,
      fireRate: 1e3
    });
    this.enemyAI.setPlayer(this.player);
    this.physics.add.overlap(this.bullets, this.enemyAI.getEnemyGroup(), this.hitEnemy, void 0, this);
  }
  update(_time, _delta) {
    const speed = 200;
    let vx = 0;
    let vy = 0;
    if (this.cursors.left.isDown) vx = -speed;
    else if (this.cursors.right.isDown) vx = speed;
    if (this.cursors.up.isDown) vy = -speed;
    else if (this.cursors.down.isDown) vy = speed;
    this.player.body.setVelocity(vx, vy);
    if (this.cursors.space.isDown && _time > this.lastFired + this.fireRate) {
      this.lastFired = _time;
      const bullet = this.bullets.get(this.player.x, this.player.y - 20, "bullet");
      if (bullet) {
        bullet.setActive(true);
        bullet.setVisible(true);
        bullet.setVelocity(0, -300);
      }
    }
    this.enemyAI.update(_time, _delta);
    this.bullets.children.each((bullet) => {
      if (bullet.active && bullet.y < -50) {
        this.bullets.killAndHide(bullet);
      }
      return true;
    }, this);
  }
  player;
  cursors;
  enemyAI;
  bullets;
  lastFired = 0;
  fireRate = 200;
  score = 0;
  gameOver = false;
  constructor() {
    super("GameScene");
  }
  hitEnemy(bullet, enemy) {
    this.bullets.killAndHide(bullet);
    this.enemyAI.getEnemyGroup().killAndHide(enemy);
    this.score += 10;
  }
};
var config = {
  type: Phaser2.AUTO,
  width: 800,
  height: 600,
  backgroundColor: "#000000",
  scene: [class _ProsperStep0 extends GameScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }],
  scale: {
    mode: Phaser2.Scale.FIT,
    autoCenter: Phaser2.Scale.CENTER_BOTH
  },
  physics: {
    default: "arcade",
    arcade: {
      gravity: { y: 0 },
      debug: false
    }
  }
};
window.game = new Phaser2.Game(config);
export {
  GameScene
};
(() => {
  if (!window.game && window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES.length) {
    window.game = window.Phaser.GAMES[window.Phaser.GAMES.length - 1];
  }
  window.focusGame = window.game || window.focusGame;
})();
