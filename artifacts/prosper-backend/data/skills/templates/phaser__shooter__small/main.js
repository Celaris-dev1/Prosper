var __defProp = Object.defineProperty;
var __defNormalProp = (obj, key, value) => key in obj ? __defProp(obj, key, { enumerable: true, configurable: true, writable: true, value }) : obj[key] = value;
var __publicField = (obj, key, value) => __defNormalProp(obj, typeof key !== "symbol" ? key + "" : key, value);

// conductor/skill_seeds/phaser__shooter__small/units/integration_pass/integration_pass/main.ts
import Phaser9 from "phaser";

// conductor/skill_seeds/phaser__shooter__small/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
import Phaser5 from "phaser";

// conductor/skill_seeds/phaser__shooter__small/units/integration_pass/integration_pass/glue.ts
import Phaser4 from "phaser";

// conductor/skill_seeds/phaser__shooter__small/units/combat_system/CombatSystem.ts
import Phaser from "phaser";
var CombatSystem = class {
  constructor(scene, options = {}) {
    __publicField(this, "scene");
    __publicField(this, "playerProjectiles");
    __publicField(this, "enemyProjectiles");
    __publicField(this, "options");
    __publicField(this, "player");
    __publicField(this, "enemies");
    __publicField(this, "health");
    __publicField(this, "shield");
    __publicField(this, "lastPlayerShot", -Infinity);
    __publicField(this, "lastEnemyShot", -Infinity);
    __publicField(this, "wiredTargets", /* @__PURE__ */ new WeakSet());
    this.scene = scene;
    this.player = options.player ?? null;
    this.enemies = options.enemies ?? null;
    this.options = {
      playerDamage: options.playerDamage ?? 1,
      enemyDamage: options.enemyDamage ?? 1,
      playerFireInterval: options.playerFireInterval ?? 180,
      enemyFireInterval: options.enemyFireInterval ?? 700,
      projectileSpeed: options.projectileSpeed ?? 560,
      maxHealth: options.maxHealth ?? 3,
      maxShield: options.maxShield ?? 100
    };
    this.health = this.options.maxHealth;
    this.shield = this.options.maxShield;
    this.playerProjectiles = scene.physics.add.group({
      allowGravity: false,
      runChildUpdate: false
    });
    this.enemyProjectiles = scene.physics.add.group({
      allowGravity: false,
      runChildUpdate: false
    });
    if (this.enemies) this.connectEnemies(this.enemies);
  }
  setPlayer(player) {
    this.player = player;
  }
  setEnemies(enemies) {
    this.enemies = enemies;
    this.connectEnemies(enemies);
  }
  connectEnemies(enemies) {
    if (!enemies || typeof enemies !== "object" && typeof enemies !== "function") return;
    if (this.wiredTargets.has(enemies)) return;
    this.wiredTargets.add(enemies);
    this.scene.physics.add.overlap(
      this.playerProjectiles,
      enemies,
      (projectile, enemy) => this.hitEnemy(projectile, enemy)
    );
    if (this.player) {
      this.scene.physics.add.overlap(
        this.enemyProjectiles,
        this.player,
        (projectile) => this.hitPlayer(projectile)
      );
    }
  }
  firePlayer(source = this.player, targetX, targetY) {
    const now = this.scene.time.now;
    if (!source || now - this.lastPlayerShot < this.options.playerFireInterval) return null;
    this.lastPlayerShot = now;
    const x = Number(source.x);
    const y = Number(source.y) - Math.max(12, Number(source.displayHeight || 32) * 0.45);
    const projectile = this.spawnProjectile(this.playerProjectiles, x, y, "laser_player", 0, -this.options.projectileSpeed);
    projectile.setData("damage", this.options.playerDamage);
    if (targetX !== void 0 && targetY !== void 0) {
      const angle = Phaser.Math.Angle.Between(x, y, targetX, targetY);
      projectile.setVelocity(Math.cos(angle) * this.options.projectileSpeed, Math.sin(angle) * this.options.projectileSpeed);
    }
    return projectile;
  }
  fireEnemy(xOrEnemy, yOrTarget, target) {
    const now = this.scene.time.now;
    if (now - this.lastEnemyShot < this.options.enemyFireInterval) return null;
    this.lastEnemyShot = now;
    let x;
    let y;
    let aimAt = target;
    if (typeof xOrEnemy === "number") {
      x = xOrEnemy;
      y = Number(yOrTarget);
    } else {
      x = Number(xOrEnemy?.x);
      y = Number(xOrEnemy?.y);
      aimAt = yOrTarget ?? target ?? this.player;
    }
    if (!Number.isFinite(x) || !Number.isFinite(y)) return null;
    let velocityX = 0;
    let velocityY = this.options.projectileSpeed * 0.62;
    if (aimAt && Number.isFinite(aimAt.x) && Number.isFinite(aimAt.y)) {
      const angle = Phaser.Math.Angle.Between(x, y, aimAt.x, aimAt.y);
      velocityX = Math.cos(angle) * this.options.projectileSpeed * 0.62;
      velocityY = Math.sin(angle) * this.options.projectileSpeed * 0.62;
    }
    const projectile = this.spawnProjectile(this.enemyProjectiles, x, y, "laser_enemy", velocityX, velocityY);
    projectile.setData("damage", this.options.enemyDamage);
    return projectile;
  }
  update(_time, _delta) {
    this.removeOutOfBounds(this.playerProjectiles);
    this.removeOutOfBounds(this.enemyProjectiles);
  }
  takeDamage(amount = 1) {
    const damage = Math.max(0, Number.isFinite(amount) ? amount : 0);
    const absorbed = Math.min(this.shield, damage);
    this.shield -= absorbed;
    const remainder = damage - absorbed;
    this.health = Math.max(0, this.health - remainder);
    return this.health <= 0;
  }
  restoreShield(amount) {
    if (Number.isFinite(amount)) this.shield = Phaser.Math.Clamp(this.shield + Math.max(0, amount), 0, this.options.maxShield);
  }
  restoreHealth(amount = 1) {
    if (Number.isFinite(amount)) this.health = Phaser.Math.Clamp(this.health + Math.max(0, amount), 0, this.options.maxHealth);
  }
  spawnProjectile(group, x, y, texture, vx, vy) {
    const projectile = this.scene.physics.add.image(x, y, texture);
    group.add(projectile);
    projectile.setActive(true).setVisible(true);
    projectile.setDepth(5);
    const body = projectile.body;
    body.allowGravity = false;
    body.setAllowRotation(false);
    body.setSize(Math.max(4, projectile.width * 0.55), Math.max(8, projectile.height * 0.8), true);
    projectile.setVelocity(vx, vy);
    projectile.setCollideWorldBounds(false);
    projectile.once(Phaser.GameObjects.Events.DESTROY, () => void 0);
    return projectile;
  }
  hitEnemy(projectile, enemy) {
    if (!projectile?.active || !enemy?.active) return;
    projectile.destroy();
    const damage = Number(projectile.getData("damage")) || this.options.playerDamage;
    if (typeof enemy.takeDamage === "function") {
      enemy.takeDamage(damage);
      return;
    }
    const remaining = Math.max(0, (Number(enemy.getData?.("health")) || Number(enemy.health) || 1) - damage);
    if (typeof enemy.setData === "function") enemy.setData("health", remaining);
    enemy.health = remaining;
    if (remaining <= 0) {
      enemy.destroy();
      this.scene.events.emit("combat:enemy-destroyed", enemy);
    }
  }
  hitPlayer(projectile) {
    if (!projectile?.active) return;
    projectile.destroy();
    const isDead = this.takeDamage(Number(projectile.getData("damage")) || this.options.enemyDamage);
    this.scene.events.emit("combat:player-hit", { health: this.health, shield: this.shield, isDead });
  }
  removeOutOfBounds(group) {
    const { width, height } = this.scene.scale;
    group.children.iterate((child) => {
      if (child && (child.x < -64 || child.x > width + 64 || child.y < -64 || child.y > height + 64)) {
        child.destroy();
      }
      return true;
    });
  }
};

// conductor/skill_seeds/phaser__shooter__small/units/enemy_ai/EnemyAI.ts
import Phaser2 from "phaser";
var ENEMY_STATS = {
  fighter: { health: 2, speed: 52, aggroRadius: 250, fireScale: 1 },
  scout: { health: 1, speed: 92, aggroRadius: 320, fireScale: 0.78 },
  heavy: { health: 5, speed: 34, aggroRadius: 210, fireScale: 1.35 },
  ufo: { health: 12, speed: 68, aggroRadius: 420, fireScale: 0.68 }
};
var TEXTURE_BY_KIND = {
  fighter: "enemy_fighter",
  scout: "enemy_scout",
  heavy: "enemy_heavy",
  ufo: "enemy_ufo"
};
var EnemyAI = class {
  constructor(scene, options) {
    __publicField(this, "scene");
    __publicField(this, "options");
    __publicField(this, "pool");
    __publicField(this, "states", /* @__PURE__ */ new Map());
    __publicField(this, "target", null);
    __publicField(this, "difficulty", 1);
    __publicField(this, "elapsed", 0);
    __publicField(this, "disposed", false);
    if (!Number.isFinite(options.width) || options.width <= 0 || !Number.isFinite(options.height) || options.height <= 0) {
      throw new RangeError("EnemyAI requires positive finite world dimensions.");
    }
    this.scene = scene;
    this.options = {
      ...options,
      width: options.width,
      height: options.height,
      maxEnemies: Math.max(1, Math.floor(options.maxEnemies ?? 48)),
      baseFireIntervalMs: Math.max(250, options.baseFireIntervalMs ?? 1500)
    };
    this.pool = scene.physics.add.group({
      classType: Phaser2.Physics.Arcade.Image,
      maxSize: this.options.maxEnemies,
      runChildUpdate: false
    });
  }
  setTarget(target) {
    this.target = target;
  }
  setDifficulty(level) {
    this.difficulty = Phaser2.Math.Clamp(Number.isFinite(level) ? level : 1, 0.5, 5);
  }
  spawn(spawn) {
    if (this.disposed || !Number.isFinite(spawn.x) || !Number.isFinite(spawn.y)) return null;
    const kind = spawn.kind ?? "fighter";
    const texture = TEXTURE_BY_KIND[kind];
    if (!this.scene.textures.exists(texture)) {
      throw new Error(`Enemy texture "${texture}" is not loaded.`);
    }
    const enemy = this.pool.get(spawn.x, spawn.y, texture);
    if (!enemy) return null;
    const stats = ENEMY_STATS[kind];
    const health = Math.max(1, Math.floor(spawn.health ?? stats.health));
    enemy.setActive(true).setVisible(true).setPosition(spawn.x, spawn.y);
    enemy.setDepth(10);
    enemy.setData("kind", kind);
    enemy.setData("health", health);
    enemy.setVelocity(0, 0);
    enemy.setCollideWorldBounds(false);
    enemy.body.enable = true;
    this.states.set(enemy, {
      kind,
      health,
      maxHealth: health,
      patrolOriginX: spawn.x,
      patrolOriginY: spawn.y,
      phase: Math.random() * Math.PI * 2,
      nextShotAt: this.elapsed + Phaser2.Math.Between(400, this.options.baseFireIntervalMs),
      aggro: false
    });
    return enemy;
  }
  spawnWave(rows, columns, startX, startY, spacingX = 92, spacingY = 78) {
    const spawned = [];
    const rowCount = Phaser2.Math.Clamp(Math.floor(rows), 1, 8);
    const columnCount = Phaser2.Math.Clamp(Math.floor(columns), 1, this.options.maxEnemies);
    const kinds = ["fighter", "scout", "fighter", "heavy"];
    for (let row = 0; row < rowCount; row += 1) {
      for (let column = 0; column < columnCount; column += 1) {
        const kind = kinds[(row + column) % kinds.length];
        const enemy = this.spawn({
          x: startX + (column - (columnCount - 1) / 2) * spacingX,
          y: startY + row * spacingY,
          kind
        });
        if (enemy) spawned.push(enemy);
      }
    }
    return spawned;
  }
  update(time, delta) {
    if (this.disposed) return;
    this.elapsed = Math.max(this.elapsed, Number.isFinite(time) ? time : this.elapsed);
    const dt = Phaser2.Math.Clamp(Number.isFinite(delta) ? delta / 1e3 : 0, 0, 0.05);
    const targetPoint = this.getTargetPoint();
    for (const [enemy, state] of this.states) {
      if (!enemy.active || !enemy.body) {
        this.states.delete(enemy);
        continue;
      }
      const stats = ENEMY_STATS[state.kind];
      const dx = targetPoint ? targetPoint.x - enemy.x : 0;
      const dy = targetPoint ? targetPoint.y - enemy.y : 0;
      const distance = targetPoint ? Math.hypot(dx, dy) : Infinity;
      state.aggro = distance <= stats.aggroRadius * Math.sqrt(this.difficulty);
      state.phase += dt * (state.aggro ? 1.8 : 1.1);
      const patrolX = state.patrolOriginX + Math.sin(state.phase) * (state.kind === "scout" ? 78 : 48);
      const patrolY = state.patrolOriginY + Math.sin(state.phase * 0.63) * 16;
      let destinationX = patrolX;
      let destinationY = patrolY;
      if (state.aggro && targetPoint) {
        destinationX = Phaser2.Math.Clamp(targetPoint.x + Math.sin(state.phase * 1.7) * 86, 28, this.options.width - 28);
        destinationY = Math.min(state.patrolOriginY + 42, targetPoint.y - 150);
      }
      const maxSpeed = stats.speed * this.difficulty;
      const desiredVelocity = new Phaser2.Math.Vector2(destinationX - enemy.x, destinationY - enemy.y);
      if (desiredVelocity.length() > 1) desiredVelocity.setLength(maxSpeed);
      else desiredVelocity.set(0, 0);
      const body = enemy.body;
      body.velocity.x = Phaser2.Math.Linear(body.velocity.x, desiredVelocity.x, Math.min(1, dt * 3.5));
      body.velocity.y = Phaser2.Math.Linear(body.velocity.y, desiredVelocity.y, Math.min(1, dt * 3.5));
      if (state.aggro && targetPoint && this.elapsed >= state.nextShotAt) {
        this.options.onShoot?.(enemy, this.target);
        const interval = this.options.baseFireIntervalMs * stats.fireScale / this.difficulty;
        state.nextShotAt = this.elapsed + Math.max(280, interval * Phaser2.Math.FloatBetween(0.82, 1.18));
      }
      if (enemy.y > this.options.height + 100 || enemy.x < -120 || enemy.x > this.options.width + 120) {
        this.release(enemy);
      }
    }
  }
  damage(enemy, amount = 1) {
    const state = this.states.get(enemy);
    if (!state || !enemy.active || !Number.isFinite(amount) || amount <= 0) return false;
    state.health = Math.max(0, state.health - Math.floor(amount));
    enemy.setData("health", state.health);
    if (state.health > 0) {
      enemy.setTint(16777215);
      this.scene.time.delayedCall(70, () => {
        if (enemy.active) enemy.clearTint();
      });
      return false;
    }
    this.options.onDestroyed?.(enemy);
    this.release(enemy);
    return true;
  }
  getEnemies() {
    return [...this.states.keys()].filter((enemy) => enemy.active);
  }
  destroy() {
    if (this.disposed) return;
    this.disposed = true;
    this.states.clear();
    this.pool.clear(true, true);
    this.pool.destroy(true);
  }
  getTargetPoint() {
    if (!this.target || !this.target.active) return null;
    const point = this.target;
    return Number.isFinite(point.x) && Number.isFinite(point.y) ? { x: point.x, y: point.y } : null;
  }
  release(enemy) {
    this.states.delete(enemy);
    enemy.setVelocity(0, 0);
    enemy.disableBody(true, true);
  }
};

// conductor/skill_seeds/phaser__shooter__small/units/player_controller/PlayerController.ts
import Phaser3 from "phaser";
var PlayerController = class {
  constructor(options) {
    __publicField(this, "sprite");
    __publicField(this, "thruster");
    __publicField(this, "cursors");
    __publicField(this, "keys");
    __publicField(this, "state", "idle");
    __publicField(this, "scene");
    __publicField(this, "speed");
    __publicField(this, "bounds");
    __publicField(this, "fireCooldownMs");
    __publicField(this, "onFire");
    __publicField(this, "fireElapsed", 0);
    __publicField(this, "damagedUntil", 0);
    __publicField(this, "destroyed", false);
    const keyboard = options.scene.input.keyboard;
    if (!keyboard) {
      throw new Error("PlayerController requires an active keyboard input plugin.");
    }
    if (!options.scene.textures.exists("player_ship")) {
      throw new Error("The player_ship texture must be loaded before creating PlayerController.");
    }
    this.scene = options.scene;
    this.speed = this.validPositive(options.speed ?? 320, "speed");
    this.fireCooldownMs = this.validPositive(options.fireCooldownMs ?? 180, "fireCooldownMs");
    this.onFire = options.onFire;
    this.bounds = options.bounds ?? new Phaser3.Geom.Rectangle(
      0,
      0,
      options.scene.scale.width,
      options.scene.scale.height
    );
    if (this.bounds.width <= 0 || this.bounds.height <= 0) {
      throw new RangeError("Player bounds must have positive width and height.");
    }
    this.sprite = options.scene.physics.add.image(options.x, options.y, "player_ship");
    this.sprite.setCollideWorldBounds(true);
    this.sprite.setDamping(true).setDrag(0.88).setMaxVelocity(this.speed);
    this.sprite.setDepth(10);
    this.sprite.setData("animationState", this.state);
    this.thruster = options.scene.add.image(options.x, options.y + 39, "thruster").setDepth(9).setOrigin(0.5, 0);
    this.thruster.setVisible(false);
    this.cursors = keyboard.createCursorKeys();
    this.keys = keyboard.addKeys("W,A,S,D");
    options.scene.cameras.main.startFollow(this.sprite, false, 0.12, 0.12);
    options.scene.events.once(Phaser3.Scenes.Events.SHUTDOWN, this.destroy, this);
    options.scene.events.once(Phaser3.Scenes.Events.DESTROY, this.destroy, this);
  }
  update(delta) {
    if (this.destroyed || !this.sprite.active) return;
    const elapsed = Phaser3.Math.Clamp(Number.isFinite(delta) ? delta : 0, 0, 100);
    this.fireElapsed += elapsed;
    if (this.state === "damaged" && this.scene.time.now >= this.damagedUntil) {
      this.setState("idle");
      this.sprite.clearTint();
    }
    if (this.state === "dead") {
      this.sprite.setVelocity(0, 0);
      return;
    }
    const left = this.cursors.left?.isDown || this.keys.A.isDown;
    const right = this.cursors.right?.isDown || this.keys.D.isDown;
    const up = this.cursors.up?.isDown || this.keys.W.isDown;
    const down = this.cursors.down?.isDown || this.keys.S.isDown;
    const direction = new Phaser3.Math.Vector2(
      Number(right) - Number(left),
      Number(down) - Number(up)
    );
    if (direction.lengthSq() > 0) {
      direction.normalize();
      this.sprite.setVelocity(direction.x * this.speed, direction.y * this.speed);
    } else {
      this.sprite.setVelocity(0, 0);
    }
    this.sprite.x = Phaser3.Math.Clamp(
      this.sprite.x,
      this.bounds.left + this.sprite.displayWidth / 2,
      this.bounds.right - this.sprite.displayWidth / 2
    );
    this.sprite.y = Phaser3.Math.Clamp(
      this.sprite.y,
      this.bounds.top + this.sprite.displayHeight / 2,
      this.bounds.bottom - this.sprite.displayHeight / 2
    );
    const firing = this.scene.input.keyboard?.addKey(Phaser3.Input.Keyboard.KeyCodes.SPACE).isDown;
    if (firing && this.fireElapsed >= this.fireCooldownMs) {
      this.fireElapsed = 0;
      this.onFire?.(this.sprite.x, this.sprite.y - this.sprite.displayHeight / 2);
      if (this.state !== "damaged") this.setState("firing");
    } else if (this.state !== "damaged") {
      this.setState(direction.lengthSq() > 0 ? "moving" : "idle");
    }
    this.thruster.setPosition(this.sprite.x, this.sprite.y + this.sprite.displayHeight * 0.34);
    this.thruster.setVisible(direction.lengthSq() > 0);
    this.thruster.setAlpha(direction.lengthSq() > 0 ? 0.75 + Math.random() * 0.25 : 0);
  }
  takeDamage(durationMs = 350) {
    if (this.destroyed || this.state === "dead") return;
    const duration = this.validPositive(durationMs, "durationMs");
    this.damagedUntil = this.scene.time.now + duration;
    this.setState("damaged");
    this.sprite.setTint(16742263);
  }
  kill() {
    if (this.destroyed) return;
    this.setState("dead");
    this.sprite.setVelocity(0, 0);
    this.thruster.setVisible(false);
    this.sprite.disableBody(true, false);
  }
  destroy() {
    if (this.destroyed) return;
    this.destroyed = true;
    this.sprite.destroy();
    this.thruster.destroy();
  }
  setState(next) {
    if (this.state === next) return;
    this.state = next;
    this.sprite.setData("animationState", next);
  }
  validPositive(value, name) {
    if (!Number.isFinite(value) || value <= 0) {
      throw new RangeError(`${name} must be a finite positive number.`);
    }
    return value;
  }
};

// conductor/skill_seeds/phaser__shooter__small/units/integration_pass/integration_pass/systems.ts
function createSystems(scene) {
  const sys = {};
  try {
    sys.combatSystem = new CombatSystem(scene);
  } catch (e) {
    console.error("[systems] CombatSystem failed", e);
  }
  return sys;
}
var SIBLING_SCENES = {};

// conductor/skill_seeds/phaser__shooter__small/units/integration_pass/integration_pass/glue.ts
var LIVES = 3;
var WAVES = 5;
var INVULNERABLE_MS = 1600;
var SHIP_SCALE = 0.6;
var ENEMY_SCALE = 0.55;
var runs = /* @__PURE__ */ new WeakMap();
var isShot = (o) => /^laser_/.test(o?.texture?.key || "");
function sorted(a, b, first) {
  return first(a) ? [a, b] : [b, a];
}
function readBest() {
  try {
    return Number(localStorage.getItem("star_lancer_best")) || 0;
  } catch {
    return 0;
  }
}
function saveBest(score) {
  try {
    if (score > readBest()) localStorage.setItem("star_lancer_best", String(score));
  } catch {
  }
}
function sfx(scene, key, volume = 0.35) {
  if (scene.cache.audio.exists(key)) scene.sound.play(key, { volume });
}
function boom(scene, x, y, scale = 0.9) {
  const fx = scene.add.image(x, y, "explosion").setDepth(20).setScale(scale * 0.4).setAngle(Phaser4.Math.Between(0, 359));
  scene.tweens.add({ targets: fx, scale, alpha: 0, duration: 380, ease: "Quad.out", onComplete: () => fx.destroy() });
}
async function setup(ctx) {
  const { scene, width, height } = ctx;
  scene.physics.world.setBounds(0, 0, width, height);
  scene.cameras.main.setBackgroundColor("#0b0820");
  const bg = scene.add.tileSprite(0, 0, width, height, "background").setOrigin(0).setDepth(-10);
  const stars = Array.from({ length: 26 }, () => scene.add.image(
    Phaser4.Math.Between(0, width),
    Phaser4.Math.Between(0, height),
    "star_particle"
  ).setDepth(-9).setScale(Phaser4.Math.FloatBetween(0.25, 0.7)).setAlpha(Phaser4.Math.FloatBetween(0.3, 0.9)));
  const combat = ctx.sys.combatSystem ?? new CombatSystem(scene);
  Object.assign(combat.options, { playerFireInterval: 170, enemyFireInterval: 240, projectileSpeed: 620 });
  const pc = new PlayerController({
    scene,
    x: width / 2,
    y: height - 60,
    speed: 360,
    // keep the ship in the lower band so it always has room to dodge
    bounds: new Phaser4.Geom.Rectangle(16, height * 0.45, width - 32, height * 0.55 - 8),
    fireCooldownMs: 170,
    onFire: () => {
      const run2 = runs.get(ctx);
      if (!run2 || run2.over) return;
      const shot = combat.firePlayer(run2.ship);
      if (!shot) return;
      if (scene.time.now < run2.doubleShotUntil) {
        shot.x -= 14;
        const twin = scene.physics.add.image(shot.x + 28, shot.y, "laser_player").setDepth(5);
        combat.playerProjectiles.add(twin);
        twin.body.allowGravity = false;
        twin.setVelocity(0, -620);
      }
      sfx(scene, "sfx_laser", 0.18);
    }
  });
  const ship = pc.sprite;
  ship.setScale(SHIP_SCALE);
  ship.body.setSize(ship.width * 0.7, ship.height * 0.6, true);
  pc.thruster.setScale(0.6);
  scene.cameras.main.stopFollow();
  scene.cameras.main.setScroll(0, 0);
  combat.setPlayer(ship);
  const enemies = new EnemyAI(scene, {
    width,
    height,
    maxEnemies: 40,
    baseFireIntervalMs: 1900,
    onShoot: (enemy) => {
      const run2 = runs.get(ctx);
      if (!run2 || run2.over || run2.betweenWaves) return;
      const shot = combat.fireEnemy(enemy.x, enemy.y + enemy.displayHeight / 2, ship);
      if (shot) {
        shot.setRotation(Math.atan2(shot.body.velocity.y, shot.body.velocity.x) - Math.PI / 2);
        sfx(scene, "sfx_enemy_laser", 0.1);
      }
    },
    onDestroyed: (enemy) => {
      const kind = String(enemy.getData("kind"));
      const pts = kind === "ufo" ? 2e3 : kind === "heavy" ? 300 : kind === "scout" ? 150 : 100;
      addScore(ctx, pts);
      boom(scene, enemy.x, enemy.y, kind === "ufo" ? 1.6 : 0.9);
      sfx(scene, "sfx_explode", 0.3);
      if (kind === "ufo" || Math.random() < 0.14) dropPowerup(ctx, enemy.x, enemy.y);
    }
  });
  enemies.setTarget(ship);
  const meteors = scene.physics.add.group({ allowGravity: false });
  const drops = scene.physics.add.group({ allowGravity: false });
  const shield = scene.add.image(ship.x, ship.y, "player_shield").setDepth(11).setScale(0.62).setVisible(false);
  const style = { fontFamily: "Arial Black, Arial, sans-serif", fontSize: "22px", color: "#ffffff", stroke: "#0b0820", strokeThickness: 5 };
  const scoreText = scene.add.text(16, 12, "", style).setDepth(30);
  const waveText = scene.add.text(width - 16, 12, "", style).setOrigin(1, 0).setDepth(30);
  const lifeIcons = Array.from({ length: LIVES }, (_, i) => scene.add.image(20 + i * 40, height - 22, "hud_life").setDepth(30).setScale(0.9));
  scene.add.text(width - 16, 40, "BEST " + readBest(), { ...style, fontSize: "14px", strokeThickness: 3 }).setOrigin(1, 0).setDepth(30);
  const run = {
    pc,
    ship,
    enemies,
    combat,
    meteors,
    drops,
    bg,
    stars,
    shield,
    lifeIcons,
    scoreText,
    waveText,
    lives: LIVES,
    wave: 0,
    shielded: false,
    doubleShotUntil: 0,
    invulnerableUntil: 0,
    nextMeteorAt: scene.time.now + 2500,
    betweenWaves: true,
    over: false
  };
  runs.set(ctx, run);
  ctx.state.score = 0;
  refreshHud(ctx);
  nextWave(ctx);
  scene.events.once("shutdown", () => {
    runs.delete(ctx);
  });
}
function addScore(ctx, pts) {
  ctx.state.score = (ctx.state.score || 0) + pts;
  refreshHud(ctx);
}
function refreshHud(ctx) {
  const run = runs.get(ctx);
  if (!run) return;
  run.scoreText.setText("SCORE " + (ctx.state.score || 0));
  run.waveText.setText("WAVE " + Math.max(1, run.wave) + "/" + WAVES);
  run.lifeIcons.forEach((icon, i) => icon.setAlpha(i < run.lives ? 1 : 0.2));
}
function banner(scene, text, color = "#ffe47a") {
  const { width, height } = scene.scale;
  const t = scene.add.text(width / 2, height * 0.38, text, {
    fontFamily: "Arial Black, Arial, sans-serif",
    fontSize: "44px",
    color,
    stroke: "#0b0820",
    strokeThickness: 8
  }).setOrigin(0.5).setDepth(40).setAlpha(0);
  scene.tweens.add({ targets: t, alpha: 1, yoyo: true, hold: 900, duration: 250, onComplete: () => t.destroy() });
}
function nextWave(ctx) {
  const run = runs.get(ctx);
  if (!run || run.over) return;
  const { scene, width } = ctx;
  run.wave += 1;
  run.betweenWaves = true;
  refreshHud(ctx);
  banner(scene, run.wave === WAVES ? "FINAL WAVE" : "WAVE " + run.wave);
  scene.time.delayedCall(1500, () => {
    if (!runs.has(ctx) || run.over) return;
    const rows = Math.min(2 + Math.floor(run.wave / 2), 4);
    const cols = Math.min(4 + run.wave, 8);
    run.enemies.setDifficulty(0.7 + run.wave * 0.12);
    const spawned = run.enemies.spawnWave(rows, cols, width / 2, 70, 84, 58);
    if (run.wave === WAVES) {
      const boss = run.enemies.spawn({ x: width / 2, y: 60, kind: "ufo", health: 30 });
      if (boss) spawned.push(boss);
    }
    spawned.forEach((e, i) => {
      const s = e.getData("kind") === "ufo" ? 0.9 : ENEMY_SCALE;
      e.setScale(s * 0.2).setAlpha(0);
      e.body.setSize(e.width * 0.8, e.height * 0.7, true);
      scene.tweens.add({ targets: e, scale: s, alpha: 1, duration: 500, delay: i * 30, ease: "Back.out" });
    });
    scene.time.delayedCall(1100, () => {
      run.betweenWaves = false;
    });
  });
}
function spawnMeteor(ctx, size, x, y) {
  const run = runs.get(ctx);
  if (!run) return;
  const { width } = ctx;
  const m = run.meteors.create(x ?? Phaser4.Math.Between(40, width - 40), y ?? -40, "meteor_" + size);
  m.setDepth(4).setData("size", size).setData("hp", size === "big" ? 3 : 1);
  m.setVelocity(Phaser4.Math.Between(-60, 60), Phaser4.Math.Between(90, 150));
  m.setAngularVelocity(Phaser4.Math.Between(-90, 90));
  m.body.setCircle(m.width * 0.4, m.width * 0.1, m.height / 2 - m.width * 0.4);
}
function dropPowerup(ctx, x, y) {
  const run = runs.get(ctx);
  if (!run) return;
  const key = Phaser4.Utils.Array.GetRandom(["powerup_bolt", "powerup_shield", "powerup_star"]);
  const p = run.drops.create(x, y, key);
  p.setDepth(6).setVelocity(0, 110);
  ctx.scene.tweens.add({ targets: p, angle: 360, duration: 2400, repeat: -1 });
}
function hurt(ctx) {
  const run = runs.get(ctx);
  if (!run || run.over || ctx.scene.time.now < run.invulnerableUntil) return;
  const { scene } = ctx;
  if (run.shielded) {
    run.shielded = false;
    run.shield.setVisible(false);
    run.invulnerableUntil = scene.time.now + 600;
    sfx(scene, "sfx_hurt", 0.35);
    return;
  }
  run.lives -= 1;
  refreshHud(ctx);
  run.pc.takeDamage(INVULNERABLE_MS);
  run.invulnerableUntil = scene.time.now + INVULNERABLE_MS;
  scene.cameras.main.shake(180, 8e-3);
  sfx(scene, "sfx_hurt", 0.45);
  boom(scene, run.ship.x, run.ship.y, 0.7);
  if (run.lives <= 0) {
    run.over = true;
    run.pc.kill();
    run.ship.setVisible(false);
    boom(scene, run.ship.x, run.ship.y, 1.8);
    sfx(scene, "sfx_lose", 0.5);
    saveBest(ctx.state.score || 0);
    scene.time.delayedCall(1300, () => ctx.gameOver({ won: false }));
    return;
  }
  scene.tweens.add({ targets: run.ship, alpha: 0.25, yoyo: true, repeat: 6, duration: 110, onComplete: () => run.ship.setAlpha(1) });
}
function tick(ctx, time, delta) {
  const run = runs.get(ctx);
  if (!run) return;
  const { scene, width, height } = ctx;
  run.bg.tilePositionY -= delta * 0.04;
  for (const s of run.stars) {
    s.y += delta * 0.06 * s.scale;
    if (s.y > height + 4) {
      s.y = -4;
      s.x = Phaser4.Math.Between(0, width);
    }
  }
  if (run.over) return;
  run.pc.update(delta);
  run.enemies.update(time, delta);
  run.combat.update(time, delta);
  run.shield.setPosition(run.ship.x, run.ship.y);
  const live = run.enemies.getEnemies();
  scene.physics.overlap(run.combat.playerProjectiles, live, (a, b) => {
    const [shot, enemy] = sorted(a, b, isShot);
    if (!shot.active || !enemy.active) return;
    shot.destroy();
    const hit = scene.add.image(shot.x, shot.y, "laser_hit").setDepth(21).setScale(0.6);
    scene.tweens.add({ targets: hit, alpha: 0, duration: 120, onComplete: () => hit.destroy() });
    run.enemies.damage(enemy, 1);
  });
  scene.physics.overlap(run.combat.playerProjectiles, run.meteors, (a, b) => {
    const [shot, m] = sorted(a, b, isShot);
    if (!shot.active || !m.active) return;
    shot.destroy();
    const hp = Number(m.getData("hp")) - 1;
    m.setData("hp", hp);
    if (hp > 0) {
      m.setTint(16756912);
      scene.time.delayedCall(60, () => m.active && m.clearTint());
      return;
    }
    boom(scene, m.x, m.y, m.getData("size") === "big" ? 1.2 : 0.6);
    sfx(scene, "sfx_explode", 0.2);
    addScore(ctx, m.getData("size") === "big" ? 80 : 40);
    if (m.getData("size") === "big") {
      spawnMeteor(ctx, "med", m.x - 14, m.y);
      spawnMeteor(ctx, "med", m.x + 14, m.y);
    }
    m.destroy();
  });
  scene.physics.overlap(run.ship, run.combat.enemyProjectiles, (a, b) => {
    const shot = a === run.ship ? b : a;
    if (!shot.active) return;
    shot.destroy();
    hurt(ctx);
  });
  scene.physics.overlap(run.ship, live, (a, b) => {
    const enemy = a === run.ship ? b : a;
    if (!enemy.active || scene.time.now < run.invulnerableUntil) return;
    run.enemies.damage(enemy, 99);
    hurt(ctx);
  });
  scene.physics.overlap(run.ship, run.meteors, (a, b) => {
    const m = a === run.ship ? b : a;
    if (!m.active || scene.time.now < run.invulnerableUntil) return;
    boom(scene, m.x, m.y, 0.8);
    m.destroy();
    hurt(ctx);
  });
  scene.physics.overlap(run.ship, run.drops, (a, b) => {
    const p = a === run.ship ? b : a;
    if (!p.active) return;
    const key = p.texture.key;
    p.destroy();
    sfx(scene, "sfx_powerup", 0.4);
    if (key === "powerup_shield") {
      run.shielded = true;
      run.shield.setVisible(true);
      banner(scene, "SHIELD", "#7dffb0");
    } else if (key === "powerup_bolt") {
      run.doubleShotUntil = scene.time.now + 9e3;
      banner(scene, "DOUBLE SHOT", "#7fd8ff");
    } else addScore(ctx, 250);
  });
  if (time >= run.nextMeteorAt) {
    spawnMeteor(ctx, Math.random() < 0.45 ? "big" : Math.random() < 0.5 ? "med" : "small");
    run.nextMeteorAt = time + Phaser4.Math.Between(2600, 4200) - run.wave * 200;
  }
  for (const g of [run.meteors, run.drops]) {
    for (const o of g.getChildren()) if (o.active && o.y > height + 80) o.destroy();
  }
  if (!run.betweenWaves && live.length === 0) {
    addScore(ctx, 500 * run.wave);
    if (run.wave >= WAVES) {
      run.over = true;
      saveBest(ctx.state.score || 0);
      banner(scene, "SECTOR CLEAR!", "#7dffb0");
      scene.time.delayedCall(1600, () => ctx.gameOver({ won: true, message: "Sector Clear!" }));
    } else {
      nextWave(ctx);
    }
  }
}
function applyKnobs(c) {
  const n = (v, lo, hi, d) => typeof v === "number" && isFinite(v) ? Math.min(hi, Math.max(lo, v)) : d;
  LIVES = Math.round(n(c.lives, 1, 9, LIVES));
  WAVES = Math.round(n(c.waves, 1, 5, WAVES));
}

// conductor/skill_seeds/phaser__shooter__small/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
var PreloaderScene = class extends Phaser5.Scene {
  constructor() {
    super("preloader");
  }
  preload() {
    this.load.json("config", "asset_manifest/config.json");
    const { width, height } = this.scale;
    const bar = this.add.rectangle(width / 2 - 150, height / 2, 4, 16, 8190976).setOrigin(0, 0.5);
    this.add.rectangle(width / 2, height / 2, 304, 20).setStrokeStyle(2, 16777215);
    this.load.on("progress", (p) => {
      bar.width = 4 + 296 * p;
    });
    this.load.on("loaderror", (f) => console.warn("[preloader] missing asset", f && f.key));
    this.load.image("player_ship", "asset_manifest/assets/downloaded/player_ship/playerShip1_blue.png");
    this.load.image("player_ship_damaged", "asset_manifest/assets/downloaded/player_ship_damaged/playerShip1_damage2.png");
    this.load.image("player_shield", "asset_manifest/assets/downloaded/player_shield/shield1.png");
    this.load.image("thruster", "asset_manifest/assets/downloaded/thruster/fire08.png");
    this.load.image("meteor_big", "asset_manifest/assets/downloaded/meteor_big/meteorBrown_big1.png");
    this.load.image("meteor_med", "asset_manifest/assets/downloaded/meteor_med/meteorBrown_med1.png");
    this.load.image("meteor_small", "asset_manifest/assets/downloaded/meteor_small/meteorBrown_small1.png");
    this.load.image("laser_player", "asset_manifest/assets/downloaded/laser_player/laserBlue01.png");
    this.load.image("laser_enemy", "asset_manifest/assets/downloaded/laser_enemy/laserRed01.png");
    this.load.image("laser_hit", "asset_manifest/assets/downloaded/laser_hit/laserBlue08.png");
    this.load.image("powerup_bolt", "asset_manifest/assets/downloaded/powerup_bolt/powerupBlue_bolt.png");
    this.load.image("powerup_shield", "asset_manifest/assets/downloaded/powerup_shield/powerupGreen_shield.png");
    this.load.image("powerup_star", "asset_manifest/assets/downloaded/powerup_star/star_gold.png");
    this.load.image("explosion", "asset_manifest/assets/downloaded/explosion/fire17.png");
    this.load.image("enemy_fighter", "asset_manifest/assets/downloaded/enemy_fighter/enemyBlack1.png");
    this.load.image("enemy_scout", "asset_manifest/assets/downloaded/enemy_scout/enemyRed2.png");
    this.load.image("enemy_heavy", "asset_manifest/assets/downloaded/enemy_heavy/enemyGreen4.png");
    this.load.image("enemy_ufo", "asset_manifest/assets/downloaded/enemy_ufo/ufoRed.png");
    this.load.image("background", "asset_manifest/assets/downloaded/background/darkPurple.png");
    this.load.image("background_alt", "asset_manifest/assets/downloaded/background_alt/blue.png");
    this.load.image("star_particle", "asset_manifest/assets/downloaded/star_particle/star1.png");
    this.load.image("hud_life", "asset_manifest/assets/downloaded/hud_life/playerLife1_blue.png");
    this.load.audio("sfx_laser", "asset_manifest/assets/downloaded/sfx_laser/sfx_laser1.ogg");
    this.load.audio("sfx_enemy_laser", "asset_manifest/assets/downloaded/sfx_enemy_laser/sfx_laser2.ogg");
    this.load.audio("sfx_explode", "asset_manifest/assets/downloaded/sfx_explode/sfx_zap.ogg");
    this.load.audio("sfx_powerup", "asset_manifest/assets/downloaded/sfx_powerup/sfx_shieldUp.ogg");
    this.load.audio("sfx_hurt", "asset_manifest/assets/downloaded/sfx_hurt/sfx_shieldDown.ogg");
    this.load.audio("sfx_lose", "asset_manifest/assets/downloaded/sfx_lose/sfx_lose.ogg");
    this.load.audio("sfx_select", "asset_manifest/assets/downloaded/sfx_select/sfx_twoTone.ogg");
  }
  create() {
    applyKnobs(this.cache.json.get("config") || {});
    this.scene.start("main_menu");
  }
  update() {
  }
};

// conductor/skill_seeds/phaser__shooter__small/units/integration_pass/integration_pass/scenes/MainMenuScene.ts
import Phaser6 from "phaser";
var MainMenuScene = class extends Phaser6.Scene {
  constructor() {
    super("main_menu");
  }
  preload() {
  }
  create() {
    const { width, height } = this.scale;
    this.cameras.main.setBackgroundColor("#0b0820");
    const bg = this.add.tileSprite(0, 0, width, height, "background").setOrigin(0, 0);
    this.tweens.add({ targets: bg, tilePositionY: -512, duration: 14e3, repeat: -1 });
    const ship = this.add.image(width / 2, height * 0.66, "player_ship").setScale(0.8);
    const flame = this.add.image(width / 2, ship.y + 34, "thruster").setOrigin(0.5, 0).setScale(0.7);
    this.tweens.add({ targets: [ship, flame], y: "-=10", duration: 900, yoyo: true, repeat: -1, ease: "Sine.inOut" });
    this.tweens.add({ targets: flame, alpha: 0.5, duration: 90, yoyo: true, repeat: -1 });
    [["enemy_fighter", 0.2], ["enemy_scout", 0.8], ["enemy_heavy", 0.12], ["enemy_fighter", 0.88]].forEach(([k, f], i) => {
      const e = this.add.image(width * f, height * (0.2 + i % 2 * 0.12), k).setScale(0.5);
      this.tweens.add({ targets: e, x: "+=24", duration: 1400 + i * 200, yoyo: true, repeat: -1, ease: "Sine.inOut" });
    });
    this.add.text(width / 2, height * 0.24, (this.cache.json.get("config") || {}).title || "STAR LANCER", {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "60px",
      color: "#7fd8ff",
      stroke: "#0b0820",
      strokeThickness: 10
    }).setOrigin(0.5);
    this.add.text(width / 2, height * 0.36, "Five waves stand between you and the sector", {
      fontFamily: "Arial, sans-serif",
      fontSize: "18px",
      color: "#ffffff",
      stroke: "#0b0820",
      strokeThickness: 4
    }).setOrigin(0.5);
    const prompt = this.add.text(width / 2, height * 0.46, "PRESS SPACE OR CLICK TO LAUNCH", {
      fontFamily: "Arial, sans-serif",
      fontSize: "24px",
      color: "#ffe47a",
      stroke: "#0b0820",
      strokeThickness: 5
    }).setOrigin(0.5);
    this.tweens.add({ targets: prompt, alpha: 0.35, duration: 600, yoyo: true, repeat: -1 });
    this.add.text(width / 2, height - 12, "Arrows / WASD to fly   -   Space to fire   -   Grab power-ups: shield, double shot, stars", {
      fontFamily: "Arial, sans-serif",
      fontSize: "14px",
      color: "#c9d6e8",
      stroke: "#0b0820",
      strokeThickness: 3
    }).setOrigin(0.5, 1);
    let started = false;
    const go = () => {
      if (started) return;
      started = true;
      if (this.cache.audio.exists("sfx_select")) this.sound.play("sfx_select", { volume: 0.5 });
      this.cameras.main.fadeOut(250);
      this.cameras.main.once("camerafadeoutcomplete", () => this.scene.start("game"));
    };
    this.input.keyboard?.once("keydown-SPACE", go);
    this.input.keyboard?.once("keydown-ENTER", go);
    this.input.once("pointerdown", go);
  }
  update() {
  }
};

// conductor/skill_seeds/phaser__shooter__small/units/integration_pass/integration_pass/scenes/GameScene.ts
import Phaser7 from "phaser";
var OVERLAYS = [];
var GameScene = class extends Phaser7.Scene {
  constructor() {
    super("game");
    __publicField(this, "ctx");
    __publicField(this, "ready", false);
    __publicField(this, "ended", false);
  }
  preload() {
  }
  create() {
    this.ready = false;
    this.ended = false;
    const sys = createSystems(this);
    this.ctx = {
      scene: this,
      sys,
      state: { score: 0 },
      width: this.scale.width,
      height: this.scale.height,
      siblingScenes: SIBLING_SCENES,
      gameOver: (data = {}) => this.finish("game_over", data),
      toMenu: () => this.finish("main_menu", {})
    };
    for (const k of OVERLAYS) {
      try {
        this.scene.launch(k);
      } catch (e) {
        console.warn("[game] overlay", k, e);
      }
    }
    this.events.once("shutdown", () => this.teardown());
    const overlaysReady = Promise.all(OVERLAYS.map((k) => new Promise((res) => {
      const s = this.scene.get(k);
      if (!s || s.sys.settings.status >= Phaser7.Scenes.RUNNING) return res();
      s.events.once("create", () => res());
      setTimeout(res, 1e3);
    })));
    overlaysReady.then(() => setup(this.ctx)).then(() => {
      this.ready = true;
    }).catch((e) => {
      console.error("[game] glue.setup failed", e);
      this.ready = true;
    });
  }
  update(time, delta) {
    if (!this.ready || this.ended) return;
    for (const s of Object.values(this.ctx.sys)) {
      if (s && typeof s.update === "function") {
        try {
          s.update(time, delta);
        } catch (e) {
          console.error("[game] system update failed", e);
        }
      }
    }
    tick(this.ctx, time, delta);
  }
  finish(target, data) {
    if (this.ended) return;
    this.ended = true;
    this.time.delayedCall(0, () => this.scene.start(target, { score: this.ctx.state.score, ...data }));
  }
  teardown() {
    for (const k of OVERLAYS) {
      try {
        this.scene.stop(k);
      } catch (e) {
      }
    }
    for (const s of Object.values(this.ctx?.sys || {})) {
      try {
        s && typeof s.destroy === "function" && s.destroy();
      } catch (e) {
      }
    }
  }
};

// conductor/skill_seeds/phaser__shooter__small/units/integration_pass/integration_pass/scenes/GameOverScene.ts
import Phaser8 from "phaser";
var GameOverScene = class extends Phaser8.Scene {
  constructor() {
    super("game_over");
  }
  preload() {
  }
  create(data = {}) {
    const { width, height } = this.scale;
    const won = Boolean(data.won);
    this.cameras.main.setBackgroundColor("#0b0820");
    this.add.tileSprite(0, 0, width, height, won ? "background_alt" : "background").setOrigin(0, 0).setAlpha(0.7);
    const head = data.message || (won ? "Sector Clear!" : "Game Over");
    this.add.text(width / 2, height * 0.28, head, {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "52px",
      color: won ? "#7dffb0" : "#ff8a8a",
      stroke: "#0b0820",
      strokeThickness: 9
    }).setOrigin(0.5);
    this.add.image(width / 2 - 90, height * 0.47, won ? "powerup_star" : "player_ship_damaged").setScale(won ? 1.2 : 0.7);
    this.add.text(width / 2 - 55, height * 0.47, "SCORE " + (data.score ?? 0), {
      fontFamily: "Arial, sans-serif",
      fontSize: "30px",
      color: "#ffe47a",
      stroke: "#0b0820",
      strokeThickness: 5
    }).setOrigin(0, 0.5);
    let best = 0;
    try {
      best = Number(localStorage.getItem("star_lancer_best")) || 0;
    } catch {
    }
    this.add.text(width / 2, height * 0.57, "BEST " + Math.max(best, data.score ?? 0), {
      fontFamily: "Arial, sans-serif",
      fontSize: "18px",
      color: "#c9d6e8",
      stroke: "#0b0820",
      strokeThickness: 3
    }).setOrigin(0.5);
    const prompt = this.add.text(width / 2, height * 0.72, "PRESS SPACE OR CLICK TO CONTINUE", {
      fontFamily: "Arial, sans-serif",
      fontSize: "20px",
      color: "#ffffff",
      stroke: "#0b0820",
      strokeThickness: 4
    }).setOrigin(0.5);
    this.tweens.add({ targets: prompt, alpha: 0.35, duration: 600, yoyo: true, repeat: -1 });
    this.time.delayedCall(600, () => {
      const go = () => this.scene.start("main_menu");
      this.input.keyboard?.once("keydown-SPACE", go);
      this.input.once("pointerdown", go);
    });
  }
  update() {
  }
};

// conductor/skill_seeds/phaser__shooter__small/units/integration_pass/integration_pass/main.ts
var config = {
  type: Phaser9.AUTO,
  parent: "game",
  width: 960,
  height: 540,
  backgroundColor: "#1d2b53",
  pixelArt: true,
  physics: { default: "arcade", arcade: { gravity: { x: 0, y: 0 }, debug: false } },
  scale: { mode: Phaser9.Scale.FIT, autoCenter: Phaser9.Scale.CENTER_BOTH },
  scene: [PreloaderScene, MainMenuScene, GameScene, GameOverScene]
};
var game = new Phaser9.Game(config);
window.game = game;
var main_default = game;
export {
  main_default as default
};
