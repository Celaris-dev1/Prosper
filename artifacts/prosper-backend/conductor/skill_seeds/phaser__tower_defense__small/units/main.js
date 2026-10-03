var __defProp = Object.defineProperty;
var __defNormalProp = (obj, key, value) => key in obj ? __defProp(obj, key, { enumerable: true, configurable: true, writable: true, value }) : obj[key] = value;
var __publicField = (obj, key, value) => __defNormalProp(obj, typeof key !== "symbol" ? key + "" : key, value);

// conductor/skill_seeds/phaser__tower_defense__small/units/integration_pass/integration_pass/main.ts
import Phaser8 from "phaser";

// conductor/skill_seeds/phaser__tower_defense__small/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
import Phaser4 from "phaser";

// conductor/skill_seeds/phaser__tower_defense__small/units/path_system/PathSystem.ts
import Phaser from "phaser";
var _PathSystem = class _PathSystem {
  constructor(scene, options = {}) {
    __publicField(this, "scene");
    __publicField(this, "tileSize");
    __publicField(this, "cols");
    __publicField(this, "rows");
    __publicField(this, "map");
    __publicField(this, "pathCells");
    __publicField(this, "waypoints", []);
    __publicField(this, "tileSprites", []);
    this.scene = scene;
    this.tileSize = options.tileSize ?? 64;
    this.cols = options.cols ?? 15;
    this.rows = options.rows ?? 8;
    const parseResult = this.buildMap();
    this.map = parseResult.map;
    this.pathCells = parseResult.pathCells;
    this.waypoints = this.computeWaypoints();
  }
  buildMap() {
    const grid = [];
    const pathCells = [];
    const pathSet = new Set(_PathSystem.PATH_ORDER.map(([c, r]) => `${c},${r}`));
    const padSet = new Set(_PathSystem.BUILD_PADS.map(([c, r]) => `${c},${r}`));
    for (const [c, r] of _PathSystem.PATH_ORDER) {
      pathCells.push({ gx: c, gy: r });
    }
    for (let r = 0; r < this.rows; r++) {
      const row = [];
      for (let c = 0; c < this.cols; c++) {
        const key = `${c},${r}`;
        if (padSet.has(key)) {
          row.push("b");
        } else if (pathSet.has(key)) {
          row.push("r");
        } else if (Math.random() < 0.08) {
          row.push(Math.random() < 0.5 ? "d1" : "d2");
        } else {
          row.push("g");
        }
      }
      grid.push(row);
    }
    return { map: grid, pathCells };
  }
  computeWaypoints() {
    const pts = [];
    const half = this.tileSize / 2;
    for (const pc of this.pathCells) {
      pts.push({ x: pc.gx * this.tileSize + half, y: pc.gy * this.tileSize + half });
    }
    return pts.length > 0 ? pts : [{ x: this.tileSize * this.cols / 2, y: 0 }];
  }
  renderMap() {
    for (let r = 0; r < this.rows; r++) {
      for (let c = 0; c < this.cols; c++) {
        const x = c * this.tileSize + this.tileSize / 2;
        const y = r * this.tileSize + this.tileSize / 2;
        const tile = this.map[r][c];
        if (tile === "r") {
          this.tileSprites.push(this.scene.add.image(x, y, "tile_dirt_path").setDepth(-10).setScale(1));
        } else if (tile === "b") {
          this.tileSprites.push(this.scene.add.image(x, y, "tile_build_pad").setDepth(-9).setScale(1));
        } else if (tile === "g") {
          this.tileSprites.push(this.scene.add.image(x, y, "tile_grass").setDepth(-10).setScale(1));
        } else if (tile === "d1") {
          this.tileSprites.push(this.scene.add.image(x, y, "tile_grass").setDepth(-10).setScale(1));
          this.tileSprites.push(this.scene.add.image(x, y, "tile_bush_a").setDepth(-9).setScale(0.8));
        } else if (tile === "d2") {
          this.tileSprites.push(this.scene.add.image(x, y, "tile_grass").setDepth(-10).setScale(1));
          this.tileSprites.push(this.scene.add.image(x, y, "tile_rock_a").setDepth(-9).setScale(0.8));
        } else {
          this.tileSprites.push(this.scene.add.image(x, y, "tile_grass").setDepth(-10).setScale(1));
        }
      }
    }
  }
  getBuildPads() {
    const pads = [];
    for (let r = 0; r < this.rows; r++) {
      for (let c = 0; c < this.cols; c++) {
        if (this.map[r][c] === "b") {
          pads.push({
            x: c * this.tileSize + this.tileSize / 2,
            y: r * this.tileSize + this.tileSize / 2,
            gx: c,
            gy: r
          });
        }
      }
    }
    return pads;
  }
  getTileAt(worldX, worldY) {
    const gx = Math.floor(worldX / this.tileSize);
    const gy = Math.floor(worldY / this.tileSize);
    if (gx < 0 || gx >= this.cols || gy < 0 || gy >= this.rows) return null;
    return {
      type: this.map[gy][gx],
      gx,
      gy,
      x: gx * this.tileSize + this.tileSize / 2,
      y: gy * this.tileSize + this.tileSize / 2
    };
  }
  getPathLength() {
    let len = 0;
    for (let i = 1; i < this.waypoints.length; i++) {
      len += Phaser.Math.Distance.Between(
        this.waypoints[i - 1].x,
        this.waypoints[i - 1].y,
        this.waypoints[i].x,
        this.waypoints[i].y
      );
    }
    return len;
  }
  getPositionAt(t) {
    if (this.waypoints.length === 0) return { x: 0, y: 0 };
    if (this.waypoints.length === 1) return this.waypoints[0];
    const segLen = this.getPathLength();
    let dist = t * segLen;
    for (let i = 1; i < this.waypoints.length; i++) {
      const segStart = this.waypoints[i - 1];
      const segEnd = this.waypoints[i];
      const segDist = Phaser.Math.Distance.Between(segStart.x, segStart.y, segEnd.x, segEnd.y);
      if (dist <= segDist) {
        const u = segDist > 0 ? dist / segDist : 0;
        return {
          x: segStart.x + (segEnd.x - segStart.x) * u,
          y: segStart.y + (segEnd.y - segStart.y) * u
        };
      }
      dist -= segDist;
    }
    return this.waypoints[this.waypoints.length - 1];
  }
  update(_time, _delta) {
  }
  destroy() {
    this.tileSprites.forEach((s) => {
      try {
        s.destroy();
      } catch {
      }
    });
    this.tileSprites = [];
  }
};
// Ordered path cells from left edge (entry) to right edge (exit).
// 15 cols x 8 rows, 64px tiles. Path is exactly 1 tile wide with 5 turns.
// Turns (direction changes): right -> down -> right -> down -> right -> up -> right
__publicField(_PathSystem, "PATH_ORDER", [
  // Segment 1: enter at left (col 0), go RIGHT along row 3
  [0, 3],
  [1, 3],
  [2, 3],
  [3, 3],
  [4, 3],
  [5, 3],
  // Turn DOWN (turn 1)
  [5, 4],
  [5, 5],
  [5, 6],
  // Segment 2: go RIGHT along row 6 (turn 2 at end)
  [6, 6],
  [7, 6],
  [8, 6],
  [9, 6],
  [10, 6],
  // Turn UP (turn 3)
  [10, 5],
  [10, 4],
  // Segment 3: go RIGHT along row 4 (turn 4 at end)
  [11, 4],
  [12, 4],
  [13, 4],
  // Turn DOWN (turn 5)
  [13, 5],
  [13, 6],
  [13, 7],
  // Segment 4: go RIGHT along row 7 to exit at right edge
  [14, 7]
]);
// Build pads: 14 pads placed adjacent to path (never on path cells)
// Each pad touches a path cell directly (N/S/E/W of a path cell).
__publicField(_PathSystem, "BUILD_PADS", [
  [0, 2],
  [2, 2],
  [4, 2],
  [5, 2],
  [11, 3],
  [1, 4],
  [3, 4],
  [10, 3],
  [9, 4],
  [8, 5],
  [7, 5],
  [12, 5],
  [12, 7],
  [14, 6]
]);
var PathSystem = _PathSystem;

// conductor/skill_seeds/phaser__tower_defense__small/units/tower_system/TowerSystem.ts
import Phaser2 from "phaser";
var TOWER_TYPES = {
  gun: { name: "Gun Tower", range: 220, fireRate: 400, damage: 2, cost: 40, projectileSpeed: 280, splash: false, slow: false, turretKey: "turret_gun", projectileKey: "projectile_bullet" },
  cannon: { name: "Cannon", range: 180, fireRate: 900, damage: 4, cost: 75, projectileSpeed: 180, splash: true, slow: false, turretKey: "turret_cannon", projectileKey: "projectile_shell" },
  frost: { name: "Frost Tower", range: 200, fireRate: 600, damage: 1, cost: 60, projectileSpeed: 200, splash: false, slow: true, turretKey: "turret_frost", projectileKey: "projectile_rocket" }
};
var TowerSystem = class {
  constructor(scene) {
    __publicField(this, "scene");
    __publicField(this, "projectiles");
    __publicField(this, "towers", []);
    this.scene = scene;
    this.projectiles = scene.physics.add.group({
      allowGravity: false,
      runChildUpdate: false
    });
  }
  placeTower(type, gx, gy, x, y) {
    const config2 = TOWER_TYPES[type];
    if (!this.scene.textures.exists("tower_base") || !this.scene.textures.exists(config2.turretKey)) {
      console.warn("[tower] texture missing for", type);
      return null;
    }
    const sprite = this.scene.physics.add.image(x, y, "tower_base");
    sprite.setDepth(5);
    sprite.setScale(0.85);
    sprite.setOrigin(0.5);
    const body = sprite.body;
    body.setCircle(Math.max(8, sprite.displayWidth * 0.25), 0, 0);
    const turret = this.scene.add.image(x, y, config2.turretKey);
    turret.setDepth(6);
    turret.setScale(0.85);
    turret.setOrigin(0.5);
    const tower = {
      type,
      level: 1,
      x,
      y,
      gx,
      gy,
      range: config2.range,
      fireRate: config2.fireRate,
      damage: config2.damage,
      projectileSpeed: config2.projectileSpeed,
      splash: config2.splash,
      slow: config2.slow,
      lastShot: 0,
      cost: config2.cost,
      upgradeCost: Math.round(config2.cost * 1.5),
      sprite,
      turret
    };
    this.towers.push(tower);
    return tower;
  }
  getTowerAt(gx, gy) {
    return this.towers.find((t) => t.gx === gx && t.gy === gy) ?? null;
  }
  upgradeTower(tower) {
    if (tower.level >= 3) return false;
    tower.level += 1;
    tower.damage = Math.round(tower.damage * 1.8);
    tower.range = Math.round(tower.range * 1.15);
    tower.fireRate = Math.round(tower.fireRate * 0.85);
    tower.projectileSpeed = Math.round(tower.projectileSpeed * 1.1);
    tower.upgradeCost = Math.round(tower.upgradeCost * 1.8);
    tower.turret.setTint(16777130);
    return true;
  }
  sellTower(tower) {
    const refund = Math.round(tower.cost + tower.upgradeCost * 0.5 * (tower.level - 1));
    const idx = this.towers.indexOf(tower);
    if (idx >= 0) this.towers.splice(idx, 1);
    try {
      tower.sprite.destroy();
    } catch {
    }
    try {
      tower.turret.destroy();
    } catch {
    }
    return refund;
  }
  update(time, delta) {
    for (const tower of this.towers) {
      if (!tower.sprite.active) continue;
      if (time < tower.lastShot + tower.fireRate) continue;
      const enemies = this.scene.children.list.filter((o) => {
        const key = o && o.texture?.key;
        return key && /enemy|tank|boss/.test(key);
      });
      if (enemies.length === 0) continue;
      let target = null;
      let bestDist = Infinity;
      for (const enemy of enemies) {
        const e = enemy;
        if (!e.active || !e.body) continue;
        const dist = Phaser2.Math.Distance.Between(tower.x, tower.y, e.x, e.y);
        if (dist < tower.range && dist < bestDist) {
          bestDist = dist;
          target = e;
        }
      }
      if (!target) continue;
      tower.lastShot = time;
      const angle = Math.atan2(target.y - tower.y, target.x - tower.x);
      tower.turret.rotation = angle;
      this.fireProjectile(tower, target);
    }
    this.projectiles.children.iterate((child) => {
      if (!child || !child.active) return true;
      const target = child.getData("target");
      if (!target || !target.active) {
        child.destroy();
        return true;
      }
      const dx = target.x - child.x;
      const dy = target.y - child.y;
      const dist = Math.hypot(dx, dy);
      if (dist < 12) {
        this.onProjectileHit(child);
        return true;
      }
      const speed = child.speed || 250;
      child.body.setVelocity(dx / dist * speed, dy / dist * speed);
      return true;
    });
  }
  fireProjectile(tower, target) {
    const projKey = TOWER_TYPES[tower.type].projectileKey;
    if (!this.scene.textures.exists(projKey)) return;
    const proj = this.scene.physics.add.image(tower.x, tower.y, projKey);
    proj.setDepth(7);
    proj.setScale(0.45);
    proj.setData("tower", tower);
    proj.setData("damage", tower.damage);
    proj.setData("splash", tower.splash);
    proj.setData("slow", tower.slow);
    proj.setData("target", target);
    proj.speed = tower.projectileSpeed;
    this.projectiles.add(proj);
    this.scene.time.delayedCall(2500, () => {
      if (proj.active) proj.destroy();
    });
    if (this.scene.cache.audio.exists("sfx_click")) {
      this.scene.sound.play("sfx_click", { volume: 0.1 });
    }
  }
  onProjectileHit(proj) {
    const tower = proj.getData("tower");
    const target = proj.getData("target");
    if (!target || !target.active) {
      proj.destroy();
      return;
    }
    if (tower.slow) {
      target.setData("slowed", true);
      target.setData("slowFactor", 0.5);
    }
    if (tower.splash) {
      const nearby = this.scene.children.list.filter((o) => {
        const key = o && o.texture?.key;
        if (!key || !/enemy|tank|boss/.test(key)) return false;
        const e = o;
        return Phaser2.Math.Distance.Between(target.x, target.y, e.x, e.y) < 70;
      });
      for (const e of nearby) this.damageEnemy(e, tower.damage);
    } else {
      this.damageEnemy(target, tower.damage);
    }
    proj.destroy();
  }
  damageEnemy(enemy, dmg) {
    if (!enemy.active) return;
    const hp = (enemy.getData("hp") || 1) - dmg;
    enemy.setData("hp", hp);
    if (hp <= 0) {
      enemy.setData("hp", 0);
      if (this.scene.anims.exists("explosion")) {
        const fx = this.scene.add.sprite(enemy.x, enemy.y, "explosion_1").setDepth(20).setScale(0.4);
        fx.play("explosion");
        fx.once("animationcomplete", () => fx.destroy());
      }
      if (this.scene.cache.audio.exists("sfx_explode")) {
        this.scene.sound.play("sfx_explode", { volume: 0.2 });
      }
      this.scene.events.emit("tower:kill", enemy);
      enemy.destroy();
    } else {
      enemy.setTint(16755370);
      this.scene.time.delayedCall(70, () => {
        if (enemy.active) enemy.clearTint();
      });
    }
  }
  destroy() {
    this.towers.forEach((t) => {
      try {
        t.sprite.destroy();
      } catch {
      }
      try {
        t.turret.destroy();
      } catch {
      }
    });
    this.towers.length = 0;
    this.projectiles.destroy(true);
  }
};

// conductor/skill_seeds/phaser__tower_defense__small/units/wave_system/WaveSystem.ts
import Phaser3 from "phaser";
var SOLDIER_TEXTURES = ["enemy_green", "enemy_red", "enemy_brown", "enemy_grey"];
var ENEMY_STATS = {
  soldier: { textures: SOLDIER_TEXTURES, scale: 1.3, baseSpeed: 70 },
  tank: { textures: ["enemy_tank_green", "enemy_tank_sand"], scale: 0.9, baseSpeed: 45 },
  boss: { textures: ["enemy_boss"], scale: 1.5, baseSpeed: 28 }
};
var WaveSystem = class {
  constructor(scene, waypoints = []) {
    __publicField(this, "scene");
    __publicField(this, "enemies");
    __publicField(this, "waypoints", []);
    __publicField(this, "currentWave", 0);
    __publicField(this, "waveInProgress", false);
    __publicField(this, "enemiesRemaining", 0);
    __publicField(this, "enemiesSpawned", 0);
    __publicField(this, "elapsed", 0);
    __publicField(this, "totalWaves", 8);
    __publicField(this, "onStartWave");
    __publicField(this, "onEnemyKilled");
    __publicField(this, "onWaveComplete");
    __publicField(this, "onEnemyLeak");
    __publicField(this, "waveDefs", [
      { enemies: [{ kind: "soldier", count: 8, health: 1, speed: 70 }], goldReward: 30 },
      { enemies: [{ kind: "soldier", count: 12, health: 1, speed: 75 }, { kind: "tank", count: 2, health: 4, speed: 45 }], goldReward: 50 },
      { enemies: [{ kind: "soldier", count: 15, health: 1, speed: 80 }, { kind: "tank", count: 3, health: 5, speed: 48 }], goldReward: 70 },
      { enemies: [{ kind: "soldier", count: 20, health: 1, speed: 85 }, { kind: "tank", count: 4, health: 6, speed: 50 }], goldReward: 90 },
      { enemies: [{ kind: "soldier", count: 25, health: 1, speed: 90 }, { kind: "tank", count: 5, health: 7, speed: 52 }], goldReward: 120 },
      { enemies: [{ kind: "soldier", count: 30, health: 1, speed: 95 }, { kind: "tank", count: 4, health: 8, speed: 54 }, { kind: "tank", count: 2, health: 7, speed: 52 }], goldReward: 150 },
      { enemies: [{ kind: "soldier", count: 40, health: 1, speed: 100 }, { kind: "tank", count: 6, health: 8, speed: 56 }], goldReward: 200 },
      { enemies: [{ kind: "soldier", count: 20, health: 1, speed: 110 }, { kind: "tank", count: 8, health: 10, speed: 58 }, { kind: "boss", count: 1, health: 30, speed: 28 }], goldReward: 400 }
    ]);
    __publicField(this, "soldierIdx", 0);
    this.scene = scene;
    this.waypoints = waypoints;
    this.enemies = scene.physics.add.group({
      classType: Phaser3.Physics.Arcade.Image,
      maxSize: 80,
      runChildUpdate: false
    });
    this.setupWaveDefinitions();
  }
  setWaveCount(count) {
    this.totalWaves = count;
  }
  setupWaveDefinitions() {
  }
  startNextWave() {
    if (this.currentWave >= this.totalWaves) return null;
    this.currentWave += 1;
    this.waveInProgress = true;
    const def = this.waveDefs[this.currentWave - 1] ?? this.waveDefs[this.waveDefs.length - 1];
    this.onStartWave?.(this.currentWave, def);
    const SPAWN_INTERVAL_SOLDIER = 700;
    const SPAWN_INTERVAL_TANK = 1200;
    let delay = 1500;
    for (const cfg of def.enemies) {
      const interval = cfg.kind === "tank" ? SPAWN_INTERVAL_TANK : SPAWN_INTERVAL_SOLDIER;
      for (let i = 0; i < cfg.count; i++) {
        const kind = cfg.kind;
        const stats = ENEMY_STATS[kind];
        const startWp = this.waypoints[0] ?? { x: 0, y: 0 };
        this.scene.time.delayedCall(delay, () => {
          const enemy = this.spawnEnemy(kind, stats, cfg);
          if (enemy) {
            this.enemiesSpawned += 1;
            this.enemiesRemaining += 1;
          }
        });
        delay += interval;
      }
    }
    return def;
  }
  spawnEnemy(kind, stats, cfg) {
    const startWp = this.waypoints[0] ?? { x: 0, y: 0 };
    let texture;
    if (kind === "soldier") {
      texture = stats.textures[this.soldierIdx % stats.textures.length];
      this.soldierIdx++;
    } else {
      texture = stats.textures[Math.floor(Math.random() * stats.textures.length)];
    }
    if (!this.scene.textures.exists(texture)) {
      console.warn("[wave] texture missing:", texture);
      return null;
    }
    const enemy = this.enemies.get(startWp.x, startWp.y, texture);
    if (!enemy) return null;
    enemy.setActive(true).setVisible(true);
    enemy.setScale(stats.scale);
    enemy.setData("kind", kind);
    enemy.setData("hp", cfg.health);
    enemy.setData("maxHp", cfg.health);
    enemy.setData("speed", cfg.speed);
    enemy.setData("pathIndex", 0);
    enemy.setData("pathProgress", 0);
    enemy.setData("slowed", false);
    enemy.body.setSize(enemy.width * 0.5, enemy.height * 0.5, true);
    return enemy;
  }
  update(time, delta) {
    this.elapsed = Math.max(this.elapsed, time);
    const enemies = this.enemies.getChildren();
    for (const enemy of enemies) {
      if (!enemy.active || !enemy.body || enemy.getData("reachedEnd")) continue;
      this.moveAlongPath(enemy, delta / 1e3);
      const pathIndex = enemy.getData("pathIndex");
      if (pathIndex >= this.waypoints.length - 1) {
        this.enemyReachedEnd(enemy);
      }
    }
  }
  moveAlongPath(enemy, dt) {
    if (this.waypoints.length < 2) return;
    let pathIndex = enemy.getData("pathIndex");
    let prog = enemy.getData("pathProgress");
    const speed = enemy.getData("speed") * dt;
    let factor = 1;
    if (enemy.getData("slowed")) factor = enemy.getData("slowFactor") || 0.5;
    prog += speed * factor;
    while (prog >= 0 && pathIndex < this.waypoints.length - 1) {
      const wp1 = this.waypoints[pathIndex];
      const wp2 = this.waypoints[pathIndex + 1];
      const segLen = Phaser3.Math.Distance.Between(wp1.x, wp1.y, wp2.x, wp2.y);
      if (prog < segLen) break;
      prog -= segLen;
      pathIndex += 1;
      enemy.setData("pathIndex", pathIndex);
    }
    if (pathIndex < this.waypoints.length - 1) {
      const wp1 = this.waypoints[pathIndex];
      const wp2 = this.waypoints[pathIndex + 1];
      const segLen = Phaser3.Math.Distance.Between(wp1.x, wp1.y, wp2.x, wp2.y);
      const u = segLen > 0 ? prog / segLen : 0;
      const nx = wp1.x + (wp2.x - wp1.x) * Math.min(u, 1);
      const ny = wp1.y + (wp2.y - wp1.y) * Math.min(u, 1);
      enemy.setPosition(nx, ny);
      enemy.setData("pathProgress", prog);
    }
  }
  enemyReachedEnd(enemy) {
    if (enemy.getData("reachedEnd")) return;
    enemy.setData("reachedEnd", true);
    const kind = enemy.getData("kind");
    this.enemiesRemaining = Math.max(0, this.enemiesRemaining - 1);
    this.onEnemyLeak?.(enemy, kind);
    this.scene.events.emit("wave:leak", enemy);
    enemy.disableBody(true, true);
    enemy.setVisible(false);
  }
  killEnemy(enemy) {
    if (enemy.getData("killed")) return 0;
    enemy.setData("killed", true);
    const kind = enemy.getData("kind");
    if (!kind) return 0;
    this.enemiesRemaining = Math.max(0, this.enemiesRemaining - 1);
    this.onEnemyKilled?.(enemy, kind);
    const gold = kind === "tank" ? 15 : kind === "boss" ? 50 : 8;
    return gold;
  }
  isWaveComplete() {
    return this.waveInProgress && this.enemiesSpawned > 0 && this.enemiesRemaining <= 0;
  }
  startBossWave() {
    return this.currentWave === this.totalWaves;
  }
  destroy() {
    this.enemies.clear(true, true);
    this.enemies.destroy(true);
  }
};

// conductor/skill_seeds/phaser__tower_defense__small/units/integration_pass/integration_pass/systems.ts
function createSystems(scene) {
  const sys = {};
  try {
    sys.pathSystem = new PathSystem(scene);
  } catch (e) {
    console.error("[systems] PathSystem failed", e);
  }
  try {
    sys.towerSystem = new TowerSystem(scene);
  } catch (e) {
    console.error("[systems] TowerSystem failed", e);
  }
  try {
    sys.waveSystem = new WaveSystem(scene);
  } catch (e) {
    console.error("[systems] WaveSystem failed", e);
  }
  return sys;
}
var SIBLING_SCENES = {};

// conductor/skill_seeds/phaser__tower_defense__small/units/integration_pass/integration_pass/glue.ts
var MAX_WAVES = 8;
var STARTING_GOLD = 120;
var STARTING_LIVES = 10;
function emit(ctx, event, ...args) {
  const host = ctx.host;
  if (host && typeof host.emit === "function") {
    try {
      host.emit(event, ...args);
    } catch {
    }
  }
}
function provideCaps(ctx, run) {
  const host = ctx.host;
  if (!host || typeof host.provide !== "function") return;
  try {
    host.provide({
      scene: ctx.scene,
      waypoints: run.pathSystem.waypoints,
      enemies: run.waveSystem.enemies,
      pathSystem: run.pathSystem,
      towerSystem: run.towerSystem,
      waveSystem: run.waveSystem,
      addGold: (n) => {
        run.gold += n;
        ctx.state.gold = run.gold;
        emit(ctx, "gold_changed", run.gold);
        refreshHud(ctx);
      },
      getGold: () => run.gold,
      spendGold: (n) => {
        if (run.gold < n) return false;
        run.gold -= n;
        ctx.state.gold = run.gold;
        emit(ctx, "gold_changed", run.gold);
        refreshHud(ctx);
        return true;
      },
      startNextWave: () => startWave(ctx),
      setTotalWaves: (n) => {
        run.waveSystem.totalWaves = n;
      },
      totalWaves: () => run.waveSystem.totalWaves,
      waveNumber: () => run.waveCounter,
      totalWaveCount: () => run.waveSystem.totalWaves,
      isWaveInProgress: () => run.waveSystem.waveInProgress,
      waveInProgress: run.waveSystem.waveInProgress,
      addScore: (n) => {
        ctx.state.score = (ctx.state.score || 0) + n;
      },
      buildPads: () => run.pathSystem.getBuildPads(),
      registerTowerType: (type, config2) => {
        if (!type || typeof type !== "string") return;
        TOWER_COSTS[type] = typeof config2?.cost === "number" ? config2.cost : 60;
        TOWER_TYPES[type] = {
          name: config2 && config2.name || type,
          range: config2?.range ?? 200,
          fireRate: config2?.fireRate ?? 600,
          damage: config2?.damage ?? 2,
          cost: config2?.cost ?? 60,
          projectileSpeed: config2?.projectileSpeed ?? 260,
          splash: !!config2?.splash,
          slow: !!config2?.slow,
          turretKey: config2?.turretKey || "turret_gun",
          projectileKey: config2?.projectileKey || "projectile_bullet"
        };
        refreshHud(ctx);
      },
      selectTowerType: (type) => {
        if (TOWER_COSTS[type] !== void 0) selectTowerType(ctx, type);
      },
      spawnEnemy: (kind, x, y, def) => spawnCustomEnemy(ctx, run, kind, x, y, def),
      gameOver: (won, message) => ctx.gameOver({ score: ctx.state.score, won, message }),
      player: null
    });
  } catch {
  }
}
var runs = /* @__PURE__ */ new WeakMap();
var TOWER_COSTS = { gun: 40, cannon: 75, frost: 60 };
function sfx(scene, key, volume = 0.35) {
  if (scene.cache.audio.exists(key)) scene.sound.play(key, { volume });
}
function boom(scene, x, y) {
  if (!scene.anims.exists("explosion")) return;
  const fx = scene.add.sprite(x, y, "explosion_1").setDepth(20).setScale(0.35);
  fx.play("explosion");
  fx.once("animationcomplete", () => fx.destroy());
}
function readBest() {
  try {
    return Number(localStorage.getItem("bastion_road_best")) || 0;
  } catch {
    return 0;
  }
}
function saveBest(score) {
  try {
    if (score > readBest()) localStorage.setItem("bastion_road_best", String(score));
  } catch {
  }
}
function banner(scene, text, color = "#ffe47a") {
  const { width, height } = scene.scale;
  const t = scene.add.text(width / 2, height * 0.38, text, {
    fontFamily: "Arial Black, Arial, sans-serif",
    fontSize: "44px",
    color,
    stroke: "#1a1a1a",
    strokeThickness: 8
  }).setOrigin(0.5).setDepth(40).setAlpha(0);
  scene.tweens.add({ targets: t, alpha: 1, yoyo: true, hold: 900, duration: 250, onComplete: () => t.destroy() });
}
function spawnCustomEnemy(ctx, run, kind, x, y, def) {
  const texture = def?.texture || (kind === "boss" ? "enemy_boss" : kind === "tank" ? "enemy_tank_green" : "enemy_green");
  if (!ctx.scene.textures.exists(texture)) {
    const fallback = kind === "boss" ? "enemy_boss" : kind === "tank" ? "enemy_tank_green" : "enemy_green";
    if (ctx.scene.textures.exists(fallback)) {
    }
  }
  const textureKey = ctx.scene.textures.exists(texture) ? texture : "enemy_green";
  const enemy = run.waveSystem.enemies.get(x, y, textureKey);
  if (!enemy) return null;
  enemy.setActive(true).setVisible(true);
  const scale = def?.scale ?? (kind === "boss" ? 2 : kind === "tank" ? 1 : 1.3);
  enemy.setScale(scale);
  enemy.setData("kind", kind);
  enemy.setData("hp", def?.health ?? 1);
  enemy.setData("maxHp", def?.health ?? 1);
  enemy.setData("speed", def?.speed ?? 70);
  enemy.setData("pathIndex", 0);
  enemy.setData("pathProgress", 0);
  enemy.setData("slowed", false);
  enemy.body.setSize(enemy.width * 0.5, enemy.height * 0.5, true);
  run.waveSystem.enemiesSpawned += 1;
  run.waveSystem.enemiesRemaining += 1;
  return enemy;
}
async function setup(ctx) {
  const { scene, width, height } = ctx;
  scene.physics.world.setBounds(0, 0, width, height);
  scene.cameras.main.setBackgroundColor("#2d5a27");
  const pathSystem = ctx.sys.pathSystem ?? new PathSystem(scene);
  const towerSystem = ctx.sys.towerSystem ?? new TowerSystem(scene);
  const waveSystem = ctx.sys.waveSystem ?? new WaveSystem(scene, pathSystem.waypoints);
  pathSystem.renderMap();
  waveSystem.waypoints = pathSystem.waypoints;
  const HUD_TOP_Y = 16;
  const HUD_BOTTOM_Y = height - 22;
  const style = { fontFamily: "Arial Black, Arial, sans-serif", fontSize: "18px", color: "#ffffff", stroke: "#1a1a1a", strokeThickness: 4 };
  const goldText = scene.add.text(12, HUD_TOP_Y, "", style).setDepth(30);
  const livesText = scene.add.text(140, HUD_TOP_Y, "", style).setDepth(30);
  const waveText = scene.add.text(260, HUD_TOP_Y, "", style).setDepth(30);
  const nextWaveBtn = scene.add.text(80, HUD_BOTTOM_Y, "START WAVE 1", {
    fontFamily: "Arial Black, Arial, sans-serif",
    fontSize: "18px",
    color: "#ffe47a",
    stroke: "#1a1a1a",
    strokeThickness: 4
  }).setOrigin(0, 0.5).setInteractive({ pixelSniff: false }).setDepth(30).on("pointerdown", () => startWave(ctx));
  const towerButtons = [];
  const types = ["gun", "cannon", "frost"];
  const btnWidth = 120;
  const btnHeight = 36;
  const btnSpacing = 130;
  const totalWidth = (types.length - 1) * btnSpacing;
  const startX = width / 2 - totalWidth / 2;
  const btnY = height - 22;
  types.forEach((t, i) => {
    const bx = startX + i * btnSpacing;
    const btn = scene.add.text(bx, btnY, `${t.toUpperCase()} (${TOWER_COSTS[t]}G)`, {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "16px",
      color: "#ffffff",
      backgroundColor: "#333355",
      stroke: "#0b0820",
      strokeThickness: 2,
      padding: { x: 16, y: 6 },
      fixedWidth: btnWidth,
      fixedHeight: btnHeight
    }).setOrigin(0.5).setInteractive({ pixelSniff: false }).setDepth(30).on("pointerdown", () => selectTowerType(ctx, t));
    towerButtons.push(btn);
  });
  const run = {
    pathSystem,
    towerSystem,
    waveSystem,
    goldText,
    livesText,
    waveText,
    nextWaveBtn,
    towerButtons,
    waveCounter: 0,
    gold: STARTING_GOLD,
    lives: STARTING_LIVES,
    selectedTowerType: "gun",
    over: false
  };
  runs.set(ctx, run);
  ctx.state.score = 0;
  ctx.state.gold = STARTING_GOLD;
  ctx.state.lives = STARTING_LIVES;
  highlightTowerButton(ctx);
  refreshHud(ctx);
  waveSystem.onEnemyKilled = (enemy, kind) => {
    const gold = kind === "boss" ? 50 : kind === "tank" ? 15 : 8;
    run.gold += gold;
    ctx.state.score = (ctx.state.score || 0) + gold * 10;
    ctx.state.gold = run.gold;
    emit(ctx, "enemy_killed", enemy, kind, gold);
    emit(ctx, "gold_changed", run.gold);
    sfx(ctx.scene, "sfx_gold", 0.2);
    boom(ctx.scene, enemy.x, enemy.y);
    refreshHud(ctx);
  };
  waveSystem.onStartWave = (wave, def) => {
    nextWaveBtn.setText("IN PROGRESS");
    refreshHud(ctx);
    emit(ctx, "wave_started", wave, def);
  };
  waveSystem.onEnemyLeak = (enemy, kind) => {
    emit(ctx, "enemy_leaked", enemy, kind);
    run.lives = Math.max(0, run.lives - 1);
    ctx.state.lives = run.lives;
    emit(ctx, "lives_changed", run.lives);
    sfx(ctx.scene, "sfx_explode", 0.3);
    banner(ctx.scene, `LIVES ${run.lives}`, "#ff8a8a");
    refreshHud(ctx);
    if (run.lives <= 0) {
      run.over = true;
      saveBest(ctx.state.score || 0);
      emit(ctx, "level_complete", 1, false);
      ctx.gameOver({ score: ctx.state.score, won: false, message: "Enemies breached the road!" });
    }
  };
  scene.events.on("tower:kill", (enemy) => {
    waveSystem.killEnemy(enemy);
  });
  setupInput(ctx, scene);
  provideCaps(ctx, run);
  emit(ctx, "level_started", 1);
  emit(ctx, "game_started");
}
function refreshHud(ctx) {
  const run = runs.get(ctx);
  if (!run) return;
  run.goldText.setText("GOLD " + run.gold);
  run.livesText.setText("LIVES " + run.lives);
  run.waveText.setText("WAVE " + run.waveCounter + "/" + run.waveSystem.totalWaves);
  if (run.waveCounter >= run.waveSystem.totalWaves) {
    run.nextWaveBtn.setText(run.lives > 0 ? "VICTORY" : "DEFEATED");
  } else if (run.waveSystem.waveInProgress) {
    run.nextWaveBtn.setText("IN PROGRESS");
  } else {
    run.nextWaveBtn.setText(run.waveCounter === 0 ? "START WAVE 1" : "NEXT WAVE " + (run.waveCounter + 1));
  }
}
function highlightTowerButton(ctx) {
  const run = runs.get(ctx);
  if (!run) return;
  run.towerButtons.forEach((btn, i) => {
    const types = ["gun", "cannon", "frost"];
    const sel = types[i] === run.selectedTowerType;
    btn.setColor(sel ? "#7fd8ff" : "#ffffff");
    btn.setBackgroundColor(sel ? "#3a5577" : "#333355");
  });
}
function selectTowerType(ctx, type) {
  const run = runs.get(ctx);
  if (!run) return;
  run.selectedTowerType = type;
  highlightTowerButton(ctx);
  banner(ctx.scene, `SELECTED: ${type.toUpperCase()}`, "#7fd8ff");
}
function setupInput(ctx, scene) {
  scene.input.on("pointerdown", (pointer) => {
    const run = runs.get(ctx);
    if (!run || run.over) return;
    const x = pointer.x;
    const y = pointer.y;
    if (y > ctx.height - 32) return;
    const tile = run.pathSystem.getTileAt(x, y);
    if (!tile) return;
    if (tile.type === "b") {
      const existing = run.towerSystem.getTowerAt(tile.gx, tile.gy);
      if (existing) {
        selectExistingTower(ctx, existing);
        return;
      }
      const cost = TOWER_COSTS[run.selectedTowerType];
      if (run.gold < cost) {
        banner(ctx.scene, "NOT ENOUGH GOLD", "#ff8a8a");
        sfx(ctx.scene, "sfx_click", 0.15);
        return;
      }
      run.gold -= cost;
      ctx.state.gold = run.gold;
      emit(ctx, "gold_changed", run.gold);
      refreshHud(ctx);
      const tower = run.towerSystem.placeTower(run.selectedTowerType, tile.gx, tile.gy, tile.x, tile.y);
      if (tower) {
        emit(ctx, "tower_placed", tower, run.selectedTowerType, tile.gx, tile.gy);
        sfx(ctx.scene, "sfx_click", 0.25);
      }
    }
  });
}
var upgradeOverlay = null;
function selectExistingTower(ctx, tower) {
  const run = runs.get(ctx);
  if (!run || run.over) return;
  if (upgradeOverlay) {
    try {
      upgradeOverlay.destroy();
    } catch {
    }
  }
  const parts = tower.level < 3 ? [`UPGRADE (${tower.upgradeCost}G)`, `SELL (${Math.round(tower.cost * 0.5)}G)`] : [`SELL (${Math.round(tower.cost * 0.5)}G)`];
  upgradeOverlay = ctx.scene.add.text(tower.x, tower.y - 50, parts.join(" | "), {
    fontFamily: "Arial, sans-serif",
    fontSize: "13px",
    color: "#ffffff",
    backgroundColor: "#333355",
    stroke: "#0b0820",
    strokeThickness: 2,
    padding: { x: 6, y: 4 }
  }).setOrigin(0.5).setDepth(35);
  const doUpgrade = () => {
    if (run.gold < tower.upgradeCost) {
      banner(ctx.scene, "NOT ENOUGH GOLD", "#ff8a8a");
      return;
    }
    if (run.towerSystem.upgradeTower(tower)) {
      run.gold -= tower.upgradeCost;
      ctx.state.gold = run.gold;
      emit(ctx, "gold_changed", run.gold);
      refreshHud(ctx);
      sfx(ctx.scene, "sfx_upgrade", 0.3);
      banner(ctx.scene, "TOWER UPGRADED", "#7fd8ff");
      emit(ctx, "tower_upgraded", tower, tower.type, tower.level);
      updateOverlay(ctx, tower);
    }
  };
  const doSell = () => {
    const refund = run.towerSystem.sellTower(tower);
    run.gold += refund;
    ctx.state.gold = run.gold;
    emit(ctx, "gold_changed", run.gold);
    refreshHud(ctx);
    sfx(ctx.scene, "sfx_click", 0.2);
    banner(ctx.scene, "SOLD + " + refund + "G", "#ffe47a");
    emit(ctx, "tower_sold", tower, tower.type, refund);
    if (upgradeOverlay) {
      try {
        upgradeOverlay.destroy();
      } catch {
      }
      upgradeOverlay = null;
    }
  };
  upgradeOverlay.setInteractive({ pixelSniff: false });
  upgradeOverlay.on("pointerdown", (pointer) => {
    const isSell = pointer.x > tower.x + 30;
    if (tower.level < 3 && !isSell) {
      doUpgrade();
    } else {
      doSell();
    }
  });
  ctx.scene.time.delayedCall(3e3, () => {
    if (upgradeOverlay) {
      try {
        upgradeOverlay.destroy();
      } catch {
      }
      upgradeOverlay = null;
    }
  });
}
function updateOverlay(ctx, tower) {
  if (!upgradeOverlay) return;
  if (tower.level < 3) {
    upgradeOverlay.setText(`UPGRADE (${tower.upgradeCost}G) | SELL (${Math.round(tower.cost * 0.5)}G)`);
  } else {
    upgradeOverlay.setText(`SELL (${Math.round(tower.cost * 0.5)}G)`);
  }
}
function startWave(ctx) {
  const run = runs.get(ctx);
  if (!run || run.over || run.waveSystem.waveInProgress) return;
  if (run.waveCounter >= run.waveSystem.totalWaves) return;
  run.waveCounter += 1;
  banner(ctx.scene, "WAVE " + run.waveCounter, "#ff9900");
  sfx(ctx.scene, "sfx_confirm", 0.4);
  run.waveSystem.startNextWave();
  refreshHud(ctx);
}
function tick(ctx, time, delta) {
  const run = runs.get(ctx);
  if (!run || run.over) return;
  if (run.waveSystem.isWaveComplete()) {
    if (run.waveCounter >= run.waveSystem.totalWaves && run.lives > 0) {
      run.over = true;
      saveBest(ctx.state.score || 0);
      emit(ctx, "wave_cleared", run.waveCounter, 500);
      emit(ctx, "level_complete", 1, true);
      ctx.gameOver({ score: ctx.state.score, won: true, message: "All waves defended!" });
    } else if (run.waveCounter < run.waveSystem.totalWaves) {
      banner(ctx.scene, "WAVE " + run.waveCounter + " CLEARED +500G", "#7dffb0");
      run.gold += 500;
      ctx.state.gold = run.gold;
      ctx.state.score = (ctx.state.score || 0) + 500;
      run.waveSystem.waveInProgress = false;
      emit(ctx, "wave_cleared", run.waveCounter, 500);
      emit(ctx, "gold_changed", run.gold);
      refreshHud(ctx);
    }
  }
}
function applyKnobs(c) {
  const n = (v, lo, hi, d) => typeof v === "number" && isFinite(v) ? Math.min(hi, Math.max(lo, v)) : d;
  MAX_WAVES = Math.round(n(c.waves, 1, 8, MAX_WAVES));
  STARTING_GOLD = Math.round(n(c.startGold, 50, 1e3, STARTING_GOLD));
  STARTING_LIVES = Math.round(n(c.lives, 1, 50, STARTING_LIVES));
}

// conductor/skill_seeds/phaser__tower_defense__small/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
var PreloaderScene = class extends Phaser4.Scene {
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
    this.load.image("tile_grass", "asset_manifest/assets/downloaded/tile_grass/towerDefense_tile024.png");
    this.load.image("tile_dirt_path", "asset_manifest/assets/downloaded/tile_dirt_path/towerDefense_tile050.png");
    this.load.image("tile_build_pad", "asset_manifest/assets/downloaded/tile_build_pad/towerDefense_tile038.png");
    this.load.image("tile_bush_a", "asset_manifest/assets/downloaded/tile_bush_a/towerDefense_tile130.png");
    this.load.image("tile_bush_b", "asset_manifest/assets/downloaded/tile_bush_b/towerDefense_tile131.png");
    this.load.image("tile_rock_a", "asset_manifest/assets/downloaded/tile_rock_a/towerDefense_tile135.png");
    this.load.image("tile_rock_b", "asset_manifest/assets/downloaded/tile_rock_b/towerDefense_tile136.png");
    this.load.image("tower_base", "asset_manifest/assets/downloaded/tower_base/towerDefense_tile181.png");
    this.load.image("turret_gun", "asset_manifest/assets/downloaded/turret_gun/towerDefense_tile203.png");
    this.load.image("turret_cannon", "asset_manifest/assets/downloaded/turret_cannon/towerDefense_tile205.png");
    this.load.image("turret_frost", "asset_manifest/assets/downloaded/turret_frost/towerDefense_tile206.png");
    this.load.image("enemy_green", "asset_manifest/assets/downloaded/enemy_green/towerDefense_tile245.png");
    this.load.image("enemy_red", "asset_manifest/assets/downloaded/enemy_red/towerDefense_tile246.png");
    this.load.image("enemy_brown", "asset_manifest/assets/downloaded/enemy_brown/towerDefense_tile247.png");
    this.load.image("enemy_grey", "asset_manifest/assets/downloaded/enemy_grey/towerDefense_tile248.png");
    this.load.image("enemy_tank_green", "asset_manifest/assets/downloaded/enemy_tank_green/towerDefense_tile268.png");
    this.load.image("enemy_tank_sand", "asset_manifest/assets/downloaded/enemy_tank_sand/towerDefense_tile269.png");
    this.load.image("tank_turret_green", "asset_manifest/assets/downloaded/tank_turret_green/towerDefense_tile249.png");
    this.load.image("tank_turret_sand", "asset_manifest/assets/downloaded/tank_turret_sand/towerDefense_tile250.png");
    this.load.image("enemy_boss", "asset_manifest/assets/downloaded/enemy_boss/towerDefense_tile271.png");
    this.load.image("projectile_bullet", "asset_manifest/assets/downloaded/projectile_bullet/towerDefense_tile272.png");
    this.load.image("projectile_shell", "asset_manifest/assets/downloaded/projectile_shell/towerDefense_tile274.png");
    this.load.image("projectile_rocket", "asset_manifest/assets/downloaded/projectile_rocket/towerDefense_tile251.png");
    this.load.image("explosion_1", "asset_manifest/assets/downloaded/explosion_1/towerDefense_tile019.png");
    this.load.image("explosion_2", "asset_manifest/assets/downloaded/explosion_2/towerDefense_tile020.png");
    this.load.image("explosion_3", "asset_manifest/assets/downloaded/explosion_3/towerDefense_tile021.png");
    this.load.image("fire_1", "asset_manifest/assets/downloaded/fire_1/towerDefense_tile295.png");
    this.load.image("fire_2", "asset_manifest/assets/downloaded/fire_2/towerDefense_tile296.png");
    this.load.image("fire_3", "asset_manifest/assets/downloaded/fire_3/towerDefense_tile297.png");
    this.load.image("fire_4", "asset_manifest/assets/downloaded/fire_4/towerDefense_tile298.png");
    this.load.audio("sfx_click", "asset_manifest/assets/downloaded/sfx_click/sfx_click_001.ogg");
    this.load.audio("sfx_confirm", "asset_manifest/assets/downloaded/sfx_confirm/sfx_confirm_001.ogg");
    this.load.audio("sfx_explode", "asset_manifest/assets/downloaded/sfx_explode/sfx_explode_001.ogg");
    this.load.audio("sfx_gold", "asset_manifest/assets/downloaded/sfx_gold/sfx_gold_001.ogg");
    this.load.audio("sfx_upgrade", "asset_manifest/assets/downloaded/sfx_upgrade/sfx_upgrade_001.ogg");
    this.load.audio("sfx_select", "asset_manifest/assets/downloaded/sfx_select/sfx_select_001.ogg");
  }
  create() {
    applyKnobs(this.cache.json.get("config") || {});
    this.anims.create({
      key: "explosion",
      frames: [
        { key: "explosion_1" },
        { key: "explosion_2" },
        { key: "explosion_3" }
      ],
      frameRate: 15,
      repeat: 0
    });
    this.anims.create({
      key: "fire",
      frames: [
        { key: "fire_1" },
        { key: "fire_2" },
        { key: "fire_3" },
        { key: "fire_4" }
      ],
      frameRate: 10,
      repeat: -1
    });
    this.scene.start("main_menu");
  }
  update() {
  }
};

// conductor/skill_seeds/phaser__tower_defense__small/units/integration_pass/integration_pass/scenes/MainMenuScene.ts
import Phaser5 from "phaser";
var MainMenuScene = class extends Phaser5.Scene {
  constructor() {
    super("main_menu");
  }
  preload() {
  }
  create() {
    const { width, height } = this.scale;
    this.cameras.main.setBackgroundColor("#0b0820");
    const bg = this.add.tileSprite(0, 0, width, height, "tile_grass").setOrigin(0, 0);
    this.tweens.add({ targets: bg, tilePositionY: -512, duration: 14e3, repeat: -1 });
    this.add.text(width / 2, height * 0.28, (this.cache.json.get("config") || {}).title || "BASTION ROAD", {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "60px",
      color: "#7fd8ff",
      stroke: "#0b0820",
      strokeThickness: 10
    }).setOrigin(0.5);
    this.add.text(width / 2, height * 0.38, "Defense the road against 8 waves of enemies", {
      fontFamily: "Arial, sans-serif",
      fontSize: "18px",
      color: "#ffffff",
      stroke: "#0b0820",
      strokeThickness: 4
    }).setOrigin(0.5);
    this.add.text(width / 2, height * 0.44, "Click build pads to place towers \u2022 Click towers to upgrade/sell", {
      fontFamily: "Arial, sans-serif",
      fontSize: "15px",
      color: "#c9d6e8",
      stroke: "#0b0820",
      strokeThickness: 3
    }).setOrigin(0.5);
    const prompt = this.add.text(width / 2, height * 0.52, "PRESS SPACE OR CLICK TO START", {
      fontFamily: "Arial, sans-serif",
      fontSize: "24px",
      color: "#ffe47a",
      stroke: "#0b0820",
      strokeThickness: 5
    }).setOrigin(0.5);
    this.tweens.add({ targets: prompt, alpha: 0.35, duration: 600, yoyo: true, repeat: -1 });
    this.add.text(width / 2, height - 12, "Arrow keys / WASD to pan  -   Click to place towers  -   Space to start wave", {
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

// conductor/skill_seeds/phaser__tower_defense__small/units/integration_pass/integration_pass/scenes/GameScene.ts
import Phaser6 from "phaser";
var OVERLAYS = [];
var GameScene = class extends Phaser6.Scene {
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
      if (!s || s.sys.settings.status >= Phaser6.Scenes.RUNNING) return res();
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

// conductor/skill_seeds/phaser__tower_defense__small/units/integration_pass/integration_pass/scenes/GameOverScene.ts
import Phaser7 from "phaser";
var GameOverScene = class extends Phaser7.Scene {
  constructor() {
    super("game_over");
  }
  preload() {
  }
  create(data = {}) {
    const { width, height } = this.scale;
    const won = Boolean(data.won);
    this.cameras.main.setBackgroundColor("#0b0820");
    this.add.tileSprite(0, 0, width, height, won ? "tile_grass" : "tile_dirt_path").setOrigin(0, 0).setAlpha(0.5);
    const head = data.message || (won ? "Sector Clear!" : "Game Over");
    this.add.text(width / 2, height * 0.28, head, {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "52px",
      color: won ? "#7dffb0" : "#ff8a8a",
      stroke: "#0b0820",
      strokeThickness: 9
    }).setOrigin(0.5);
    this.add.image(width / 2 - 60, height * 0.47, won ? "explosion_1" : "enemy_tank_green").setScale(won ? 1.4 : 1);
    this.add.text(width / 2 - 55, height * 0.47, "SCORE " + (data.score ?? 0), {
      fontFamily: "Arial, sans-serif",
      fontSize: "30px",
      color: "#ffe47a",
      stroke: "#0b0820",
      strokeThickness: 5
    }).setOrigin(0, 0.5);
    let best = 0;
    try {
      best = Number(localStorage.getItem("bastion_road_best")) || 0;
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

// conductor/skill_seeds/phaser__tower_defense__small/units/integration_pass/integration_pass/main.ts
var config = {
  type: Phaser8.AUTO,
  parent: "game",
  width: 960,
  height: 540,
  backgroundColor: "#2d5a27",
  pixelArt: true,
  physics: { default: "arcade", arcade: { gravity: { x: 0, y: 0 }, debug: false } },
  scale: { mode: Phaser8.Scale.FIT, autoCenter: Phaser8.Scale.CENTER_BOTH },
  scene: [PreloaderScene, MainMenuScene, GameScene, GameOverScene]
};
var game = new Phaser8.Game(config);
window.game = game;
var main_default = game;
export {
  main_default as default
};
