// ../../../../../tmp/tmpt1jd20b6/combat_system/main.ts
import * as Phaser3 from "phaser";

// ../../../../../tmp/tmpt1jd20b6/combat_system/GameScene.ts
import * as Phaser2 from "phaser";

// ../../../../../tmp/tmpt1jd20b6/combat_system/combat_system.ts
import * as Phaser from "phaser";
var CombatSystem = class {
  scene;
  player;
  bullets = [];
  enemies = [];
  score = 0;
  lives = 3;
  gameOver = false;
  lastShotTime = 0;
  fireRate = 200;
  // ms
  constructor(scene) {
    this.scene = scene;
  }
  createPlayer(x, y) {
    this.player = this.scene.add.rectangle(x, y, 50, 30, 6737151);
    this.scene.physics.add.existing(this.player);
    const body = this.player.body;
    body.setCollideWorldBounds(true);
  }
  movePlayer(dx) {
    if (this.gameOver) return;
    this.player.x += dx;
    this.player.x = Phaser.Math.Clamp(this.player.x, 25, 775);
  }
  fireBullet() {
    if (this.gameOver) return;
    const now = this.scene.time.now;
    if (now - this.lastShotTime < this.fireRate) return;
    this.lastShotTime = now;
    const bullet = this.scene.add.rectangle(this.player.x, this.player.y - 20, 5, 15, 16776960);
    bullet.speed = 500;
    this.scene.physics.add.existing(bullet);
    const body = bullet.body;
    body.setVelocityY(-bullet.speed);
    this.bullets.push(bullet);
  }
  spawnEnemy() {
    if (this.gameOver) return;
    const x = Phaser.Math.Between(30, 770);
    const enemy = this.scene.add.rectangle(x, -20, 40, 40, 16711680);
    enemy.speed = Phaser.Math.Between(50, 150);
    this.scene.physics.add.existing(enemy);
    const body = enemy.body;
    body.setVelocityY(enemy.speed);
    this.enemies.push(enemy);
  }
  update(delta) {
    if (this.gameOver) return;
    this.bullets = this.bullets.filter((b) => b.y > -20);
    this.enemies = this.enemies.filter((e) => e.y < 620);
    for (let i = this.bullets.length - 1; i >= 0; i--) {
      const bullet = this.bullets[i];
      for (let j = this.enemies.length - 1; j >= 0; j--) {
        const enemy = this.enemies[j];
        if (Phaser.Geom.Intersects.RectangleToRectangle(bullet.getBounds(), enemy.getBounds())) {
          this.scene.tweens.add({
            targets: enemy,
            alpha: 0,
            duration: 100,
            onComplete: () => enemy.destroy()
          });
          this.enemies.splice(j, 1);
          this.bullets.splice(i, 1);
          bullet.destroy();
          this.score += 10;
          break;
        }
      }
    }
    for (let i = this.enemies.length - 1; i >= 0; i--) {
      const enemy = this.enemies[i];
      if (Phaser.Geom.Intersects.RectangleToRectangle(enemy.getBounds(), this.player.getBounds())) {
        enemy.destroy();
        this.enemies.splice(i, 1);
        this.lives--;
        if (this.lives <= 0) {
          this.gameOver = true;
          this.player.destroy();
        }
      }
    }
  }
  getScore() {
    return this.score;
  }
  getLives() {
    return this.lives;
  }
  isGameOver() {
    return this.gameOver;
  }
};

// ../../../../../tmp/tmpt1jd20b6/combat_system/GameScene.ts
var GameScene = class extends Phaser2.Scene {
  preload() {
    this.load.image("hint_bullet", "assets/downloaded/hint_bullet/M484BulletCollection1.png");
    this.load.image("hint_starfield_background", "assets/downloaded/hint_starfield_background/bg_1_1.png");
  }
  create() {
    this.combat = new CombatSystem(this);
    this.cursors = this.input.keyboard.createCursorKeys();
    this.spaceKey = this.input.keyboard.addKey(Phaser2.Input.Keyboard.KeyCodes.SPACE);
    this.scoreText = this.add.text(16, 16, "Score: 0", { fontSize: "20px", color: "#fff" });
    this.livesText = this.add.text(16, 48, "Lives: 3", { fontSize: "20px", color: "#fff" });
    this.gameOverText = this.add.text(400, 300, "", { fontSize: "48px", color: "#ff0000" }).setOrigin(0.5);
    this.combat.createPlayer(400, 550);
    this.time.addEvent({
      delay: 1e3,
      callback: () => this.combat.spawnEnemy(),
      callbackScope: this,
      loop: true
    });
  }
  update(_time, _delta) {
    if (this.combat.isGameOver()) {
      this.gameOverText.setText("GAME OVER\nPress R to restart");
      if (this.input.keyboard.addKey(Phaser2.Input.Keyboard.KeyCodes.R).isDown) {
        this.scene.restart();
      }
      return;
    }
    const speed = 300;
    if (this.cursors.left.isDown) {
      this.combat.movePlayer(-speed * _delta / 1e3);
    } else if (this.cursors.right.isDown) {
      this.combat.movePlayer(speed * _delta / 1e3);
    }
    if (this.spaceKey.isDown) {
      this.combat.fireBullet();
    }
    this.combat.update(_delta);
    this.scoreText.setText(`Score: ${this.combat.getScore()}`);
    this.livesText.setText(`Lives: ${this.combat.getLives()}`);
  }
  combat;
  cursors;
  spaceKey;
  scoreText;
  livesText;
  gameOverText;
  constructor() {
    super("GameScene");
  }
};

// ../../../../../tmp/tmpt1jd20b6/combat_system/main.ts
var config = {
  type: Phaser3.AUTO,
  width: 800,
  height: 600,
  backgroundColor: "#000000",
  physics: {
    default: "arcade",
    arcade: {
      gravity: { x: 0, y: 0 },
      debug: false
    }
  },
  scale: {
    mode: Phaser3.Scale.FIT,
    autoCenter: Phaser3.Scale.CENTER_BOTH
  },
  scene: [class _ProsperStep0 extends GameScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }]
};
window.game = new Phaser3.Game(config);
(() => {
  if (!window.game && window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES.length) {
    window.game = window.Phaser.GAMES[window.Phaser.GAMES.length - 1];
  }
  window.focusGame = window.game || window.focusGame;
})();
