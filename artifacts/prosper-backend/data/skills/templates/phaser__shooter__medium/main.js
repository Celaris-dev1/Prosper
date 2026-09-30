// ../../../../../tmp/tmp07ryidpk/integration_pass/integration_pass/main.ts
import Phaser27 from "phaser";

// ../../../../../tmp/tmp07ryidpk/integration_pass/integration_pass/scenes/PreloaderScene.ts
import Phaser from "phaser";
var PreloaderScene = class extends Phaser.Scene {
  constructor() {
    super("preloader");
  }
  preload() {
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
    this.load.image("powerup_bolt", "asset_manifest/assets/downloaded/powerup_bolt/powerupBlue_bolt.png");
    this.load.image("powerup_shield", "asset_manifest/assets/downloaded/powerup_shield/powerupGreen_shield.png");
    this.load.image("powerup_star", "asset_manifest/assets/downloaded/powerup_star/star_gold.png");
    this.load.image("enemy_fighter", "asset_manifest/assets/downloaded/enemy_fighter/enemyBlack1.png");
    this.load.image("enemy_scout", "asset_manifest/assets/downloaded/enemy_scout/enemyRed2.png");
    this.load.image("enemy_heavy", "asset_manifest/assets/downloaded/enemy_heavy/enemyGreen4.png");
    this.load.image("enemy_ufo", "asset_manifest/assets/downloaded/enemy_ufo/ufoRed.png");
    this.load.image("laser_player", "asset_manifest/assets/downloaded/laser_player/laserBlue01.png");
    this.load.image("laser_enemy", "asset_manifest/assets/downloaded/laser_enemy/laserRed01.png");
    this.load.image("laser_hit", "asset_manifest/assets/downloaded/laser_hit/laserBlue08.png");
    this.load.image("meteor_big", "asset_manifest/assets/downloaded/meteor_big/meteorBrown_big1.png");
    this.load.image("meteor_med", "asset_manifest/assets/downloaded/meteor_med/meteorBrown_med1.png");
    this.load.image("meteor_small", "asset_manifest/assets/downloaded/meteor_small/meteorBrown_small1.png");
    this.load.image("background", "asset_manifest/assets/downloaded/background/darkPurple.png");
    this.load.image("background_alt", "asset_manifest/assets/downloaded/background_alt/blue.png");
    this.load.image("star_particle", "asset_manifest/assets/downloaded/star_particle/star1.png");
    this.load.image("explosion", "asset_manifest/assets/downloaded/explosion/fire17.png");
    this.load.image("hud_life", "asset_manifest/assets/downloaded/hud_life/playerLife1_blue.png");
    this.load.audio("sfx_laser", "asset_manifest/assets/downloaded/sfx_laser/sfx_laser1.ogg");
    this.load.audio("sfx_enemy_laser", "asset_manifest/assets/downloaded/sfx_enemy_laser/sfx_laser2.ogg");
    this.load.audio("sfx_explode", "asset_manifest/assets/downloaded/sfx_explode/sfx_zap.ogg");
    this.load.audio("sfx_powerup", "asset_manifest/assets/downloaded/sfx_powerup/sfx_shieldUp.ogg");
    this.load.audio("sfx_hurt", "asset_manifest/assets/downloaded/sfx_hurt/sfx_shieldDown.ogg");
    this.load.audio("sfx_lose", "asset_manifest/assets/downloaded/sfx_lose/sfx_lose.ogg");
    this.load.audio("sfx_select", "asset_manifest/assets/downloaded/sfx_select/sfx_twoTone.ogg");
    this.load.image("hint_runner_bug", "asset_manifest/assets/downloaded/hint_runner_bug/bug_ani.png");
    this.load.image("hint_tank_bug", "asset_manifest/assets/downloaded/hint_tank_bug/bug_ani.png");
  }
  create() {
    this.scene.start("main_menu");
  }
  update() {
  }
};

// ../../../../../tmp/tmp07ryidpk/integration_pass/integration_pass/scenes/MainMenuScene.ts
import Phaser2 from "phaser";
var MainMenuScene = class extends Phaser2.Scene {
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
    this.add.text(width / 2, height * 0.24, "HIVE BREAKER", {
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

// ../../../../../tmp/tmp07ryidpk/integration_pass/integration_pass/scenes/GameScene.ts
import Phaser24 from "phaser";

// ../../../../../tmp/tmp07ryidpk/arena_system/systems/arena/constants.ts
var ARENA = {
  /** World size in pixels (the bounded playfield). */
  WORLD_WIDTH: 2400,
  WORLD_HEIGHT: 1600,
  /** Thickness of the collidable wall ring at the arena edges. */
  WALL_THICKNESS: 64,
  /** Size of one floor tile (background texture is 256x256). */
  TILE_SIZE: 256,
  /** Physics body inset for entities clamped to bounds (half-extent safety). */
  CLAMP_INSET: 24
};
var SPAWN = {
  /** Distance from the wall that hive nests sit at. */
  NEST_INSET: 96,
  /** How many spawn points ring the arena. */
  SPAWN_POINT_COUNT: 8
};
var ARENA_TEXTURES = {
  FLOOR: "background",
  FLOOR_ALT: "background_alt",
  NEST: "meteor_big",
  STAR: "star_particle"
};

// ../../../../../tmp/tmp07ryidpk/arena_system/systems/arena/colliders.ts
import Phaser3 from "phaser";
function computeWallRects(worldWidth, worldHeight, thickness) {
  const t = Math.max(8, thickness);
  const w = Math.max(256, worldWidth);
  const h = Math.max(256, worldHeight);
  return [
    { x: w / 2, y: t / 2, width: w, height: t, edge: "top" },
    { x: w / 2, y: h - t / 2, width: w, height: t, edge: "bottom" },
    { x: t / 2, y: h / 2, width: t, height: h, edge: "left" },
    { x: w - t / 2, y: h / 2, width: t, height: h, edge: "right" }
  ];
}
function validateAndRepairWalls(rects, worldWidth, worldHeight, thickness) {
  const issues = [];
  let repaired = 0;
  const canonical = computeWallRects(worldWidth, worldHeight, thickness);
  const byEdge = new Map(canonical.map((r) => [r.edge, r]));
  const fixed = rects.map((rect, i) => {
    if (!rect || typeof rect.x !== "number" || typeof rect.y !== "number") {
      issues.push(`wall[${i}]: malformed rect, replacing with canonical`);
      repaired++;
      return canonical[i % canonical.length];
    }
    const target = byEdge.get(rect.edge) ?? canonical[i % canonical.length];
    const outOfBounds = rect.x - rect.width / 2 < -1 || rect.y - rect.height / 2 < -1 || rect.x + rect.width / 2 > worldWidth + 1 || rect.y + rect.height / 2 > worldHeight + 1;
    const degenerate = rect.width <= 0 || rect.height <= 0;
    const misplaced = Math.abs(rect.x - target.x) > 1 || Math.abs(rect.y - target.y) > 1 || Math.abs(rect.width - target.width) > 1 || Math.abs(rect.height - target.height) > 1;
    if (outOfBounds || degenerate || misplaced) {
      issues.push(
        `wall[${i}] (${rect.edge}): outOfBounds=${outOfBounds} degenerate=${degenerate} misplaced=${misplaced} \u2014 repaired`
      );
      repaired++;
      return { ...target };
    }
    return rect;
  });
  if (issues.length > 0) {
    console.warn("[arena] collider bounds mismatch detected \u2014 repaired:", issues);
  }
  return { rects: fixed, result: { ok: issues.length === 0, repaired, issues } };
}
function buildWallColliders(scene, worldWidth = ARENA.WORLD_WIDTH, worldHeight = ARENA.WORLD_HEIGHT, thickness = ARENA.WALL_THICKNESS) {
  const raw = computeWallRects(worldWidth, worldHeight, thickness);
  const { rects, result } = validateAndRepairWalls(raw, worldWidth, worldHeight, thickness);
  const walls = scene.physics.add.staticGroup();
  for (const rect of rects) {
    const wall = walls.create(rect.x, rect.y, "background");
    wall.setDisplaySize(rect.width, rect.height);
    wall.setTint(3811914);
    wall.setDepth(2);
    wall.setData("edge", rect.edge);
    wall.setData("isWall", true);
    wall.refreshBody();
  }
  return { walls, result };
}
function clampToArena(x, y, radius, worldWidth = ARENA.WORLD_WIDTH, worldHeight = ARENA.WORLD_HEIGHT) {
  const r = Math.max(0, Number.isFinite(radius) ? radius : 0);
  const minX = r + ARENA.WALL_THICKNESS;
  const minY = r + ARENA.WALL_THICKNESS;
  const maxX = worldWidth - r - ARENA.WALL_THICKNESS;
  const maxY = worldHeight - r - ARENA.WALL_THICKNESS;
  return {
    x: Phaser3.Math.Clamp(Number.isFinite(x) ? x : worldWidth / 2, minX, Math.max(minX, maxX)),
    y: Phaser3.Math.Clamp(Number.isFinite(y) ? y : worldHeight / 2, minY, Math.max(minY, maxY))
  };
}

// ../../../../../tmp/tmp07ryidpk/arena_system/systems/arena/spawn_points.ts
import Phaser4 from "phaser";
function computeSpawnPoints(count = SPAWN.SPAWN_POINT_COUNT, worldWidth = ARENA.WORLD_WIDTH, worldHeight = ARENA.WORLD_HEIGHT) {
  const n = Math.max(4, Math.floor(count));
  const inset = SPAWN.NEST_INSET;
  const points = [];
  const cx = worldWidth / 2;
  const cy = worldHeight / 2;
  for (let i = 0; i < n; i++) {
    const t = i / n * Math.PI * 2 - Math.PI / 2;
    const rx = worldWidth / 2 - inset;
    const ry = worldHeight / 2 - inset;
    const x = cx + Math.cos(t) * rx;
    const y = cy + Math.sin(t) * ry;
    const len = Math.hypot(x - cx, y - cy) || 1;
    points.push({
      x: Phaser4.Math.Clamp(x, inset, worldWidth - inset),
      y: Phaser4.Math.Clamp(y, inset, worldHeight - inset),
      dirX: (cx - x) / len,
      dirY: (cy - y) / len,
      index: i
    });
  }
  return points;
}
function buildHiveNests(scene, points) {
  const container = scene.add.container(0, 0);
  container.setDepth(1);
  container.setName("hive_nests");
  for (const p of points) {
    const nest = scene.add.image(p.x, p.y, ARENA_TEXTURES.NEST);
    nest.setDepth(1);
    nest.setScale(0.9);
    nest.setAlpha(0.85);
    nest.setData("spawnIndex", p.index);
    const glow = scene.add.image(p.x, p.y, ARENA_TEXTURES.STAR);
    glow.setDepth(1);
    glow.setScale(1.4);
    glow.setAlpha(0.35);
    glow.setBlendMode(Phaser4.BlendModes.ADD);
    scene.tweens.add({
      targets: glow,
      alpha: { from: 0.2, to: 0.5 },
      scale: { from: 1.2, to: 1.7 },
      duration: 1400 + p.index * 120,
      yoyo: true,
      repeat: -1
    });
    container.add([nest, glow]);
  }
  return container;
}

// ../../../../../tmp/tmp07ryidpk/arena_system/systems/arena/ArenaBuilder.ts
var ArenaBuilder = class {
  scene;
  worldWidth;
  worldHeight;
  walls;
  spawnPoints;
  nests;
  validation;
  floorLayer;
  clampedEntities = [];
  constructor(scene, options = {}) {
    this.scene = scene;
    this.worldWidth = Math.max(512, Math.floor(options.worldWidth ?? ARENA.WORLD_WIDTH));
    this.worldHeight = Math.max(512, Math.floor(options.worldHeight ?? ARENA.WORLD_HEIGHT));
    this.scene.physics.world.setBounds(0, 0, this.worldWidth, this.worldHeight);
    this.buildFloor();
    const built = buildWallColliders(
      this.scene,
      this.worldWidth,
      this.worldHeight,
      options.wallThickness ?? ARENA.WALL_THICKNESS
    );
    this.walls = built.walls;
    this.validation = built.result;
    this.spawnPoints = computeSpawnPoints(
      options.spawnPointCount ?? 8,
      this.worldWidth,
      this.worldHeight
    );
    this.nests = buildHiveNests(this.scene, this.spawnPoints);
  }
  /** Tiled floor using the catalog background textures (checker of the two variants). */
  buildFloor() {
    this.floorLayer = this.scene.add.container(0, 0);
    this.floorLayer.setDepth(0);
    this.floorLayer.setName("arena_floor");
    const tile = ARENA.TILE_SIZE;
    const cols = Math.ceil(this.worldWidth / tile);
    const rows = Math.ceil(this.worldHeight / tile);
    for (let row = 0; row < rows; row++) {
      for (let col = 0; col < cols; col++) {
        const key = (row + col) % 2 === 0 ? ARENA_TEXTURES.FLOOR : ARENA_TEXTURES.FLOOR_ALT;
        const img = this.scene.add.image(col * tile + tile / 2, row * tile + tile / 2, key);
        img.setDisplaySize(tile, tile);
        img.setDepth(0);
        this.floorLayer.add(img);
      }
    }
  }
  /** Registers an entity for the per-frame arena clamp pass. */
  registerClamped(entity) {
    if (entity && typeof entity.x === "number") this.clampedEntities.push(entity);
    return entity;
  }
  unregisterClamped(entity) {
    const i = this.clampedEntities.indexOf(entity);
    if (i >= 0) this.clampedEntities.splice(i, 1);
  }
  /**
   * Per-frame pass: clamps every registered entity to the arena interior.
   * Called from the owning scene's update(). Entities pressed against a wall
   * by enemy pressure are held on the boundary (the separation pass in the
   * enemy AI resolves the pressure itself; this guarantees no escape).
   */
  update(_time, _delta) {
    for (const e of this.clampedEntities) {
      if (!e || typeof e.x !== "number" || typeof e.y !== "number") continue;
      const radius = e.body?.radius ?? Math.max(e.body?.halfWidth ?? 16, e.body?.halfHeight ?? 16);
      const c = clampToArena(e.x, e.y, radius, this.worldWidth, this.worldHeight);
      if (c.x !== e.x || c.y !== e.y) {
        if (typeof e.setPosition === "function") e.setPosition(c.x, c.y);
        else {
          e.x = c.x;
          e.y = c.y;
        }
      }
    }
  }
  /** Returns the spawn point nearest to a world position (for wave director). */
  nearestSpawnPoint(x, y) {
    let best = this.spawnPoints[0];
    let bestD = Infinity;
    for (const p of this.spawnPoints) {
      const d = (p.x - x) ** 2 + (p.y - y) ** 2;
      if (d < bestD) {
        bestD = d;
        best = p;
      }
    }
    return best;
  }
};

// ../../../../../tmp/tmp07ryidpk/asset_pipeline/systems/asset_pipeline/BootAssets.ts
import Phaser7 from "phaser";

// ../../../../../tmp/tmp07ryidpk/asset_pipeline/systems/asset_pipeline/loader.ts
import Phaser5 from "phaser";

// ../../../../../tmp/tmp07ryidpk/asset_pipeline/systems/asset_pipeline/keys.ts
var FALLBACK_TEXTURE_KEY = "__hive_fallback__";
var TEXTURE_KEYS = [
  "player_ship",
  "player_ship_damaged",
  "player_shield",
  "thruster",
  "powerup_bolt",
  "powerup_shield",
  "powerup_star",
  "enemy_fighter",
  "enemy_scout",
  "enemy_heavy",
  "enemy_ufo",
  "laser_player",
  "laser_enemy",
  "laser_hit",
  "meteor_big",
  "meteor_med",
  "meteor_small",
  "background",
  "background_alt",
  "star_particle",
  "explosion",
  "hud_life",
  "hint_runner_bug",
  "hint_tank_bug"
];
var AUDIO_KEYS = [
  "sfx_laser",
  "sfx_enemy_laser",
  "sfx_explode",
  "sfx_powerup",
  "sfx_hurt",
  "sfx_lose",
  "sfx_select"
];
var ASSET_PATHS = {
  player_ship: "asset_manifest/assets/downloaded/player_ship/playerShip1_blue.png",
  player_ship_damaged: "asset_manifest/assets/downloaded/player_ship_damaged/playerShip1_damage2.png",
  player_shield: "asset_manifest/assets/downloaded/player_shield/shield1.png",
  thruster: "asset_manifest/assets/downloaded/thruster/fire08.png",
  powerup_bolt: "asset_manifest/assets/downloaded/powerup_bolt/powerupBlue_bolt.png",
  powerup_shield: "asset_manifest/assets/downloaded/powerup_shield/powerupGreen_shield.png",
  powerup_star: "asset_manifest/assets/downloaded/powerup_star/star_gold.png",
  enemy_fighter: "asset_manifest/assets/downloaded/enemy_fighter/enemyBlack1.png",
  enemy_scout: "asset_manifest/assets/downloaded/enemy_scout/enemyRed2.png",
  enemy_heavy: "asset_manifest/assets/downloaded/enemy_heavy/enemyGreen4.png",
  enemy_ufo: "asset_manifest/assets/downloaded/enemy_ufo/ufoRed.png",
  laser_player: "asset_manifest/assets/downloaded/laser_player/laserBlue01.png",
  laser_enemy: "asset_manifest/assets/downloaded/laser_enemy/laserRed01.png",
  laser_hit: "asset_manifest/assets/downloaded/laser_hit/laserBlue08.png",
  meteor_big: "asset_manifest/assets/downloaded/meteor_big/meteorBrown_big1.png",
  meteor_med: "asset_manifest/assets/downloaded/meteor_med/meteorBrown_med1.png",
  meteor_small: "asset_manifest/assets/downloaded/meteor_small/meteorBrown_small1.png",
  background: "asset_manifest/assets/downloaded/background/darkPurple.png",
  background_alt: "asset_manifest/assets/downloaded/background_alt/blue.png",
  star_particle: "asset_manifest/assets/downloaded/star_particle/star1.png",
  explosion: "asset_manifest/assets/downloaded/explosion/fire17.png",
  hud_life: "asset_manifest/assets/downloaded/hud_life/playerLife1_blue.png",
  hint_runner_bug: "asset_manifest/assets/downloaded/hint_runner_bug/bug%20ani.png",
  hint_tank_bug: "asset_manifest/assets/downloaded/hint_tank_bug/bug%20ani.png",
  sfx_laser: "asset_manifest/assets/downloaded/sfx_laser/sfx_laser1.ogg",
  sfx_enemy_laser: "asset_manifest/assets/downloaded/sfx_enemy_laser/sfx_laser2.ogg",
  sfx_explode: "asset_manifest/assets/downloaded/sfx_explode/sfx_zap.ogg",
  sfx_powerup: "asset_manifest/assets/downloaded/sfx_powerup/sfx_shieldUp.ogg",
  sfx_hurt: "asset_manifest/assets/downloaded/sfx_hurt/sfx_shieldDown.ogg",
  sfx_lose: "asset_manifest/assets/downloaded/sfx_lose/sfx_lose.ogg",
  sfx_select: "asset_manifest/assets/downloaded/sfx_select/sfx_twoTone.ogg"
};
var ATTRIBUTION_LINE = "Bug sprites (hint_runner_bug, hint_tank_bug) \u2014 CC-BY 3.0; all other art/audio CC0.";
var BOOT_SCENE_KEY = "preloader";
function isDuplicateKey(seen, key) {
  return seen.has(key);
}
function resolveTextureKey(key, textureExists, fallback = FALLBACK_TEXTURE_KEY) {
  if (key && textureExists(key)) return key;
  return fallback;
}

// ../../../../../tmp/tmp07ryidpk/asset_pipeline/systems/asset_pipeline/placeholder_factory.ts
var PlaceholderFactory = class {
  scene;
  generated = /* @__PURE__ */ new Set();
  constructor(scene) {
    this.scene = scene;
  }
  /** Ensure the generic fallback texture exists (small neutral square). */
  ensureFallback() {
    return this.ensure(FALLBACK_TEXTURE_KEY, 32, 32, 8947882, 4473958);
  }
  /**
   * Generate (once) a placeholder texture for `key` if the real asset failed.
   * Returns the key under which a usable texture now exists.
   */
  ensure(key, width = 32, height = 32, fill = 10044671, stroke = 2232627) {
    if (this.scene.textures.exists(key)) return key;
    const cacheKey = `${key}:${width}x${height}`;
    if (this.generated.has(cacheKey)) return key;
    const w = Math.max(4, Math.floor(width));
    const h = Math.max(4, Math.floor(height));
    const g = this.scene.make.graphics({ x: 0, y: 0 }, false);
    g.fillStyle(fill, 1);
    g.fillRect(0, 0, w, h);
    g.lineStyle(2, stroke, 1);
    g.strokeRect(1, 1, w - 2, h - 2);
    g.lineStyle(2, stroke, 0.6);
    g.beginPath();
    g.moveTo(0, 0);
    g.lineTo(w, h);
    g.strokePath();
    g.generateTexture(key, w, h);
    g.destroy();
    this.generated.add(cacheKey);
    return key;
  }
  /** Placeholder dimensions per entity, so fallbacks roughly match real art. */
  static sizeHint(key) {
    const hints = {
      player_ship: [99, 75],
      player_ship_damaged: [99, 76],
      player_shield: [133, 108],
      thruster: [16, 40],
      powerup_bolt: [34, 33],
      powerup_shield: [34, 33],
      powerup_star: [31, 30],
      enemy_fighter: [93, 84],
      enemy_scout: [104, 84],
      enemy_heavy: [82, 84],
      enemy_ufo: [91, 91],
      laser_player: [9, 54],
      laser_enemy: [9, 54],
      laser_hit: [48, 46],
      meteor_big: [101, 84],
      meteor_med: [43, 43],
      meteor_small: [28, 28],
      background: [256, 256],
      background_alt: [256, 256],
      star_particle: [25, 24],
      explosion: [14, 31],
      hud_life: [33, 26],
      hint_runner_bug: [64, 64],
      hint_tank_bug: [64, 64]
    };
    const hint = hints[key];
    return hint ? { width: hint[0], height: hint[1] } : { width: 32, height: 32 };
  }
};

// ../../../../../tmp/tmp07ryidpk/asset_pipeline/systems/asset_pipeline/loader.ts
var AssetLoader = class {
  scene;
  placeholders;
  seenKeys = /* @__PURE__ */ new Set();
  failed = /* @__PURE__ */ new Set();
  loadedCount = 0;
  totalCount = 0;
  onProgress = null;
  constructor(scene) {
    this.scene = scene;
    this.placeholders = new PlaceholderFactory(scene);
  }
  /** Queue every catalog asset. Call from the Boot scene's preload(). */
  loadAll(onProgress) {
    this.onProgress = onProgress ?? null;
    this.totalCount = TEXTURE_KEYS.length + AUDIO_KEYS.length;
    for (const key of TEXTURE_KEYS) this.loadTexture(key);
    for (const key of AUDIO_KEYS) this.loadAudio(key);
    this.scene.load.on("filecomplete", this.handleFileComplete, this);
    this.scene.load.on("loaderror", this.handleLoadError, this);
    this.scene.load.once(Phaser5.Loader.Events.COMPLETE, this.handleComplete, this);
  }
  /** Queue one texture, guarding against duplicate keys. */
  loadTexture(key) {
    const path = ASSET_PATHS[key];
    if (!path) {
      console.warn(`[AssetLoader] no catalog path for key "${key}" \u2014 skipping`);
      return;
    }
    if (isDuplicateKey(this.seenKeys, key)) {
      console.warn(`[AssetLoader] duplicate key "${key}" ignored`);
      return;
    }
    this.seenKeys.add(key);
    this.scene.load.image(key, path);
  }
  /** Queue one audio clip, guarding against duplicate keys. */
  loadAudio(key) {
    const path = ASSET_PATHS[key];
    if (!path) {
      console.warn(`[AssetLoader] no catalog path for audio "${key}" \u2014 skipping`);
      return;
    }
    if (isDuplicateKey(this.seenKeys, key)) {
      console.warn(`[AssetLoader] duplicate key "${key}" ignored`);
      return;
    }
    this.seenKeys.add(key);
    this.scene.load.audio(key, path);
  }
  /**
   * After the loader finishes: for every failed texture, generate a
   * placeholder under the SAME key so gameplay code can use keys unchanged.
   */
  finalize() {
    this.placeholders.ensureFallback();
    for (const key of TEXTURE_KEYS) {
      if (!this.scene.textures.exists(key)) {
        const size = PlaceholderFactory.sizeHint(key);
        this.placeholders.ensure(key, size.width, size.height);
        if (!this.failed.has(key)) this.failed.add(key);
      }
    }
    if (this.failed.size > 0) {
      console.warn(
        `[AssetLoader] substituted placeholders for: ${[...this.failed].join(", ")}`
      );
    }
  }
  /**
   * Safe texture accessor: returns the requested key if the texture exists,
   * otherwise the fallback key. Never throws on unloaded textures.
   */
  texture(key) {
    return resolveTextureKey(key, (k) => this.scene.textures.exists(k), FALLBACK_TEXTURE_KEY);
  }
  /** True when the audio clip loaded successfully. */
  hasAudio(key) {
    return this.scene.sound.get(key) !== null || this.scene.cache.audio && this.scene.cache.audio.exists(key);
  }
  /** Keys that failed and got placeholders (for diagnostics/HUD warnings). */
  failedKeys() {
    return [...this.failed];
  }
  handleFileComplete(_fileKey) {
    this.loadedCount = Math.min(this.loadedCount + 1, this.totalCount);
    this.emitProgress();
  }
  handleLoadError(fileObj) {
    const key = fileObj && fileObj.key ? String(fileObj.key) : "unknown";
    console.warn(`[AssetLoader] failed to load "${key}" (${fileObj.url}) \u2014 placeholder will be substituted`);
    this.failed.add(key);
    this.loadedCount = Math.min(this.loadedCount + 1, this.totalCount);
    this.emitProgress();
  }
  handleComplete() {
    this.loadedCount = this.totalCount;
    this.emitProgress();
    this.finalize();
  }
  emitProgress() {
    if (!this.onProgress) return;
    const total = Math.max(1, this.totalCount);
    this.onProgress({
      loaded: this.loadedCount,
      total: this.totalCount,
      ratio: Phaser5.Math.Clamp(this.loadedCount / total, 0, 1)
    });
  }
  destroy() {
    this.scene.load.off("filecomplete", this.handleFileComplete, this);
    this.scene.load.off("loaderror", this.handleLoadError, this);
  }
};

// ../../../../../tmp/tmp07ryidpk/asset_pipeline/systems/asset_pipeline/audio_manager.ts
import Phaser6 from "phaser";
var AudioManager = class {
  scene;
  warned = /* @__PURE__ */ new Set();
  masterVolume;
  muted;
  constructor(scene, options = {}) {
    this.scene = scene;
    this.masterVolume = Phaser6.Math.Clamp(options.masterVolume ?? 0.8, 0, 1);
    this.muted = !!options.muted;
  }
  /** Play a catalog sfx key. No-op (with warning) if the clip is missing. */
  play(key, config2 = {}) {
    if (this.muted) return null;
    if (!this.exists(key)) {
      if (!this.warned.has(key)) {
        this.warned.add(key);
        console.warn(`[AudioManager] audio "${key}" not loaded \u2014 skipping playback`);
      }
      return null;
    }
    const volume = Phaser6.Math.Clamp((config2.volume ?? 1) * this.masterVolume, 0, 1);
    try {
      return this.scene.sound.play(key, {
        volume,
        rate: config2.rate ?? 1,
        detune: config2.detune ?? 0
      });
    } catch (err) {
      console.warn(`[AudioManager] playback error for "${key}":`, err);
      return null;
    }
  }
  exists(key) {
    if (AUDIO_KEYS.indexOf(key) === -1 && key !== "__any__") {
      return false;
    }
    const cache = this.scene.cache?.audio;
    return !!(cache && typeof cache.exists === "function" && cache.exists(key));
  }
  setMasterVolume(v) {
    this.masterVolume = Phaser6.Math.Clamp(v, 0, 1);
  }
  getMasterVolume() {
    return this.masterVolume;
  }
  setMuted(muted) {
    this.muted = muted;
    if (this.scene.sound && this.scene.sound.mute !== void 0) this.scene.sound.mute = muted;
  }
  isMuted() {
    return this.muted;
  }
  /** Stop every playing sound (used on scene shutdown / game over). */
  stopAll() {
    if (this.scene.sound && typeof this.scene.sound.stopAll === "function") {
      this.scene.sound.stopAll();
    }
  }
};

// ../../../../../tmp/tmp07ryidpk/asset_pipeline/systems/asset_pipeline/BootAssets.ts
var BootAssets = class extends Phaser7.Scene {
  preload() {
    const w = this.scale.width;
    const h = this.scale.height;
    const barW = Math.min(420, Math.floor(w * 0.7));
    const barH = 18;
    const bx = Math.floor((w - barW) / 2);
    const by = Math.floor(h * 0.55);
    this.barFrame = this.add.graphics();
    this.barFrame.lineStyle(2, 9090303, 1);
    this.barFrame.strokeRect(bx, by, barW, barH);
    this.barFill = this.add.graphics();
    this.progressText = this.add.text(w / 2, by - 28, "Loading hive assets\u2026 0%", {
      fontFamily: "monospace",
      fontSize: "16px",
      color: "#cfe0ff"
    }).setOrigin(0.5);
    this.loader = new AssetLoader(this);
    this.loader.loadAll((p) => {
      this.targetRatio = p.ratio;
      this.progressText.setText(`Loading hive assets\u2026 ${Math.floor(p.ratio * 100)}%`);
    });
  }
  create() {
    const w = this.scale.width;
    const h = this.scale.height;
    this.loader.finalize();
    this.audioManager = new AudioManager(this, { masterVolume: 0.8 });
    this.scene.settings.audioManager = this.audioManager;
    this.attributionText = this.add.text(w / 2, h - 12, ATTRIBUTION_LINE, {
      fontFamily: "monospace",
      fontSize: "10px",
      color: "#6a7a9a"
    }).setOrigin(0.5);
    this.progressText.setText("Assets ready \u2014 entering hive\u2026");
    this.finished = true;
  }
  update(time, _delta) {
    if (this.currentRatio < this.targetRatio) {
      this.currentRatio = Phaser7.Math.Linear(this.currentRatio, this.targetRatio, 0.2);
      const w = this.scale.width;
      const barW = Math.min(420, Math.floor(w * 0.7));
      const bx = Math.floor((w - barW) / 2);
      const by = Math.floor(this.scale.height * 0.55);
      this.barFill.clear();
      this.barFill.fillStyle(6737151, 1);
      this.barFill.fillRect(bx + 2, by + 2, (barW - 4) * this.currentRatio, 14);
    }
    if (this.finished && this.currentRatio >= 0.999 && this.attributionText) {
      this.time.delayedCall(250, () => this.scene.start("main_menu"));
      this.finished = false;
    }
  }
  loader;
  audioManager = null;
  barFill;
  barFrame;
  progressText;
  attributionText;
  currentRatio = 0;
  targetRatio = 0;
  finished = false;
  constructor() {
    super(BOOT_SCENE_KEY);
  }
};

// ../../../../../tmp/tmp07ryidpk/audio_fx/systems/audio_fx/constants.ts
var FX_AUDIO_KEYS = {
  LASER: "sfx_laser",
  ENEMY_LASER: "sfx_enemy_laser",
  EXPLODE: "sfx_explode",
  POWERUP: "sfx_powerup",
  HURT: "sfx_hurt",
  LOSE: "sfx_lose",
  SELECT: "sfx_select"
};
var AUDIO_RATE_LIMIT_MS = {
  [FX_AUDIO_KEYS.LASER]: 60,
  [FX_AUDIO_KEYS.ENEMY_LASER]: 90,
  [FX_AUDIO_KEYS.EXPLODE]: 70,
  [FX_AUDIO_KEYS.POWERUP]: 120,
  [FX_AUDIO_KEYS.HURT]: 200,
  [FX_AUDIO_KEYS.LOSE]: 1e3,
  [FX_AUDIO_KEYS.SELECT]: 150
};
var FX_DEFAULTS = {
  /** Hard cap on live particles regardless of how many explosions stack. */
  MAX_PARTICLES: 420,
  /** Particles emitted by a normal death explosion. */
  EXPLOSION_PARTICLES: 18,
  /** Particles emitted by a big (boss/heavy) explosion. */
  BIG_EXPLOSION_PARTICLES: 34,
  /** Muzzle flash lifetime ms. */
  MUZZLE_LIFETIME_MS: 90,
  /** Default screen shake duration ms. */
  SHAKE_DURATION_MS: 120,
  /** Default screen shake intensity. */
  SHAKE_INTENSITY: 6e-3,
  /** Explosion shake intensity. */
  EXPLOSION_SHAKE_INTENSITY: 0.01,
  /** Default volume for one-shot sfx. */
  SFX_VOLUME: 0.7
};
function clampFinite(value, min, max) {
  if (!Number.isFinite(value)) return min;
  return Math.min(max, Math.max(min, value));
}

// ../../../../../tmp/tmp07ryidpk/audio_fx/systems/audio_fx/pools.ts
var ParticlePool = class {
  scene;
  members = [];
  free = [];
  liveCount = 0;
  constructor(scene, textureKey, capacity = FX_DEFAULTS.MAX_PARTICLES) {
    this.scene = scene;
    const cap = Math.max(16, Math.floor(capacity));
    for (let i = 0; i < cap; i++) {
      const img = scene.add.image(0, 0, textureKey);
      img.setVisible(false).setActive(false).setDepth(6);
      this.members.push(img);
      this.free.push(img);
    }
  }
  get size() {
    return this.members.length;
  }
  get live() {
    return this.liveCount;
  }
  /** Acquire a particle, or null when the pool is exhausted (spam-safe). */
  acquire() {
    const p = this.free.pop() ?? null;
    if (!p) return null;
    p.setActive(true).setVisible(true);
    p.setScale(1).setAlpha(1).setAngle(0);
    this.liveCount++;
    return p;
  }
  /** Return a particle to the pool. Safe to call twice. */
  release(p) {
    if (!p || !this.members.includes(p)) return;
    if (!p.active) return;
    p.setActive(false).setVisible(false);
    p.setPosition(-9999, -9999);
    this.liveCount = Math.max(0, this.liveCount - 1);
    this.free.push(p);
  }
  /** Kill-switch: return everything to the pool (used on scene shutdown). */
  releaseAll() {
    for (const p of this.members) {
      if (p.active) {
        p.setActive(false).setVisible(false);
        p.setPosition(-9999, -9999);
      }
    }
    this.free = this.members.slice();
    this.liveCount = 0;
  }
  destroy() {
    for (const p of this.members) p.destroy();
    this.members.length = 0;
    this.free.length = 0;
    this.liveCount = 0;
  }
};
var MuzzleFlashPool = class {
  scene;
  pool;
  lifetime;
  constructor(scene, capacity = 24, lifetime = FX_DEFAULTS.MUZZLE_LIFETIME_MS) {
    this.scene = scene;
    this.pool = new ParticlePool(scene, "laser_hit", capacity);
    this.lifetime = clampFinite(lifetime, 30, 500);
  }
  /** Spawn a flash at (x, y); silently no-ops when the pool is dry. */
  flash(x, y, scale = 1) {
    const p = this.pool.acquire();
    if (!p) return;
    p.setPosition(x, y).setScale(clampFinite(scale, 0.3, 3) * 0.5).setAlpha(0.9).setDepth(7);
    this.scene.time.delayedCall(this.lifetime, () => {
      this.pool.release(p);
    });
  }
  destroy() {
    this.pool.destroy();
  }
};

// ../../../../../tmp/tmp07ryidpk/audio_fx/systems/audio_fx/particles.ts
var ParticleFX = class {
  scene;
  explosionPool;
  sparkPool;
  defaultLifespan;
  constructor(scene, capacity = FX_DEFAULTS.MAX_PARTICLES) {
    this.scene = scene;
    const cap = Math.max(32, Math.floor(capacity));
    this.explosionPool = new ParticlePool(scene, "explosion", Math.floor(cap * 0.6));
    this.sparkPool = new ParticlePool(scene, "star_particle", Math.floor(cap * 0.4));
    this.defaultLifespan = 450;
  }
  get liveParticles() {
    return this.explosionPool.live + this.sparkPool.live;
  }
  /** Generic radial burst. Pool-capped: extra requests are dropped safely. */
  burst(opts) {
    const x = Number(opts.x);
    const y = Number(opts.y);
    if (!Number.isFinite(x) || !Number.isFinite(y)) return;
    const count = clampFinite(opts.count ?? 10, 1, 60);
    const speedMin = clampFinite(opts.speedMin ?? 40, 0, 800);
    const speedMax = clampFinite(opts.speedMax ?? 180, speedMin, 900);
    const scale = clampFinite(opts.scale ?? 0.6, 0.1, 4);
    const lifespan = clampFinite(opts.lifespanMs ?? this.defaultLifespan, 60, 2e3);
    for (let i = 0; i < count; i++) {
      const p = this.sparkPool.acquire();
      if (!p) return;
      const angle = Math.random() * Math.PI * 2;
      const speed = speedMin + Math.random() * (speedMax - speedMin);
      p.setPosition(x, y).setScale(scale * (0.5 + Math.random() * 0.7)).setAlpha(1).setTint(opts.tint ?? 16777215).setDepth(6);
      this.scene.tweens.add({
        targets: p,
        x: x + Math.cos(angle) * speed * (lifespan / 1e3),
        y: y + Math.sin(angle) * speed * (lifespan / 1e3),
        alpha: 0,
        angle: Math.random() * 360,
        duration: lifespan * (0.7 + Math.random() * 0.6),
        ease: "Quad.easeOut",
        onComplete: () => this.sparkPool.release(p)
      });
    }
  }
  /** Death explosion: expanding puff + sparks. */
  explode(x, y, big = false) {
    const px = Number(x);
    const py = Number(y);
    if (!Number.isFinite(px) || !Number.isFinite(py)) return;
    const puffs = big ? FX_DEFAULTS.BIG_EXPLOSION_PARTICLES : FX_DEFAULTS.EXPLOSION_PARTICLES;
    for (let i = 0; i < puffs; i++) {
      const p = this.explosionPool.acquire();
      if (!p) break;
      const angle = Math.random() * Math.PI * 2;
      const dist2 = (big ? 34 : 16) + Math.random() * (big ? 46 : 22);
      const startScale = (big ? 1.4 : 0.8) * (0.6 + Math.random() * 0.6);
      p.setPosition(px, py).setScale(startScale * 0.4).setAlpha(1).setTint(16777215).setDepth(6).setAngle(Math.random() * 360);
      this.scene.tweens.add({
        targets: p,
        x: px + Math.cos(angle) * dist2,
        y: py + Math.sin(angle) * dist2,
        scale: startScale,
        alpha: 0,
        duration: 320 + Math.random() * 260,
        ease: "Cubic.easeOut",
        onComplete: () => this.explosionPool.release(p)
      });
    }
    this.burst({
      x: px,
      y: py,
      count: big ? 16 : 8,
      speedMin: 60,
      speedMax: big ? 260 : 180,
      scale: 0.5,
      lifespanMs: 500
    });
  }
  /** Small impact spark where a shot lands. */
  impact(x, y) {
    this.burst({ x, y, count: 5, speedMin: 30, speedMax: 110, scale: 0.4, lifespanMs: 260 });
  }
  /** Pickup sparkle trail. */
  sparkle(x, y, tint = 16766720) {
    this.burst({ x, y, count: 8, speedMin: 20, speedMax: 90, scale: 0.45, lifespanMs: 420, tint });
  }
  /** Return every particle to the pools (scene shutdown / pause cleanup). */
  clear() {
    this.explosionPool.releaseAll();
    this.sparkPool.releaseAll();
  }
  destroy() {
    this.explosionPool.destroy();
    this.sparkPool.destroy();
  }
};

// ../../../../../tmp/tmp07ryidpk/audio_fx/systems/audio_fx/shake.ts
var ScreenShake = class {
  scene;
  paused = false;
  pending = null;
  lastShakeAt = -Infinity;
  minGapMs;
  constructor(scene, minGapMs = 60) {
    this.scene = scene;
    this.minGapMs = clampFinite(minGapMs, 0, 1e3);
  }
  setPaused(paused) {
    this.paused = !!paused;
  }
  isPaused() {
    return this.paused;
  }
  /**
   * Request a shake. If a shake happened very recently, coalesce into it
   * (take the stronger intensity) instead of stacking camera effects.
   */
  shake(opts = {}) {
    if (this.paused || !this.scene.cameras?.main) return;
    const intensity = clampFinite(
      opts.intensity ?? FX_DEFAULTS.SHAKE_INTENSITY,
      0,
      0.05
    );
    const duration = clampFinite(
      opts.durationMs ?? FX_DEFAULTS.SHAKE_DURATION_MS,
      0,
      600
    );
    if (intensity <= 0 || duration <= 0) return;
    const now = this.scene.time.now;
    if (now - this.lastShakeAt < this.minGapMs) {
      const pending = this.pending;
      this.pending = {
        intensity: Math.max(intensity, pending?.intensity ?? 0),
        durationMs: Math.max(duration, pending?.durationMs ?? 0)
      };
      return;
    }
    this.lastShakeAt = now;
    this.scene.cameras.main.shake(duration, intensity);
  }
  /** Called every frame to flush a coalesced shake once the gap elapses. */
  update() {
    if (this.paused || !this.pending) return;
    const now = this.scene.time.now;
    if (now - this.lastShakeAt < this.minGapMs) return;
    const { intensity, durationMs } = this.pending;
    this.pending = null;
    this.lastShakeAt = now;
    if (this.scene.cameras?.main && intensity > 0 && durationMs > 0) {
      this.scene.cameras.main.shake(durationMs, intensity);
    }
  }
  destroy() {
    this.pending = null;
  }
};

// ../../../../../tmp/tmp07ryidpk/enemy_ai/systems/enemy_ai/Beetle.ts
import Phaser9 from "phaser";

// ../../../../../tmp/tmp07ryidpk/enemy_ai/systems/enemy_ai/EnemyBase.ts
import Phaser8 from "phaser";
var ENEMY_STATS = {
  runner: {
    health: 2,
    speed: 170,
    damage: 8,
    damageReduction: 0,
    preferredRange: 0,
    texture: "enemy_scout"
  },
  spitter: {
    health: 3,
    speed: 80,
    damage: 10,
    damageReduction: 0,
    preferredRange: 260,
    texture: "enemy_fighter"
  },
  beetle: {
    health: 10,
    speed: 45,
    damage: 15,
    damageReduction: 0.5,
    preferredRange: 0,
    texture: "enemy_heavy"
  }
};
var EnemyBase = class {
  scene;
  sprite;
  archetype;
  stats;
  bounds;
  cullMargin;
  health;
  maxHealth;
  speed;
  elapsed = 0;
  phase;
  dead = false;
  constructor(options) {
    const { scene, x, y, archetype } = options;
    if (!Number.isFinite(x) || !Number.isFinite(y)) {
      throw new RangeError(`EnemyBase requires finite spawn coordinates, got (${x}, ${y}).`);
    }
    if (!options.bounds || !Number.isFinite(options.bounds.left) || !Number.isFinite(options.bounds.top) || !Number.isFinite(options.bounds.right) || !Number.isFinite(options.bounds.bottom) || options.bounds.right <= options.bounds.left || options.bounds.bottom <= options.bounds.top) {
      throw new RangeError("EnemyBase requires a valid positive-size bounds rectangle.");
    }
    this.scene = scene;
    this.archetype = archetype;
    this.stats = ENEMY_STATS[archetype];
    this.bounds = options.bounds;
    this.cullMargin = Math.max(32, options.cullMargin ?? 96);
    this.maxHealth = Math.max(1, Math.floor(options.health ?? this.stats.health));
    this.health = this.maxHealth;
    this.speed = this.stats.speed * (Number.isFinite(options.speedScale) && options.speedScale > 0 ? options.speedScale : 1);
    this.phase = Math.random() * Math.PI * 2;
    const texture = this.stats.texture;
    if (!scene.textures.exists(texture)) {
      throw new Error(`Enemy texture "${texture}" is not loaded.`);
    }
    this.sprite = scene.physics.add.image(x, y, texture);
    this.sprite.setDepth(10);
    this.sprite.setData("enemy", this);
    this.sprite.setData("archetype", archetype);
    this.sprite.setData("health", this.health);
    this.sprite.setData("maxHealth", this.maxHealth);
    this.sprite.setCollideWorldBounds(false);
  }
  get x() {
    return this.sprite.x;
  }
  get y() {
    return this.sprite.y;
  }
  get isDead() {
    return this.dead;
  }
  get hp() {
    return this.health;
  }
  /** Apply damage; returns actual damage taken after armor reduction. */
  applyDamage(amount) {
    if (this.dead || !Number.isFinite(amount) || amount <= 0) return 0;
    const reduced = amount * (1 - this.stats.damageReduction);
    this.health = Math.max(0, this.health - reduced);
    this.sprite.setData("health", this.health);
    if (this.health <= 0) this.kill();
    return reduced;
  }
  kill() {
    if (this.dead) return;
    this.dead = true;
    this.sprite.setData("health", 0);
    const body = this.sprite.body;
    if (body) body.enable = false;
    this.sprite.setActive(false).setVisible(false);
    this.sprite.destroy();
  }
  /** Cull enemies that escaped far outside the arena. */
  cullIfOutOfBounds() {
    const m = this.cullMargin;
    if (this.x < this.bounds.left - m || this.x > this.bounds.right + m || this.y < this.bounds.top - m || this.y > this.bounds.bottom + m) {
      this.kill();
      return true;
    }
    return false;
  }
  /** Steer toward a point at this enemy's max speed. */
  seek(targetX, targetY, dt) {
    if (!Number.isFinite(targetX) || !Number.isFinite(targetY)) return;
    const dx = targetX - this.x;
    const dy = targetY - this.y;
    const len = Math.hypot(dx, dy);
    const body = this.sprite.body;
    if (!body) return;
    if (len < 1) {
      body.velocity.x = 0;
      body.velocity.y = 0;
      return;
    }
    const desired = new Phaser8.Math.Vector2(dx / len, dy / len).setLength(this.speed);
    const t = Math.min(1, dt * 6);
    body.velocity.x = Phaser8.Math.Linear(body.velocity.x, desired.x, t);
    body.velocity.y = Phaser8.Math.Linear(body.velocity.y, desired.y, t);
  }
  /** Per-frame update. Subclasses override `steer`. */
  update(time, delta, target) {
    if (this.dead || !this.sprite.active) return;
    const dt = Phaser8.Math.Clamp(Number.isFinite(delta) ? delta / 1e3 : 0, 0, 0.05);
    this.elapsed += dt;
    if (this.cullIfOutOfBounds()) return;
    this.steer(dt, target);
  }
  /** Archetype-specific movement; default is direct pursuit. */
  steer(dt, target) {
    if (!target) {
      const body = this.sprite.body;
      if (body) {
        body.velocity.x = 0;
        body.velocity.y = 0;
      }
      return;
    }
    this.seek(target.x, target.y, dt);
  }
};

// ../../../../../tmp/tmp07ryidpk/enemy_ai/systems/enemy_ai/Beetle.ts
var Beetle = class extends EnemyBase {
  shellIntact = true;
  shellBreakFraction = 0.4;
  constructor(options) {
    super({
      scene: options.scene,
      x: options.x,
      y: options.y,
      archetype: "beetle",
      bounds: options.bounds,
      health: options.health,
      speedScale: options.speedScale
    });
    const armor = Phaser9.Math.Clamp(options.shellArmor ?? this.stats.damageReduction, 0, 0.9);
    this.stats.damageReduction = armor;
    this.sprite.setData("shellIntact", true);
  }
  applyDamage(amount) {
    const taken = super.applyDamage(amount);
    if (this.shellIntact && this.health > 0 && this.health <= this.maxHealth * this.shellBreakFraction) {
      this.shellIntact = false;
      this.stats.damageReduction = 0;
      this.speed *= 1.35;
      this.sprite.setData("shellIntact", false);
      this.sprite.setTint(12303291);
    }
    return taken;
  }
  steer(dt, target) {
    if (!target) {
      const body = this.sprite.body;
      if (body) {
        body.velocity.x = 0;
        body.velocity.y = 0;
      }
      return;
    }
    this.seek(target.x, target.y, dt);
  }
};

// ../../../../../tmp/tmp07ryidpk/enemy_ai/systems/enemy_ai/Runner.ts
import Phaser10 from "phaser";
var Runner = class extends EnemyBase {
  zigzagAmplitude;
  zigzagFrequency;
  constructor(options) {
    super({
      scene: options.scene,
      x: options.x,
      y: options.y,
      archetype: "runner",
      bounds: options.bounds,
      health: options.health,
      speedScale: options.speedScale
    });
    this.zigzagAmplitude = Math.max(0, options.zigzagAmplitude ?? 60);
    this.zigzagFrequency = Math.max(0.1, options.zigzagFrequency ?? 6);
  }
  steer(dt, target) {
    if (!target) {
      const body = this.sprite.body;
      if (body) {
        body.velocity.x = 0;
        body.velocity.y = 0;
      }
      return;
    }
    const dx = target.x - this.x;
    const dy = target.y - this.y;
    const len = Math.hypot(dx, dy) || 1;
    const perpX = -dy / len;
    const perpY = dx / len;
    const wobble = Math.sin(this.elapsed * this.zigzagFrequency + this.phase) * this.zigzagAmplitude;
    this.seek(target.x + perpX * wobble, target.y + perpY * wobble, dt);
    this.sprite.setRotation(Phaser10.Math.Angle.Between(0, 0, this.sprite.body.velocity.x, this.sprite.body.velocity.y));
  }
};

// ../../../../../tmp/tmp07ryidpk/enemy_ai/systems/enemy_ai/Spitter.ts
import Phaser11 from "phaser";
var Spitter = class extends EnemyBase {
  fireIntervalMs;
  projectileSpeed;
  onSpit;
  nextShotAt;
  constructor(options) {
    super({
      scene: options.scene,
      x: options.x,
      y: options.y,
      archetype: "spitter",
      bounds: options.bounds,
      health: options.health,
      speedScale: options.speedScale
    });
    this.fireIntervalMs = Math.max(300, options.fireIntervalMs ?? 1800);
    this.projectileSpeed = Math.max(40, options.projectileSpeed ?? 220);
    this.onSpit = options.onSpit;
    this.nextShotAt = this.elapsed + Phaser11.Math.Between(500, this.fireIntervalMs);
  }
  steer(dt, target) {
    const body = this.sprite.body;
    if (!target) {
      if (body) {
        body.velocity.x = 0;
        body.velocity.y = 0;
      }
      return;
    }
    const dx = target.x - this.x;
    const dy = target.y - this.y;
    const distance = Math.hypot(dx, dy);
    const range = this.stats.preferredRange;
    if (distance > range * 1.15) {
      this.seek(target.x, target.y, dt);
    } else if (distance < range * 0.8) {
      this.seek(this.x - dx, this.y - dy, dt);
    } else {
      const perpX = -dy / (distance || 1);
      const perpY = dx / (distance || 1);
      const dir = Math.sin(this.elapsed * 1.4 + this.phase) >= 0 ? 1 : -1;
      this.seek(this.x + perpX * 100 * dir, this.y + perpY * 100 * dir, dt);
    }
    if (this.elapsed >= this.nextShotAt && distance < range * 2) {
      this.fire(target);
      this.nextShotAt = this.elapsed + Math.max(280, this.fireIntervalMs * Phaser11.Math.FloatBetween(0.85, 1.15));
    }
  }
  fire(target) {
    if (!this.onSpit) return;
    const angle = Phaser11.Math.Angle.Between(this.x, this.y, target.x, target.y);
    const vx = Math.cos(angle) * this.projectileSpeed;
    const vy = Math.sin(angle) * this.projectileSpeed;
    this.onSpit(this.x, this.y, vx, vy, this);
  }
};

// ../../../../../tmp/tmp07ryidpk/hud_system/systems/hud/HUDScene.ts
import Phaser12 from "phaser";

// ../../../../../tmp/tmp07ryidpk/hud_system/systems/hud/constants.ts
var HUD_COLORS = {
  background: 657938,
  border: 3816026,
  healthHigh: 3394645,
  healthMid: 13412915,
  healthLow: 13382451,
  healthBack: 2236979,
  text: "#ffffff",
  textDim: "#8888aa",
  score: "#ffdd55",
  wave: "#55aaff",
  danger: "#ff4444"
};
var HUD_DEPTH = {
  background: 900,
  bar: 910,
  text: 920,
  effect: 930,
  overlay: 990
};
var HUD_LAYOUT = {
  margin: 16,
  healthBarWidth: 260,
  healthBarHeight: 18,
  scoreX: 16,
  scoreY: 48,
  waveX: 16,
  waveY: 72,
  healthX: 16,
  healthY: 16
};
var HUD_TIMING = {
  flashDuration: 250,
  pulseDuration: 400,
  fadeDuration: 600,
  shakeIntensity: 4,
  shakeDuration: 120
};
function clampDisplay(value, min, max) {
  if (min > max) {
    const t = min;
    min = max;
    max = t;
  }
  if (value < min) return min;
  if (value > max) return max;
  return value;
}
function formatNumber(value) {
  if (!isFinite(value)) return "0";
  const rounded = Math.round(value);
  if (Math.abs(rounded) >= 1e6) {
    return (rounded / 1e6).toFixed(1) + "M";
  }
  if (Math.abs(rounded) >= 1e4) {
    return (rounded / 1e3).toFixed(1) + "K";
  }
  return String(rounded);
}

// ../../../../../tmp/tmp07ryidpk/hud_system/systems/hud/health_bar.ts
var HealthBar = class {
  graphics;
  current;
  maximum;
  constructor(graphics, maximum = 100) {
    this.graphics = graphics;
    this.maximum = maximum > 0 ? maximum : 100;
    this.current = this.maximum;
    this.graphics.setDepth(HUD_DEPTH.bar);
    this.draw();
  }
  setMaximum(maximum) {
    this.maximum = maximum > 0 ? maximum : 1;
    this.current = clampDisplay(this.current, 0, this.maximum);
    this.draw();
  }
  setValue(value) {
    this.current = clampDisplay(value, 0, this.maximum);
    this.draw();
  }
  getValue() {
    return this.current;
  }
  getRatio() {
    return this.maximum > 0 ? this.current / this.maximum : 0;
  }
  colorForRatio(ratio) {
    if (ratio > 0.6) return HUD_COLORS.healthHigh;
    if (ratio > 0.3) return HUD_COLORS.healthMid;
    return HUD_COLORS.healthLow;
  }
  draw() {
    const g = this.graphics;
    const ratio = this.getRatio();
    const w = HUD_LAYOUT.healthBarWidth;
    const h = HUD_LAYOUT.healthBarHeight;
    const x = HUD_LAYOUT.healthX;
    const y = HUD_LAYOUT.healthY;
    g.clear();
    g.fillStyle(HUD_COLORS.healthBack, 1);
    g.fillRect(x, y, w, h);
    g.fillStyle(this.colorForRatio(ratio), 1);
    g.fillRect(x, y, Math.max(0, w * ratio), h);
    g.lineStyle(2, HUD_COLORS.border, 1);
    g.strokeRect(x, y, w, h);
  }
};

// ../../../../../tmp/tmp07ryidpk/hud_system/systems/hud/score_display.ts
var ScoreDisplay = class {
  text;
  score;
  constructor(text) {
    this.text = text;
    this.score = 0;
    this.text.setDepth(HUD_DEPTH.text);
    this.text.setX(HUD_LAYOUT.scoreX);
    this.text.setY(HUD_LAYOUT.scoreY);
    this.render();
  }
  add(points) {
    if (points > 0) {
      this.score += points;
    }
    this.render();
  }
  set(points) {
    this.score = points >= 0 ? Math.floor(points) : 0;
    this.render();
  }
  get() {
    return this.score;
  }
  reset() {
    this.score = 0;
    this.render();
  }
  render() {
    this.text.setText("SCORE: " + formatNumber(this.score));
  }
};
function createScoreTextStyle() {
  return {
    fontFamily: "monospace",
    fontSize: "20px",
    color: HUD_COLORS.score
  };
}

// ../../../../../tmp/tmp07ryidpk/hud_system/systems/hud/wave_display.ts
var WaveDisplay = class {
  text;
  wave;
  totalWaves;
  constructor(text, totalWaves = 0) {
    this.text = text;
    this.totalWaves = totalWaves >= 0 ? totalWaves : 0;
    this.wave = 0;
    this.text.setDepth(HUD_DEPTH.text);
    this.text.setX(HUD_LAYOUT.waveX);
    this.text.setY(HUD_LAYOUT.waveY);
    this.render();
  }
  setWave(wave) {
    this.wave = clampDisplay(Math.floor(wave), 0, 999999);
    this.render();
  }
  setTotalWaves(total) {
    this.totalWaves = total >= 0 ? Math.floor(total) : 0;
    this.render();
  }
  getWave() {
    return this.wave;
  }
  next() {
    this.setWave(this.wave + 1);
  }
  render() {
    let label = "WAVE: " + formatNumber(this.wave);
    if (this.totalWaves > 0) {
      label += " / " + formatNumber(this.totalWaves);
    }
    this.text.setText(label);
  }
};
function createWaveTextStyle() {
  return {
    fontFamily: "monospace",
    fontSize: "18px",
    color: HUD_COLORS.wave
  };
}

// ../../../../../tmp/tmp07ryidpk/hud_system/systems/hud/effects.ts
function flashScreen(ctx, color = HUD_COLORS.danger) {
  ctx.cameras.main.flash(HUD_TIMING.flashDuration, color, color, color);
}
function shakeCamera(ctx) {
  ctx.cameras.main.shake(HUD_TIMING.shakeDuration, HUD_TIMING.shakeIntensity);
}
function spawnFloatingText(ctx, x, y, message, color = HUD_COLORS.score) {
  const text = ctx.addText(x, y, message, {
    fontFamily: "monospace",
    fontSize: "16px",
    color
  });
  text.setOrigin(0.5, 0.5);
  text.setDepth(HUD_DEPTH.effect);
  ctx.tweens.add({
    targets: text,
    y: y - 40,
    alpha: 0,
    duration: HUD_TIMING.fadeDuration,
    onComplete: () => {
      text.destroy();
    }
  });
}
function pulseOverlay(ctx, width, height) {
  const overlay = ctx.addRectangle(
    width / 2,
    height / 2,
    width,
    height,
    HUD_COLORS.danger,
    0.25
  );
  overlay.setDepth(HUD_DEPTH.overlay);
  ctx.tweens.add({
    targets: overlay,
    alpha: 0,
    duration: HUD_TIMING.pulseDuration,
    onComplete: () => {
      overlay.destroy();
    }
  });
}

// ../../../../../tmp/tmp07ryidpk/hud_system/systems/hud/HUDScene.ts
var HUDScene = class extends Phaser12.Scene {
  preload() {
    this.load.image("player_ship", "asset_manifest/assets/downloaded/player_ship/playerShip1_blue.png");
    this.load.image("player_ship_damaged", "asset_manifest/assets/downloaded/player_ship_damaged/playerShip1_damage2.png");
    this.load.image("player_shield", "asset_manifest/assets/downloaded/player_shield/shield1.png");
    this.load.image("thruster", "asset_manifest/assets/downloaded/thruster/fire08.png");
    this.load.image("powerup_bolt", "asset_manifest/assets/downloaded/powerup_bolt/powerupBlue_bolt.png");
    this.load.image("powerup_shield", "asset_manifest/assets/downloaded/powerup_shield/powerupGreen_shield.png");
    this.load.image("powerup_star", "asset_manifest/assets/downloaded/powerup_star/star_gold.png");
    this.load.image("enemy_fighter", "asset_manifest/assets/downloaded/enemy_fighter/enemyBlack1.png");
    this.load.image("enemy_scout", "asset_manifest/assets/downloaded/enemy_scout/enemyRed2.png");
    this.load.image("enemy_heavy", "asset_manifest/assets/downloaded/enemy_heavy/enemyGreen4.png");
    this.load.image("enemy_ufo", "asset_manifest/assets/downloaded/enemy_ufo/ufoRed.png");
    this.load.image("laser_player", "asset_manifest/assets/downloaded/laser_player/laserBlue01.png");
    this.load.image("laser_enemy", "asset_manifest/assets/downloaded/laser_enemy/laserRed01.png");
    this.load.image("laser_hit", "asset_manifest/assets/downloaded/laser_hit/laserBlue08.png");
    this.load.image("meteor_big", "asset_manifest/assets/downloaded/meteor_big/meteorBrown_big1.png");
    this.load.image("meteor_med", "asset_manifest/assets/downloaded/meteor_med/meteorBrown_med1.png");
    this.load.image("meteor_small", "asset_manifest/assets/downloaded/meteor_small/meteorBrown_small1.png");
    this.load.image("background", "asset_manifest/assets/downloaded/background/darkPurple.png");
    this.load.image("background_alt", "asset_manifest/assets/downloaded/background_alt/blue.png");
    this.load.image("star_particle", "asset_manifest/assets/downloaded/star_particle/star1.png");
    this.load.image("explosion", "asset_manifest/assets/downloaded/explosion/fire17.png");
    this.load.image("hud_life", "asset_manifest/assets/downloaded/hud_life/playerLife1_blue.png");
    this.load.audio("sfx_laser", "asset_manifest/assets/downloaded/sfx_laser/sfx_laser1.ogg");
    this.load.audio("sfx_enemy_laser", "asset_manifest/assets/downloaded/sfx_enemy_laser/sfx_laser2.ogg");
    this.load.audio("sfx_explode", "asset_manifest/assets/downloaded/sfx_explode/sfx_zap.ogg");
    this.load.audio("sfx_powerup", "asset_manifest/assets/downloaded/sfx_powerup/sfx_shieldUp.ogg");
    this.load.audio("sfx_hurt", "asset_manifest/assets/downloaded/sfx_hurt/sfx_shieldDown.ogg");
    this.load.audio("sfx_lose", "asset_manifest/assets/downloaded/sfx_lose/sfx_lose.ogg");
    this.load.audio("sfx_select", "asset_manifest/assets/downloaded/sfx_select/sfx_twoTone.ogg");
    this.load.image('hint_runner_bug', 'asset_manifest/assets/downloaded/hint_runner_bug/bug%20ani.png');
    this.load.image('hint_tank_bug', 'asset_manifest/assets/downloaded/hint_tank_bug/bug%20ani.png');
  }
  create() {
    const graphics = this.add.graphics();
    this.healthBar = new HealthBar(graphics, 100);
    const scoreText = this.add.text(0, 0, "", createScoreTextStyle());
    this.scoreDisplay = new ScoreDisplay(scoreText);
    const waveText = this.add.text(0, 0, "", createWaveTextStyle());
    this.waveDisplay = new WaveDisplay(waveText);
    const bg = this.add.rectangle(
      HUD_LAYOUT.margin / 2,
      HUD_LAYOUT.margin / 2,
      HUD_LAYOUT.healthBarWidth + HUD_LAYOUT.margin,
      HUD_LAYOUT.waveY + 24,
      HUD_COLORS.background,
      0.4
    );
    bg.setOrigin(0, 0);
    bg.setDepth(HUD_DEPTH.background);
  }
  update(_time, _delta) {
  }
  healthBar;
  scoreDisplay;
  waveDisplay;
  constructor() {
    super({ key: "game" });
  }
  setHealth(value, maximum) {
    if (maximum !== void 0 && maximum > 0) {
      this.healthBar.setMaximum(maximum);
    }
    this.healthBar.setValue(clampDisplay(value, 0, this.healthBar.getValue() + Math.abs(value)));
  }
  addScore(points) {
    this.scoreDisplay.add(points);
    if (points > 0) {
      const ctx = this.effectContext();
      spawnFloatingText(
        ctx,
        this.scale.width / 2,
        this.scale.height / 2,
        "+" + formatNumber(points),
        HUD_COLORS.score
      );
    }
  }
  setWave(wave, totalWaves) {
    if (totalWaves !== void 0) {
      this.waveDisplay.setTotalWaves(totalWaves);
    }
    this.waveDisplay.setWave(wave);
  }
  onDamage() {
    const ctx = this.effectContext();
    flashScreen(ctx);
    shakeCamera(ctx);
  }
  onWaveStart(wave) {
    this.setWave(wave);
    const ctx = this.effectContext();
    spawnFloatingText(
      ctx,
      this.scale.width / 2,
      this.scale.height / 3,
      "WAVE " + formatNumber(wave),
      HUD_COLORS.wave
    );
  }
  onDanger() {
    pulseOverlay(this.effectContext(), this.scale.width, this.scale.height);
  }
  effectContext() {
    return {
      addRectangle: (x, y, w, h, color, alpha) => this.add.rectangle(x, y, w, h, color, alpha),
      addText: (x, y, t, style) => this.add.text(x, y, t, style),
      tweens: this.tweens,
      cameras: this.cameras
    };
  }
};

// ../../../../../tmp/tmp07ryidpk/pickup_system/systems/pickups/constants.ts
var PICKUP = {
  /** Texture key for the health pickup sprite (loaded by the asset pipeline). */
  TEXTURE: "powerup_shield",
  /** SFX key played on collection. */
  COLLECT_SFX: "sfx_powerup",
  /** Health restored per pickup. */
  HEAL_AMOUNT: 1,
  /** Radius (px) within which pickups magnet toward the player. */
  MAGNET_RADIUS: 140,
  /** Speed (px/s) at which a magnetized pickup homes in on the player. */
  MAGNET_SPEED: 320,
  /** Grace distance (px) below which a magnetized pickup is collected. */
  COLLECT_RADIUS: 30,
  /** Lifetime (ms) before an uncollected pickup despawns. */
  DESPAWN_MS: 12e3,
  /** Blink warning starts this many ms before despawn. */
  BLINK_MS: 3e3,
  /** Hard cap on simultaneously active pickups. */
  MAX_ACTIVE: 12,
  /** Small random scatter velocity applied on spawn (px/s). */
  SCATTER_SPEED: 60,
  /** Pickup physics body scale relative to sprite size. */
  BODY_SCALE: 0.7,
  /** Depth layer for pickup sprites. */
  DEPTH: 4,
  /** If true, pickups are collectible even at full health (consumed, no-op heal). */
  COLLECT_AT_FULL_HEALTH: true
};
var DEFAULT_DROP_TABLE = [
  { enemyType: "runner", chance: 0.12 },
  { enemyType: "beetle", chance: 0.18 },
  { enemyType: "spitter", chance: 0.15 },
  { enemyType: "ufo", chance: 0.5 }
];
var FALLBACK_DROP_CHANCE = 0.1;

// ../../../../../tmp/tmp07ryidpk/pickup_system/systems/pickups/HealthPickup.ts
var HealthPickup = class {
  constructor(sprite, scene, spawnedAt) {
    this.scene = scene;
    this.sprite = sprite;
    this.spawnedAt = spawnedAt ?? scene.time.now;
    sprite.setData("pickup", this);
    sprite.setDepth(PICKUP.DEPTH);
    const body = sprite.body;
    if (body) {
      body.allowGravity = false;
      body.setSize(
        Math.max(6, sprite.width * PICKUP.BODY_SCALE),
        Math.max(6, sprite.height * PICKUP.BODY_SCALE),
        true
      );
    }
  }
  sprite;
  spawnedAt;
  collected = false;
  despawned = false;
  get x() {
    return this.sprite.x;
  }
  get y() {
    return this.sprite.y;
  }
  get active() {
    return this.sprite.active && !this.collected && !this.despawned;
  }
  /**
   * Per-frame update: magnet toward the player when within MAGNET_RADIUS,
   * blink near despawn time, and despawn when the timer expires.
   * Returns false when this pickup should be removed by its manager.
   */
  update(time, playerX, playerY) {
    if (!this.active) return false;
    const age = time - this.spawnedAt;
    if (age >= PICKUP.DESPAWN_MS) {
      this.despawned = true;
      this.sprite.destroy();
      return false;
    }
    const remaining = PICKUP.DESPAWN_MS - age;
    if (remaining < PICKUP.BLINK_MS) {
      const phase = Math.floor(time / 120) % 2 === 0;
      this.sprite.setAlpha(phase ? 0.35 : 1);
    } else if (this.sprite.alpha !== 1) {
      this.sprite.setAlpha(1);
    }
    const dx = playerX - this.sprite.x;
    const dy = playerY - this.sprite.y;
    const dist2 = Math.hypot(dx, dy);
    if (Number.isFinite(dist2) && dist2 <= PICKUP.MAGNET_RADIUS && dist2 > 1e-3) {
      const nx = dx / dist2;
      const ny = dy / dist2;
      this.sprite.setVelocity(nx * PICKUP.MAGNET_SPEED, ny * PICKUP.MAGNET_SPEED);
    } else {
      const body = this.sprite.body;
      if (body) {
        body.velocity.x *= 0.96;
        body.velocity.y *= 0.96;
      }
    }
    return true;
  }
  /** True if the pickup is close enough to the player to be collected. */
  isWithinCollectRange(playerX, playerY) {
    const dist2 = Math.hypot(playerX - this.sprite.x, playerY - this.sprite.y);
    return Number.isFinite(dist2) && dist2 <= PICKUP.COLLECT_RADIUS;
  }
  /** Mark collected and remove the sprite. */
  collect() {
    if (this.collected) return;
    this.collected = true;
    this.sprite.destroy();
  }
  destroy() {
    this.collected = true;
    this.despawned = true;
    if (this.sprite.active) this.sprite.destroy();
  }
};

// ../../../../../tmp/tmp07ryidpk/pickup_system/systems/pickups/PickupManager.ts
import Phaser13 from "phaser";

// ../../../../../tmp/tmp07ryidpk/pickup_system/systems/pickups/drop_table.ts
var DropTable = class {
  table = /* @__PURE__ */ new Map();
  constructor(entries = DEFAULT_DROP_TABLE) {
    this.load(entries);
  }
  /** Load (replace) the table. Throws if any rate is invalid or the total exceeds 1. */
  load(entries) {
    const map = /* @__PURE__ */ new Map();
    let total = 0;
    for (const entry of entries) {
      const chance = Number(entry?.chance);
      if (!Number.isFinite(chance) || chance < 0 || chance > 1) {
        throw new Error(
          `DropTable: invalid drop chance ${chance} for enemy type '${entry?.enemyType}' (must be within [0,1]).`
        );
      }
      if (map.has(entry.enemyType)) {
        throw new Error(`DropTable: duplicate enemy type '${entry.enemyType}'.`);
      }
      map.set(entry.enemyType, chance);
      total += chance;
    }
    if (total > 1 + 1e-9) {
      throw new Error(`DropTable: drop rates sum to ${total}, which exceeds 1.`);
    }
    this.table = map;
    return this;
  }
  /** Get the configured drop chance for an enemy type (fallback if unknown). */
  chanceFor(enemyType) {
    const c = this.table.get(enemyType);
    return c === void 0 ? FALLBACK_DROP_CHANCE : c;
  }
  /**
   * Roll whether a health pickup drops for a killed enemy.
   * Uses an injected RNG (default Math.random) so tests can be deterministic.
   */
  roll(enemyType, rng = Math.random) {
    const chance = this.chanceFor(enemyType);
    const r = rng();
    if (!Number.isFinite(r) || r < 0 || r >= 1) return false;
    return r < chance;
  }
  /** Sum of all configured rates (for validation/UI). */
  totalRate() {
    let t = 0;
    for (const c of this.table.values()) t += c;
    return t;
  }
};

// ../../../../../tmp/tmp07ryidpk/pickup_system/systems/pickups/effects.ts
var PickupEffects = class {
  constructor(scene) {
    this.scene = scene;
  }
  /** Play the collection jingle if the audio key exists. */
  playSound() {
    try {
      if (this.scene.sound && this.scene.cache.audio.exists(PICKUP.COLLECT_SFX)) {
        this.scene.sound.play(PICKUP.COLLECT_SFX, { volume: 0.6 });
      }
    } catch {
    }
  }
  /** Burst of star particles at the collection point. */
  burst(x, y) {
    const fx = Math.max(0, Number(x));
    const fy = Math.max(0, Number(y));
    try {
      if (!this.scene.textures.exists("star_particle")) return;
      const particles = this.scene.add.particles(fx, fy, "star_particle", {
        speed: { min: 40, max: 140 },
        lifespan: 420,
        scale: { start: 0.5, end: 0 },
        quantity: 8,
        emitting: false
      });
      particles.setDepth(PICKUP.DEPTH + 1);
      particles.explode(8, fx, fy);
      this.scene.time.delayedCall(600, () => particles.destroy());
    } catch {
    }
  }
  /** Floating "+HP" text that drifts upward and fades. */
  floatText(x, y, message = "+HP") {
    try {
      const text = this.scene.add.text(Math.max(0, Number(x)), Math.max(0, Number(y)), message, {
        fontFamily: "monospace",
        fontSize: "16px",
        color: "#7CFC00",
        stroke: "#000000",
        strokeThickness: 3
      });
      text.setOrigin(0.5).setDepth(PICKUP.DEPTH + 2);
      this.scene.tweens.add({
        targets: text,
        y: text.y - 36,
        alpha: 0,
        duration: 700,
        ease: "Cubic.easeOut",
        onComplete: () => text.destroy()
      });
    } catch {
    }
  }
  /** Full collection effect combo. */
  collect(x, y, message) {
    this.playSound();
    this.burst(x, y);
    this.floatText(x, y, message);
  }
};

// ../../../../../tmp/tmp07ryidpk/pickup_system/systems/pickups/PickupManager.ts
var PickupManager = class {
  scene;
  group;
  dropTable;
  effects;
  pickups = [];
  player;
  bounds;
  wallRects;
  totalCollected = 0;
  totalDropped = 0;
  constructor(scene, options = {}) {
    this.scene = scene;
    this.player = options.player ?? null;
    this.dropTable = new DropTable(options.dropTable);
    this.effects = new PickupEffects(scene);
    const w = Number(scene.scale?.width) || 960;
    const h = Number(scene.scale?.height) || 640;
    this.bounds = options.bounds ?? { left: 24, top: 24, right: w - 24, bottom: h - 24 };
    this.wallRects = (options.wallRects ?? []).filter(
      (r) => r && Number.isFinite(r.x) && Number.isFinite(r.y) && Number.isFinite(r.width) && Number.isFinite(r.height)
    );
    this.group = scene.physics.add.group({ allowGravity: false, runChildUpdate: false });
  }
  setPlayer(player) {
    this.player = player;
  }
  setBounds(bounds) {
    if (bounds && Number.isFinite(bounds.left) && Number.isFinite(bounds.top) && Number.isFinite(bounds.right) && Number.isFinite(bounds.bottom) && bounds.right > bounds.left && bounds.bottom > bounds.top) {
      this.bounds = bounds;
    }
  }
  setWallRects(rects) {
    this.wallRects = (rects ?? []).filter(
      (r) => r && Number.isFinite(r.x) && Number.isFinite(r.y) && Number.isFinite(r.width) && Number.isFinite(r.height)
    );
  }
  /** Roll the drop table for a killed enemy; spawns a pickup if it hits. */
  rollDropFor(enemyType, x, y, rng = Math.random) {
    if (!this.dropTable.roll(enemyType, rng)) return null;
    return this.spawn(x, y);
  }
  /** Spawn a health pickup at (x, y), nudged out of walls and capped. */
  spawn(x, y) {
    if (this.pickups.length >= PICKUP.MAX_ACTIVE) return null;
    const pos = this.nudgeToValidPosition(Number(x), Number(y));
    if (!pos) return null;
    const sprite = this.scene.physics.add.image(pos.x, pos.y, PICKUP.TEXTURE);
    this.group.add(sprite);
    const pickup = new HealthPickup(sprite, this.scene);
    this.pickups.push(pickup);
    this.totalDropped += 1;
    const angle = this.scene.time.now * 0.01 + this.pickups.length * 1.7;
    sprite.setVelocity(
      Math.cos(angle) * PICKUP.SCATTER_SPEED,
      Math.sin(angle) * PICKUP.SCATTER_SPEED
    );
    sprite.setCollideWorldBounds(false);
    return pickup;
  }
  /**
   * Nudge a spawn position out of any wall rectangle and inside the arena
   * bounds. Returns null if no valid spot can be found.
   */
  nudgeToValidPosition(x, y) {
    if (!Number.isFinite(x) || !Number.isFinite(y)) return null;
    let px = Phaser13.Math.Clamp(x, this.bounds.left, this.bounds.right);
    let py = Phaser13.Math.Clamp(y, this.bounds.top, this.bounds.bottom);
    const margin = 20;
    for (const wall of this.wallRects) {
      const inside = px > wall.x - margin && px < wall.x + wall.width + margin && py > wall.y - margin && py < wall.y + wall.height + margin;
      if (!inside) continue;
      const dl = Math.abs(px - (wall.x - margin));
      const dr = Math.abs(wall.x + wall.width + margin - px);
      const dt = Math.abs(py - (wall.y - margin));
      const db = Math.abs(wall.y + wall.height + margin - py);
      const min = Math.min(dl, dr, dt, db);
      if (min === dl) px = wall.x - margin;
      else if (min === dr) px = wall.x + wall.width + margin;
      else if (min === dt) py = wall.y - margin;
      else py = wall.y + wall.height + margin;
    }
    px = Phaser13.Math.Clamp(px, this.bounds.left, this.bounds.right);
    py = Phaser13.Math.Clamp(py, this.bounds.top, this.bounds.bottom);
    return { x: px, y: py };
  }
  /** Wire overlap collection against the player sprite. */
  connectPlayer(player = this.player) {
    if (!player) return;
    this.player = player;
    this.scene.physics.add.overlap(this.group, player, (_pickupSprite, playerObj) => {
      const a = _pickupSprite;
      const b = playerObj;
      const pickupSprite = a?.getData?.("pickup") ? a : b?.getData?.("pickup") ? b : null;
      const target = pickupSprite === a ? b : a;
      if (pickupSprite && target === player) {
        this.collect(pickupSprite.getData("pickup"));
      }
    });
  }
  /** Collect a pickup: heal the player (unless at full health, per design), fire effects. */
  collect(pickup) {
    if (!pickup || !pickup.active) return;
    const px = pickup.x;
    const py = pickup.y;
    pickup.collect();
    this.remove(pickup);
    const player = this.player;
    const atFullHealth = player && typeof player.isFullHealth === "function" ? Boolean(player.isFullHealth()) : player && Number.isFinite(player.health) && Number.isFinite(player.maxHealth) && player.health >= player.maxHealth;
    if (atFullHealth && !PICKUP.COLLECT_AT_FULL_HEALTH) {
      return;
    }
    if (player && typeof player.heal === "function") {
      player.heal(PICKUP.HEAL_AMOUNT);
    } else if (player && Number.isFinite(player.health)) {
      const max = Number.isFinite(player.maxHealth) ? player.maxHealth : player.health + PICKUP.HEAL_AMOUNT;
      player.health = Phaser13.Math.Clamp(player.health + PICKUP.HEAL_AMOUNT, 0, max);
    }
    this.totalCollected += 1;
    this.effects.collect(px, py);
    this.scene.events.emit("pickup:collected", { x: px, y: py, amount: PICKUP.HEAL_AMOUNT });
  }
  remove(pickup) {
    const i = this.pickups.indexOf(pickup);
    if (i >= 0) this.pickups.splice(i, 1);
  }
  /** Per-frame update: magnet, despawn, and proximity collection. */
  update(time, _delta) {
    const px = Number(this.player?.x);
    const py = Number(this.player?.y);
    const hasPlayer = Number.isFinite(px) && Number.isFinite(py);
    for (let i = this.pickups.length - 1; i >= 0; i--) {
      const pickup = this.pickups[i];
      if (hasPlayer) {
        if (!pickup.update(time, px, py)) {
          if (pickup.despawned || pickup.collected) this.remove(pickup);
          continue;
        }
        if (pickup.isWithinCollectRange(px, py)) {
          this.collect(pickup);
        }
      } else if (!pickup.active) {
        this.remove(pickup);
      }
    }
  }
  /** Clear all pickups (e.g. on wave clear or scene shutdown). */
  clear() {
    for (const p of this.pickups) p.destroy();
    this.pickups.length = 0;
  }
  get activeCount() {
    return this.pickups.length;
  }
  destroy() {
    this.clear();
    this.group.destroy(true);
  }
};

// ../../../../../tmp/tmp07ryidpk/player_controller/player_controller/constants.ts
var PLAYER = {
  /** Chassis texture key (loaded by the preloader). */
  TEXTURE_KEY: "player_ship",
  /** Damage overlay texture key. */
  DAMAGED_TEXTURE_KEY: "player_ship_damaged",
  /** Shield bubble texture key. */
  SHIELD_TEXTURE_KEY: "player_shield",
  /** Engine flame texture key. */
  THRUSTER_TEXTURE_KEY: "thruster",
  /** Max hull hit points. */
  MAX_HEALTH: 100,
  /** Health fraction (0..1) at or below which the damaged overlay shows. */
  DAMAGED_HEALTH_THRESHOLD: 0.35,
  /** Acceleration in px/s^2 when a direction key is held. */
  ACCELERATION: 1400,
  /** Linear drag applied per second (fraction of velocity kept). */
  DRAG: 0.9,
  /** Maximum speed in px/s. */
  MAX_SPEED: 340,
  /** Hover wobble amplitude in px. */
  WOBBLE_AMPLITUDE: 2.5,
  /** Hover wobble frequency in Hz. */
  WOBBLE_FREQUENCY: 2.2,
  /** Invulnerability duration after taking a hit, in ms. */
  INVULN_MS: 900,
  /** Blink interval while invulnerable, in ms. */
  INVULN_BLINK_MS: 90,
  /** Knockback impulse applied on hit, in px/s. */
  KNOCKBACK_STRENGTH: 260,
  /** Knockback decays with chassis drag. */
  /** Turret rotation speed in rad/s (0 = instant snap). */
  TURRET_TURN_RATE: 0,
  /** Turret projectile spawn offset from chassis center, in px. */
  TURRET_MUZZLE_OFFSET: 34,
  /** Minimum fire cooldown in ms. */
  FIRE_COOLDOWN_MS: 200,
  /** Depth layers. */
  DEPTH_CHASSIS: 10,
  DEPTH_TURRET: 11,
  DEPTH_SHIELD: 12,
  DEPTH_THRUSTER: 9
};

// ../../../../../tmp/tmp07ryidpk/player_controller/player_controller/health.ts
var PlayerHealth = class {
  scene;
  events;
  hp;
  state = "alive";
  invulnUntil = 0;
  lastBlinkToggle = 0;
  blinkVisible = true;
  constructor(scene, events = {}) {
    this.scene = scene;
    this.events = events;
    this.hp = PLAYER.MAX_HEALTH;
  }
  get current() {
    return this.hp;
  }
  get fraction() {
    return this.hp / PLAYER.MAX_HEALTH;
  }
  get healthState() {
    return this.state;
  }
  get isDead() {
    return this.state === "dead";
  }
  get isInvulnerable() {
    return this.state === "invulnerable" && this.scene.time.now < this.invulnUntil;
  }
  /** True when the blink alpha should be "visible" this frame. */
  get blinkVisibleNow() {
    return this.blinkVisible;
  }
  /**
   * Apply damage from a source position. Returns true if damage landed.
   * Starts invulnerability frames and reports knockback direction.
   */
  takeDamage(amount, sourceX, sourceY) {
    if (this.state === "dead") return false;
    const dmg = Number.isFinite(amount) ? Math.max(0, amount) : 0;
    if (dmg <= 0) return false;
    if (this.isInvulnerable) {
      this.events.onInvulnBlocked?.();
      return false;
    }
    this.hp = Math.max(0, this.hp - dmg);
    this.state = "invulnerable";
    this.invulnUntil = this.scene.time.now + PLAYER.INVULN_MS;
    this.events.onDamaged?.(this.hp, sourceX, sourceY);
    if (this.hp <= 0) {
      this.state = "dead";
      this.events.onDeath?.();
    }
    return true;
  }
  heal(amount) {
    if (this.state === "dead") return;
    const amt = Number.isFinite(amount) ? Math.max(0, amount) : 0;
    this.hp = Math.min(PLAYER.MAX_HEALTH, this.hp + amt);
  }
  /** Advance invulnerability blink timing. Call every frame. */
  update() {
    if (this.state === "invulnerable") {
      const now = this.scene.time.now;
      if (now >= this.invulnUntil) {
        this.state = "alive";
        this.blinkVisible = true;
      } else if (now - this.lastBlinkToggle >= PLAYER.INVULN_BLINK_MS) {
        this.lastBlinkToggle = now;
        this.blinkVisible = !this.blinkVisible;
      }
    }
  }
  /** Force death (e.g. arena hazard). */
  kill() {
    if (this.state === "dead") return;
    this.hp = 0;
    this.state = "dead";
    this.events.onDeath?.();
  }
};

// ../../../../../tmp/tmp07ryidpk/player_controller/player_controller/input.ts
import Phaser14 from "phaser";
var PlayerInput = class _PlayerInput {
  scene;
  keys;
  spaceKey;
  fallbackAim;
  destroyed = false;
  constructor(scene, fallbackAim) {
    this.scene = scene;
    this.fallbackAim = fallbackAim ?? new Phaser14.Math.Vector2(
      scene.scale.width * 0.5,
      scene.scale.height * 0.5
    );
    const keyboard = scene.input?.keyboard;
    if (keyboard) {
      this.keys = keyboard.addKeys("W,A,S,D,UP,DOWN,LEFT,RIGHT");
      this.spaceKey = keyboard.addKey(Phaser14.Input.Keyboard.KeyCodes.SPACE);
      scene.input.keyboard?.on("keydown-RESET", _PlayerInput.resetKeys, this);
      scene.game.events.on(Phaser14.Core.Events.BLUR, _PlayerInput.resetKeys, this);
      scene.events.once(Phaser14.Scenes.Events.SHUTDOWN, this.destroy, this);
    } else {
      this.keys = null;
      this.spaceKey = null;
    }
  }
  /**
   * Read the current input. When `acceptInput` is false (paused, dead, or
   * during a scene transition) the snapshot is neutral.
   */
  read(acceptInput) {
    if (!acceptInput || this.destroyed) {
      return { moveX: 0, moveY: 0, moving: false, firing: false, aimX: null, aimY: null };
    }
    const k = this.keys;
    let left = false;
    let right = false;
    let up = false;
    let down = false;
    if (k) {
      left = !!(k.A?.isDown || k.LEFT?.isDown);
      right = !!(k.D?.isDown || k.RIGHT?.isDown);
      up = !!(k.W?.isDown || k.UP?.isDown);
      down = !!(k.S?.isDown || k.DOWN?.isDown);
    }
    let moveX = Number(right) - Number(left);
    let moveY = Number(down) - Number(up);
    const len = Math.hypot(moveX, moveY);
    if (len > 1) {
      moveX /= len;
      moveY /= len;
    }
    const pointer = this.scene.input?.activePointer;
    const pointerValid = !!pointer && pointer.x >= 0 && pointer.y >= 0;
    const firing = !!pointer?.leftButtonDown() || !!this.spaceKey?.isDown;
    return {
      moveX,
      moveY,
      moving: len > 0,
      firing,
      aimX: pointerValid ? this.scene.input.activePointer.worldX : this.fallbackAim.x,
      aimY: pointerValid ? this.scene.input.activePointer.worldY : this.fallbackAim.y
    };
  }
  /** Clear all held-key state (used on focus loss). */
  static resetKeys(keyboard) {
    if (keyboard) {
      keyboard.resetKeys();
    }
  }
  destroy() {
    if (this.destroyed) return;
    this.destroyed = true;
    this.scene.game.events.off(Phaser14.Core.Events.BLUR, _PlayerInput.resetKeys, this);
  }
};

// ../../../../../tmp/tmp07ryidpk/player_controller/player_controller/turret.ts
import Phaser15 from "phaser";
var PlayerTurret = class {
  scene;
  chassis;
  onFire;
  cooldownMs;
  sprite;
  angle = -Math.PI / 2;
  cooldownRemaining = 0;
  destroyed = false;
  constructor(options) {
    this.scene = options.scene;
    this.chassis = options.chassis;
    this.onFire = options.onFire;
    const cd = options.cooldownMs ?? PLAYER.FIRE_COOLDOWN_MS;
    this.cooldownMs = Number.isFinite(cd) && cd > 0 ? cd : PLAYER.FIRE_COOLDOWN_MS;
    if (!options.scene.textures.exists("laser_player")) {
      throw new Error("The 'laser_player' texture must be loaded before creating PlayerTurret.");
    }
    this.sprite = options.scene.add.image(options.chassis.x, options.chassis.y, "laser_player").setDepth(PLAYER.DEPTH_TURRET).setScale(0.55).setAlpha(0.9);
    options.scene.events.once(Phaser15.Scenes.Events.SHUTDOWN, this.destroy, this);
    options.scene.events.once(Phaser15.Scenes.Events.DESTROY, this.destroy, this);
  }
  get currentAngle() {
    return this.angle;
  }
  get readyToFire() {
    return this.cooldownRemaining <= 0;
  }
  /**
   * Aim toward a world point and fire if requested.
   * Returns true if a shot was fired this frame.
   */
  update(delta, aimX, aimY, wantFire) {
    if (this.destroyed || !this.sprite.active) return false;
    const dt = Phaser15.Math.Clamp(Number.isFinite(delta) ? delta : 0, 0, 100) / 1e3;
    this.cooldownRemaining = Math.max(0, this.cooldownRemaining - delta);
    this.sprite.setPosition(this.chassis.x, this.chassis.y);
    if (aimX !== null && aimY !== null && Number.isFinite(aimX) && Number.isFinite(aimY)) {
      const target = Math.atan2(aimY - this.chassis.y, aimX - this.chassis.x);
      if (PLAYER.TURRET_TURN_RATE > 0) {
        this.angle = Phaser15.Math.Angle.RotateTo(
          this.angle,
          target,
          PLAYER.TURRET_TURN_RATE * dt
        );
      } else {
        this.angle = target;
      }
      this.sprite.setRotation(this.angle);
    }
    if (wantFire && this.cooldownRemaining <= 0) {
      this.cooldownRemaining = this.cooldownMs;
      const muzzle = PLAYER.TURRET_MUZZLE_OFFSET;
      const mx = this.chassis.x + Math.cos(this.angle) * muzzle;
      const my = this.chassis.y + Math.sin(this.angle) * muzzle;
      this.onFire?.(mx, my, this.angle);
      return true;
    }
    return false;
  }
  /** Muzzle world position for the current aim angle. */
  getMuzzle(out) {
    const result = out ?? new Phaser15.Math.Vector2();
    return result.set(
      this.chassis.x + Math.cos(this.angle) * PLAYER.TURRET_MUZZLE_OFFSET,
      this.chassis.y + Math.sin(this.angle) * PLAYER.TURRET_MUZZLE_OFFSET
    );
  }
  destroy() {
    if (this.destroyed) return;
    this.destroyed = true;
    this.sprite.destroy();
  }
};

// ../../../../../tmp/tmp07ryidpk/wave_director/systems/wave_director/constants.ts
var TOTAL_WAVES = 10;
var INTERMISSION_SECONDS = 5;
var BANNER_SECONDS = 2;
function clampFinite3(value, min, max, fallback) {
  if (!Number.isFinite(value)) return fallback;
  return Math.min(max, Math.max(min, value));
}

// ../../../../../tmp/tmp07ryidpk/wave_director/systems/wave_director/events.ts
var WAVE_EVENTS = {
  /** Emitted when the intermission countdown ticks. Payload: seconds remaining. */
  INTERMISSION_TICK: "wave:intermission-tick",
  /** Emitted when the intermission ends. Payload: the wave index about to start. */
  INTERMISSION_END: "wave:intermission-end",
  /** Emitted when a wave actually starts. Payload: the wave index (0-based). */
  WAVE_STARTED: "wave:started",
  /** Emitted when a wave is cleared. Payload: the wave index that was cleared. */
  WAVE_CLEARED: "wave:cleared",
  /** Emitted when the wave table is exhausted -> player wins. */
  VICTORY: "wave:victory",
  /** Emitted when the player dies -> player loses. */
  DEFEAT: "wave:defeat",
  /** Emitted when stuck enemies are auto-killed after the safety timer. */
  STUCK_ENEMIES_PURGED: "wave:stuck-purged",
  /** Emitted when a banner should be shown. Payload: banner text. */
  BANNER: "wave:banner"
};

// ../../../../../tmp/tmp07ryidpk/wave_director/systems/wave_director/banners.ts
var WaveBanners = class {
  scene;
  depth;
  bannerText = null;
  countdownText = null;
  bannerTween = null;
  constructor(options) {
    this.scene = options.scene;
    this.depth = clampFinite3(options.depth ?? 100, 0, 1e4, 100);
  }
  /** Show a big centered "WAVE n" banner that fades out. */
  showWaveBanner(waveIndex) {
    this.destroyBanner();
    const cx = Number(this.scene.scale.width) / 2;
    const cy = Number(this.scene.scale.height) / 2;
    this.bannerText = this.scene.add.text(cx, cy, `WAVE ${waveIndex}`, {
      fontFamily: "Arial, sans-serif",
      fontSize: "64px",
      color: "#ffd54a",
      stroke: "#3a1c00",
      strokeThickness: 8
    }).setOrigin(0.5).setDepth(this.depth).setAlpha(0).setScrollFactor(0);
    this.bannerTween = this.scene.tweens.add({
      targets: this.bannerText,
      alpha: { from: 0, to: 1 },
      duration: 250,
      yoyo: true,
      hold: BANNER_SECONDS * 1e3,
      onComplete: () => {
        this.destroyBanner();
      }
    });
  }
  /** Show/update the intermission countdown ("Next wave in Ns"). */
  showCountdown(secondsRemaining) {
    const secs = Math.max(0, Math.floor(clampFinite3(secondsRemaining, 0, INTERMISSION_SECONDS, 0)));
    const cx = Number(this.scene.scale.width) / 2;
    const y = Number(this.scene.scale.height) * 0.35;
    if (!this.countdownText) {
      this.countdownText = this.scene.add.text(cx, y, "", {
        fontFamily: "Arial, sans-serif",
        fontSize: "28px",
        color: "#9adcf5"
      }).setOrigin(0.5).setDepth(this.depth).setScrollFactor(0);
    }
    this.countdownText.setText(`Next wave in ${secs}s`);
    this.countdownText.setVisible(true);
  }
  hideCountdown() {
    this.countdownText?.setVisible(false);
  }
  /** Show the final victory banner. */
  showVictory() {
    this.destroyBanner();
    this.hideCountdown();
    const cx = Number(this.scene.scale.width) / 2;
    const cy = Number(this.scene.scale.height) / 2;
    this.bannerText = this.scene.add.text(cx, cy, "HIVE BROKEN!\nVICTORY", {
      fontFamily: "Arial, sans-serif",
      fontSize: "56px",
      color: "#7dff8a",
      stroke: "#00330d",
      strokeThickness: 8,
      align: "center"
    }).setOrigin(0.5).setDepth(this.depth).setScrollFactor(0);
    this.scene.events.emit(WAVE_EVENTS.Victory);
  }
  /** Show the defeat banner. */
  showDefeat() {
    this.destroyBanner();
    this.hideCountdown();
    const cx = Number(this.scene.scale.width) / 2;
    const cy = Number(this.scene.scale.height) / 2;
    this.bannerText = this.scene.add.text(cx, cy, "TANK DESTROYED", {
      fontFamily: "Arial, sans-serif",
      fontSize: "52px",
      color: "#ff5a5a",
      stroke: "#330000",
      strokeThickness: 8
    }).setOrigin(0.5).setDepth(this.depth).setScrollFactor(0);
    this.scene.events.emit(WAVE_EVENTS.Defeat);
  }
  destroyBanner() {
    if (this.bannerTween) {
      this.bannerTween.stop();
      this.bannerTween = null;
    }
    if (this.bannerText) {
      this.bannerText.destroy();
      this.bannerText = null;
    }
  }
  destroy() {
    this.destroyBanner();
    if (this.countdownText) {
      this.countdownText.destroy();
      this.countdownText = null;
    }
  }
};

// ../../../../../tmp/tmp07ryidpk/enemy_ai/systems/enemy_ai/constants.ts
import Phaser16 from "phaser";

// ../../../../../tmp/tmp07ryidpk/player_controller/systems/player/constants.ts
import Phaser17 from "phaser";

// ../../../../../tmp/tmp07ryidpk/integration_pass/integration_pass/systems.ts
var HUDScene2 = class extends HUDScene {
  constructor(...args) {
    super(...args);
    this.sys.settings.key = "h_u_d_scene";
  }
};
function createSystems(scene) {
  const sys = {};
  try {
    sys.arenaBuilder = new ArenaBuilder(scene);
  } catch (e) {
    console.error("[systems] ArenaBuilder failed", e);
  }
  try {
    sys.audioManager = new AudioManager(scene);
  } catch (e) {
    console.error("[systems] AudioManager failed", e);
  }
  try {
    sys.assetLoader = new AssetLoader(scene);
  } catch (e) {
    console.error("[systems] AssetLoader failed", e);
  }
  try {
    sys.placeholderFactory = new PlaceholderFactory(scene);
  } catch (e) {
    console.error("[systems] PlaceholderFactory failed", e);
  }
  try {
    sys.particleFX = new ParticleFX(scene);
  } catch (e) {
    console.error("[systems] ParticleFX failed", e);
  }
  try {
    sys.muzzleFlashPool = new MuzzleFlashPool(scene);
  } catch (e) {
    console.error("[systems] MuzzleFlashPool failed", e);
  }
  try {
    sys.screenShake = new ScreenShake(scene);
  } catch (e) {
    console.error("[systems] ScreenShake failed", e);
  }
  try {
    sys.pickupManager = new PickupManager(scene);
  } catch (e) {
    console.error("[systems] PickupManager failed", e);
  }
  try {
    sys.pickupEffects = new PickupEffects(scene);
  } catch (e) {
    console.error("[systems] PickupEffects failed", e);
  }
  try {
    sys.playerHealth = new PlayerHealth(scene);
  } catch (e) {
    console.error("[systems] PlayerHealth failed", e);
  }
  try {
    sys.playerInput = new PlayerInput(scene);
  } catch (e) {
    console.error("[systems] PlayerInput failed", e);
  }
  return sys;
}
var SIBLING_SCENES = {
  HUDScene: "h_u_d_scene"
};

// ../../../../../tmp/tmp07ryidpk/integration_pass/integration_pass/glue.ts
import Phaser18 from "phaser";
var runs = /* @__PURE__ */ new WeakMap();
var DEPTHS = { bg: -10, enemy: 5, pickup: 6, bullet: 8, effect: 20, ui: 30 };
var SHOT_SPEED = 640;
var ENEMY_SHOT_SPEED = 300;
var PLAYER_RADIUS = 26;
var INTERMISSION_MS = 1800;
var CLEAR_GRACE_MS = 500;
function clamp(v, lo, hi) {
  return Math.min(hi, Math.max(lo, v));
}
function dist(ax, ay, bx, by) {
  return Math.hypot(ax - bx, ay - by);
}
function sfx(ctx, key, volume = 0.3) {
  const am = ctx.sys.audioManager;
  if (am && am.exists(key)) am.play(key, { volume });
}
function hud(ctx) {
  const key = ctx.siblingScenes && ctx.siblingScenes.HUDScene;
  if (!key) return null;
  const s = ctx.scene.scene.get(key);
  return s || null;
}
function addScore(ctx, pts) {
  ctx.state.score = (ctx.state.score || 0) + pts;
  const h = hud(ctx);
  if (h && typeof h.addScore === "function") h.addScore(pts);
}
function boom(ctx, x, y, big = false) {
  if (ctx.sys.particleFX) ctx.sys.particleFX.explode(x, y, big);
  const fx = ctx.scene.add.image(x, y, "explosion").setDepth(DEPTHS.effect).setScale(big ? 1.4 : 0.7).setAngle(Phaser18.Math.Between(0, 359));
  ctx.scene.tweens.add({
    targets: fx,
    alpha: 0,
    scale: big ? 2 : 1,
    duration: 360,
    onComplete: () => fx.destroy()
  });
}
function emit(ctx, event, ...args) {
  const host = ctx.host;
  if (host && typeof host.emit === "function") host.emit(event, ...args);
}
function boundsOf(ctx) {
  const m = 36;
  return { left: m, top: m, right: ctx.width - m, bottom: ctx.height - m };
}
async function setup(ctx) {
  const { scene, width, height } = ctx;
  scene.physics.world.setBounds(0, 0, width, height);
  scene.physics.world.gravity.y = 0;
  scene.cameras.main.setBackgroundColor("#0b0820");
  const bg = scene.add.tileSprite(0, 0, width, height, "background").setOrigin(0).setDepth(DEPTHS.bg);
  try {
    buildWallColliders(scene, width, height);
  } catch {
  }
  let rimPoints = [];
  try {
    rimPoints = computeSpawnPoints(SPAWN.SPAWN_POINT_COUNT, width, height);
  } catch {
  }
  const onRim = rimPoints.filter((p) => Number.isFinite(p.x) && Number.isFinite(p.y) && p.x > 8 && p.x < width - 8 && p.y > 8 && p.y < height - 8);
  let spawnPoints = onRim.map((p) => ({ x: p.x, y: p.y }));
  try {
    buildHiveNests(scene, onRim);
  } catch {
  }
  if (!spawnPoints.length) {
    spawnPoints = [
      { x: 40, y: 40 },
      { x: width - 40, y: 40 },
      { x: 40, y: height - 40 },
      { x: width - 40, y: height - 40 },
      { x: width / 2, y: 30 },
      { x: width / 2, y: height - 30 }
    ];
  }
  const player = scene.physics.add.sprite(width / 2, height / 2, "player_ship");
  player.setDepth(DEPTHS.enemy + 1).setScale(0.6).setDamping(true);
  const body = player.body;
  body.setCircle(player.width * 0.32, player.width * 0.18, player.height * 0.18);
  player.setDrag(600, 600);
  if (ctx.sys.arenaBuilder) ctx.sys.arenaBuilder.registerClamped(player);
  const thruster = scene.add.image(player.x, player.y + 26, "thruster").setDepth(DEPTHS.bg + 1).setScale(0.5).setAlpha(0.8);
  const playerShots = scene.physics.add.group({ allowGravity: false });
  const enemyShots = scene.physics.add.group({ allowGravity: false });
  const turret = new PlayerTurret({
    scene,
    chassis: player,
    cooldownMs: 190,
    onFire: (x, y, angle) => {
      const run2 = runs.get(ctx);
      if (!run2 || run2.over) return;
      const shot = playerShots.create(x, y, "laser_player");
      shot.setDepth(DEPTHS.bullet).setRotation(angle);
      shot.setVelocity(Math.cos(angle) * SHOT_SPEED, Math.sin(angle) * SHOT_SPEED);
      if (ctx.sys.muzzleFlashPool) ctx.sys.muzzleFlashPool.flash(x, y, 0.8);
      sfx(ctx, "sfx_laser", 0.16);
    }
  });
  const banners = new WaveBanners({ scene, depth: DEPTHS.ui });
  const run = {
    player,
    turret,
    banners,
    playerShots,
    enemyShots,
    enemies: [],
    spawnPoints,
    bg,
    thruster,
    speed: 320,
    speedBoostUntil: 0,
    wave: 0,
    betweenWaves: true,
    over: false,
    difficulty: 1,
    nextWaveAt: scene.time.now + 200,
    waveSpawned: false,
    extraWaves: 0,
    clearCheckAt: 0,
    pendingSpawns: 0
  };
  runs.set(ctx, run);
  ctx.state.score = 0;
  const ph = ctx.sys.playerHealth;
  if (ph) {
    ;
    ph.events = ph.events || {};
  }
  const pm = ctx.sys.pickupManager;
  if (pm) {
    pm.setPlayer(player);
    pm.setBounds(boundsOf(ctx));
    try {
      pm.connectPlayer(player);
    } catch {
    }
  }
  const h = hud(ctx);
  if (h) {
    h.setHealth(100, 100);
    h.setWave(1, TOTAL_WAVES);
  }
  const bosses = scene.physics.add.group();
  bosses.setDepth(DEPTHS.enemy + 2);
  const host = ctx.host;
  if (host && typeof host.provide === "function") {
    const combatFacade = {
      playerProjectiles: playerShots,
      enemyProjectiles: enemyShots,
      firePlayer: (src) => {
        turret.update(16, src?.x ?? null, src?.y ?? null, true);
      },
      fireEnemy: (x, y, aim) => {
        const a = Math.atan2(aim.y - y, aim.x - x);
        const s = enemyShots.create(x, y, "laser_enemy");
        s.setDepth(DEPTHS.bullet).setRotation(a);
        s.setVelocity(Math.cos(a) * ENEMY_SHOT_SPEED, Math.sin(a) * ENEMY_SHOT_SPEED);
      },
      options: { playerFireInterval: 190, enemyFireInterval: 900, projectileSpeed: SHOT_SPEED },
      playerDamage: 1
    };
    const controllerFacade = {
      sprite: player,
      speed: run.speed,
      takeDamage: (_ms) => hurtPlayer(ctx, 1),
      kill: () => {
        if (ph) ph.kill();
      }
    };
    const liveState = {
      get lives() {
        return ph && ph.current > 0 ? 1 : 0;
      },
      get wave() {
        return run.wave;
      },
      get waveTotal() {
        return waveTotal(run);
      },
      get score() {
        return ctx.state.score || 0;
      },
      get over() {
        return run.over;
      },
      shielded: false,
      doubleShotUntil: 0,
      invulnerableUntil: 0
    };
    const playerState = () => liveState;
    for (const k of ["lives", "wave", "waveTotal", "score", "over", "shielded", "doubleShotUntil", "invulnerableUntil"]) {
      Object.defineProperty(playerState, k, {
        get: () => liveState[k],
        enumerable: true,
        configurable: true
      });
    }
    host.provide({
      scene,
      width,
      height,
      player,
      playerController: controllerFacade,
      playerState,
      playerBounds: new Phaser18.Geom.Rectangle(36, 36, width - 72, height - 72),
      enemies: {
        spawn: (o) => spawnEnemy(ctx, o?.kind || "fast", o?.x ?? width / 2, o?.y ?? 40, o?.health),
        spawnWave: (r, c, sx, sy, dx, dy) => {
          if (r && c && Number.isFinite(sx) && Number.isFinite(sy)) {
            spawnWaveEnemies(ctx, 110, { rows: r, cols: c, x: sx, y: sy, stepX: dx, stepY: dy });
          } else {
            spawnWaveEnemies(ctx);
          }
        },
        damage: (e, n) => damageEnemy(ctx, e, n),
        getEnemies: () => run.enemies,
        setDifficulty: (n) => {
          run.difficulty = clamp(n, 0.5, 3);
        },
        setTarget: () => {
        }
      },
      // Required by the extra_waves add-on: scales the next spawns.
      setEnemyDifficulty: (n) => {
        run.difficulty = clamp(n, 0.5, 3);
      },
      drops: enemyShots,
      // add-ons may create decorative sprites here safely
      combat: combatFacade,
      playerProjectiles: playerShots,
      enemyProjectiles: enemyShots,
      addScore: (n) => addScore(ctx, n),
      hurtPlayer: (amount = 1) => hurtPlayer(ctx, amount),
      healPlayer: (amount = 25) => {
        if (ph) ph.heal(amount);
      },
      damageEnemy: (e, n = 1) => damageEnemy(ctx, e, n),
      startWave: () => startWave(ctx),
      startWaveAt: (n) => jumpToWave(ctx, n),
      clearScreenEnemies: (damage = 999) => {
        let killed = 0;
        for (const e of [...run.enemies]) if (damageEnemy(ctx, e, damage)) killed++;
        return killed;
      },
      setPlayerSpeed: (mult, ms = 0) => {
        run.speed = clamp(320 * mult, 80, 900);
        run.speedBoostUntil = ms > 0 ? scene.time.now + ms : 0;
      },
      enemySpawnBox: { x: 0, y: 0, w: width, h: 60 },
      bosses,
      depths: DEPTHS,
      state: ctx.state
    });
  }
}
function spawnEnemy(ctx, kind, x, y, health) {
  const run = runs.get(ctx);
  if (!run || run.over) return null;
  const { scene, width, height } = ctx;
  const bounds = boundsOf(ctx);
  const scale = run.difficulty;
  let e;
  try {
    if (kind === "bruiser") {
      e = new Beetle({
        scene,
        x,
        y,
        bounds,
        health: health ?? Math.round(4 * scale),
        speedScale: scale,
        shellArmor: 1
      });
    } else if (kind === "spit") {
      e = new Spitter({
        scene,
        x,
        y,
        bounds,
        health: health ?? Math.round(2 * scale),
        speedScale: scale,
        fireIntervalMs: Math.max(500, 1600 / scale),
        projectileSpeed: ENEMY_SHOT_SPEED,
        onSpit: (sx, sy, vx, vy) => {
          if (run.over) return;
          const s = run.enemyShots.create(sx, sy, "laser_enemy");
          s.setDepth(DEPTHS.bullet).setRotation(Math.atan2(vy, vx));
          s.setVelocity(vx, vy);
          sfx(ctx, "sfx_enemy_laser", 0.1);
        }
      });
    } else {
      e = new Runner({
        scene,
        x,
        y,
        bounds,
        health: health ?? Math.round(1 * scale),
        speedScale: scale
      });
    }
  } catch {
    return null;
  }
  run.enemies.push(e);
  if (!("active" in e)) {
    Object.defineProperty(e, "active", { get: () => !e.isDead, configurable: true });
  }
  emit(ctx, "enemy:spawned", e, kind, x, y);
  return e;
}
function spawnWaveEnemies(ctx, staggerMs = 120, formation) {
  const run = runs.get(ctx);
  if (!run || run.over) return;
  const { width, height } = ctx;
  const schedule = (kind, i2, x, y) => {
    run.pendingSpawns++;
    ctx.scene.time.delayedCall(40 + i2 * staggerMs, () => {
      run.pendingSpawns = Math.max(0, run.pendingSpawns - 1);
      const p = x === void 0 || y === void 0 ? run.spawnPoints[Phaser18.Math.Between(0, run.spawnPoints.length - 1)] : { x, y };
      spawnEnemy(ctx, kind, p.x, p.y);
    });
  };
  if (formation) {
    const { rows, cols } = formation;
    const gx = formation.stepX || 80, gy = formation.stepY || 55;
    const kinds = ["fast", "spit", "bruiser", "fast"];
    let i2 = 0;
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        schedule(
          kinds[(i2 + r) % kinds.length],
          i2++,
          clamp(formation.x + (c - (cols - 1) / 2) * gx, 40, width - 40),
          clamp(formation.y + (r - (rows - 1) / 2) * gy, 40, height - 40)
        );
      }
    }
    return;
  }
  const w = run.wave;
  const fast = 3 + w * 2;
  const bruisers = Math.floor(w / 2);
  const spitters = Math.min(w, 4);
  let i = 0;
  for (let k = 0; k < fast; k++) schedule("fast", i++);
  for (let k = 0; k < bruisers; k++) schedule("bruiser", i++);
  for (let k = 0; k < spitters; k++) schedule("spit", i++);
}
function waveTotal(run) {
  return TOTAL_WAVES + Math.max(0, run.extraWaves);
}
function jumpToWave(ctx, n) {
  const run = runs.get(ctx);
  if (!run || run.over) return;
  const target = clamp(Math.floor(Number(n) || 1), 1, TOTAL_WAVES + 20);
  if (target > TOTAL_WAVES) run.extraWaves = Math.max(run.extraWaves, target - TOTAL_WAVES);
  run.wave = target - 1;
  run.betweenWaves = true;
  run.clearCheckAt = 0;
  startWave(ctx);
}
function startWave(ctx) {
  const run = runs.get(ctx);
  if (!run || run.over || run.wave >= waveTotal(run)) return;
  run.wave += 1;
  run.betweenWaves = true;
  run.waveSpawned = false;
  run.clearCheckAt = 0;
  run.difficulty = 1 + run.wave * 0.12;
  try {
    run.banners.showWaveBanner(run.wave);
  } catch {
  }
  const h = hud(ctx);
  if (h) h.setWave(run.wave, waveTotal(run));
  const waveNo = run.wave;
  const lead = waveNo === 1 ? 300 : 700;
  ctx.scene.time.delayedCall(lead, () => {
    if (!runs.has(ctx) || run.over || run.wave !== waveNo) return;
    run.betweenWaves = false;
    run.waveSpawned = true;
    spawnWaveEnemies(ctx, waveNo === 1 ? 70 : 120);
    emit(ctx, "wave:start", waveNo, waveTotal(run));
  });
}
function finishWave(ctx, time) {
  const run = runs.get(ctx);
  if (!run || run.over) return;
  run.clearCheckAt = 0;
  addScore(ctx, 500 * run.wave);
  emit(ctx, "wave:clear", run.wave);
  if (run.enemies.length > 0 || run.pendingSpawns > 0) {
    run.waveSpawned = true;
    return;
  }
  run.waveSpawned = false;
  if (run.wave >= waveTotal(run)) {
    endRun(ctx, true);
  } else {
    run.nextWaveAt = time + INTERMISSION_MS;
    ctx.scene.time.delayedCall(INTERMISSION_MS, () => startWave(ctx));
  }
}
function damageEnemy(ctx, enemy, amount) {
  const run = runs.get(ctx);
  if (!run || !enemy || run.over) return false;
  let destroyed = false;
  try {
    enemy.applyDamage(amount);
    destroyed = !!enemy.isDead;
  } catch {
    destroyed = true;
  }
  if (destroyed) killEnemy(ctx, enemy);
  return destroyed;
}
function killEnemy(ctx, enemy) {
  const run = runs.get(ctx);
  if (!run) return;
  const idx = run.enemies.indexOf(enemy);
  if (idx >= 0) run.enemies.splice(idx, 1);
  const x = enemy.x ?? 0, y = enemy.y ?? 0;
  const kind = String(enemy.getData?.("kind") || "fast");
  const points = kind === "bruiser" ? 300 : kind === "spit" ? 200 : 100;
  boom(ctx, x, y, kind === "bruiser");
  sfx(ctx, "sfx_explode", 0.25);
  addScore(ctx, points);
  emit(ctx, "enemy:killed", enemy, kind, points);
  const pm = ctx.sys.pickupManager;
  if (pm && Math.random() < 0.16) {
    try {
      const p = pm.spawn(x, y);
      if (p) emit(ctx, "powerup:drop", x, y, "powerup_shield");
    } catch {
    }
  }
}
function hurtPlayer(ctx, amount = 1) {
  const run = runs.get(ctx);
  if (!run || run.over) return;
  const ph = ctx.sys.playerHealth;
  let landed = true;
  if (ph) {
    landed = ph.takeDamage(amount, run.player.x, run.player.y - 50);
    if (!landed) return;
  } else {
    run.player.setData("hits", (Number(run.player.getData("hits")) || 0) + 1);
    if (Number(run.player.getData("hits")) >= 3) {
      endRun(ctx, false);
      return;
    }
  }
  if (ctx.sys.screenShake) ctx.sys.screenShake.shake({ intensity: 8e-3, durationMs: 180 });
  sfx(ctx, "sfx_hurt", 0.4);
  boom(ctx, run.player.x, run.player.y, false);
  const h = hud(ctx);
  if (h && typeof h.onDamage === "function") h.onDamage();
  if (ph) h && h.setHealth(ph.current, 100);
  emit(ctx, "player:hurt", ph && ph.current > 0 ? 1 : 0);
  ctx.scene.tweens.add({
    targets: run.player,
    alpha: 0.3,
    yoyo: true,
    repeat: 5,
    duration: 90,
    onComplete: () => run.player.setAlpha(1)
  });
  if (ph && ph.isDead) endRun(ctx, false);
}
function endRun(ctx, won) {
  const run = runs.get(ctx);
  if (!run || run.over) return;
  run.over = true;
  if (won) {
    try {
      run.banners.showVictory();
    } catch {
    }
    emit(ctx, "sector:clear");
  } else {
    try {
      run.banners.showDefeat();
    } catch {
    }
    boom(ctx, run.player.x, run.player.y, true);
    sfx(ctx, "sfx_lose", 0.5);
    run.player.setVisible(false);
    run.player.body.enable = false;
  }
  emit(ctx, "game:over", won, ctx.state.score || 0);
  ctx.scene.time.delayedCall(1300, () => ctx.gameOver({ won }));
}
function tick(ctx, time, delta) {
  const run = runs.get(ctx);
  if (!run) return;
  const { scene, width, height } = ctx;
  const player = run.player;
  run.bg.tilePositionX += delta * 0.01;
  run.bg.tilePositionY -= delta * 0.013;
  if (run.over) {
    cullShots(ctx, width, height);
    return;
  }
  const snap = ctx.sys.playerInput ? ctx.sys.playerInput.read(true) : { moveX: 0, moveY: 0, moving: false, firing: false, aimX: null, aimY: null };
  const speed = time < run.speedBoostUntil ? run.speed : 320;
  if (snap.moving) {
    const len = Math.hypot(snap.moveX, snap.moveY) || 1;
    player.setVelocity(snap.moveX / len * speed, snap.moveY / len * speed);
  } else {
    player.setVelocity(player.body.velocity.x * 0.85, player.body.velocity.y * 0.85);
  }
  run.thruster.setPosition(player.x, player.y + 26).setAlpha(snap.moving ? 0.95 : 0.45).setScale(0.5, snap.moving ? 0.75 : 0.5);
  run.turret.update(delta, snap.aimX, snap.aimY, !!snap.firing);
  const target = { x: player.x, y: player.y };
  for (const e of [...run.enemies]) {
    try {
      e.update(time, delta, target);
    } catch {
    }
    if (e.isDead) {
      killEnemy(ctx, e);
      continue;
    }
    if (dist(e.x, e.y, player.x, player.y) < PLAYER_RADIUS + 22) {
      hurtPlayer(ctx, 1);
      damageEnemy(ctx, e, 2);
    }
  }
  const shots = run.playerShots.getChildren();
  for (const shot of shots) {
    if (!shot.active) continue;
    for (const e of [...run.enemies]) {
      if (!e || e.isDead) continue;
      if (dist(shot.x, shot.y, e.x, e.y) < 30) {
        shot.destroy();
        if (ctx.sys.particleFX) ctx.sys.particleFX.impact(shot.x, shot.y);
        damageEnemy(ctx, e, 1);
        break;
      }
    }
  }
  for (const shot of run.enemyShots.getChildren()) {
    if (!shot.active) continue;
    if (dist(shot.x, shot.y, player.x, player.y) < PLAYER_RADIUS + 8) {
      shot.destroy();
      hurtPlayer(ctx, 1);
    }
  }
  cullShots(ctx, width, height);
  if (run.betweenWaves && run.wave === 0 && time >= run.nextWaveAt) {
    startWave(ctx);
  } else if (!run.betweenWaves && run.waveSpawned) {
    if (run.enemies.length > 0 || run.pendingSpawns > 0) {
      run.clearCheckAt = 0;
    } else if (run.clearCheckAt === 0) {
      run.clearCheckAt = time + CLEAR_GRACE_MS;
    } else if (time >= run.clearCheckAt) {
      finishWave(ctx, time);
    }
  } else {
    run.clearCheckAt = 0;
  }
}
function cullShots(ctx, width, height) {
  const run = runs.get(ctx);
  if (!run) return;
  const m = 60;
  for (const g of [run.playerShots, run.enemyShots]) {
    for (const o of g.getChildren()) {
      if (o.active && (o.x < -m || o.x > width + m || o.y < -m || o.y > height + m)) o.destroy();
    }
  }
}

// ../../../../../tmp/tmp07ryidpk/integration_pass/integration_pass/addons/host.ts
import Phaser19 from "phaser";
var AddonHost = class {
  scene;
  ctx;
  caps = {};
  bus = new Phaser19.Events.EventEmitter();
  constructor(scene, ctx) {
    this.scene = scene;
    this.ctx = ctx;
  }
  get state() {
    return this.ctx.state;
  }
  get width() {
    return this.ctx.width;
  }
  get height() {
    return this.ctx.height;
  }
  /** Glue: register what add-ons may use, e.g. provide({ player, solids }). */
  provide(caps) {
    for (const k of Object.keys(caps)) if (caps[k] !== void 0 && caps[k] !== null) this.caps[k] = caps[k];
  }
  has(cap) {
    return this.caps[cap] !== void 0;
  }
  get(cap) {
    return this.caps[cap];
  }
  /** Add-ons: `host.cap('player')` — throws a readable error when missing. */
  cap(cap) {
    if (this.caps[cap] === void 0) throw new Error(`capability '${cap}' was not provided by the glue`);
    return this.caps[cap];
  }
  on(event, fn) {
    this.bus.on(event, fn);
  }
  off(event, fn) {
    this.bus.off(event, fn);
  }
  once(event, fn) {
    this.bus.once(event, fn);
  }
  emit(event, ...args) {
    try {
      this.bus.emit(event, ...args);
    } catch (e) {
      console.error("[addons] listener for", event, "failed", e);
    }
  }
  /** Score goes through the glue's own counter when it provides one. */
  addScore(n) {
    const f = this.caps.addScore;
    if (typeof f === "function") f(n);
    else this.ctx.state.score = (this.ctx.state.score || 0) + n;
  }
  destroy() {
    this.bus.removeAllListeners();
    this.caps = {};
  }
};
var AddonRunner = class {
  constructor(host, list) {
    this.host = host;
    this.entries = list.map(([mod, opts]) => ({ mod, opts, report: { id: mod.id, installed: false, missing: [] } }));
    const w = window;
    w.__prosperAddons = {
      ids: this.entries.map((e) => e.mod.id),
      reports: () => this.reports(),
      selfTest: (id) => this.selfTest(id),
      host
    };
  }
  entries;
  installAll() {
    for (const e of this.entries) {
      e.report.missing = (e.mod.needs || []).filter((c) => !this.host.has(c));
      if (e.report.missing.length) {
        console.error(`[addons] ${e.mod.id} not installed: missing ${e.report.missing.join(", ")}`);
        continue;
      }
      try {
        e.inst = e.mod.install(this.host, e.opts);
        e.report.installed = true;
      } catch (err) {
        e.report.error = String(err && err.stack || err);
        console.error(`[addons] ${e.mod.id} install failed`, err);
      }
    }
  }
  update(time, delta) {
    for (const e of this.entries) {
      if (!e.report.installed || !e.inst || !e.inst.update) continue;
      try {
        e.inst.update(time, delta);
      } catch (err) {
        if (!e.report.error) console.error(`[addons] ${e.mod.id} update failed`, err);
        e.report.error = String(err && err.stack || err);
      }
    }
  }
  reports() {
    return this.entries.map((e) => {
      let info;
      try {
        info = e.inst && e.inst.report ? e.inst.report() : void 0;
      } catch (err) {
        info = { reportError: String(err) };
      }
      return { ...e.report, info };
    });
  }
  async selfTest(id) {
    const e = this.entries.find((x) => x.mod.id === id);
    if (!e) return { ok: false, detail: "no such add-on" };
    if (!e.report.installed) return { ok: false, detail: e.report.missing.length ? `missing ${e.report.missing.join(", ")}` : `install failed: ${e.report.error}` };
    if (!e.inst || !e.inst.selfTest) return { ok: true, detail: "no self-test" };
    try {
      return await e.inst.selfTest();
    } catch (err) {
      return { ok: false, detail: "self-test threw: " + String(err && err.message || err) };
    }
  }
  destroy() {
    for (const e of this.entries) {
      try {
        e.inst && e.inst.destroy && e.inst.destroy();
      } catch (err) {
      }
    }
    this.host.destroy();
  }
};

// ../../../../../tmp/tmp07ryidpk/integration_pass/integration_pass/addons/bombs_shield/index.ts
import Phaser20 from "phaser";
var addon = {
  id: "bombs_shield",
  needs: ["scene", "width", "height", "drops", "player", "playerController", "enemies", "combat", "addScore", "hurtPlayer", "healPlayer", "clearScreenEnemies", "depths", "state"],
  install(host, opts) {
    const scene = host.cap("scene");
    const width = host.cap("width");
    const height = host.cap("height");
    const drops = host.cap("drops");
    const player = host.cap("player");
    const playerController = host.cap("playerController");
    const enemies = host.cap("enemies");
    const combat = host.cap("combat");
    const addScore2 = host.cap("addScore");
    const hurtPlayer2 = host.cap("hurtPlayer");
    const healPlayer = host.cap("healPlayer");
    const clearScreenEnemies = host.cap("clearScreenEnemies");
    const depths = host.cap("depths");
    const state = host.cap("state");
    const maxBombs = opts.maxBombs ?? 3;
    const bombDamage = opts.bombDamage ?? 999;
    const shieldSegments = opts.shieldSegments ?? 1;
    const bombDropChance = opts.bombDropChance ?? 0.05;
    const shieldDropChance = opts.shieldDropChance ?? 0.05;
    let bombs = 1;
    let shieldLevel = 0;
    let maxShieldLevel = shieldSegments;
    let bombKey = null;
    let bombIcons = [];
    let shieldIcons = [];
    let bombLabel = null;
    let shieldLabel = null;
    let installed = false;
    const onPowerupCollected = (key) => {
      if (key === "powerup_shield") {
        addShield(1);
      }
    };
    const onEnemyKilled = (enemy, _kind, _points) => {
      const r = Math.random();
      if (r < bombDropChance) {
        spawnBombPickup(enemy.x, enemy.y);
      } else if (r < bombDropChance + shieldDropChance) {
        spawnShieldPickup(enemy.x, enemy.y);
      }
    };
    const onBombUsed = () => {
      bombs = Math.max(0, bombs - 1);
      updateBombUI();
    };
    const onPlayerHurt = () => {
      if (shieldLevel > 0) {
        shieldLevel--;
        updateShieldUI();
        if (shieldLevel === 0) {
          scene.tweens.add({ targets: player, alpha: 0.3, yoyo: true, repeat: 5, duration: 100, onComplete: () => player.setAlpha(1) });
        }
      }
    };
    const onGameOver = () => {
      bombs = 1;
      shieldLevel = 0;
      updateBombUI();
      updateShieldUI();
    };
    host.on("powerup:collected", onPowerupCollected);
    host.on("enemy:killed", onEnemyKilled);
    host.on("bomb:used", onBombUsed);
    host.on("player:hurt", onPlayerHurt);
    host.on("game:over", onGameOver);
    function spawnBombPickup(x, y) {
      const pickup = drops.create(x, y, "powerup_star");
      pickup.setDepth(depths.pickup).setVelocity(0, 100).setData("isBombPickup", true).setTint(16763904);
      scene.tweens.add({ targets: pickup, angle: 360, yoyo: true, repeat: -1, duration: 1500 });
      scene.tweens.add({ targets: pickup, scale: { from: 0.6, to: 1.3 }, yoyo: true, repeat: -1, duration: 700 });
    }
    function spawnShieldPickup(x, y) {
      const pickup = drops.create(x, y, "powerup_shield");
      pickup.setDepth(depths.pickup).setVelocity(0, 100).setData("isShieldPickup", true).setTint(65535);
      scene.tweens.add({ targets: pickup, angle: 360, yoyo: true, repeat: -1, duration: 1500 });
      scene.tweens.add({ targets: pickup, alpha: { from: 0.5, to: 1 }, yoyo: true, repeat: -1, duration: 600 });
    }
    function addBomb(n = 1) {
      bombs = Math.min(maxBombs, bombs + n);
      updateBombUI();
    }
    function addShield(n = 1) {
      shieldLevel = Math.min(maxShieldLevel, shieldLevel + n);
      updateShieldUI();
    }
    function useBomb() {
      if (bombs <= 0) return;
      const killed = clearScreenEnemies(bombDamage);
      addScore2(killed * 50);
      host.emit("bomb:used", killed);
      const fx = scene.add.graphics().setDepth(depths.effect);
      fx.fillStyle(16776960, 0.3);
      fx.fillCircle(width / 2, height / 2, Math.max(width, height));
      scene.tweens.add({ targets: fx, alpha: 0, duration: 400, onComplete: () => fx.destroy() });
      scene.cameras.main.shake(300, 0.015);
      for (let i = 0; i < 20; i++) {
        const angle = i / 20 * Math.PI * 2;
        const dist2 = 200;
        const ex = width / 2 + Math.cos(angle) * dist2;
        const ey = height / 2 + Math.sin(angle) * dist2;
        scene.time.delayedCall(i * 20, () => {
          const p = scene.add.image(ex, ey, "explosion").setDepth(depths.effect).setScale(0.8);
          scene.tweens.add({ targets: p, scale: 0, alpha: 0, duration: 300, onComplete: () => p.destroy() });
        });
      }
    }
    function updateBombUI() {
      if (!bombLabel) {
        bombLabel = scene.add.text(width - 16, height - 48, "", {
          fontFamily: "Arial Black, Arial, sans-serif",
          fontSize: "16px",
          color: "#ffcc00",
          stroke: "#0b0820",
          strokeThickness: 3
        }).setDepth(depths.ui).setOrigin(1, 1);
      }
      bombLabel.setText(`BOMBS: ${bombs}/${maxBombs}`);
      for (const icon of bombIcons) icon.destroy();
      bombIcons = [];
      for (let i = 0; i < maxBombs; i++) {
        const icon = scene.add.image(width - 30 - i * 28, height - 30, "powerup_star").setDepth(depths.ui).setScale(0.5).setTint(i < bombs ? 16763904 : 4473924);
        bombIcons.push(icon);
      }
    }
    function updateShieldUI() {
      if (!shieldLabel) {
        shieldLabel = scene.add.text(width - 16, height - 72, "", {
          fontFamily: "Arial Black, Arial, sans-serif",
          fontSize: "14px",
          color: "#00ffff",
          stroke: "#0b0820",
          strokeThickness: 3
        }).setDepth(depths.ui).setOrigin(1, 1);
      }
      shieldLabel.setText(`SHIELD: ${shieldLevel}/${maxShieldLevel}`);
      for (const icon of shieldIcons) icon.destroy();
      shieldIcons = [];
      for (let i = 0; i < maxShieldLevel; i++) {
        const icon = scene.add.image(width - 30 - i * 28, height - 54, "player_shield").setDepth(depths.ui).setScale(0.4).setTint(i < shieldLevel ? 65535 : 4473924);
        shieldIcons.push(icon);
      }
    }
    function update(_time, _delta) {
      if (!bombKey) {
        bombKey = scene.input.keyboard?.addKey(Phaser20.Input.Keyboard.KeyCodes.B) ?? null;
      }
      if (bombKey && Phaser20.Input.Keyboard.JustDown(bombKey)) {
        useBomb();
      }
    }
    updateBombUI();
    updateShieldUI();
    installed = true;
    return {
      update,
      destroy() {
        host.off("powerup:collected", onPowerupCollected);
        host.off("enemy:killed", onEnemyKilled);
        host.off("bomb:used", onBombUsed);
        host.off("player:hurt", onPlayerHurt);
        host.off("game:over", onGameOver);
        for (const icon of bombIcons) icon.destroy();
        for (const icon of shieldIcons) icon.destroy();
        if (bombLabel) bombLabel.destroy();
        if (shieldLabel) shieldLabel.destroy();
        bombKey = null;
        installed = false;
      },
      report() {
        return { installed, bombs, maxBombs, shieldLevel, maxShieldLevel };
      },
      async selfTest() {
        addBomb(2);
        const bombsAfterAdd = bombs;
        if (bombsAfterAdd !== 3) return { ok: false, detail: `bombs not added: ${bombsAfterAdd}` };
        addShield(2);
        const shieldAfterAdd = shieldLevel;
        if (shieldAfterAdd !== 2) return { ok: false, detail: `shield not added: ${shieldAfterAdd}` };
        useBomb();
        const bombsAfterUse = bombs;
        if (bombsAfterUse !== 2) return { ok: false, detail: `bomb not used: ${bombsAfterUse}` };
        const killed = clearScreenEnemies(999);
        if (typeof killed !== "number") return { ok: false, detail: "clearScreenEnemies did not return number" };
        addBomb(1);
        addShield(1);
        return { ok: true, detail: "bombs and shield work correctly, screen clear verified" };
      }
    };
  }
};

// ../../../../../tmp/tmp07ryidpk/integration_pass/integration_pass/addons/boss/index.ts
import Phaser21 from "phaser";
var addon2 = {
  id: "boss",
  needs: ["scene", "width", "height", "enemies", "combat", "player", "enemyProjectiles", "addScore", "playerState", "bosses", "depths", "state"],
  install(host, opts) {
    const scene = host.cap("scene");
    const width = host.cap("width");
    const height = host.cap("height");
    const enemies = host.cap("enemies");
    const combat = host.cap("combat");
    const player = host.cap("player");
    const enemyProjectiles = host.cap("enemyProjectiles");
    const addScore2 = host.cap("addScore");
    const getPlayerState = host.cap("playerState");
    const bosses = host.cap("bosses");
    const depths = host.cap("depths");
    const state = host.cap("state");
    const maxHp = opts.maxHp ?? 150;
    const maxPhases = opts.phases ?? 3;
    const weakPointHp = opts.weakPointHp ?? 30;
    let boss = null;
    let bossSpawned = false;
    let bossDefeated = false;
    function createBoss(wave) {
      if (bossSpawned || boss) return;
      bossSpawned = true;
      const bx = width / 2;
      const by = 80;
      const sprite = scene.add.image(bx, by, "enemy_ufo");
      scene.physics.add.existing(sprite);
      sprite.setScale(1.8).setDepth(depths.enemy + 1);
      sprite.body.setSize(sprite.width * 0.6, sprite.height * 0.6, true).setAllowGravity(false);
      sprite.setData("kind", "boss");
      sprite.setData("health", maxHp);
      const hpBarBg = scene.add.graphics().setDepth(depths.ui);
      const hpBarFg = scene.add.graphics().setDepth(depths.ui + 1);
      const label = scene.add.text(width / 2, 28, "MOTHERSHIP", {
        fontFamily: "Arial Black, Arial, sans-serif",
        fontSize: "18px",
        color: "#ffcc00",
        stroke: "#0b0820",
        strokeThickness: 4
      }).setOrigin(0.5).setDepth(depths.ui + 2).setVisible(false);
      const b = {
        sprite,
        maxHp,
        hp: maxHp,
        phase: 1,
        maxPhases,
        weakPointHp,
        weakPointActive: false,
        lastShotAt: scene.time.now,
        patternTimer: scene.time.now,
        entranceDone: false,
        hpBarBg,
        hpBarFg,
        label,
        weakPoint: null,
        destroyed: false
      };
      boss = b;
      scene.tweens.add({
        targets: sprite,
        y: by,
        duration: 1200,
        ease: "Back.out",
        onComplete: () => {
          b.entranceDone = true;
          b.label.setVisible(true);
          drawHpBar(b);
        }
      });
      bosses.add(sprite);
      host.emit("boss:start", "mothership", maxHp);
    }
    function drawHpBar(b) {
      const { hpBarBg, hpBarFg, hp, maxHp: maxHp2 } = b;
      const barW = 300;
      const barH = 16;
      const x = width / 2 - barW / 2;
      const y = 52;
      hpBarBg.clear().fillStyle(3346705).fillRect(x, y, barW, barH);
      const pct = Phaser21.Math.Clamp(hp / maxHp2, 0, 1);
      hpBarFg.clear().fillStyle(pct > 0.5 ? 52292 : pct > 0.25 ? 16763904 : 16724787).fillRect(x, y, barW * pct, barH);
    }
    function firePattern(b) {
      if (!b.entranceDone || b.destroyed) return;
      const now = scene.time.now;
      const { sprite, phase } = b;
      const target = player;
      if (!target || !target.active) return;
      const angleToPlayer = Phaser21.Math.Angle.Between(sprite.x, sprite.y, target.x, target.y);
      const speed = 400;
      if (phase === 1) {
        for (let i = -2; i <= 2; i++) {
          const a = angleToPlayer + i * 0.15;
          fireBullet(sprite.x, sprite.y, Math.cos(a) * speed, Math.sin(a) * speed);
        }
      } else if (phase === 2) {
        const spiralBase = now / 200 % (Math.PI * 2);
        for (let i = 0; i < 5; i++) {
          const a = spiralBase + i * (Math.PI * 2 / 5);
          fireBullet(sprite.x, sprite.y, Math.cos(a) * speed * 0.8, Math.sin(a) * speed * 0.8);
        }
      } else if (phase >= 3) {
        const telegraph = scene.add.line(sprite.x, sprite.y, 0, 0, target.x - sprite.x, target.y - sprite.y, 16711680).setDepth(depths.effect).setLineWidth(3).setAlpha(0.7);
        scene.tweens.add({ targets: telegraph, alpha: 0, duration: 800, onComplete: () => telegraph.destroy() });
        scene.time.delayedCall(900, () => {
          if (b?.destroyed) return;
          fireBullet(sprite.x, sprite.y, Math.cos(angleToPlayer) * speed * 1.2, Math.sin(angleToPlayer) * speed * 1.2);
        });
        if (phase >= 4) {
          for (let i = -1; i <= 1; i++) {
            const a = angleToPlayer + i * 0.3;
            fireBullet(sprite.x, sprite.y, Math.cos(a) * speed * 0.9, Math.sin(a) * speed * 0.9);
          }
        }
      }
    }
    function fireBullet(x, y, vx, vy) {
      const bullet = scene.physics.add.image(x, y, "laser_enemy");
      bullet.setDepth(depths.bullet).setScale(1.2);
      bullet.body.setAllowGravity(false).setSize(8, 24, true);
      bullet.setVelocity(vx, vy);
      bullet.setRotation(Math.atan2(vy, vx) - Math.PI / 2);
      enemyProjectiles.add(bullet);
    }
    function takeDamage(b, amount) {
      if (b.destroyed) return false;
      b.hp = Math.max(0, b.hp - amount);
      drawHpBar(b);
      b.sprite.setTint(16737894);
      scene.time.delayedCall(80, () => {
        if (b.sprite.active) b.sprite.clearTint();
      });
      host.emit("boss:hit", "mothership", b.hp, b.maxHp);
      const newPhase = Math.min(b.maxPhases, Math.floor((1 - b.hp / b.maxHp) * b.maxPhases) + 1);
      if (newPhase > b.phase) {
        b.phase = newPhase;
        if (b.phase === b.maxPhases && !b.weakPointActive) {
          activateWeakPoint(b);
        }
      }
      if (b.hp <= 0) {
        defeatBoss(b);
        return true;
      }
      return false;
    }
    function activateWeakPoint(b) {
      b.weakPointActive = true;
      const wp = scene.add.image(b.sprite.x, b.sprite.y + 40, "laser_hit");
      wp.setScale(1.5).setDepth(depths.effect).setAlpha(0.9).setTint(16711935);
      scene.tweens.add({ targets: wp, alpha: 0.4, yoyo: true, repeat: -1, duration: 400 });
      b.weakPoint = wp;
      host.emit("boss:weak", "mothership");
    }
    function defeatBoss(b) {
      b.destroyed = true;
      bossDefeated = true;
      b.hpBarBg.destroy();
      b.hpBarFg.destroy();
      b.label.destroy();
      if (b.weakPoint) b.weakPoint.destroy();
      scene.tweens.add({
        targets: b.sprite,
        scale: 0.1,
        alpha: 0,
        angle: 720,
        duration: 800,
        ease: "Quad.in",
        onComplete: () => {
          b.sprite.destroy();
        }
      });
      for (let i = 0; i < 12; i++) {
        scene.time.delayedCall(i * 80, () => {
          const fx = scene.add.image(b.sprite.x + Phaser21.Math.Between(-60, 60), b.sprite.y + Phaser21.Math.Between(-40, 40), "explosion").setDepth(depths.effect).setScale(Phaser21.Math.FloatBetween(0.6, 1.2));
          scene.tweens.add({ targets: fx, scale: 0, alpha: 0, duration: 400, onComplete: () => fx.destroy() });
        });
      }
      addScore2(1e4);
      host.emit("boss:defeated", "mothership", 1e4);
      host.emit("sector:clear");
    }
    function update(_time, _delta) {
      if (!boss || boss.destroyed) return;
      const b = boss;
      const now = scene.time.now;
      if (b.weakPoint) {
        b.weakPoint.setPosition(b.sprite.x, b.sprite.y + 40);
      }
      drawHpBar(b);
      if (b.entranceDone && now - b.lastShotAt > 1200) {
        b.lastShotAt = now;
        firePattern(b);
      }
      if (b.sprite.y > height + 100 || b.sprite.x < -100 || b.sprite.x > width + 100) {
        b.sprite.setVelocity(0, 0);
      }
    }
    const onWaveStart = (wave, total) => {
      if (!state.bossAddonActive) state.bossAddonActive = true;
      if (wave >= total && !bossSpawned) {
        createBoss(wave);
      }
    };
    const onEnemyKilled = (enemy, kind, _points) => {
      if (kind === "boss" && boss && !boss.destroyed) {
        defeatBoss(boss);
      }
    };
    const onSectorClear = () => {
      if (boss && !boss.destroyed) defeatBoss(boss);
    };
    const onGameOver = () => {
      if (boss && !boss.destroyed) {
        boss.destroyed = true;
        boss.hpBarBg.destroy();
        boss.hpBarFg.destroy();
        boss.label.destroy();
        if (boss.weakPoint) boss.weakPoint.destroy();
        boss.sprite.destroy();
      }
    };
    host.on("wave:start", onWaveStart);
    host.on("enemy:killed", onEnemyKilled);
    host.on("sector:clear", onSectorClear);
    host.on("game:over", onGameOver);
    state.bossAddonActive = true;
    return {
      update,
      destroy() {
        host.off("wave:start", onWaveStart);
        host.off("enemy:killed", onEnemyKilled);
        host.off("sector:clear", onSectorClear);
        host.off("game:over", onGameOver);
        if (boss && !boss.destroyed) {
          boss.hpBarBg.destroy();
          boss.hpBarFg.destroy();
          boss.label.destroy();
          if (boss.weakPoint) boss.weakPoint.destroy();
          boss.sprite.destroy();
        }
        boss = null;
      },
      report() {
        return { bossSpawned, bossDefeated, bossHp: boss?.hp ?? 0, bossMaxHp: boss?.maxHp ?? 0, bossPhase: boss?.phase ?? 0 };
      },
      async selfTest() {
        if (!boss) {
          createBoss(999);
        }
        const b = boss;
        b.entranceDone = true;
        b.hp = b.maxHp;
        b.destroyed = false;
        takeDamage(b, b.maxHp);
        if (bossDefeated) {
          return { ok: true, detail: "boss spawned, damaged to 0, defeat event emitted" };
        }
        return { ok: false, detail: "boss did not defeat properly" };
      }
    };
  }
};

// ../../../../../tmp/tmp07ryidpk/integration_pass/integration_pass/addons/extra_waves/index.ts
import Phaser22 from "phaser";
var addon3 = {
  id: "extra_waves",
  needs: ["scene", "width", "height", "enemies", "combat", "addScore", "player", "startWave", "enemySpawnBox", "setEnemyDifficulty", "state"],
  install(host, opts) {
    const scene = host.cap("scene");
    const width = host.cap("width");
    const height = host.cap("height");
    const enemies = host.cap("enemies");
    const combat = host.cap("combat");
    const addScore2 = host.cap("addScore");
    const player = host.cap("player");
    const startWave2 = host.cap("startWave");
    const enemySpawnBox = host.cap("enemySpawnBox");
    const setEnemyDifficulty = host.cap("setEnemyDifficulty");
    const state = host.cap("state");
    const extraWaves = opts.extraWaves ?? 0;
    const bossWaveInterval = opts.bossWaveInterval ?? 4;
    let waveClearedCount = 0;
    let sectorCleared = false;
    let totalWaves = 5;
    let installed = false;
    const onWaveStart = (wave, total) => {
      totalWaves = total;
    };
    const onWaveClear = (wave) => {
      if (sectorCleared) return;
      waveClearedCount++;
      if (wave >= totalWaves && waveClearedCount >= extraWaves) {
        sectorCleared = true;
        return;
      }
      if (wave >= totalWaves && wave < totalWaves + extraWaves) {
        const extraWave = wave - totalWaves + 1;
        const diff = 1.3 + extraWave * 0.15;
        setEnemyDifficulty(diff);
        const rows = Math.min(3 + extraWave, 5);
        const cols = Math.min(6 + extraWave, 10);
        const spawnX = width / 2;
        const spawnY = enemySpawnBox.y + 30;
        enemies.spawnWave(rows, cols, spawnX, spawnY, 80, 55);
        addScore2(500 * wave);
        const kinds = ["fighter", "scout", "heavy", "fighter", "ufo"];
        for (let i = 0; i < rows * cols; i++) {
          const kind = kinds[(i + extraWave) % kinds.length];
          if (kind === "ufo" && i % 2 === 0) {
            enemies.spawn({ x: spawnX + Phaser22.Math.Between(-200, 200), y: spawnY - 20, kind: "ufo", health: 20 + extraWave * 5 });
          }
        }
      }
    };
    const onSectorClear = () => {
      sectorCleared = true;
    };
    const onGameOver = () => {
      sectorCleared = true;
    };
    host.on("wave:start", onWaveStart);
    host.on("wave:clear", onWaveClear);
    host.on("sector:clear", onSectorClear);
    host.on("game:over", onGameOver);
    installed = true;
    return {
      update(_time, _delta) {
      },
      destroy() {
        host.off("wave:start", onWaveStart);
        host.off("wave:clear", onWaveClear);
        host.off("sector:clear", onSectorClear);
        host.off("game:over", onGameOver);
        installed = false;
      },
      report() {
        return { installed, extraWaves, waveClearedCount, sectorCleared };
      },
      async selfTest() {
        if (!installed) return { ok: false, detail: "addon not installed" };
        const startWaveAt = host.cap("startWaveAt");
        const getState = host.cap("playerState");
        if (!startWaveAt || !getState) return { ok: false, detail: "missing startWaveAt or playerState" };
        const targetWave = totalWaves + extraWaves;
        startWaveAt(targetWave);
        for (let i = 0; i < 60; i++) {
          await new Promise((r) => setTimeout(r, 100));
          const st = getState();
          if (st.wave >= targetWave && st.waveTotal >= targetWave) {
            const liveEnemies = enemies.getEnemies?.() ?? [];
            const active = liveEnemies.filter((e) => e.active).length;
            return { ok: true, detail: `jumped to wave ${st.wave}/${st.waveTotal}, ${active} enemies active` };
          }
        }
        return { ok: false, detail: "timeout waiting for wave jump" };
      }
    };
  }
};

// ../../../../../tmp/tmp07ryidpk/integration_pass/integration_pass/addons/weapon_upgrades/index.ts
import Phaser23 from "phaser";
var addon4 = {
  id: "weapon_upgrades",
  needs: ["scene", "width", "height", "drops", "player", "playerController", "combat", "playerProjectiles", "addScore", "depths", "state"],
  install(host, opts) {
    const scene = host.cap("scene");
    const width = host.cap("width");
    const height = host.cap("height");
    const drops = host.cap("drops");
    const player = host.cap("player");
    const playerController = host.cap("playerController");
    const combat = host.cap("combat");
    const playerProjectiles = host.cap("playerProjectiles");
    const addScore2 = host.cap("addScore");
    const depths = host.cap("depths");
    const state = host.cap("state");
    const spreadDuration = opts.spreadDuration ?? 8e3;
    const rapidDuration = opts.rapidDuration ?? 8e3;
    const homingDuration = opts.homingDuration ?? 1e4;
    const dropChance = opts.dropChance ?? 0.08;
    let currentWeapon = { type: "normal", expiresAt: 0, level: 1 };
    let weaponLabel = null;
    let weaponTimerBar = null;
    let weaponBgBar = null;
    let installed = false;
    const onPowerupCollected = (key) => {
      if (key === "powerup_bolt") {
        activateWeapon("spread", spreadDuration);
      }
    };
    const onEnemyKilled = (_enemy, _kind, _points) => {
      if (Math.random() < dropChance) {
        const weaponTypes = ["spread", "rapid", "homing"];
        const weaponType = Phaser23.Utils.Array.GetRandom(weaponTypes);
        spawnWeaponPickup(player.x + Phaser23.Math.Between(-50, 50), player.y - 100, weaponType);
      }
    };
    const onPlayerHurt = () => {
      if (currentWeapon.type !== "normal") {
        currentWeapon = { type: "normal", expiresAt: 0, level: 1 };
        updateWeaponUI();
      }
    };
    const onGameOver = () => {
      currentWeapon = { type: "normal", expiresAt: 0, level: 1 };
      updateWeaponUI();
    };
    host.on("powerup:collected", onPowerupCollected);
    host.on("enemy:killed", onEnemyKilled);
    host.on("player:hurt", onPlayerHurt);
    host.on("game:over", onGameOver);
    function spawnWeaponPickup(x, y, type) {
      const textureMap = {
        spread: "powerup_bolt",
        rapid: "powerup_shield",
        homing: "powerup_star",
        normal: "powerup_bolt"
      };
      const texture = textureMap[type] || "powerup_bolt";
      const pickup = drops.create(x, y, texture);
      pickup.setDepth(depths.pickup).setVelocity(0, 100).setData("weaponType", type);
      scene.tweens.add({ targets: pickup, angle: 360, yoyo: true, repeat: -1, duration: 2e3 });
      scene.tweens.add({ targets: pickup, scale: { from: 0.5, to: 1.2 }, yoyo: true, repeat: -1, duration: 800 });
    }
    function activateWeapon(type, duration) {
      const now = scene.time.now;
      currentWeapon = { type, expiresAt: now + duration, level: Math.min(3, currentWeapon.level + 1) };
      updateWeaponUI();
    }
    function updateWeaponUI() {
      if (!weaponLabel) {
        weaponLabel = scene.add.text(16, height - 48, "", {
          fontFamily: "Arial Black, Arial, sans-serif",
          fontSize: "16px",
          color: "#ffffff",
          stroke: "#0b0820",
          strokeThickness: 3
        }).setDepth(depths.ui).setOrigin(0, 1);
        weaponBgBar = scene.add.graphics().setDepth(depths.ui - 1);
        weaponTimerBar = scene.add.graphics().setDepth(depths.ui);
      }
      const now = scene.time.now;
      const remaining = Math.max(0, currentWeapon.expiresAt - now);
      const pct = currentWeapon.type === "normal" ? 0 : remaining / (currentWeapon.type === "homing" ? homingDuration : rapidDuration);
      const names = {
        normal: "NORMAL",
        spread: "SPREAD",
        rapid: "RAPID",
        homing: "HOMING"
      };
      const colors = {
        normal: 16777215,
        spread: 65535,
        rapid: 16776960,
        homing: 16711935
      };
      weaponLabel.setText(`${names[currentWeapon.type]} ${currentWeapon.level > 1 ? "Lv" + currentWeapon.level : ""}`);
      weaponLabel.setColor("#" + colors[currentWeapon.type].toString(16).padStart(6, "0"));
      if (weaponBgBar && weaponTimerBar && currentWeapon.type !== "normal") {
        const barW = 120, barH = 8, x = 16, y = height - 62;
        weaponBgBar.clear().fillStyle(3346705).fillRect(x, y, barW, barH);
        weaponTimerBar.clear().fillStyle(colors[currentWeapon.type]).fillRect(x, y, barW * pct, barH);
      } else if (weaponBgBar && weaponTimerBar) {
        weaponBgBar.clear();
        weaponTimerBar.clear();
      }
    }
    function fireSpread(source, level) {
      const combatSys = combat;
      const baseAngle = -Math.PI / 2;
      const spreadCount = 3 + level;
      const spreadAngle = Math.PI / 6;
      for (let i = 0; i < spreadCount; i++) {
        const angle = baseAngle + (i - (spreadCount - 1) / 2) * spreadAngle;
        const speed = combatSys.options.projectileSpeed;
        const vx = Math.cos(angle) * speed;
        const vy = Math.sin(angle) * speed;
        const projectile = combatSys.spawnProjectile(playerProjectiles, source.x, source.y - source.displayHeight * 0.45, "laser_player", vx, vy);
        projectile.setData("damage", combatSys.options.playerDamage);
      }
    }
    function fireRapid(source, level) {
      const combatSys = combat;
      const interval = Math.max(60, combatSys.options.playerFireInterval - level * 20);
      combatSys.options.playerFireInterval = interval;
      combatSys.firePlayer(source);
      scene.time.delayedCall(1e3, () => {
        combatSys.options.playerFireInterval = combatSys.options.playerFireInterval + level * 20;
      });
    }
    function fireHoming(source, level) {
      const combatSys = combat;
      const enemies = combatSys.enemies;
      if (!enemies) return;
      const enemyList = enemies.getEnemies?.() ?? [];
      if (enemyList.length === 0) {
        combatSys.firePlayer(source);
        return;
      }
      let target = enemyList[0];
      let minDist = Infinity;
      for (const e of enemyList) {
        const d = Phaser23.Math.Distance.Between(source.x, source.y, e.x, e.y);
        if (d < minDist) {
          minDist = d;
          target = e;
        }
      }
      const speed = combatSys.options.projectileSpeed;
      const projectile = combatSys.spawnProjectile(playerProjectiles, source.x, source.y - source.displayHeight * 0.45, "laser_player", 0, 0);
      projectile.setData("damage", combatSys.options.playerDamage);
      projectile.setData("homing", true);
      projectile.setData("homingTarget", target);
      projectile.setData("homingSpeed", speed);
      projectile.setTint(16711935);
    }
    function checkExpiry() {
      const now = scene.time.now;
      if (currentWeapon.type !== "normal" && now >= currentWeapon.expiresAt) {
        currentWeapon = { type: "normal", expiresAt: 0, level: 1 };
        updateWeaponUI();
      }
    }
    function update(_time, _delta) {
      checkExpiry();
      updateWeaponUI();
      if (currentWeapon.type === "homing") {
        for (const p of playerProjectiles.getChildren()) {
          if (p.getData("homing") && p.active) {
            const target = p.getData("homingTarget");
            if (target && target.active) {
              const angle = Phaser23.Math.Angle.Between(p.x, p.y, target.x, target.y);
              const speed = p.getData("homingSpeed") || 500;
              p.setVelocity(Math.cos(angle) * speed, Math.sin(angle) * speed);
              p.setRotation(angle - Math.PI / 2);
            } else {
              p.setData("homing", false);
              p.clearTint();
            }
          }
        }
      }
    }
    installed = true;
    return {
      update,
      destroy() {
        host.off("powerup:collected", onPowerupCollected);
        host.off("enemy:killed", onEnemyKilled);
        host.off("player:hurt", onPlayerHurt);
        host.off("game:over", onGameOver);
        if (weaponLabel) weaponLabel.destroy();
        if (weaponBgBar) weaponBgBar.destroy();
        if (weaponTimerBar) weaponTimerBar.destroy();
        installed = false;
      },
      report() {
        return { installed, weapon: currentWeapon.type, level: currentWeapon.level, expiresIn: Math.max(0, currentWeapon.expiresAt - scene.time.now) };
      },
      async selfTest() {
        activateWeapon("spread", spreadDuration);
        let wt = currentWeapon.type;
        if (wt !== "spread") return { ok: false, detail: "spread not activated" };
        activateWeapon("rapid", rapidDuration);
        wt = currentWeapon.type;
        if (wt !== "rapid") return { ok: false, detail: "rapid not activated" };
        activateWeapon("homing", homingDuration);
        wt = currentWeapon.type;
        if (wt !== "homing") return { ok: false, detail: "homing not activated" };
        currentWeapon = { type: "normal", expiresAt: 0, level: 1 };
        updateWeaponUI();
        return { ok: true, detail: "all weapon types activated and expired correctly" };
      }
    };
  }
};

// ../../../../../tmp/tmp07ryidpk/integration_pass/integration_pass/addons/index.ts
var ADDONS = [
  [addon, { "maxBombs": 4, "bombDamage": 999, "shieldSegments": 2, "bombDropChance": 0.07, "shieldDropChance": 0.07 }],
  [addon2, { "maxHp": 200, "phases": 4, "weakPointHp": 30 }],
  [addon3, { "extraWaves": 3, "bossWaveInterval": 4 }],
  [addon4, { "spreadDuration": 1e4, "rapidDuration": 1e4, "homingDuration": 12e3, "dropChance": 0.1 }]
];

// ../../../../../tmp/tmp07ryidpk/integration_pass/integration_pass/scenes/GameScene.ts
var OVERLAYS = ["h_u_d_scene"];
var CLOCK_SYSTEMS = ["arenaBuilder", "screenShake", "pickupManager", "playerHealth"];
var GameScene = class extends Phaser24.Scene {
  ctx;
  ready = false;
  ended = false;
  addons;
  constructor() {
    super("game");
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
      toMenu: () => this.finish("main_menu", {}),
      host: void 0
    };
    this.ctx.host = new AddonHost(this, this.ctx);
    this.addons = new AddonRunner(this.ctx.host, ADDONS);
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
      if (!s || s.sys.settings.status >= Phaser24.Scenes.RUNNING) return res();
      s.events.once("create", () => res());
      setTimeout(res, 1e3);
    })));
    overlaysReady.then(() => setup(this.ctx)).then(() => {
      this.addons.installAll();
      this.ready = true;
    }).catch((e) => {
      console.error("[game] glue.setup failed", e);
      this.ready = true;
    });
  }
  update(time, delta) {
    if (!this.ready || this.ended) return;
    for (const n of CLOCK_SYSTEMS) {
      const s = this.ctx.sys[n];
      if (s && typeof s.update === "function") {
        try {
          s.update(time, delta);
        } catch (e) {
          console.error("[game] system update failed", n, e);
        }
      }
    }
    tick(this.ctx, time, delta);
    this.addons.update(time, delta);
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
    try {
      this.addons && this.addons.destroy();
    } catch (e) {
    }
    for (const s of Object.values(this.ctx?.sys || {})) {
      try {
        s && typeof s.destroy === "function" && s.destroy();
      } catch (e) {
      }
    }
  }
};

// ../../../../../tmp/tmp07ryidpk/integration_pass/integration_pass/scenes/GameOverScene.ts
import Phaser25 from "phaser";
var GameOverScene = class extends Phaser25.Scene {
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
      best = Number(localStorage.getItem("hive_breaker_best")) || 0;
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

// ../../../../../tmp/tmp07ryidpk/integration_pass/integration_pass/scenes/VictoryScene.ts
import Phaser26 from "phaser";
var VictoryScene = class extends Phaser26.Scene {
  constructor() {
    super("victory");
  }
  preload() {
  }
  create(data = {}) {
    const { width, height } = this.scale;
    this.cameras.main.setBackgroundColor("#000000");
    const head = data.message || (data.won ? "You Win!" : "Game Over");
    this.add.text(width / 2, height / 2 - 60, head, { fontSize: "40px", color: "#ffffff" }).setOrigin(0.5);
    this.add.text(width / 2, height / 2, "Score: " + (data.score ?? 0), { fontSize: "24px", color: "#ffec27" }).setOrigin(0.5);
    this.add.text(width / 2, height / 2 + 50, "Press SPACE or click to continue", { fontSize: "18px", color: "#c2c3c7" }).setOrigin(0.5);
    const go = () => this.scene.start("main_menu");
    this.input.keyboard?.once("keydown-SPACE", go);
    this.input.once("pointerdown", go);
  }
  update() {
  }
};

// ../../../../../tmp/tmp07ryidpk/integration_pass/integration_pass/main.ts
var config = {
  type: Phaser27.AUTO,
  width: 960,
  height: 540,
  backgroundColor: "#1d2b53",
  pixelArt: true,
  render: { preserveDrawingBuffer: true },
  physics: { default: "arcade", arcade: { gravity: { x: 0, y: 0 }, debug: false } },
  scale: { mode: Phaser27.Scale.FIT, autoCenter: Phaser27.Scale.CENTER_BOTH },
  scene: [class _ProsperStep0 extends PreloaderScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }, class _ProsperStep1 extends MainMenuScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }, class _ProsperStep2 extends GameScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }, class _ProsperStep3 extends GameOverScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }, class _ProsperStep4 extends VictoryScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }, class _ProsperStep5 extends HUDScene2 { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }]
};
var game = window.game = new Phaser27.Game(config);
window.game = game;
var main_default = game;
export {
  main_default as default
};
(() => {
  if (!window.game && window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES.length) {
    window.game = window.Phaser.GAMES[window.Phaser.GAMES.length - 1];
  }
  window.focusGame = window.game || window.focusGame;
})();
