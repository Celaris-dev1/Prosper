var __defProp = Object.defineProperty;
var __defNormalProp = (obj, key, value) => key in obj ? __defProp(obj, key, { enumerable: true, configurable: true, writable: true, value }) : obj[key] = value;
var __publicField = (obj, key, value) => __defNormalProp(obj, typeof key !== "symbol" ? key + "" : key, value);

// conductor/skill_seeds/phaser__adventure__small/units/integration_pass/integration_pass/main.ts
import Phaser7 from "phaser";

// conductor/skill_seeds/phaser__adventure__small/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
import Phaser3 from "phaser";

// conductor/skill_seeds/phaser__adventure__small/units/enemy_ai/EnemyAI.ts
import Phaser from "phaser";
var ENEMY_STATS = {
  slime: { health: 2, speed: 40, texture: "enemy_slime", scoreValue: 50 },
  bat: { health: 1, speed: 80, texture: "enemy_bat", scoreValue: 30 },
  spider: { health: 2, speed: 60, texture: "enemy_spider", scoreValue: 40 },
  boss: { health: 15, speed: 30, texture: "enemy_boss", scoreValue: 500 }
};
var EnemyAI = class {
  constructor(config2) {
    __publicField(this, "group");
    __publicField(this, "scene");
    __publicField(this, "tileSize");
    __publicField(this, "states", /* @__PURE__ */ new Map());
    __publicField(this, "target", null);
    __publicField(this, "disposed", false);
    this.scene = config2.scene;
    this.tileSize = config2.tileSize ?? 48;
    this.group = this.scene.physics.add.group({
      classType: Phaser.Physics.Arcade.Sprite,
      maxSize: 64,
      runChildUpdate: false
    });
  }
  setTarget(target) {
    this.target = target;
  }
  spawn(x, y, kind = "slime") {
    if (this.disposed) return null;
    const stats = ENEMY_STATS[kind];
    if (!this.scene.textures.exists(stats.texture)) return null;
    const enemy = this.group.get(x, y, stats.texture);
    if (!enemy) return null;
    enemy.setActive(true).setVisible(true);
    const enemyScale = this.tileSize / 16 * 0.8;
    enemy.setScale(enemyScale);
    enemy.setDepth(10);
    enemy.setData("kind", kind);
    enemy.setCollideWorldBounds(true);
    enemy.body.setSize(this.tileSize * 0.85, this.tileSize * 0.85, true);
    const state = {
      kind,
      health: stats.health,
      maxHealth: stats.health,
      speed: stats.speed,
      state: "patrol",
      dirX: Phaser.Math.Between(-1, 1),
      dirY: Phaser.Math.Between(-1, 1),
      moveTimer: 0
    };
    this.states.set(enemy, state);
    return enemy;
  }
  spawnWave(wave, playerX, playerY) {
    const spawned = [];
    let kinds = ["slime", "bat"];
    if (wave >= 2) kinds = ["slime", "bat", "spider"];
    if (wave >= 3) kinds = ["spider", "bat", "slime"];
    const count = 3 + wave * 2;
    for (let i = 0; i < count; i++) {
      const kind = kinds[i % kinds.length];
      const offset = 120 + Phaser.Math.Between(-40, 40);
      const angle = i / count * Math.PI * 2;
      const x = playerX + Math.cos(angle) * offset;
      const y = playerY + Math.sin(angle) * offset;
      const enemy = this.spawn(x, y, kind);
      if (enemy) spawned.push(enemy);
    }
    return spawned;
  }
  spawnBoss(x, y) {
    return this.spawn(x, y, "boss");
  }
  damage(enemy, amount = 1) {
    const state = this.states.get(enemy);
    if (!state || !enemy.active) return false;
    state.health = Math.max(0, state.health - amount);
    if (state.health > 0) {
      enemy.setTint(16755370);
      this.scene.time.delayedCall(80, () => enemy.clearTint());
      return false;
    }
    const effect = this.scene.add.image(enemy.x, enemy.y, "explosion").setDepth(11);
    effect.setScale(this.tileSize / 16);
    this.scene.tweens.add({
      targets: effect,
      alpha: 0,
      scale: this.tileSize / 16 * 1.5,
      duration: 300,
      onComplete: () => effect.destroy()
    });
    this.group.remove(enemy, true, true);
    this.states.delete(enemy);
    return true;
  }
  getAlive() {
    return [...this.states.keys()].filter((e) => e.active);
  }
  update(time, delta) {
    if (this.disposed) return;
    const dt = Math.min(delta / 1e3, 0.05);
    for (const [enemy, state] of this.states) {
      if (!enemy.active || !enemy.body) continue;
      const stats = ENEMY_STATS[state.kind];
      state.moveTimer -= dt * 1e3;
      const target = this.target;
      if (target && target.active) {
        const dist = Phaser.Math.Distance.Between(enemy.x, enemy.y, target.x, target.y);
        const aggroRange = state.kind === "boss" ? 250 : 160;
        if (dist < aggroRange) {
          state.state = "chase";
          const angle = Phaser.Math.Angle.Between(enemy.x, enemy.y, target.x, target.y);
          enemy.setVelocity(Math.cos(angle) * state.speed, Math.sin(angle) * state.speed);
        } else {
          state.state = "patrol";
          if (state.moveTimer <= 0) {
            state.dirX = Phaser.Math.Between(-1, 1);
            state.dirY = Phaser.Math.Between(-1, 1);
            state.moveTimer = 800;
          }
          const len = Math.sqrt(state.dirX * state.dirX + state.dirY * state.dirY);
          if (len > 0) {
            enemy.setVelocity(state.dirX / len * state.speed, state.dirY / len * state.speed);
          } else {
            enemy.setVelocity(0, 0);
          }
        }
      } else {
        if (state.moveTimer <= 0) {
          state.dirX = Phaser.Math.Between(-1, 1);
          state.dirY = Phaser.Math.Between(-1, 1);
          state.moveTimer = 1e3;
        }
        const len = Math.sqrt(state.dirX * state.dirX + state.dirY * state.dirY);
        if (len > 0) {
          enemy.setVelocity(state.dirX / len * state.speed, state.dirY / len * state.speed);
        }
      }
    }
  }
  destroy() {
    if (this.disposed) return;
    this.disposed = true;
    this.states.clear();
    this.group.destroy(true);
  }
};

// conductor/skill_seeds/phaser__adventure__small/units/level_system/LevelSystem.ts
var TILE_SIZE = 60;
var VIEW_W = 960;
var VIEW_H = 540;
var FLOOR_1 = [
  "###############",
  "#....1.k..2..4#",
  "#..C#######..C#",
  "#..#.....#..#.#",
  "#..c.+.#....#.#",
  "#..#C..#..2..##",
  "#..#######..C.#",
  "#....3..s.....#",
  "###############"
];
var FLOOR_2 = [
  "###############",
  "#...2.3.......#",
  "#..C####C#..#.#",
  "#..#k...#...#.#",
  "#..#..+.#...#.#",
  "#..#C..c#..4.C#",
  "#..####C#..#.#",
  "#C..1..5s....C#",
  "###############"
];
var FLOOR_3 = [
  "###############",
  "#...b....C....#",
  "#..#####C#..#.#",
  "#..#....C#..#.#",
  "#..#...P#..2C##",
  "#..#....#..C#.#",
  "#..#####C#.#.#",
  "#C..........C#",
  "###############"
];
function parseRoom(layout) {
  const height = layout.length;
  const width = Math.max(...layout.map((l) => l.length));
  const floor = [];
  const wall = [];
  const enemySpawns = [];
  const collectibles = [];
  let playerStart = { x: TILE_SIZE * 7, y: TILE_SIZE * 5 };
  for (let y = 0; y < height; y++) {
    const floorRow = [];
    const wallRow = [];
    for (let x = 0; x < width; x++) {
      const ch = layout[y]?.[x] ?? " ";
      const isWall = ch === "#";
      floorRow.push(!isWall);
      wallRow.push(isWall);
      const rx = x * TILE_SIZE + TILE_SIZE / 2;
      const ry = y * TILE_SIZE + TILE_SIZE / 2;
      switch (ch) {
        case "1":
        case "2":
          enemySpawns.push({ x: rx, y: ry, kind: "slime" });
          break;
        case "3":
        case "4":
          enemySpawns.push({ x: rx, y: ry, kind: "bat" });
          break;
        case "5":
        case "6":
          enemySpawns.push({ x: rx, y: ry, kind: "spider" });
          break;
        case "b":
          enemySpawns.push({ x: rx, y: ry, kind: "boss" });
          break;
        case "k":
          collectibles.push({ x: rx, y: ry, type: "key" });
          break;
        case "c":
          collectibles.push({ x: rx, y: ry, type: "chest" });
          break;
        case "s":
          collectibles.push({ x: rx, y: ry, type: "stairs" });
          break;
        case "+":
          collectibles.push({ x: rx, y: ry, type: "door" });
          break;
        case "C":
          collectibles.push({ x: rx, y: ry, type: "coin" });
          break;
        case "P":
          playerStart = { x: rx, y: ry };
          break;
      }
    }
    floor.push(floorRow);
    wall.push(wallRow);
  }
  if (!playerStart) playerStart = { x: width * TILE_SIZE / 2, y: height * TILE_SIZE / 2 };
  const roomW = width * TILE_SIZE;
  const roomH = height * TILE_SIZE;
  const offsetX = Math.max(0, Math.floor((VIEW_W - roomW) / 2));
  const offsetY = Math.max(0, Math.floor((VIEW_H - roomH) / 2));
  const adjustedSpawns = enemySpawns.map((s) => ({ ...s, x: s.x + offsetX, y: s.y + offsetY }));
  const adjustedCollectibles = collectibles.map((c) => ({ ...c, x: c.x + offsetX, y: c.y + offsetY }));
  const adjustedPlayerStart = { x: playerStart.x + offsetX, y: playerStart.y + offsetY };
  return { width, height, floor, wall, enemySpawns: adjustedSpawns, collectibles: adjustedCollectibles, playerStart: adjustedPlayerStart, offsetX, offsetY };
}
var ROOMS = [
  parseRoom(FLOOR_1),
  parseRoom(FLOOR_2),
  parseRoom(FLOOR_3)
];
var LevelSystem = class {
  constructor(scene, tileSize = TILE_SIZE) {
    __publicField(this, "scene");
    __publicField(this, "tileSize");
    __publicField(this, "wallGroup");
    __publicField(this, "floorTileSprites", []);
    __publicField(this, "currentRoomIndex", 0);
    __publicField(this, "wallSprites", []);
    this.scene = scene;
    this.tileSize = tileSize;
    const room = ROOMS[0];
    const ox = room.offsetX ?? 0;
    const oy = room.offsetY ?? 0;
    const w = room.width * tileSize;
    const h = room.height * tileSize;
    this.wallGroup = scene.physics.add.staticGroup();
    scene.physics.world.setBounds(0, 0, VIEW_W, VIEW_H);
    scene.cameras.main.setBounds(0, 0, VIEW_W, VIEW_H);
    this.loadRoom(0);
  }
  get currentRoom() {
    return ROOMS[this.currentRoomIndex];
  }
  getRoomIndex() {
    return this.currentRoomIndex;
  }
  getFloorCount() {
    return ROOMS.length;
  }
  isLastFloor() {
    return this.currentRoomIndex === ROOMS.length - 1;
  }
  clearWalls() {
    this.wallGroup.clear(true, true);
    for (const s of this.wallSprites) {
      s.destroy();
    }
    this.wallSprites = [];
  }
  clearFloorTiles() {
    for (const t of this.floorTileSprites) {
      t.destroy();
    }
    this.floorTileSprites = [];
  }
  loadRoom(roomIndex) {
    this.currentRoomIndex = roomIndex;
    const room = ROOMS[roomIndex];
    this.clearWalls();
    this.clearFloorTiles();
    const offsetX = room.offsetX ?? 0;
    const offsetY = room.offsetY ?? 0;
    const cols = Math.ceil(VIEW_W / this.tileSize);
    const rows = Math.ceil(VIEW_H / this.tileSize);
    for (let y = 0; y < rows; y++) {
      for (let x = 0; x < cols; x++) {
        const px = x * this.tileSize;
        const py = y * this.tileSize;
        const tile = this.scene.add.sprite(px, py, "floor_floor").setOrigin(0).setDepth(0);
        tile.setScale(this.tileSize / 16);
        this.floorTileSprites.push(tile);
      }
    }
    for (let y = 0; y < room.height; y++) {
      for (let x = 0; x < room.width; x++) {
        if (room.wall[y][x]) continue;
        const px = offsetX + x * this.tileSize;
        const py = offsetY + y * this.tileSize;
        const r = Math.random();
        let key = "floor_floor";
        if (r < 0.15) key = "floor_floor_02";
        else if (r < 0.3) key = "floor_floor_03";
        const tile = this.scene.add.sprite(px, py, key).setOrigin(0).setDepth(0);
        tile.setScale(this.tileSize / 16);
        this.floorTileSprites.push(tile);
      }
    }
    for (let y = 0; y < room.height; y++) {
      for (let x = 0; x < room.width; x++) {
        if (room.wall[y][x]) {
          const px = offsetX + x * this.tileSize;
          const py = offsetY + y * this.tileSize;
          const wall = this.wallGroup.create(px, py, "wall_tile");
          wall.setScale(this.tileSize / 16);
          wall.setOrigin(0);
          const ws = this.scene.add.sprite(px, py, "wall_tile").setOrigin(0).setDepth(1);
          ws.setScale(this.tileSize / 16);
          this.wallSprites.push(ws);
        }
      }
    }
    this.wallGroup.refresh();
  }
  advanceToNextFloor() {
    if (this.currentRoomIndex < ROOMS.length - 1) {
      this.loadRoom(this.currentRoomIndex + 1);
      return true;
    }
    return false;
  }
  getCurrentRoom() {
    return ROOMS[this.currentRoomIndex];
  }
  destroy() {
    this.wallGroup.destroy(true);
    this.clearFloorTiles();
    for (const s of this.wallSprites) {
      s.destroy();
    }
  }
};

// conductor/skill_seeds/phaser__adventure__small/units/player_controller/PlayerController.ts
import Phaser2 from "phaser";
var PlayerController = class {
  constructor(options) {
    __publicField(this, "sprite");
    __publicField(this, "cursors");
    __publicField(this, "keys");
    __publicField(this, "attackGroup");
    __publicField(this, "maxHealth", 10);
    // 5 hearts = 10 half-hearts (the glue sets it from the maxHealth knob)
    __publicField(this, "health", 10);
    __publicField(this, "invulnerableUntil", 0);
    __publicField(this, "hurtInvulnMs", 900);
    // time after a hit when contact does no damage: long enough that a player who has not reacted yet is not shredded
    __publicField(this, "direction", "down");
    __publicField(this, "score", 0);
    __publicField(this, "coins", 0);
    __publicField(this, "hasKey", false);
    __publicField(this, "scene");
    __publicField(this, "speed");
    __publicField(this, "tileSize");
    __publicField(this, "onAttack");
    __publicField(this, "attackCooldown", 0);
    __publicField(this, "destroyed", false);
    const keyboard = options.scene.input.keyboard;
    if (!keyboard) {
      throw new Error("PlayerController requires an active keyboard input plugin.");
    }
    if (!options.scene.textures.exists("player_character")) {
      throw new Error("The player_character texture must be loaded before creating PlayerController.");
    }
    this.scene = options.scene;
    this.speed = options.speed ?? 160;
    this.tileSize = options.tileSize ?? 48;
    this.onAttack = options.onAttack;
    this.sprite = options.scene.physics.add.sprite(options.x, options.y, "player_character").setDepth(10);
    const playerScale = this.tileSize / 16 * 0.85;
    this.sprite.setScale(playerScale);
    this.sprite.setCollideWorldBounds(true);
    this.sprite.setBodySize(this.tileSize * 0.8, this.tileSize * 0.8, true);
    this.cursors = keyboard.createCursorKeys();
    this.keys = keyboard.addKeys("W,A,S,D,SPACE");
    this.attackGroup = options.scene.physics.add.group({
      allowGravity: false,
      runChildUpdate: false
    });
    options.scene.cameras.main.startFollow(this.sprite, true, 0.15, 0.15);
  }
  update(delta) {
    if (this.destroyed || !this.sprite.active) return;
    const left = this.cursors.left?.isDown || this.keys.A.isDown;
    const right = this.cursors.right?.isDown || this.keys.D.isDown;
    const up = this.cursors.up?.isDown || this.keys.W.isDown;
    const down = this.cursors.down?.isDown || this.keys.S.isDown;
    const dir = new Phaser2.Math.Vector2(
      Number(right) - Number(left),
      Number(down) - Number(up)
    );
    if (dir.lengthSq() > 0) {
      dir.normalize();
      this.sprite.setVelocity(dir.x * this.speed, dir.y * this.speed);
      if (Math.abs(dir.x) > Math.abs(dir.y)) {
        this.direction = dir.x > 0 ? "right" : "left";
      } else {
        this.direction = dir.y > 0 ? "down" : "up";
      }
    } else {
      this.sprite.setVelocity(0, 0);
    }
    if (this.attackCooldown > 0) {
      this.attackCooldown -= delta;
    }
    if (this.attackCooldown <= 0 && (this.keys.SPACE.isDown || this.scene.input.activePointer?.isDown)) {
      this.attack();
    }
  }
  attack() {
    if (this.attackCooldown > 0) return;
    if (this.onAttack) this.onAttack();
    this.attackCooldown = 250;
    const offset = this.tileSize * 0.6;
    let dx = 0, dy = 0;
    switch (this.direction) {
      case "up":
        dy = -offset;
        break;
      case "down":
        dy = offset;
        break;
      case "left":
        dx = -offset;
        break;
      case "right":
        dx = offset;
        break;
    }
    if (!this.scene.textures.exists("sword")) {
      this.scene.sound.play("sfx_sword", { volume: 0.4 });
      return;
    }
    const sword = this.scene.physics.add.sprite(
      this.sprite.x + dx,
      this.sprite.y + dy,
      "sword"
    ).setDepth(11);
    sword.setScale(this.tileSize / 16 * 0.8);
    sword.setVelocity(dx * 2, dy * 2);
    sword.setData("lifetime", 150);
    this.attackGroup.add(sword);
    this.scene.sound.play("sfx_sword", { volume: 0.4 });
  }
  takeDamage(amount = 1) {
    if (this.scene.time.now < this.invulnerableUntil) return false;
    this.health = Math.max(0, this.health - amount);
    this.invulnerableUntil = this.scene.time.now + this.hurtInvulnMs;
    this.sprite.setTint(16742263);
    this.scene.time.delayedCall(500, () => this.sprite.clearTint());
    return this.health <= 0;
  }
  heal(amount) {
    this.health = Math.min(this.maxHealth, this.health + amount);
  }
  addScore(points) {
    this.score += points;
  }
  addCoin() {
    this.coins += 1;
    this.score += 10;
  }
  pickupKey() {
    this.hasKey = true;
  }
  destroy() {
    if (this.destroyed) return;
    this.destroyed = true;
    this.sprite.destroy();
    this.attackGroup.destroy(true);
  }
};

// conductor/skill_seeds/phaser__adventure__small/units/integration_pass/integration_pass/systems.ts
function createSystems(scene) {
  const sys = {};
  try {
    sys.levelSystem = new LevelSystem(scene);
  } catch (e) {
    console.error("[systems] LevelSystem failed", e);
  }
  return sys;
}
var SIBLING_SCENES = {};

// conductor/skill_seeds/phaser__adventure__small/units/integration_pass/integration_pass/glue.ts
var TILE_SIZE2 = 60;
var MAX_HEALTH = 10;
var HP_PER_POTION = 2;
var runs = /* @__PURE__ */ new WeakMap();
function isOnFloor(room, x, y) {
  const offsetX = room.offsetX ?? 0;
  const offsetY = room.offsetY ?? 0;
  const tx = Math.floor((x - offsetX - TILE_SIZE2 / 2) / TILE_SIZE2);
  const ty = Math.floor((y - offsetY - TILE_SIZE2 / 2) / TILE_SIZE2);
  if (tx < 0 || tx >= room.width || ty < 0 || ty >= room.height) return true;
  return room.floor[ty]?.[tx] !== false;
}
function sfx(scene, key, volume = 0.4) {
  if (scene.cache.audio.exists(key)) scene.sound.play(key, { volume });
}
function boom(scene, x, y) {
  const effect = scene.add.image(x, y, "explosion").setDepth(20);
  effect.setScale(TILE_SIZE2 / 16);
  scene.tweens.add({
    targets: effect,
    alpha: 0,
    scale: TILE_SIZE2 / 16 * 1.5,
    duration: 300,
    onComplete: () => effect.destroy()
  });
}
function readBest() {
  try {
    return Number(localStorage.getItem("dungeon_delve_best")) || 0;
  } catch {
    return 0;
  }
}
function saveBest(score) {
  try {
    if (score > readBest()) localStorage.setItem("dungeon_delve_best", String(score));
  } catch {
  }
}
function refreshHud(ctx) {
  const run = runs.get(ctx);
  if (!run) return;
  const hp = run.pc.health;
  run.potionIcons.forEach((h, i) => {
    const threshold = (i + 1) * HP_PER_POTION;
    const halfThreshold = i * HP_PER_POTION + HP_PER_POTION / 2;
    if (hp >= threshold) {
      h.setTexture("potion_life").clearTint().setAlpha(1);
    } else if (hp > halfThreshold) {
      h.setTexture("potion_life").clearTint().setAlpha(1);
    } else {
      h.setTexture("potion_empty").clearTint().setAlpha(1);
    }
  });
  run.scoreText.setText("SCORE " + (run.pc.score || 0));
  run.floorText.setText("FLOOR " + run.floor);
  run.coinText.setText("COINS " + (run.pc.coins || 0));
}
async function setup(ctx) {
  const { scene } = ctx;
  const level = ctx.sys.levelSystem;
  const room = level.getCurrentRoom();
  scene.cameras.main.setBackgroundColor("#2b1a14");
  const pc = new PlayerController({
    scene,
    x: room.playerStart.x,
    y: room.playerStart.y,
    speed: 160,
    tileSize: TILE_SIZE2
  });
  scene.physics.add.collider(pc.sprite, level.wallGroup);
  pc.maxHealth = MAX_HEALTH;
  pc.health = MAX_HEALTH;
  pc.invulnerableUntil = scene.time.now + 2e3;
  const enemies = new EnemyAI({ scene, tileSize: TILE_SIZE2 });
  enemies.setTarget(pc.sprite);
  scene.physics.add.collider(enemies.group, level.wallGroup);
  for (const spawn of room.enemySpawns) {
    if (!isOnFloor(room, spawn.x, spawn.y)) continue;
    const enemy = enemies.spawn(spawn.x, spawn.y, spawn.kind);
    if (enemy) enemy.setVelocity(0, 0);
  }
  let keySprite = null;
  let doorSprite = null;
  let stairsSprite = null;
  const chestSprites = [];
  const coinSprites = [];
  let doorOpen = false;
  for (const item of room.collectibles) {
    if (item.type === "key") {
      keySprite = scene.add.sprite(item.x, item.y, "key").setDepth(1).setScale(TILE_SIZE2 / 16);
    } else if (item.type === "door") {
      doorSprite = scene.physics.add.sprite(item.x, item.y, "door_closed").setDepth(1).setScale(TILE_SIZE2 / 16);
      doorSprite.setImmovable(true);
      scene.physics.add.collider(pc.sprite, doorSprite);
    } else if (item.type === "chest") {
      const chest = scene.add.sprite(item.x, item.y, "chest").setDepth(1).setScale(TILE_SIZE2 / 16);
      chestSprites.push({ sprite: chest, open: false });
    } else if (item.type === "stairs") {
      stairsSprite = scene.add.sprite(item.x, item.y, "stairs").setDepth(1).setScale(TILE_SIZE2 / 16);
    } else if (item.type === "coin") {
      const coin = scene.add.sprite(item.x, item.y, "coin").setDepth(1).setScale(TILE_SIZE2 / 16);
      coinSprites.push(coin);
      scene.physics.add.overlap(pc.sprite, coin, () => {
        coin.destroy();
        pc.addCoin();
        sfx(scene, "sfx_pickup", 0.3);
      });
    }
  }
  const isLastFloor = level.isLastFloor();
  if (isLastFloor && stairsSprite) stairsSprite.setVisible(false);
  const potionIcons = [];
  for (let i = 0; i < MAX_HEALTH; i++) {
    const h = scene.add.sprite(30 + i * 32, 20, "potion_life").setScale(2).setDepth(30).setScrollFactor(0);
    potionIcons.push(h);
  }
  const style = { fontFamily: "Arial, sans-serif", fontSize: "18px", color: "#ffffff", stroke: "#000000", strokeThickness: 4 };
  const scoreText = scene.add.text(16, 50, "", style).setDepth(30).setScrollFactor(0);
  const floorText = scene.add.text(16, 80, "", style).setDepth(30).setScrollFactor(0);
  const coinText = scene.add.text(900, 50, "", style).setOrigin(1, 0).setDepth(30).setScrollFactor(0);
  const run = {
    pc,
    enemies,
    levelSystem: level,
    keySprite,
    doorSprite,
    doorOpen,
    chestSprites,
    stairsSprite,
    coinSprites,
    potionIcons,
    scoreText,
    floorText,
    coinText,
    over: false,
    floor: level.getRoomIndex() + 1
  };
  runs.set(ctx, run);
  ctx.state.score = 0;
  scene.physics.add.overlap(pc.attackGroup, enemies.group, (sword, enemy) => {
    if (!sword.active || !enemy.active) return;
    sword.destroy();
    const kind = String(enemy.getData("kind"));
    const killed = enemies.damage(enemy, 1);
    if (killed) {
      pc.addScore(kind === "boss" ? 500 : kind === "spider" ? 80 : kind === "slime" ? 50 : 30);
      if (kind === "boss") {
        if (stairsSprite) stairsSprite.setVisible(true);
        boom(scene, enemy.x, enemy.y);
        sfx(scene, "sfx_win", 0.5);
      }
    } else {
      sfx(scene, "sfx_hit", 0.3);
    }
  });
  scene.physics.add.overlap(pc.attackGroup, level.wallGroup, (sword) => {
    if (sword) sword.destroy();
  });
  scene.physics.add.overlap(enemies.group, pc.sprite, (enemy) => {
    if (scene.time.now < pc.invulnerableUntil) return;
    if (pc.takeDamage(1)) {
      boom(scene, pc.sprite.x, pc.sprite.y);
      sfx(scene, "sfx_death", 0.5);
      run.over = true;
      saveBest(pc.score);
      ctx.gameOver({ won: false, score: pc.score, message: "You were defeated!" });
    } else {
      sfx(scene, "sfx_hit", 0.3);
    }
  });
  if (keySprite) {
    scene.physics.add.overlap(pc.sprite, keySprite, () => {
      keySprite.destroy();
      pc.pickupKey();
      pc.addScore(50);
      sfx(scene, "sfx_pickup", 0.4);
    });
  }
  if (doorSprite) {
    scene.physics.add.overlap(pc.sprite, doorSprite, () => {
      if (pc.hasKey && !run.doorOpen) {
        run.doorOpen = true;
        doorSprite.setTexture("door_open");
        doorSprite.body.enable = false;
        pc.hasKey = false;
        sfx(scene, "sfx_door", 0.4);
        if (stairsSprite) stairsSprite.setVisible(true);
      }
    });
  }
  for (const chest of chestSprites) {
    scene.physics.add.overlap(pc.sprite, chest.sprite, () => {
      if (chest.open) return;
      chest.open = true;
      if (Math.random() < 0.5) {
        pc.heal(2);
        pc.addScore(30);
      } else {
        pc.addCoin();
        pc.addScore(20);
      }
      sfx(scene, "sfx_pickup", 0.3);
      chest.sprite.setTexture("chest_open");
    });
  }
  if (stairsSprite) {
    scene.physics.add.overlap(pc.sprite, stairsSprite, () => {
      if (stairsSprite.visible && !run.over) {
        advanceFloor(ctx, run);
      }
    });
  }
  scene.events.once("shutdown", () => {
    runs.delete(ctx);
  });
  refreshHud(ctx);
}
function advanceFloor(ctx, run) {
  const { scene } = ctx;
  run.over = true;
  run.pc.addScore(200);
  sfx(scene, "sfx_win", 0.4);
  saveBest(run.pc.score);
  scene.cameras.main.fadeOut(400);
  scene.cameras.main.once("camerafadeoutcomplete", () => {
    if (!runs.has(ctx)) return;
    const next = run.levelSystem.advanceToNextFloor();
    if (next) {
      const room = run.levelSystem.getCurrentRoom();
      run.pc.sprite.setPosition(room.playerStart.x, room.playerStart.y);
      run.pc.hasKey = false;
      run.pc.health = MAX_HEALTH;
      if (run.keySprite) run.keySprite.destroy();
      if (run.doorSprite) run.doorSprite.destroy();
      for (const c of run.chestSprites) c.sprite.destroy();
      run.chestSprites = [];
      for (const c of run.coinSprites) c.destroy();
      run.coinSprites = [];
      if (run.stairsSprite) run.stairsSprite.destroy();
      for (const item of room.collectibles) {
        if (item.type === "key") {
          run.keySprite = scene.add.sprite(item.x, item.y, "key").setDepth(1).setScale(TILE_SIZE2 / 16);
          scene.physics.add.overlap(run.pc.sprite, run.keySprite, () => {
            run.keySprite.destroy();
            run.pc.pickupKey();
            run.pc.addScore(50);
            sfx(scene, "sfx_pickup", 0.4);
          });
        } else if (item.type === "door") {
          run.doorSprite = scene.physics.add.sprite(item.x, item.y, "door_closed").setDepth(1).setScale(TILE_SIZE2 / 16);
          run.doorSprite.setImmovable(true);
          run.doorOpen = false;
          scene.physics.add.collider(run.pc.sprite, run.doorSprite);
          scene.physics.add.overlap(run.pc.sprite, run.doorSprite, () => {
            if (run.pc.hasKey && !run.doorOpen) {
              run.doorOpen = true;
              run.doorSprite.setTexture("door_open");
              run.doorSprite.body.enable = false;
              run.pc.hasKey = false;
              sfx(scene, "sfx_door", 0.4);
              if (run.stairsSprite) run.stairsSprite.setVisible(true);
            }
          });
        } else if (item.type === "chest") {
          const c = scene.add.sprite(item.x, item.y, "chest").setDepth(1).setScale(TILE_SIZE2 / 16);
          run.chestSprites.push({ sprite: c, open: false });
          scene.physics.add.overlap(run.pc.sprite, c, () => {
            const chest = run.chestSprites.find((ch) => ch.sprite === c);
            if (!chest || chest.open) return;
            chest.open = true;
            if (Math.random() < 0.5) {
              run.pc.heal(2);
              run.pc.addScore(30);
            } else {
              run.pc.addCoin();
              run.pc.addScore(20);
            }
            sfx(scene, "sfx_pickup", 0.3);
            c.setTexture("chest_open");
          });
        } else if (item.type === "stairs") {
          run.stairsSprite = scene.add.sprite(item.x, item.y, "stairs").setDepth(1).setScale(TILE_SIZE2 / 16);
          if (run.levelSystem.isLastFloor()) run.stairsSprite.setVisible(false);
          scene.physics.add.overlap(run.pc.sprite, run.stairsSprite, () => {
            if (run.stairsSprite.visible && !run.over) {
              advanceFloor(ctx, run);
            }
          });
        } else if (item.type === "coin") {
          const coin = scene.add.sprite(item.x, item.y, "coin").setDepth(1).setScale(TILE_SIZE2 / 16);
          run.coinSprites.push(coin);
          scene.physics.add.overlap(run.pc.sprite, coin, () => {
            coin.destroy();
            run.pc.addCoin();
            sfx(scene, "sfx_pickup", 0.3);
          });
        }
      }
      run.enemies.destroy();
      run.enemies = new EnemyAI({ scene, tileSize: TILE_SIZE2 });
      run.enemies.setTarget(run.pc.sprite);
      scene.physics.add.collider(run.enemies.group, run.levelSystem.wallGroup);
      for (const spawn of room.enemySpawns) {
        if (!isOnFloor(room, spawn.x, spawn.y)) continue;
        const enemy = run.enemies.spawn(spawn.x, spawn.y, spawn.kind);
        if (enemy) enemy.setVelocity(0, 0);
      }
      run.over = false;
      run.floor = run.levelSystem.getRoomIndex() + 1;
      refreshHud(ctx);
    } else {
      ctx.gameOver({ won: true, score: run.pc.score, message: "Dungeon Cleared!" });
    }
  });
}
function tick(ctx, time, delta) {
  const run = runs.get(ctx);
  if (!run || run.over) return;
  run.pc.update(delta);
  run.enemies.update(time, delta);
  run.pc.attackGroup.children.iterate((child) => {
    if (child && child.active) {
      if (child.body && child.body.velocity.x === 0 && child.body.velocity.y === 0) {
        child.destroy();
      }
    }
    return true;
  });
  refreshHud(ctx);
}
function applyKnobs(c) {
  const n = (v, lo, hi, d) => typeof v === "number" && isFinite(v) ? Math.min(hi, Math.max(lo, v)) : d;
  MAX_HEALTH = Math.round(n(c.maxHealth, 3, 20, MAX_HEALTH));
  HP_PER_POTION = Math.round(n(c.potionHeal, 1, 10, HP_PER_POTION));
}

// conductor/skill_seeds/phaser__adventure__small/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
var PreloaderScene = class extends Phaser3.Scene {
  constructor() {
    super("preloader");
  }
  preload() {
    this.load.json("config", "asset_manifest/config.json");
    const { width, height } = this.scale;
    const bar = this.add.rectangle(width / 2 - 150, height / 2, 4, 16, 9159498).setOrigin(0, 0.5);
    this.add.rectangle(width / 2, height / 2, 304, 20).setStrokeStyle(2, 16777215);
    this.load.on("progress", (p) => {
      bar.width = 4 + 296 * p;
    });
    this.load.on("loaderror", (f) => console.warn("[preloader] missing asset", f && f.key));
    this.load.image("floor_floor", "asset_manifest/assets/downloaded/floor_floor/tile_0048.png");
    this.load.image("floor_floor_02", "asset_manifest/assets/downloaded/floor_floor_02/tile_0049.png");
    this.load.image("floor_floor_03", "asset_manifest/assets/downloaded/floor_floor_03/tile_0051.png");
    this.load.image("wall_tile", "asset_manifest/assets/downloaded/wall_tile/tile_0040.png");
    this.load.image("door_open", "asset_manifest/assets/downloaded/door_open/tile_0045.png");
    this.load.image("door_closed", "asset_manifest/assets/downloaded/door_locked/tile_0033.png");
    this.load.image("chest", "asset_manifest/assets/downloaded/chest/tile_0089.png");
    this.load.image("chest_open", "asset_manifest/assets/downloaded/chest_open/tile_0090.png");
    this.load.image("stairs", "asset_manifest/assets/downloaded/stairs/tile_0039.png");
    this.load.image("player_character", "asset_manifest/assets/downloaded/player_character/tile_0097.png");
    this.load.image("enemy_slime", "asset_manifest/assets/downloaded/enemy_slime/tile_0108.png");
    this.load.image("enemy_bat", "asset_manifest/assets/downloaded/enemy_bat/tile_0120.png");
    this.load.image("enemy_spider", "asset_manifest/assets/downloaded/enemy_spider/tile_0122.png");
    this.load.image("enemy_boss", "asset_manifest/assets/downloaded/enemy_boss/tile_0110.png");
    this.load.image("sword", "asset_manifest/assets/downloaded/sword/tile_0104.png");
    this.load.image("key", "asset_manifest/assets/downloaded/key_gold/tile_0102.png");
    this.load.image("coin", "asset_manifest/assets/downloaded/coin/tile_0101.png");
    this.load.image("potion_life", "asset_manifest/assets/downloaded/potion_life/tile_0115.png");
    this.load.image("potion_empty", "asset_manifest/assets/downloaded/potion_empty/tile_0113.png");
    this.load.image("explosion", "asset_manifest/assets/downloaded/explosion/tile_0062.png");
    this.load.audio("sfx_sword", "asset_manifest/assets/downloaded/sfx_sword/bong_001.ogg");
    this.load.audio("sfx_hit", "asset_manifest/assets/downloaded/sfx_hit/glass_001.ogg");
    this.load.audio("sfx_pickup", "asset_manifest/assets/downloaded/sfx_pickup/drop_001.ogg");
    this.load.audio("sfx_select", "asset_manifest/assets/downloaded/sfx_select/select_001.ogg");
    this.load.audio("sfx_door", "asset_manifest/assets/downloaded/sfx_door/open_001.ogg");
    this.load.audio("sfx_death", "asset_manifest/assets/downloaded/sfx_death/error_001.ogg");
    this.load.audio("sfx_win", "asset_manifest/assets/downloaded/sfx_win/confirmation_001.ogg");
  }
  create() {
    applyKnobs(this.cache.json.get("config") || {});
    this.scene.start("main_menu");
  }
  update() {
  }
};

// conductor/skill_seeds/phaser__adventure__small/units/integration_pass/integration_pass/scenes/MainMenuScene.ts
import Phaser4 from "phaser";
var MainMenuScene = class extends Phaser4.Scene {
  constructor() {
    super("main_menu");
  }
  preload() {
  }
  create() {
    const { width, height } = this.scale;
    this.cameras.main.setBackgroundColor("#1a120d");
    const bg = this.add.tileSprite(0, 0, width, height, "floor_floor").setOrigin(0).setDepth(-1);
    bg.setScale(48 / 16);
    this.add.text(width / 2, height * 0.22, (this.cache.json.get("config") || {}).title || "DUNGEON DELVE", {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "60px",
      color: "#8bc34a",
      stroke: "#1a120d",
      strokeThickness: 10
    }).setOrigin(0.5);
    this.add.text(width / 2, height * 0.34, "Delve through 3 dungeon floors", {
      fontFamily: "Arial, sans-serif",
      fontSize: "18px",
      color: "#ffffff",
      stroke: "#1a120d",
      strokeThickness: 4
    }).setOrigin(0.5);
    this.add.text(width / 2, height * 0.39, "Defeat the boss to escape", {
      fontFamily: "Arial, sans-serif",
      fontSize: "18px",
      color: "#ffffff",
      stroke: "#1a120d",
      strokeThickness: 4
    }).setOrigin(0.5);
    const prompt = this.add.text(width / 2, height * 0.52, "PRESS SPACE OR CLICK TO START", {
      fontFamily: "Arial, sans-serif",
      fontSize: "24px",
      color: "#ffe47a",
      stroke: "#1a120d",
      strokeThickness: 5
    }).setOrigin(0.5);
    this.tweens.add({ targets: prompt, alpha: 0.35, duration: 600, yoyo: true, repeat: -1 });
    this.add.text(width / 2, height - 12, "WASD / Arrows to move   -   Space to attack   -   Find key + open door", {
      fontFamily: "Arial, sans-serif",
      fontSize: "14px",
      color: "#c9d6e8",
      stroke: "#1a120d",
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

// conductor/skill_seeds/phaser__adventure__small/units/integration_pass/integration_pass/scenes/GameScene.ts
import Phaser5 from "phaser";
var OVERLAYS = [];
var GameScene = class extends Phaser5.Scene {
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
      state: { score: 0, floor: 1, won: false },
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
      if (!s || s.sys.settings.status >= Phaser5.Scenes.RUNNING) return res();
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

// conductor/skill_seeds/phaser__adventure__small/units/integration_pass/integration_pass/scenes/GameOverScene.ts
import Phaser6 from "phaser";
var GameOverScene = class extends Phaser6.Scene {
  constructor() {
    super("game_over");
  }
  preload() {
  }
  create(data = {}) {
    const { width, height } = this.scale;
    const won = Boolean(data.won);
    this.cameras.main.setBackgroundColor("#1a120d");
    this.add.tileSprite(0, 0, width, height, won ? "floor_floor" : "floor_floor").setOrigin(0, 0).setAlpha(0.4).setScale(48 / 16);
    const head = data.message || (won ? "DUNGEON CLEARED!" : "GAME OVER");
    this.add.text(width / 2, height * 0.28, head, {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "52px",
      color: won ? "#8bc34a" : "#ff8a8a",
      stroke: "#1a120d",
      strokeThickness: 9
    }).setOrigin(0.5);
    this.add.image(width / 2 - 90, height * 0.47, won ? "stairs" : "player_character").setScale(2.5);
    this.add.text(width / 2 - 55, height * 0.47, "SCORE " + (data.score ?? 0), {
      fontFamily: "Arial, sans-serif",
      fontSize: "30px",
      color: "#ffe47a",
      stroke: "#1a120d",
      strokeThickness: 5
    }).setOrigin(0, 0.5);
    let best = 0;
    try {
      best = Number(localStorage.getItem("dungeon_delve_best")) || 0;
    } catch {
    }
    this.add.text(width / 2, height * 0.57, "BEST " + Math.max(best, data.score ?? 0), {
      fontFamily: "Arial, sans-serif",
      fontSize: "18px",
      color: "#c9d6e8",
      stroke: "#1a120d",
      strokeThickness: 3
    }).setOrigin(0.5);
    const prompt = this.add.text(width / 2, height * 0.72, "PRESS SPACE OR CLICK TO CONTINUE", {
      fontFamily: "Arial, sans-serif",
      fontSize: "20px",
      color: "#ffffff",
      stroke: "#1a120d",
      strokeThickness: 4
    }).setOrigin(0.5);
    this.tweens.add({ targets: prompt, alpha: 0.35, duration: 600, yoyo: true, repeat: -1 });
    this.time.delayedCall(600, () => {
      const go = () => this.scene.start("main_menu");
      this.input.keyboard?.once("keydown-SPACE", go);
      this.input.keyboard?.once("keydown-ENTER", go);
      this.input.once("pointerdown", go);
    });
  }
  update() {
  }
};

// conductor/skill_seeds/phaser__adventure__small/units/integration_pass/integration_pass/main.ts
var config = {
  type: Phaser7.AUTO,
  parent: "game",
  width: 960,
  height: 540,
  backgroundColor: "#2b1a14",
  pixelArt: true,
  physics: { default: "arcade", arcade: { gravity: { x: 0, y: 0 }, debug: false } },
  scale: { mode: Phaser7.Scale.FIT, autoCenter: Phaser7.Scale.CENTER_BOTH },
  scene: [PreloaderScene, MainMenuScene, GameScene, GameOverScene]
};
var game = new Phaser7.Game(config);
window.game = game;
var main_default = game;
export {
  main_default as default
};
