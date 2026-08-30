// ../../../../../../tmp/tmp4pmz9202/gameplay_system/systems/gameplay_system/index.ts
import Phaser4 from "phaser";

// ../../../../../../tmp/tmp4pmz9202/gameplay_system/systems/gameplay_system/game_scene.ts
import Phaser3 from "phaser";

// ../../../../../../tmp/tmp4pmz9202/gameplay_system/systems/gameplay_system/spaceship.ts
import Phaser from "phaser";
var Spaceship = class extends Phaser.GameObjects.Container {
  lives;
  shield;
  speed;
  fireRate;
  lastFired;
  sceneRef;
  shipSprite;
  shieldSprite;
  constructor(config2) {
    super(config2.scene, config2.x, config2.y);
    this.sceneRef = config2.scene;
    this.speed = config2.speed ?? 300;
    this.lives = config2.lives ?? 3;
    this.shield = config2.shield ?? false;
    this.fireRate = config2.fireRate ?? 200;
    this.lastFired = 0;
    this.shipSprite = this.sceneRef.add.rectangle(0, 0, 40, 20, 65280);
    this.add(this.shipSprite);
    this.shieldSprite = this.sceneRef.add.circle(0, 0, 30, 65535, 0.3);
    this.shieldSprite.setVisible(this.shield);
    this.add(this.shieldSprite);
    this.sceneRef.add.existing(this);
    this.sceneRef.physics.add.existing(this);
    const body = this.body;
    body.setSize(40, 20);
    body.setOffset(-20, -10);
  }
  move(direction, delta) {
    const dx = Phaser.Math.Clamp(direction.x, -1, 1);
    const dy = Phaser.Math.Clamp(direction.y, -1, 1);
    this.x += dx * this.speed * delta;
    this.y += dy * this.speed * delta;
    const bounds = this.sceneRef.cameras.main.getBounds();
    this.x = Phaser.Math.Clamp(this.x, 0, bounds.width);
    this.y = Phaser.Math.Clamp(this.y, 0, bounds.height);
  }
  canFire(time) {
    return time - this.lastFired >= this.fireRate;
  }
  fire(time) {
    if (!this.canFire(time)) return null;
    this.lastFired = time;
    const bullet = this.sceneRef.add.rectangle(this.x, this.y - 20, 5, 10, 16776960);
    this.sceneRef.physics.add.existing(bullet);
    bullet.body.setVelocity(0, -500);
    return bullet;
  }
  takeDamage() {
    if (this.shield) {
      this.shield = false;
      this.shieldSprite.setVisible(false);
      return false;
    }
    this.lives--;
    if (this.lives <= 0) {
      return true;
    }
    return false;
  }
  activateShield() {
    this.shield = true;
    this.shieldSprite.setVisible(true);
  }
};

// ../../../../../../tmp/tmp4pmz9202/gameplay_system/systems/gameplay_system/enemy_ai.ts
import Phaser2 from "phaser";
var Enemy = class extends Phaser2.GameObjects.Container {
  hp;
  scoreValue;
  type;
  sceneRef;
  enemySprite;
  constructor(config2) {
    super(config2.scene, config2.x, config2.y);
    this.sceneRef = config2.scene;
    this.type = config2.type;
    this.hp = config2.hp ?? (this.type === "ship" ? 1 : 2);
    this.scoreValue = config2.scoreValue ?? (this.type === "ship" ? 10 : 5);
    this.speed = config2.speed ?? (this.type === "ship" ? 100 : 50);
    if (this.type === "ship") {
      this.enemySprite = this.sceneRef.add.rectangle(0, 0, 30, 20, 16711680);
    } else {
      this.enemySprite = this.sceneRef.add.circle(0, 0, 15, 8947848);
    }
    this.add(this.enemySprite);
    this.sceneRef.add.existing(this);
    this.sceneRef.physics.add.existing(this);
    const body = this.body;
    body.setSize(30, 20);
    body.setOffset(-15, -10);
  }
  update(delta) {
    this.y += this.speed * delta;
  }
  takeDamage(amount) {
    this.hp -= amount;
    return this.hp <= 0;
  }
};
var EnemyAI = class {
  scene;
  enemies = [];
  spawnTimer = 0;
  spawnInterval = 1e3;
  maxEnemies = 10;
  constructor(scene) {
    this.scene = scene;
  }
  update(time, delta) {
    this.spawnTimer += delta;
    if (this.spawnTimer >= this.spawnInterval && this.enemies.length < this.maxEnemies) {
      this.spawnTimer = 0;
      this.spawnEnemy();
    }
    for (let i = this.enemies.length - 1; i >= 0; i--) {
      const enemy = this.enemies[i];
      enemy.update(delta);
      if (enemy.y > this.scene.cameras.main.height + 50) {
        this.removeEnemy(enemy);
      }
    }
  }
  spawnEnemy() {
    const x = Phaser2.Math.Between(20, this.scene.cameras.main.width - 20);
    const y = -20;
    const type = Math.random() > 0.5 ? "ship" : "asteroid";
    const enemy = new Enemy({
      scene: this.scene,
      x,
      y,
      type
    });
    this.enemies.push(enemy);
  }
  getEnemies() {
    return this.enemies;
  }
  removeEnemy(enemy) {
    const index = this.enemies.indexOf(enemy);
    if (index !== -1) {
      this.enemies.splice(index, 1);
    }
    enemy.destroy();
  }
};

// ../../../../../../tmp/tmp4pmz9202/gameplay_system/systems/gameplay_system/game_scene.ts
var GameScene = class extends Phaser3.Scene {
  spaceship;
  enemyAI;
  cursors;
  wasd;
  spaceKey;
  bullets = [];
  score = 0;
  scoreText;
  livesText;
  shieldText;
  gameOver = false;
  constructor() {
    super("GameScene");
  }
  create() {
    this.spaceship = new Spaceship({
      scene: this,
      x: this.cameras.main.width / 2,
      y: this.cameras.main.height - 50
    });
    this.enemyAI = new EnemyAI(this);
    this.cursors = this.input.keyboard.createCursorKeys();
    this.wasd = {
      W: this.input.keyboard.addKey(Phaser3.Input.Keyboard.KeyCodes.W),
      A: this.input.keyboard.addKey(Phaser3.Input.Keyboard.KeyCodes.A),
      S: this.input.keyboard.addKey(Phaser3.Input.Keyboard.KeyCodes.S),
      D: this.input.keyboard.addKey(Phaser3.Input.Keyboard.KeyCodes.D)
    };
    this.spaceKey = this.input.keyboard.addKey(Phaser3.Input.Keyboard.KeyCodes.SPACE);
    this.scoreText = this.add.text(10, 10, "Score: 0", { fontSize: "20px", color: "#ffffff" });
    this.livesText = this.add.text(10, 40, "Lives: 3", { fontSize: "20px", color: "#ffffff" });
    this.shieldText = this.add.text(10, 70, "Shield: OFF", { fontSize: "20px", color: "#ffffff" });
    this.physics.add.overlap(this.bullets, this.enemyAI.getEnemies(), this.handleBulletEnemyCollision, void 0, this);
    this.physics.add.overlap(this.spaceship, this.enemyAI.getEnemies(), this.handleShipEnemyCollision, void 0, this);
  }
  update(time, delta) {
    if (this.gameOver) return;
    let moveX = 0;
    let moveY = 0;
    if (this.cursors.left.isDown || this.wasd.A.isDown) moveX = -1;
    if (this.cursors.right.isDown || this.wasd.D.isDown) moveX = 1;
    if (this.cursors.up.isDown || this.wasd.W.isDown) moveY = -1;
    if (this.cursors.down.isDown || this.wasd.S.isDown) moveY = 1;
    if (moveX !== 0 && moveY !== 0) {
      const factor = 1 / Math.sqrt(2);
      moveX *= factor;
      moveY *= factor;
    }
    this.spaceship.move({ x: moveX, y: moveY }, delta / 1e3);
    if (this.spaceKey.isDown) {
      const bullet = this.spaceship.fire(time);
      if (bullet) {
        this.bullets.push(bullet);
      }
    }
    this.enemyAI.update(time, delta);
    for (let i = this.bullets.length - 1; i >= 0; i--) {
      const bullet = this.bullets[i];
      if (bullet.y < -20) {
        bullet.destroy();
        this.bullets.splice(i, 1);
      }
    }
    this.scoreText.setText(`Score: ${this.score}`);
    this.livesText.setText(`Lives: ${this.spaceship.lives}`);
    this.shieldText.setText(`Shield: ${this.spaceship.shield ? "ON" : "OFF"}`);
  }
  handleBulletEnemyCollision(bullet, enemy) {
    bullet.destroy();
    const bulletIndex = this.bullets.indexOf(bullet);
    if (bulletIndex !== -1) this.bullets.splice(bulletIndex, 1);
    if (enemy.takeDamage(1)) {
      this.score += enemy.scoreValue;
      this.enemyAI.removeEnemy(enemy);
    }
  }
  handleShipEnemyCollision(ship, enemy) {
    const dead = ship.takeDamage();
    this.enemyAI.removeEnemy(enemy);
    if (dead) {
      this.gameOver = true;
      this.scene.restart();
    }
  }
};

// ../../../../../../tmp/tmp4pmz9202/gameplay_system/systems/gameplay_system/index.ts
var config = {
  type: Phaser4.AUTO,
  width: 800,
  height: 600,
  scene: (function(scenes){return scenes.map(function(S){if (!S || typeof S !== 'function') return S;if (!S.prototype || typeof S.prototype.create !== 'function' && typeof S.prototype.preload !== 'function') return S;var key=(S.prototype.key)||(S.prototype.constructor&&S.prototype.constructor.key)||S.name||'Scene';var lit={key:key};['init','preload','create','update','render'].forEach(function(n){if(S.prototype&&typeof S.prototype[n]==='function')lit[n]=function(){return S.prototype[n].apply(this,arguments);};});lit._cls=S;return lit;});})([GameScene]),
  scale: {
    mode: Phaser4.Scale.FIT,
    autoCenter: Phaser4.Scale.CENTER_BOTH
  },
  physics: {
    default: "arcade",
    arcade: {
      gravity: { x: 0, y: 0 },
      debug: false
    }
  }
};
window.game = new Phaser4.Game(config);
(() => {
  if (!window.game && window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES.length) {
    window.game = window.Phaser.GAMES[window.Phaser.GAMES.length - 1];
  }
  window.focusGame = window.game || window.focusGame;
})();
