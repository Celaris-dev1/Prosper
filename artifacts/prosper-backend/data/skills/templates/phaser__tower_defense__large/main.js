// ../../../../../tmp/tmplxgzdtdt/integration_pass/integration_pass/main.ts
import Phaser16 from "phaser";

// ../../../../../tmp/tmplxgzdtdt/integration_pass/integration_pass/scenes/PreloaderScene.ts
import Phaser2 from "phaser";
var PreloaderScene = class extends Phaser2.Scene {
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
    this.load.image("enemy_boss", "asset_manifest/assets/downloaded/enemy_boss/towerDefense_tile271.png");
    this.load.image("enemy_brown", "asset_manifest/assets/downloaded/enemy_brown/towerDefense_tile247.png");
    this.load.image("enemy_green", "asset_manifest/assets/downloaded/enemy_green/towerDefense_tile245.png");
    this.load.image("enemy_grey", "asset_manifest/assets/downloaded/enemy_grey/towerDefense_tile248.png");
    this.load.image("enemy_red", "asset_manifest/assets/downloaded/enemy_red/towerDefense_tile246.png");
    this.load.image("enemy_tank_green", "asset_manifest/assets/downloaded/enemy_tank_green/towerDefense_tile268.png");
    this.load.image("enemy_tank_sand", "asset_manifest/assets/downloaded/enemy_tank_sand/towerDefense_tile269.png");
    this.load.image("explosion_1", "asset_manifest/assets/downloaded/explosion_1/towerDefense_tile019.png");
    this.load.image("explosion_2", "asset_manifest/assets/downloaded/explosion_2/towerDefense_tile020.png");
    this.load.image("explosion_3", "asset_manifest/assets/downloaded/explosion_3/towerDefense_tile021.png");
    this.load.image("fire_1", "asset_manifest/assets/downloaded/fire_1/towerDefense_tile295.png");
    this.load.image("fire_2", "asset_manifest/assets/downloaded/fire_2/towerDefense_tile296.png");
    this.load.image("fire_3", "asset_manifest/assets/downloaded/fire_3/towerDefense_tile297.png");
    this.load.image("fire_4", "asset_manifest/assets/downloaded/fire_4/towerDefense_tile298.png");
    this.load.image("projectile_bullet", "asset_manifest/assets/downloaded/projectile_bullet/towerDefense_tile272.png");
    this.load.image("projectile_rocket", "asset_manifest/assets/downloaded/projectile_rocket/towerDefense_tile251.png");
    this.load.image("projectile_shell", "asset_manifest/assets/downloaded/projectile_shell/towerDefense_tile274.png");
    this.load.image("tank_turret_green", "asset_manifest/assets/downloaded/tank_turret_green/towerDefense_tile249.png");
    this.load.image("tank_turret_sand", "asset_manifest/assets/downloaded/tank_turret_sand/towerDefense_tile250.png");
    this.load.image("tile_build_pad", "asset_manifest/assets/downloaded/tile_build_pad/towerDefense_tile038.png");
    this.load.image("tile_bush_a", "asset_manifest/assets/downloaded/tile_bush_a/towerDefense_tile130.png");
    this.load.image("tile_bush_b", "asset_manifest/assets/downloaded/tile_bush_b/towerDefense_tile131.png");
    this.load.image("tile_dirt_path", "asset_manifest/assets/downloaded/tile_dirt_path/towerDefense_tile050.png");
    this.load.image("tile_grass", "asset_manifest/assets/downloaded/tile_grass/towerDefense_tile024.png");
    this.load.image("tile_rock_a", "asset_manifest/assets/downloaded/tile_rock_a/towerDefense_tile135.png");
    this.load.image("tile_rock_b", "asset_manifest/assets/downloaded/tile_rock_b/towerDefense_tile136.png");
    this.load.image("tower_base", "asset_manifest/assets/downloaded/tower_base/towerDefense_tile181.png");
    this.load.image("turret_cannon", "asset_manifest/assets/downloaded/turret_cannon/towerDefense_tile205.png");
    this.load.image("turret_frost", "asset_manifest/assets/downloaded/turret_frost/towerDefense_tile206.png");
    this.load.image("turret_gun", "asset_manifest/assets/downloaded/turret_gun/towerDefense_tile203.png");
    this.load.audio("sfx_click", "asset_manifest/assets/downloaded/sfx_click/click_001.ogg");
    this.load.audio("sfx_confirm", "asset_manifest/assets/downloaded/sfx_confirm/confirmation_001.ogg");
    this.load.audio("sfx_explode", "asset_manifest/assets/downloaded/sfx_explode/glass_001.ogg");
    this.load.audio("sfx_gold", "asset_manifest/assets/downloaded/sfx_gold/drop_001.ogg");
    this.load.audio("sfx_select", "asset_manifest/assets/downloaded/sfx_select/select_001.ogg");
    this.load.audio("sfx_upgrade", "asset_manifest/assets/downloaded/sfx_upgrade/maximize_002.ogg");
    this.load.image('hint_mountain_background', 'asset_manifest/assets/downloaded/hint_mountain_background/Mountains.jpg');
    this.load.image("hint_keep_sprite", "asset_manifest/assets/downloaded/hint_keep_sprite/Walk_1.gif");
  }
  create() {
    this.scene.start("main_menu");
  }
  update() {
  }
};

// ../../../../../tmp/tmplxgzdtdt/integration_pass/integration_pass/scenes/MainMenuScene.ts
import Phaser3 from "phaser";
var MainMenuScene = class extends Phaser3.Scene {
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
    this.add.text(width / 2, height * 0.28, "BASTION PASS", {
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

// ../../../../../tmp/tmplxgzdtdt/integration_pass/integration_pass/scenes/GameOverScene.ts
import Phaser4 from "phaser";
var GameOverScene = class extends Phaser4.Scene {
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
      best = Number(localStorage.getItem("bastion_pass_best")) || 0;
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

// ../../../../../tmp/tmplxgzdtdt/integration_pass/integration_pass/scenes/VictoryScene.ts
import Phaser5 from "phaser";
var VictoryScene = class extends Phaser5.Scene {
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

// ../../../../../tmp/tmplxgzdtdt/integration_pass/integration_pass/scenes/GameScene.ts
import Phaser15 from "phaser";

// ../../../../../tmp/tmplxgzdtdt/asset_pipeline/systems/assets/loader.ts
import Phaser6 from "phaser";

// ../../../../../tmp/tmplxgzdtdt/asset_pipeline/systems/assets/catalog.ts
var OVERSIZE_WARNING_BYTES = 15e5;
var ASSET_CATALOG = [
  // Enemies
  { key: "enemy_boss", kind: "image", path: "asset_manifest/assets/downloaded/enemy_boss/towerDefense_tile271.png", approxBytes: 4096, license: "CC0" },
  { key: "enemy_brown", kind: "image", path: "asset_manifest/assets/downloaded/enemy_brown/towerDefense_tile247.png", approxBytes: 4096, license: "CC0" },
  { key: "enemy_green", kind: "image", path: "asset_manifest/assets/downloaded/enemy_green/towerDefense_tile245.png", approxBytes: 4096, license: "CC0" },
  { key: "enemy_grey", kind: "image", path: "asset_manifest/assets/downloaded/enemy_grey/towerDefense_tile248.png", approxBytes: 4096, license: "CC0" },
  { key: "enemy_red", kind: "image", path: "asset_manifest/assets/downloaded/enemy_red/towerDefense_tile246.png", approxBytes: 4096, license: "CC0" },
  { key: "enemy_tank_green", kind: "image", path: "asset_manifest/assets/downloaded/enemy_tank_green/towerDefense_tile268.png", approxBytes: 4096, license: "CC0" },
  { key: "enemy_tank_sand", kind: "image", path: "asset_manifest/assets/downloaded/enemy_tank_sand/towerDefense_tile269.png", approxBytes: 4096, license: "CC0" },
  // Explosions
  { key: "explosion_1", kind: "image", path: "asset_manifest/assets/downloaded/explosion_1/towerDefense_tile019.png", approxBytes: 4096, license: "CC0" },
  { key: "explosion_2", kind: "image", path: "asset_manifest/assets/downloaded/explosion_2/towerDefense_tile020.png", approxBytes: 4096, license: "CC0" },
  { key: "explosion_3", kind: "image", path: "asset_manifest/assets/downloaded/explosion_3/towerDefense_tile021.png", approxBytes: 4096, license: "CC0" },
  // Fire
  { key: "fire_1", kind: "image", path: "asset_manifest/assets/downloaded/fire_1/towerDefense_tile295.png", approxBytes: 4096, license: "CC0" },
  { key: "fire_2", kind: "image", path: "asset_manifest/assets/downloaded/fire_2/towerDefense_tile296.png", approxBytes: 4096, license: "CC0" },
  { key: "fire_3", kind: "image", path: "asset_manifest/assets/downloaded/fire_3/towerDefense_tile297.png", approxBytes: 4096, license: "CC0" },
  { key: "fire_4", kind: "image", path: "asset_manifest/assets/downloaded/fire_4/towerDefense_tile298.png", approxBytes: 4096, license: "CC0" },
  // Projectiles
  { key: "projectile_bullet", kind: "image", path: "asset_manifest/assets/downloaded/projectile_bullet/towerDefense_tile272.png", approxBytes: 4096, license: "CC0" },
  { key: "projectile_rocket", kind: "image", path: "asset_manifest/assets/downloaded/projectile_rocket/towerDefense_tile251.png", approxBytes: 4096, license: "CC0" },
  { key: "projectile_shell", kind: "image", path: "asset_manifest/assets/downloaded/projectile_shell/towerDefense_tile274.png", approxBytes: 4096, license: "CC0" },
  // Turrets / towers
  { key: "tank_turret_green", kind: "image", path: "asset_manifest/assets/downloaded/tank_turret_green/towerDefense_tile249.png", approxBytes: 4096, license: "CC0" },
  { key: "tank_turret_sand", kind: "image", path: "asset_manifest/assets/downloaded/tank_turret_sand/towerDefense_tile250.png", approxBytes: 4096, license: "CC0" },
  { key: "tower_base", kind: "image", path: "asset_manifest/assets/downloaded/tower_base/towerDefense_tile181.png", approxBytes: 4096, license: "CC0" },
  { key: "turret_cannon", kind: "image", path: "asset_manifest/assets/downloaded/turret_cannon/towerDefense_tile205.png", approxBytes: 4096, license: "CC0" },
  { key: "turret_frost", kind: "image", path: "asset_manifest/assets/downloaded/turret_frost/towerDefense_tile206.png", approxBytes: 4096, license: "CC0" },
  { key: "turret_gun", kind: "image", path: "asset_manifest/assets/downloaded/turret_gun/towerDefense_tile203.png", approxBytes: 4096, license: "CC0" },
  // Terrain tiles
  { key: "tile_build_pad", kind: "image", path: "asset_manifest/assets/downloaded/tile_build_pad/towerDefense_tile038.png", approxBytes: 4096, license: "CC0" },
  { key: "tile_bush_a", kind: "image", path: "asset_manifest/assets/downloaded/tile_bush_a/towerDefense_tile130.png", approxBytes: 4096, license: "CC0" },
  { key: "tile_bush_b", kind: "image", path: "asset_manifest/assets/downloaded/tile_bush_b/towerDefense_tile131.png", approxBytes: 4096, license: "CC0" },
  { key: "tile_dirt_path", kind: "image", path: "asset_manifest/assets/downloaded/tile_dirt_path/towerDefense_tile050.png", approxBytes: 4096, license: "CC0" },
  { key: "tile_grass", kind: "image", path: "asset_manifest/assets/downloaded/tile_grass/towerDefense_tile024.png", approxBytes: 4096, license: "CC0" },
  { key: "tile_rock_a", kind: "image", path: "asset_manifest/assets/downloaded/tile_rock_a/towerDefense_tile135.png", approxBytes: 4096, license: "CC0" },
  { key: "tile_rock_b", kind: "image", path: "asset_manifest/assets/downloaded/tile_rock_b/towerDefense_tile136.png", approxBytes: 4096, license: "CC0" },
  // Audio
  { key: "sfx_click", kind: "audio", path: "asset_manifest/assets/downloaded/sfx_click/click_001.ogg", approxBytes: 2e4, license: "CC0" },
  { key: "sfx_confirm", kind: "audio", path: "asset_manifest/assets/downloaded/sfx_confirm/confirmation_001.ogg", approxBytes: 3e4, license: "CC0" },
  { key: "sfx_explode", kind: "audio", path: "asset_manifest/assets/downloaded/sfx_explode/glass_001.ogg", approxBytes: 4e4, license: "CC0" },
  { key: "sfx_gold", kind: "audio", path: "asset_manifest/assets/downloaded/sfx_gold/drop_001.ogg", approxBytes: 25e3, license: "CC0" },
  { key: "sfx_select", kind: "audio", path: "asset_manifest/assets/downloaded/sfx_select/select_001.ogg", approxBytes: 2e4, license: "CC0" },
  { key: "sfx_upgrade", kind: "audio", path: "asset_manifest/assets/downloaded/sfx_upgrade/maximize_002.ogg", approxBytes: 3e4, license: "CC0" },
  // Hint art (attribution-required licenses)
  { key: "hint_mountain_background", kind: "image", path: "asset_manifest/assets/downloaded/tile_dirt_path/towerDefense_tile050.png", approxBytes: 9e5, license: "CC-BY 3.0" },
  { key: "hint_keep_sprite", kind: "image", path: "asset_manifest/assets/downloaded/hint_keep_sprite/Walk_1.gif", approxBytes: 12e4, license: "CC-BY-SA 4.0" }
];
var REQUIRED_TEXTURE_KEYS = ASSET_CATALOG.filter((e) => e.kind === "image").map((e) => e.key);
var REQUIRED_AUDIO_KEYS = ASSET_CATALOG.filter((e) => e.kind === "audio").map((e) => e.key);
var byKey = /* @__PURE__ */ new Map();
for (const entry of ASSET_CATALOG) {
  if (byKey.has(entry.key)) {
    throw new Error(`[catalog] duplicate asset key rejected: ${entry.key}`);
  }
  byKey.set(entry.key, entry);
}
function isCatalogKey(key) {
  return byKey.has(key);
}

// ../../../../../tmp/tmplxgzdtdt/asset_pipeline/systems/assets/loader.ts
var AssetLoader = class {
  scene;
  onError;
  warnings = [];
  failed = [];
  loadedImages = [];
  loadedAudio = [];
  queued = false;
  constructor(scene, onError) {
    this.scene = scene;
    this.onError = onError ?? null;
  }
  /** Queue every catalog asset into the scene's Phaser loader. */
  preloadAll() {
    if (this.queued) return;
    this.queued = true;
    const seen = /* @__PURE__ */ new Set();
    for (const entry of ASSET_CATALOG) {
      if (seen.has(entry.key)) {
        this.fail(entry.key, entry.path, "duplicate asset key rejected");
        continue;
      }
      seen.add(entry.key);
      if (entry.approxBytes > OVERSIZE_WARNING_BYTES) {
        this.warnings.push({
          key: entry.key,
          message: `oversized asset (~${Math.round(entry.approxBytes / 1024)} KB) may slow the boot load`
        });
      }
      if (entry.kind === "image") {
        this.scene.load.image(entry.key, entry.path);
      } else {
        this.scene.load.audio(entry.key, entry.path);
      }
    }
    this.scene.load.on(Phaser6.Loader.Events.FILE_LOAD_ERROR, (file) => {
      this.fail(file.key, file.src, "file failed to load");
    });
  }
  /** Called from the scene's create() after the load completes. */
  validateLoaded() {
    const tex = this.scene.textures;
    const audioCache = this.scene.cache.audio;
    for (const entry of ASSET_CATALOG) {
      if (this.failed.includes(entry.key)) continue;
      if (entry.kind === "image") {
        if (tex.exists(entry.key)) {
          this.loadedImages.push(entry.key);
        } else {
          this.fail(entry.key, entry.path, "texture missing after load");
        }
      } else if (audioCache.exists(entry.key)) {
        this.loadedAudio.push(entry.key);
      } else {
        this.fail(entry.key, entry.path, "audio missing after load");
      }
    }
    return this.report();
  }
  /** Resolve a texture key, falling back to a catalog key if missing. */
  resolveTexture(key, fallbackKey) {
    if (this.scene.textures.exists(key)) return key;
    if (isCatalogKey(fallbackKey) && this.scene.textures.exists(fallbackKey)) {
      this.warnings.push({ key, message: `texture '${key}' missing; using '${fallbackKey}'` });
      return fallbackKey;
    }
    this.fail(key, "", "no texture and no catalog fallback");
    return fallbackKey;
  }
  fail(key, path, reason) {
    if (!this.failed.includes(key)) this.failed.push(key);
    if (this.onError) {
      this.onError(key, path);
    } else {
      throw new Error(`[asset_pipeline] asset '${key}' (${path}) failed: ${reason}`);
    }
  }
  report() {
    return {
      loadedImages: [...this.loadedImages],
      loadedAudio: [...this.loadedAudio],
      warnings: [...this.warnings],
      failed: [...this.failed]
    };
  }
};

// ../../../../../tmp/tmplxgzdtdt/asset_pipeline/systems/assets/procedural_textures.ts
var RANGE_PREFIX = "proc_range_";
var RING_PREFIX = "proc_ring_";
var GLOW_PREFIX = "proc_glow_";
var ProceduralTextures = class {
  scene;
  /** Memo of key -> true for textures we generated this session. */
  generated = /* @__PURE__ */ new Set();
  constructor(scene) {
    this.scene = scene;
  }
  /** Guard: refuse to procedurally generate anything the catalog provides. */
  assertNotCatalog(key) {
    if (isCatalogKey(key)) {
      throw new Error(
        `[procedural_textures] refusing to generate '${key}': a real catalog file exists for it`
      );
    }
  }
  ensure(key, width, height, draw) {
    if (this.scene.textures.exists(key)) {
      this.generated.add(key);
      return key;
    }
    this.assertNotCatalog(key);
    const g2 = this.scene.make.graphics({ x: 0, y: 0 }, false);
    draw(g2);
    g2.generateTexture(key, width, height);
    g2.destroy();
    this.generated.add(key);
    return key;
  }
  /**
   * Filled translucent circle showing a tower's attack range.
   * No catalog sprite exists for range indicators, so generation is correct.
   */
  rangeCircle(radius, color = 8378623, alpha = 0.18) {
    const size = Math.ceil(radius * 2) + 4;
    const key = `${RANGE_PREFIX}${radius}_${color.toString(16)}`;
    return this.ensure(key, size, size, (g2) => {
      g2.fillStyle(color, alpha);
      g2.fillCircle(size / 2, size / 2, radius);
      g2.lineStyle(2, color, 0.8);
      g2.strokeCircle(size / 2, size / 2, radius);
    });
  }
  /** Thin outline ring highlighting a selected build spot. */
  highlightRing(radius, color = 16770170, thickness = 3) {
    const size = Math.ceil(radius * 2) + 4;
    const key = `${RING_PREFIX}${radius}_${color.toString(16)}`;
    return this.ensure(key, size, size, (g2) => {
      g2.lineStyle(thickness, color, 0.9);
      g2.strokeCircle(size / 2, size / 2, radius);
    });
  }
  /** Soft radial glow used behind explosion/fire catalog sprites. */
  glow(radius, color = 16755251, alpha = 0.35) {
    const size = Math.ceil(radius * 2) + 4;
    const key = `${GLOW_PREFIX}${radius}_${color.toString(16)}`;
    return this.ensure(key, size, size, (g2) => {
      for (let i = 3; i >= 1; i--) {
        g2.fillStyle(color, alpha / 3 * (4 - i));
        g2.fillCircle(size / 2, size / 2, radius * i / 3);
      }
    });
  }
  /** True if this cache generated the given key this session. */
  hasGenerated(key) {
    return this.generated.has(key);
  }
  /** Number of textures generated (for tests / diagnostics). */
  generatedCount() {
    return this.generated.size;
  }
  /** Clear memo only; the TextureManager keeps ownership of the textures. */
  reset() {
    this.generated.clear();
  }
};

// ../../../../../tmp/tmplxgzdtdt/audio_system/systems/audio/mixer.ts
var MIN_VOLUME = 0;
var MAX_VOLUME = 1;
function clampVolume(value) {
  if (typeof value !== "number" || !Number.isFinite(value)) return MIN_VOLUME;
  return Math.min(MAX_VOLUME, Math.max(MIN_VOLUME, value));
}
var Mixer = class {
  volumes = { master: 1, sfx: 0.8, music: 0.5 };
  muted = false;
  constructor(initial) {
    if (initial) {
      if (typeof initial.master === "number") this.volumes.master = clampVolume(initial.master);
      if (typeof initial.sfx === "number") this.volumes.sfx = clampVolume(initial.sfx);
      if (typeof initial.music === "number") this.volumes.music = clampVolume(initial.music);
    }
  }
  setVolume(channel, value) {
    this.volumes[channel] = clampVolume(value);
  }
  getVolume(channel) {
    return this.volumes[channel];
  }
  /** Effective volume for a channel: 0 when muted. */
  effective(channel) {
    if (this.muted) return 0;
    return clampVolume(this.volumes.master * this.volumes[channel]);
  }
  toggleMute() {
    this.muted = !this.muted;
    return this.muted;
  }
  setMuted(muted) {
    this.muted = !!muted;
  }
  isMuted() {
    return this.muted;
  }
  snapshot() {
    return {
      master: this.volumes.master,
      sfx: this.volumes.sfx,
      music: this.volumes.music,
      muted: this.muted
    };
  }
  /** Restore from a snapshot (e.g. persisted settings). Values are clamped. */
  restore(snapshot) {
    if (typeof snapshot.master === "number") this.setVolume("master", snapshot.master);
    if (typeof snapshot.sfx === "number") this.setVolume("sfx", snapshot.sfx);
    if (typeof snapshot.music === "number") this.setVolume("music", snapshot.music);
    if (typeof snapshot.muted === "boolean") this.setMuted(snapshot.muted);
  }
};

// ../../../../../tmp/tmplxgzdtdt/audio_system/systems/audio/events_map.ts
var AUDIO_BANK_KEYS = [
  "sfx_click",
  "sfx_confirm",
  "sfx_explode",
  "sfx_gold",
  "sfx_select",
  "sfx_upgrade"
];
var EVENT_KEYS = {
  shot_archer: "sfx_select",
  shot_cannon: "sfx_explode",
  shot_frost: "sfx_click",
  hit: "sfx_click",
  enemy_death: "sfx_explode",
  coin_pickup: "sfx_gold",
  keep_damage: "sfx_explode",
  wave_start: "sfx_confirm",
  victory: "sfx_confirm",
  defeat: "sfx_explode",
  ui_click: "sfx_click",
  ui_confirm: "sfx_confirm",
  ui_select: "sfx_select",
  tower_place: "sfx_click",
  tower_upgrade: "sfx_upgrade"
};
var EVENT_TO_KEY = EVENT_KEYS;
function isAudioEvent(name) {
  return Object.prototype.hasOwnProperty.call(EVENT_TO_KEY, name);
}
function bindingFor(event) {
  return EVENT_TO_KEY[event];
}

// ../../../../../tmp/tmplxgzdtdt/audio_system/systems/audio/sfx.ts
var DEFAULT_SFX_OVERLAP_CAP = 4;
var SfxController = class {
  scene = null;
  mixer;
  overlapCap;
  playing = [];
  constructor(options) {
    if (!options || !options.mixer) throw new Error("SfxController requires a Mixer");
    this.mixer = options.mixer;
    this.overlapCap = typeof options.overlapCap === "number" && options.overlapCap >= 1 ? Math.floor(options.overlapCap) : DEFAULT_SFX_OVERLAP_CAP;
  }
  /** Attach to a scene; call from scene create(). */
  attach(scene) {
    this.scene = scene;
    scene.events.on(Phaser.Scenes.Events.UPDATE, this.prune, this);
    scene.events.once(Phaser.Scenes.Events.SHUTDOWN, this.detach, this);
  }
  detach() {
    if (this.scene) {
      this.scene.events.off(Phaser.Scenes.Events.UPDATE, this.prune, this);
    }
    this.scene = null;
    this.playing = [];
  }
  prune() {
    this.playing = this.playing.filter((p) => p.markerOrSound && p.markerOrSound.isPlaying);
  }
  /** AudioBank.has — true when the key exists in the loaded audio cache. */
  has(key) {
    if (!this.scene) return false;
    try {
      return this.scene.cache.audio.exists(key);
    } catch {
      return false;
    }
  }
  /** Validate the whole event map against the currently loaded bank. */
  validateBank(options = {}) {
    const warn = typeof options.warn === "function" ? options.warn : () => {
    };
    let valid = 0;
    const missing = [];
    for (const key of AUDIO_BANK_KEYS) {
      if (!this.has(key)) missing.push(key);
    }
    for (const event of Object.keys(EVENT_KEYS)) {
      const key = EVENT_KEYS[event];
      if (this.has(key)) {
        valid += 1;
      } else {
        warn(`Missing audio key "${key}" for event "${event}"`);
      }
    }
    return { totalEvents: Object.keys(EVENT_KEYS).length, validEvents: valid, missingKeys: missing };
  }
  /** Play a raw bank key. Returns the sound, or null when missing/capped. */
  playKey(key, volume = 1, rate = 1) {
    if (!this.scene) return null;
    if (!this.has(key)) return null;
    this.prune();
    const live = this.playing.filter((p) => p.key === key).length;
    if (live >= this.overlapCap) return null;
    const effective = this.mixer.effective("sfx") * clamp01(volume);
    if (effective <= 0) return null;
    const sound = this.scene.sound.add(key, { volume: effective, rate });
    sound.play();
    this.playing.push({ key, markerOrSound: sound });
    return sound;
  }
  /** Play a mapped gameplay event. Unknown/missing events fail silently. */
  playEvent(event, volume = 1, rate = 1) {
    const key = bindingFor(event);
    if (!key) return null;
    return this.playKey(key, volume, rate);
  }
};
function clamp01(value) {
  if (typeof value !== "number" || !Number.isFinite(value)) return 1;
  return Math.min(1, Math.max(0, value));
}

// ../../../../../tmp/tmplxgzdtdt/audio_system/systems/audio/music.ts
var SCENE_RECIPES = {
  main_menu: { key: "sfx_select", detune: -1200, volumeScale: 0.25, rate: 0.5 },
  game: { key: "sfx_click", detune: -700, volumeScale: 0.18, rate: 0.4 },
  victory: { key: "sfx_confirm", detune: 0, volumeScale: 0.5, rate: 1 },
  game_over: { key: "sfx_explode", detune: -400, volumeScale: 0.4, rate: 0.6 }
};
var MusicController = class {
  scene = null;
  mixer;
  current = null;
  currentScene = null;
  unlocked = false;
  constructor(mixer) {
    if (!mixer) throw new Error("MusicController requires a Mixer");
    this.mixer = mixer;
  }
  attach(scene) {
    this.scene = scene;
    this.registerUnlock(scene);
  }
  detach() {
    this.stop();
    this.scene = null;
  }
  /**
   * Browser autoplay policy: WebAudio contexts start suspended until a user
   * gesture. Hook the first pointerdown/keydown to resume the context.
   */
  registerUnlock(scene) {
    if (this.unlocked) return;
    const unlock = () => {
      this.unlocked = true;
      this.resumeContext();
      scene.input.off("pointerdown", unlock);
      scene.input.keyboard?.off("keydown", unlock);
      if (this.currentScene) this.playForScene(this.currentScene, true);
    };
    scene.input.on("pointerdown", unlock);
    scene.input.keyboard?.on("keydown", unlock);
  }
  resumeContext() {
    try {
      const ctx = this.scene?.sound?.context;
      if (ctx && typeof ctx.resume === "function" && ctx.state !== "running") {
        void ctx.resume();
      }
    } catch {
    }
  }
  /** Start (or switch to) the ambient loop for a scene. */
  playForScene(sceneName, force = false) {
    if (!this.scene) return;
    if (this.currentScene === sceneName && !force) return;
    this.stop();
    this.currentScene = sceneName;
    const recipe = SCENE_RECIPES[sceneName];
    try {
      if (!this.scene.cache.audio.exists(recipe.key)) return;
    } catch {
      return;
    }
    const volume = this.mixer.effective("music") * recipe.volumeScale;
    if (volume <= 0) return;
    const sound = this.scene.sound.add(recipe.key, {
      loop: true,
      volume,
      rate: recipe.rate,
      detune: recipe.detune
    });
    sound.play();
    this.current = sound;
  }
  stop() {
    if (this.current) {
      try {
        this.current.stop();
        this.current.destroy();
      } catch {
      }
      this.current = null;
    }
  }
  isPlaying() {
    return !!(this.current && this.current.isPlaying);
  }
  currentSceneName() {
    return this.currentScene;
  }
};

// ../../../../../tmp/tmplxgzdtdt/audio_system/systems/audio/mute_toggle.ts
var MuteToggle = class {
  mixer;
  sfx;
  music;
  constructor(mixer, sfx3, music) {
    if (!mixer) throw new Error("MuteToggle requires a Mixer");
    if (!sfx3) throw new Error("MuteToggle requires a SfxController");
    if (!music) throw new Error("MuteToggle requires a MusicController");
    this.mixer = mixer;
    this.sfx = sfx3;
    this.music = music;
  }
  /** Flip the master mute; returns the new muted state. */
  toggle() {
    const muted = this.mixer.toggleMute();
    this.apply();
    return muted;
  }
  setMuted(muted) {
    this.mixer.setMuted(muted);
    this.apply();
  }
  isMuted() {
    return this.mixer.isMuted();
  }
  /** Push the mute state to live controllers (stop music while muted). */
  apply() {
    if (this.mixer.isMuted()) {
      this.music.stop();
    } else if (this.music.currentSceneName()) {
      this.music.playForScene(this.music.currentSceneName(), true);
    }
  }
};

// ../../../../../tmp/tmplxgzdtdt/audio_system/systems/audio/manager.ts
var AudioManager = class {
  scene;
  mixer;
  sfx;
  music;
  muteToggle;
  warnedKeys = /* @__PURE__ */ new Set();
  warn;
  unlocked = false;
  unlockBound;
  constructor(scene, options = {}) {
    this.scene = scene;
    this.mixer = new Mixer(options.mixerLevels);
    this.sfx = new SfxController({ mixer: this.mixer, overlapCap: options.overlapCap });
    this.music = new MusicController(this.mixer);
    this.muteToggle = new MuteToggle(this.mixer, this.sfx, this.music);
    this.warn = typeof options.warn === "function" ? options.warn : (message) => {
      try {
        console.warn("[AudioManager]", message);
      } catch {
      }
    };
    this.unlockBound = () => this.unlock();
    const target = typeof document !== "undefined" ? document : null;
    if (target && typeof target.addEventListener === "function") {
      target.addEventListener("pointerdown", this.unlockBound, { once: true });
      target.addEventListener("keydown", this.unlockBound, { once: true });
    }
    this.sfx.attach(scene);
    this.music.attach(scene);
  }
  /** Resume the WebAudio context (idempotent). */
  unlock() {
    if (this.unlocked) return;
    this.unlocked = true;
    try {
      const ctx = this.scene.sound?.context;
      if (ctx && typeof ctx.resume === "function" && ctx.state !== "running") {
        void ctx.resume();
      }
    } catch {
    }
  }
  /** Warn once per missing key, then fail silently. */
  warnMissing(key) {
    if (this.warnedKeys.has(key)) return;
    this.warnedKeys.add(key);
    this.warn(`Audio key "${key}" is not loaded; skipping.`);
  }
  /** Play a raw bank key. Returns false when missing or capped. */
  playKey(key, volume = 1, rate = 1) {
    if (!this.sfx.has(key)) {
      this.warnMissing(key);
      return false;
    }
    return this.sfx.playKey(key, volume, rate) !== null;
  }
  /** Play a mapped gameplay/menu event. Unknown events fail silently. */
  playEvent(event, volume = 1, rate = 1) {
    if (!isAudioEvent(event)) {
      this.warn(`Unknown audio event "${String(event)}".`);
      return false;
    }
    const key = bindingFor(event);
    if (!this.sfx.has(key)) {
      this.warnMissing(key);
      return false;
    }
    return this.sfx.playKey(key, volume, rate) !== null;
  }
  /** Start (or switch to) the ambient loop for a scene. */
  playMusic(scene) {
    this.music.playForScene(scene);
  }
  stopMusic() {
    this.music.stop();
  }
  /** Toggle master mute; returns the new muted state. */
  toggleMute() {
    return this.muteToggle.toggle();
  }
  setMuted(muted) {
    this.muteToggle.setMuted(muted);
  }
  isMuted() {
    return this.muteToggle.isMuted();
  }
  setVolume(channel, value) {
    this.mixer.setVolume(channel, value);
  }
  getVolume(channel) {
    return this.mixer.getVolume(channel);
  }
  /** Validate the event map against the loaded bank. */
  validateBank() {
    return this.sfx.validateBank({ warn: this.warn });
  }
  /** Tear down listeners; safe to call from scene shutdown. */
  destroy() {
    const target = typeof document !== "undefined" ? document : null;
    if (target && typeof target.removeEventListener === "function") {
      target.removeEventListener("pointerdown", this.unlockBound);
      target.removeEventListener("keydown", this.unlockBound);
    }
    this.music.detach();
    this.sfx.detach();
  }
};

// ../../../../../tmp/tmplxgzdtdt/core_boot/systems/core/boot_scene.ts
import Phaser8 from "phaser";

// ../../../../../tmp/tmplxgzdtdt/core_boot/systems/core/config.ts
import Phaser7 from "phaser";
var GAME_WIDTH = 960;
var GAME_HEIGHT = 640;
var SCENE_KEYS = {
  BOOT: "preloader",
  MAIN_MENU: "main_menu",
  GAME: "game",
  GAME_OVER: "game_over",
  VICTORY: "victory"
};
var FALLBACK_SCENE = SCENE_KEYS.MAIN_MENU;
var FALLBACK_SCENE_KEY = FALLBACK_SCENE;
function isSceneKey(key) {
  return typeof key === "string" && Object.prototype.hasOwnProperty.call(SCENE_KEYS, key.toUpperCase()) === false ? false : typeof key === "string" && Object.values(SCENE_KEYS).includes(key);
}
function createGameConfig() {
  return {
    type: Phaser7.AUTO,
    width: GAME_WIDTH,
    height: GAME_HEIGHT,
    backgroundColor: "#2d5a27",
    render: { preserveDrawingBuffer: true },
    scale: {
      mode: Phaser7.Scale.FIT,
      autoCenter: Phaser7.Scale.CENTER_BOTH
    },
    physics: {
      default: "arcade",
      arcade: {
        gravity: { x: 0, y: 0 },
        debug: false
      }
    },
    pixelArt: true,
    roundPixels: true,
    // Scenes are registered by integration_pass; this config is data-only.
    scene: []
  };
}
var GAME_CONFIG = createGameConfig();

// ../../../../../tmp/tmplxgzdtdt/core_boot/systems/core/asset_manifest.ts
var IMG = (key, folder, file) => ({ key, path: `asset_manifest/assets/downloaded/${folder}/${file}` });
var AUD = (key, folder, file) => ({ key, path: `asset_manifest/assets/downloaded/${folder}/${file}` });
var ASSET_MANIFEST = {
  // Every entry below must point at a file that actually exists under
  // asset_manifest/assets/downloaded/. The previous list named tile numbers and
  // folders that were never downloaded, so the map, turret and audio assets all
  // 404'd and the whole bank was empty.
  images: [
    // Enemies
    IMG("enemy_boss", "enemy_boss", "towerDefense_tile271.png"),
    IMG("enemy_brown", "enemy_brown", "towerDefense_tile247.png"),
    IMG("enemy_green", "enemy_green", "towerDefense_tile245.png"),
    IMG("enemy_grey", "enemy_grey", "towerDefense_tile248.png"),
    IMG("enemy_red", "enemy_red", "towerDefense_tile246.png"),
    IMG("enemy_tank_green", "enemy_tank_green", "towerDefense_tile268.png"),
    IMG("enemy_tank_sand", "enemy_tank_sand", "towerDefense_tile269.png"),
    // Effects
    IMG("explosion_1", "explosion_1", "towerDefense_tile019.png"),
    IMG("explosion_2", "explosion_2", "towerDefense_tile020.png"),
    IMG("explosion_3", "explosion_3", "towerDefense_tile021.png"),
    IMG("fire_1", "fire_1", "towerDefense_tile295.png"),
    IMG("fire_2", "fire_2", "towerDefense_tile296.png"),
    IMG("fire_3", "fire_3", "towerDefense_tile297.png"),
    IMG("fire_4", "fire_4", "towerDefense_tile298.png"),
    // Projectiles
    IMG("projectile_bullet", "projectile_bullet", "towerDefense_tile272.png"),
    IMG("projectile_rocket", "projectile_rocket", "towerDefense_tile251.png"),
    IMG("projectile_shell", "projectile_shell", "towerDefense_tile274.png"),
    // Towers
    IMG("tank_turret_green", "tank_turret_green", "towerDefense_tile249.png"),
    IMG("tank_turret_sand", "tank_turret_sand", "towerDefense_tile250.png"),
    IMG("tower_base", "tower_base", "towerDefense_tile181.png"),
    IMG("turret_cannon", "turret_cannon", "towerDefense_tile205.png"),
    IMG("turret_frost", "turret_frost", "towerDefense_tile206.png"),
    IMG("turret_gun", "turret_gun", "towerDefense_tile203.png"),
    // Terrain
    IMG("tile_build_pad", "tile_build_pad", "towerDefense_tile038.png"),
    IMG("tile_bush_a", "tile_bush_a", "towerDefense_tile130.png"),
    IMG("tile_bush_b", "tile_bush_b", "towerDefense_tile131.png"),
    IMG("tile_dirt_path", "tile_dirt_path", "towerDefense_tile050.png"),
    IMG("tile_grass", "tile_grass", "towerDefense_tile024.png"),
    IMG("tile_rock_a", "tile_rock_a", "towerDefense_tile135.png"),
    IMG("tile_rock_b", "tile_rock_b", "towerDefense_tile136.png"),
    // Hint art and UI chrome, mapped onto files that were really downloaded.
    IMG("hint_keep_sprite", "hint_keep_sprite", "Walk_1.gif"),
    IMG("hint_mountain_background", "hint_mountain_background", "Mountains.jpg"),
    IMG("hint_mountain_terrain", "hint_mountain_terrain", "terrain_dirt_block.png"),
    IMG("ui_button", "tile_build_pad", "towerDefense_tile038.png"),
    IMG("ui_panel", "hint_mountain_terrain", "terrain_dirt_block.png")
  ],
  audio: [
    // These are the keys the audio system's event map asks for.
    AUD("sfx_click", "sfx_click", "click_001.ogg"),
    AUD("sfx_confirm", "sfx_confirm", "confirmation_001.ogg"),
    AUD("sfx_explode", "sfx_explode", "glass_001.ogg"),
    AUD("sfx_gold", "sfx_gold", "drop_001.ogg"),
    AUD("sfx_select", "sfx_select", "select_001.ogg"),
    AUD("sfx_upgrade", "sfx_upgrade", "maximize_002.ogg")
  ]
};
function loadAllAssets(scene, manifest = ASSET_MANIFEST, onError) {
  let count = 0;
  for (const img of manifest.images) {
    scene.load.image(img.key, img.path);
    count++;
  }
  for (const aud of manifest.audio) {
    scene.load.audio(aud.key, aud.path);
    count++;
  }
  if (onError) {
    scene.load.on("loaderror", (file) => {
      onError(file.key, file.src || "");
    });
  }
  return count;
}

// ../../../../../tmp/tmplxgzdtdt/core_boot/systems/core/error_handler.ts
var MAX_ATTEMPTS = 2;
var LoadErrorHandler = class {
  failures = /* @__PURE__ */ new Map();
  reporter;
  fatal = false;
  constructor(reporter) {
    this.reporter = reporter || ((message) => {
      console.warn("[BastionPass] load error:", message);
    });
  }
  /** Record a failed file. Returns true if a retry should be attempted. */
  recordFailure(key, path) {
    const existing = this.failures.get(key);
    const attempts = existing ? existing.attempts + 1 : 1;
    this.failures.set(key, { key, path, attempts });
    if (attempts >= MAX_ATTEMPTS) {
      this.fatal = true;
      this.reporter(
        `Failed to load asset "${key}" after ${attempts} attempt(s).`,
        this.list()
      );
      return false;
    }
    return true;
  }
  /** Convenience alias used by the boot scene. */
  handleLoadError(key, path = "") {
    return this.recordFailure(key, path);
  }
  /** Clear failure state for a key after a successful retry. */
  clearFailure(key) {
    this.failures.delete(key);
  }
  isFatal() {
    return this.fatal;
  }
  list() {
    return Array.from(this.failures.values());
  }
  /** Keys that should be retried (failed exactly once). */
  retryKeys() {
    return this.list().filter((f) => f.attempts < MAX_ATTEMPTS).map((f) => f.key);
  }
  /** Human-readable summary safe for display (no filesystem paths). */
  summary() {
    if (this.failures.size === 0) return "All assets loaded.";
    const failed = this.list();
    return `Some assets failed to load (${failed.length}). ` + (this.fatal ? "Please refresh the page." : "Retrying...");
  }
  reset() {
    this.failures.clear();
    this.fatal = false;
  }
};
var ErrorHandler = LoadErrorHandler;

// ../../../../../tmp/tmplxgzdtdt/core_boot/systems/core/boot_scene.ts
var BootScene = class extends Phaser8.Scene {
  preload() {
    const { width, height } = this.scale;
    this.cameras.main.setBackgroundColor("#1c2b1e");
    const pad = 24;
    const barWidth = width - pad * 2;
    const segments = 20;
    const segW = barWidth / segments;
    const barY = height * 0.62;
    for (let i = 0; i < segments; i++) {
      const seg = this.add.image(pad + segW * (i + 0.5), barY, "tile_dirt_path");
      seg.setDisplaySize(segW - 2, 18).setAlpha(0.25).setTint(5592405);
      this.barSprites.push(seg);
    }
    this.spinner = this.add.image(width / 2, height * 0.42, "turret_gun").setDisplaySize(72, 72).setDepth(10);
    this.titleText = this.add.text(width / 2, height * 0.3, "BASTION PASS", {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "40px",
      color: "#ffe47a",
      stroke: "#1a1a1a",
      strokeThickness: 6
    }).setOrigin(0.5).setDepth(10);
    this.add.text(width / 2, barY + 40, "Defend the keep. Art: CC0 / CC-BY contributors.", {
      fontFamily: "Arial, sans-serif",
      fontSize: "12px",
      color: "#a8b5a0"
    }).setOrigin(0.5).setDepth(10);
    this.load.on("progress", (value) => {
      const filled = Math.round(value * this.barSprites.length);
      this.barSprites.forEach((seg, i) => {
        seg.setAlpha(i < filled ? 1 : 0.25).clearTint();
      });
    });
    this.load.on("loaderror", (fileObj) => {
      this.errorHandler.handleLoadError(fileObj.key);
    });
    loadAllAssets(this, ASSET_MANIFEST);
  }
  create() {
    if (this.errorHandler.isFatal()) {
      this.renderErrorScreen();
      return;
    }
    this.startTargetScene(this.targetScene);
  }
  update(_time, _delta) {
  }
  barSprites = [];
  spinner;
  titleText;
  errorHandler = new ErrorHandler();
  targetScene = FALLBACK_SCENE;
  constructor() {
    super({ key: SCENE_KEYS.BOOT });
  }
  /** Validate the requested scene key and start it, or the safe fallback. */
  startTargetScene(key) {
    const target = isSceneKey(key) ? key : FALLBACK_SCENE;
    this.scene.start(target);
  }
  /** Fatal-load error screen, built from catalog textures. */
  renderErrorScreen() {
    const { width, height } = this.scale;
    this.add.image(width / 2, height / 2, "ui_panel").setDisplaySize(width * 0.7, height * 0.4).setAlpha(0.9).setDepth(20);
    this.add.text(width / 2, height * 0.42, "ASSET LOAD FAILED", {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "32px",
      color: "#ff6b5e",
      stroke: "#1a1a1a",
      strokeThickness: 5
    }).setOrigin(0.5).setDepth(21);
    this.add.text(width / 2, height * 0.55, this.errorHandler.summary(), {
      fontFamily: "Arial, sans-serif",
      fontSize: "16px",
      color: "#e8e8e8",
      wordWrap: { width: width * 0.6 }
    }).setOrigin(0.5).setDepth(21);
  }
};

// ../../../../../tmp/tmplxgzdtdt/core_boot/systems/core/scene_registry.ts
var SceneRegistry = class {
  sceneKeys;
  fallbackKey;
  transitionLog = [];
  constructor(knownKeys) {
    const keys = knownKeys && knownKeys.length > 0 ? knownKeys : Object.values(SCENE_KEYS);
    this.sceneKeys = new Set(keys);
    this.fallbackKey = keys.includes(FALLBACK_SCENE_KEY) ? FALLBACK_SCENE_KEY : keys[0];
  }
  /** True if the key is a registered, known scene key. */
  isValid(key) {
    return typeof key === "string" && this.sceneKeys.has(key);
  }
  /** Resolve a requested key to a valid key, falling back to main_menu. */
  resolve(key) {
    if (this.isValid(key)) {
      this.transitionLog.push(`${key}:ok`);
      return key;
    }
    this.transitionLog.push(`${String(key)}:fallback->${this.fallbackKey}`);
    return this.fallbackKey;
  }
  /**
   * Safely start a scene on a Phaser.Scene manager handle.
   * Validates the key AND that the scene manager actually has the scene
   * installed before transitioning.
   */
  safeStart(scene, key) {
    const resolved = this.resolve(key);
    const manager = scene.scene;
    if (typeof manager.get !== "function" || !manager.get(resolved)) {
      this.transitionLog.push(`${resolved}:not-installed`);
      return resolved;
    }
    if (manager.isActive(resolved)) {
      this.transitionLog.push(`${resolved}:already-active`);
      return resolved;
    }
    manager.start(resolved);
    this.transitionLog.push(`${resolved}:started`);
    return resolved;
  }
  /** Safe shutdown: stop a scene if it is active or paused, ignore otherwise. */
  safeShutdown(scene, key) {
    const manager = scene.scene;
    if (!this.isValid(key)) return false;
    if (manager.isActive(key) || manager.isPaused(key) || manager.isSleeping(key)) {
      manager.stop(key);
      this.transitionLog.push(`${key}:stopped`);
      return true;
    }
    return false;
  }
  keys() {
    return Array.from(this.sceneKeys);
  }
  log() {
    return this.transitionLog.slice();
  }
};
var sceneRegistry = new SceneRegistry();

// ../../../../../tmp/tmplxgzdtdt/economy_system/systems/economy/economy_events.ts
var EconomyEventBus = class {
  listeners = /* @__PURE__ */ new Map();
  anyListeners = /* @__PURE__ */ new Set();
  on(type, listener) {
    let set = this.listeners.get(type);
    if (!set) {
      set = /* @__PURE__ */ new Set();
      this.listeners.set(type, set);
    }
    set.add(listener);
    return () => set.delete(listener);
  }
  onAny(listener) {
    this.anyListeners.add(listener);
    return () => this.anyListeners.delete(listener);
  }
  emit(type, amount, balance, reason, source) {
    const event = {
      type,
      amount,
      balance,
      reason,
      source,
      timestamp: Date.now()
    };
    const set = this.listeners.get(type);
    if (set) for (const l of set) l(event);
    for (const l of this.anyListeners) l(event);
  }
  clear() {
    this.listeners.clear();
    this.anyListeners.clear();
  }
};
var economyEvents = new EconomyEventBus();

// ../../../../../tmp/tmplxgzdtdt/enemy_system/systems/enemy/Enemy.ts
import Phaser9 from "phaser";

// ../../../../../tmp/tmplxgzdtdt/game_state_machine/systems/state/events.ts
var StateEventBus = class {
  listeners = /* @__PURE__ */ new Map();
  log = [];
  on(event, listener) {
    let set = this.listeners.get(event);
    if (!set) {
      set = /* @__PURE__ */ new Set();
      this.listeners.set(event, set);
    }
    set.add(listener);
    return this;
  }
  off(event, listener) {
    this.listeners.get(event)?.delete(listener);
    return this;
  }
  once(event, listener) {
    const wrapped = (payload) => {
      this.off(event, wrapped);
      listener(payload);
    };
    return this.on(event, wrapped);
  }
  emit(event, payload) {
    const set = this.listeners.get(event);
    if (!set || set.size === 0) return;
    for (const listener of Array.from(set)) {
      try {
        listener(payload);
      } catch (err) {
        const msg = `state event listener error on '${event}': ${String(err)}`;
        this.log.push(msg);
      }
    }
  }
  listenerCount(event) {
    if (event !== void 0) return this.listeners.get(event)?.size ?? 0;
    let total = 0;
    for (const set of this.listeners.values()) total += set.size;
    return total;
  }
  clear() {
    this.listeners.clear();
    this.log = [];
  }
  /** Recent internal error log entries (for diagnostics / HUD debug). */
  recentLog() {
    return this.log.slice(-20);
  }
};
var stateEvents = new StateEventBus();

// ../../../../../tmp/tmplxgzdtdt/game_state_machine/systems/state/schema.ts
var GameState = /* @__PURE__ */ ((GameState2) => {
  GameState2["Menu"] = "menu";
  GameState2["Playing"] = "playing";
  GameState2["Paused"] = "paused";
  GameState2["Victory"] = "victory";
  GameState2["Defeat"] = "defeat";
  return GameState2;
})(GameState || {});
var SCENE_FOR_STATE = {
  ["menu" /* Menu */]: "main_menu",
  ["playing" /* Playing */]: "game",
  ["paused" /* Paused */]: "game",
  ["victory" /* Victory */]: "victory",
  ["defeat" /* Defeat */]: "game_over"
};
var ALL_STATES = Object.values(GameState);
var STATE_SCHEMA = {
  ["menu" /* Menu */]: {
    state: "menu" /* Menu */,
    scene: SCENE_FOR_STATE["menu" /* Menu */],
    simulationActive: false,
    hudInteractive: false,
    terminal: false
  },
  ["playing" /* Playing */]: {
    state: "playing" /* Playing */,
    scene: SCENE_FOR_STATE["playing" /* Playing */],
    simulationActive: true,
    hudInteractive: true,
    terminal: false
  },
  ["paused" /* Paused */]: {
    state: "paused" /* Paused */,
    scene: SCENE_FOR_STATE["paused" /* Paused */],
    simulationActive: false,
    hudInteractive: true,
    terminal: false
  },
  ["victory" /* Victory */]: {
    state: "victory" /* Victory */,
    scene: SCENE_FOR_STATE["victory" /* Victory */],
    simulationActive: false,
    hudInteractive: false,
    terminal: true
  },
  ["defeat" /* Defeat */]: {
    state: "defeat" /* Defeat */,
    scene: SCENE_FOR_STATE["defeat" /* Defeat */],
    simulationActive: false,
    hudInteractive: false,
    terminal: true
  }
};
function isGameState(value) {
  return typeof value === "string" && ALL_STATES.includes(value);
}
function schemaFor(state) {
  return STATE_SCHEMA[state];
}

// ../../../../../tmp/tmplxgzdtdt/game_state_machine/systems/state/transitions.ts
var ACTIONS = [
  "start_game",
  "open_menu",
  "pause",
  "resume",
  "win",
  "lose",
  "restart"
];
var TRANSITION_TABLE = {
  start_game: { menu: "playing", defeat: "playing", victory: "playing" },
  open_menu: { playing: "menu", paused: "menu", victory: "menu", defeat: "menu" },
  pause: { playing: "paused" },
  resume: { paused: "playing" },
  win: { playing: "victory", paused: "victory" },
  lose: { playing: "defeat", paused: "defeat" },
  restart: { playing: "playing", paused: "playing", victory: "playing", defeat: "playing", menu: "playing" }
};
function isTransitionAction(value) {
  return typeof value === "string" && ACTIONS.includes(value);
}
function resolveTransition(action, from, frame) {
  if (!isTransitionAction(action)) {
    return { accepted: false, action: "restart", from, to: from, reason: `unknown action ${String(action)}` };
  }
  const target = TRANSITION_TABLE[action][from];
  if (!isGameState(target)) {
    return { accepted: false, action, from, to: from, reason: `action "${action}" not allowed from "${from}"` };
  }
  return { accepted: true, action, from, to: target, reason: `${from} -> ${target} via ${action}` };
}
function resolveSameFrameOutcome(winRequested, loseRequested, from, frame) {
  if (winRequested && loseRequested) {
    const resolved = resolveTransition("lose", from, frame);
    return {
      ...resolved,
      reason: `same-frame win+lose at frame ${frame}: defeat wins (${resolved.reason})`
    };
  }
  if (loseRequested) {
    return resolveTransition("lose", from, frame);
  }
  if (winRequested) {
    return resolveTransition("win", from, frame);
  }
  return {
    accepted: false,
    action: "restart",
    from,
    to: from,
    reason: `no outcome requested at frame ${frame}`
  };
}

// ../../../../../tmp/tmplxgzdtdt/game_state_machine/systems/state/reset_manager.ts
var ResetManager = class {
  subsystems = [];
  bus;
  constructor(bus = stateEvents) {
    this.bus = bus;
  }
  register(subsystem) {
    if (!subsystem || typeof subsystem.reset !== "function") return this;
    this.subsystems = this.subsystems.filter((s) => s.name !== subsystem.name);
    this.subsystems.push(subsystem);
    return this;
  }
  unregister(name) {
    this.subsystems = this.subsystems.filter((s) => s.name !== name);
    return this;
  }
  registeredNames() {
    return this.subsystems.map((s) => s.name);
  }
  /**
   * Fully reset all registered subsystem state. Never throws: a failing
   * subsystem is recorded in the report and the remaining subsystems are
   * still reset, so a restart cannot leave the run half-initialized.
   */
  resetAll() {
    const failures = [];
    let resetCount = 0;
    for (const subsystem of this.subsystems) {
      try {
        subsystem.reset();
        resetCount += 1;
      } catch (err) {
        failures.push(`${subsystem.name}: ${String(err)}`);
      }
    }
    const restarted = failures.length === 0;
    this.bus.emit("restart", {});
    return { restarted, resetCount, failures };
  }
  /**
   * Convenience helper for the common flow: reset everything, then hand the
   * resulting state back so the machine can transition Menu -> Playing.
   */
  restartRun() {
    this.resetAll();
    return "menu" /* Menu */;
  }
};

// ../../../../../tmp/tmplxgzdtdt/game_state_machine/systems/state/machine.ts
function routeScene(router, sceneKey, data) {
  if (!router || typeof router.startScene !== "function") return;
  try {
    router.startScene(sceneKey, data);
  } catch {
  }
}
function routePause(router, sceneKey, paused) {
  if (!router || typeof router.setScenePaused !== "function") return;
  try {
    router.setScenePaused(sceneKey, paused);
  } catch {
  }
}
function createSnapshot(m) {
  const entry = schemaFor(m.state);
  return {
    state: m.state,
    previousState: m.previousState,
    frame: m.frame,
    transitionCount: m.transitionCount,
    rejectedCount: m.rejectedCount,
    paused: m.state === "paused" /* Paused */,
    terminal: entry.terminal,
    scene: entry.scene
  };
}
var GameStateMachine = class {
  events;
  router = null;
  subsystems = [];
  resetManager;
  _state = "menu" /* Menu */;
  _previousState = null;
  _frame = 0;
  _transitionCount = 0;
  _rejectedCount = 0;
  _winRequested = false;
  _loseRequested = false;
  _pendingReason;
  constructor(router) {
    this.events = new StateEventBus();
    this.resetManager = new ResetManager();
    if (router) {
      this.router = router;
      routeScene(this.router, SCENE_FOR_STATE[this._state]);
    }
  }
  get state() {
    return this._state;
  }
  get frame() {
    return this._frame;
  }
  attachRouter(router) {
    this.router = router;
    routeScene(this.router, SCENE_FOR_STATE[this._state]);
  }
  registerSubsystem(controller) {
    this.subsystems.push(controller);
    this.resetManager.register(controller);
  }
  snapshot() {
    return createSnapshot({
      state: this._state,
      previousState: this._previousState,
      frame: this._frame,
      transitionCount: this._transitionCount,
      rejectedCount: this._rejectedCount
    });
  }
  /** Advance one frame; flushes any same-frame win/lose requests. */
  tick() {
    this._frame += 1;
    if (this._winRequested || this._loseRequested) {
      const win = this._winRequested;
      const lose = this._loseRequested;
      this._winRequested = false;
      this._loseRequested = false;
      const resolved = resolveSameFrameOutcome(win, lose, this._state, this._frame);
      this.applyResolved(resolved, this._pendingReason);
      this._pendingReason = void 0;
    }
  }
  /** Request an arbitrary transition by target state. Invalid requests are logged and ignored. */
  requestTransition(request) {
    if (!isGameState(request.to)) {
      this.reject(`invalid target state ${String(request.to)}`);
      return false;
    }
    if (request.from !== void 0 && request.from !== this._state) {
      this.reject(
        `expected from "${request.from}" but machine is in "${this._state}"`
      );
      return false;
    }
    const action = this.actionForTarget(request.to);
    if (action === null) {
      this.reject(`no action maps "${this._state}" -> "${request.to}"`);
      return false;
    }
    return this.applyAction(action, request.reason, request.data);
  }
  startGame(reason) {
    return this.applyAction("start_game", reason);
  }
  openMenu(reason) {
    return this.applyAction("open_menu", reason);
  }
  pause(reason) {
    return this.applyAction("pause", reason);
  }
  resume(reason) {
    return this.applyAction("resume", reason);
  }
  restart(reason) {
    return this.applyAction("restart", reason);
  }
  /** Queue a victory for this frame. Resolved on tick; defeat wins ties. */
  requestWin(reason) {
    if (this._state === "playing" /* Playing */ || this._state === "paused" /* Paused */) {
      this._winRequested = true;
      this._pendingReason = reason;
    } else {
      this.reject(`win not allowed from "${this._state}"`);
    }
  }
  /** Queue a defeat for this frame. Resolved on tick; defeat wins ties. */
  requestLose(reason) {
    if (this._state === "playing" /* Playing */ || this._state === "paused" /* Paused */) {
      this._loseRequested = true;
      this._pendingReason = reason;
    } else {
      this.reject(`lose not allowed from "${this._state}"`);
    }
  }
  /** Full reset to the main menu for a brand-new run. */
  reset() {
    this.resetManager.resetAll();
    this._previousState = this._state;
    this._state = "menu" /* Menu */;
    this._frame = 0;
    this._transitionCount = 0;
    this._rejectedCount = 0;
    this._winRequested = false;
    this._loseRequested = false;
    this._pendingReason = void 0;
    this.events.emit("state_changed", {
      state: this._state,
      previousState: this._previousState,
      frame: this._frame
    });
    if (this.router) {
      routeScene(this.router, SCENE_FOR_STATE[this._state]);
    }
  }
  actionForTarget(target) {
    const actions = [
      "start_game",
      "open_menu",
      "pause",
      "resume",
      "win",
      "lose",
      "restart"
    ];
    for (const action of actions) {
      if (resolveTransition(action, this._state, this._frame).accepted && resolveTransition(action, this._state, this._frame).to === target) {
        return action;
      }
    }
    return null;
  }
  applyAction(action, reason, data) {
    const resolved = resolveTransition(action, this._state, this._frame);
    if (!resolved.accepted) {
      this.reject(resolved.reason);
      return false;
    }
    this.applyResolved(resolved, reason, data);
    return true;
  }
  applyResolved(resolved, reason, data) {
    if (!resolved.accepted) {
      this.reject(resolved.reason);
      return;
    }
    const wasPlaying = this._state === "playing" /* Playing */;
    const wasPaused = this._state === "paused" /* Paused */;
    this._previousState = this._state;
    this._state = resolved.to;
    this._transitionCount += 1;
    if (this.router) {
      const scene = SCENE_FOR_STATE[this._state];
      if (resolved.action === "restart" || resolved.action === "start_game") {
        this.resetManager.resetAll();
      }
      routeScene(this.router, scene, data);
      if (wasPlaying && this._state === "paused" /* Paused */) {
        routePause(this.router, SCENE_FOR_STATE["playing" /* Playing */], true);
      }
      if (wasPaused && this._state === "playing" /* Playing */) {
        routePause(this.router, SCENE_FOR_STATE["playing" /* Playing */], false);
      }
    }
    this.events.emit("state_changed", {
      state: this._state,
      previousState: this._previousState,
      frame: this._frame,
      action: resolved.action,
      reason: reason ?? resolved.reason
    });
    if (this._state === "victory" /* Victory */ || this._state === "defeat" /* Defeat */) {
      const payload = {
        outcome: this._state === "victory" /* Victory */ ? "win" : "lose",
        frame: this._frame,
        state: this._state,
        reason
      };
      this.events.emit("run_over", payload);
    }
  }
  reject(reason) {
    this._rejectedCount += 1;
    this.events.emit("transition_rejected", {
      state: this._state,
      frame: this._frame,
      reason
    });
  }
};

// ../../../../../tmp/tmplxgzdtdt/hud_system/systems/hud/buttons.ts
var DEFAULT_DEBOUNCE_MS = 250;
var DebouncedButton = class {
  scene;
  rect;
  text;
  onClick;
  debounceMs;
  lastAcceptedAt = -Infinity;
  enabled = true;
  fillColor;
  disabledFillColor;
  suppressedClicks = 0;
  constructor(scene, opts) {
    this.scene = scene;
    this.onClick = opts.onClick;
    this.debounceMs = typeof opts.debounceMs === "number" && opts.debounceMs >= 0 ? opts.debounceMs : DEFAULT_DEBOUNCE_MS;
    this.fillColor = opts.fillColor ?? 3368499;
    this.disabledFillColor = opts.disabledFillColor ?? 5592405;
    this.rect = scene.add.rectangle(opts.x, opts.y, opts.width, opts.height, this.fillColor).setOrigin(0.5).setScrollFactor(0).setDepth(1001).setInteractive({ useHandCursor: true });
    this.text = scene.add.text(opts.x, opts.y, opts.label, {
      fontFamily: "Georgia, serif",
      fontSize: "16px",
      color: opts.textColor ?? "#ffffff"
    }).setOrigin(0.5).setScrollFactor(0).setDepth(1002);
    this.rect.on("pointerdown", () => this.handleClick());
    this.rect.on("pointerover", () => {
      if (this.enabled) this.rect.setFillStyle(4491332);
    });
    this.rect.on("pointerout", () => {
      this.rect.setFillStyle(this.enabled ? this.fillColor : this.disabledFillColor);
    });
  }
  /**
   * Debounced click handler. Returns true when the click was accepted.
   * Time source is injectable for tests.
   */
  handleClick(now = this.scene.time.now) {
    if (!this.enabled) {
      this.suppressedClicks += 1;
      return false;
    }
    if (now - this.lastAcceptedAt < this.debounceMs) {
      this.suppressedClicks += 1;
      return false;
    }
    this.lastAcceptedAt = now;
    this.onClick();
    return true;
  }
  setEnabled(enabled) {
    this.enabled = enabled;
    this.rect.setFillStyle(enabled ? this.fillColor : this.disabledFillColor);
  }
  isEnabled() {
    return this.enabled;
  }
  setLabel(label) {
    this.text.setText(label);
  }
  getSuppressedClicks() {
    return this.suppressedClicks;
  }
  /** The clickable background rectangle, so panels can re-parent it. */
  getRect() {
    return this.rect;
  }
  /** The button caption, so panels can re-parent it. */
  getText() {
    return this.text;
  }
  destroy() {
    this.rect.destroy();
    this.text.destroy();
  }
};
var HudButton = DebouncedButton;
function createDebouncedClick(onClick, debounceMs = DEFAULT_DEBOUNCE_MS, now = () => Date.now()) {
  let lastAcceptedAt = -Infinity;
  let suppressed = 0;
  const wrapped = (..._args) => {
    const t = now();
    if (t - lastAcceptedAt < debounceMs) {
      suppressed += 1;
      return false;
    }
    lastAcceptedAt = t;
    onClick();
    return true;
  };
  wrapped.suppressedCount = () => suppressed;
  return wrapped;
}

// ../../../../../tmp/tmplxgzdtdt/hud_system/systems/hud/gold_display.ts
var GOLD_PLACEHOLDER = "--";
function sanitizeGoldRead(raw) {
  if (typeof raw !== "number" || !Number.isFinite(raw) || raw < 0) {
    return { value: GOLD_PLACEHOLDER, raw: null, usedPlaceholder: true };
  }
  const rounded = Math.floor(raw);
  return { value: String(rounded), raw: rounded, usedPlaceholder: false };
}
var GoldDisplay = class {
  scene;
  x;
  y;
  label;
  text;
  lastValue = GOLD_PLACEHOLDER;
  constructor(scene, x, y, label = "Gold") {
    this.scene = scene;
    this.x = x;
    this.y = y;
    this.label = label;
    this.text = scene.add.text(x, y, `${label}: ${GOLD_PLACEHOLDER}`, {
      fontFamily: "Georgia, serif",
      fontSize: "20px",
      color: "#ffd700",
      stroke: "#000000",
      strokeThickness: 3
    }).setOrigin(0, 0.5).setScrollFactor(0).setDepth(1e3);
  }
  /** Reads gold from an economy provider each frame; falls back to placeholder. */
  update(goldProvider) {
    let raw = null;
    if (goldProvider && typeof goldProvider.getGold === "function") {
      try {
        raw = goldProvider.getGold();
      } catch {
        raw = null;
      }
    }
    const result = sanitizeGoldRead(raw);
    if (result.value !== this.lastValue) {
      this.lastValue = result.value;
      this.text.setText(`${this.label}: ${result.value}`);
      if (result.usedPlaceholder) {
        this.text.setColor("#ff6666");
      } else {
        this.text.setColor("#ffd700");
      }
    }
    return result;
  }
  getPosition() {
    return { x: this.x, y: this.y };
  }
  destroy() {
    this.text.destroy();
  }
};

// ../../../../../tmp/tmplxgzdtdt/hud_system/systems/hud/hud_scene.ts
import Phaser10 from "phaser";

// ../../../../../tmp/tmplxgzdtdt/hud_system/systems/hud/lives_display.ts
var LIVES_PLACEHOLDER = "--";
function sanitizeLivesRead(raw) {
  if (typeof raw !== "number" || !Number.isFinite(raw) || raw < 0) {
    return { value: LIVES_PLACEHOLDER, raw: null, usedPlaceholder: true };
  }
  const rounded = Math.floor(raw);
  return { value: String(rounded), raw: rounded, usedPlaceholder: false };
}
var LivesDisplay = class {
  scene;
  x;
  y;
  label;
  text;
  lastValue = LIVES_PLACEHOLDER;
  constructor(scene, x, y, label = "Lives") {
    this.scene = scene;
    this.x = x;
    this.y = y;
    this.label = label;
    this.text = scene.add.text(x, y, `${label}: ${LIVES_PLACEHOLDER}`, {
      fontFamily: "Georgia, serif",
      fontSize: "20px",
      color: "#ff4444",
      stroke: "#000000",
      strokeThickness: 3
    }).setOrigin(0, 0.5).setScrollFactor(0).setDepth(1e3);
  }
  update(livesProvider) {
    let raw = null;
    if (livesProvider && typeof livesProvider.getLives === "function") {
      try {
        raw = livesProvider.getLives();
      } catch {
        raw = null;
      }
    }
    const result = sanitizeLivesRead(raw);
    if (result.value !== this.lastValue) {
      this.lastValue = result.value;
      this.text.setText(`${this.label}: ${result.value}`);
      this.text.setColor(result.usedPlaceholder ? "#ff6666" : "#ff4444");
      if (result.raw !== null && result.raw <= 3) {
        this.text.setColor("#ff0000");
      }
    }
    return result;
  }
  getPosition() {
    return { x: this.x, y: this.y };
  }
  destroy() {
    this.text.destroy();
  }
};

// ../../../../../tmp/tmplxgzdtdt/hud_system/systems/hud/wave_display.ts
var WAVE_PLACEHOLDER = "--";
function sanitizeWaveRead(waveRaw, totalRaw) {
  const waveOk = typeof waveRaw === "number" && Number.isFinite(waveRaw) && waveRaw >= 0;
  const totalOk = totalRaw === void 0 || totalRaw === null || typeof totalRaw === "number" && Number.isFinite(totalRaw) && totalRaw > 0;
  if (!waveOk || !totalOk) {
    return { value: WAVE_PLACEHOLDER, rawWave: null, rawTotal: null, usedPlaceholder: true };
  }
  const wave = Math.floor(waveRaw);
  let total = null;
  if (typeof totalRaw === "number") {
    total = Math.floor(totalRaw);
    if (wave > total) {
      return { value: WAVE_PLACEHOLDER, rawWave: null, rawTotal: null, usedPlaceholder: true };
    }
  }
  const totalText = total !== null ? `/${total}` : "";
  return {
    value: `${wave}${totalText}`,
    rawWave: wave,
    rawTotal: total,
    usedPlaceholder: false
  };
}
var WaveDisplay = class {
  scene;
  x;
  y;
  label;
  text;
  lastValue = WAVE_PLACEHOLDER;
  constructor(scene, x, y, label = "Wave") {
    this.scene = scene;
    this.x = x;
    this.y = y;
    this.label = label;
    this.text = scene.add.text(x, y, `${label}: ${WAVE_PLACEHOLDER}`, {
      fontFamily: "Georgia, serif",
      fontSize: "20px",
      color: "#aaddff",
      stroke: "#000000",
      strokeThickness: 3
    }).setOrigin(0, 0.5).setScrollFactor(0).setDepth(1e3);
  }
  update(waveProvider) {
    let waveRaw = null;
    let totalRaw = null;
    if (waveProvider && typeof waveProvider.getCurrentWave === "function") {
      try {
        waveRaw = waveProvider.getCurrentWave();
        if (typeof waveProvider.getTotalWaves === "function") {
          totalRaw = waveProvider.getTotalWaves();
        }
      } catch {
        waveRaw = null;
      }
    }
    const result = sanitizeWaveRead(waveRaw, totalRaw);
    if (result.value !== this.lastValue) {
      this.lastValue = result.value;
      this.text.setText(`${this.label}: ${result.value}`);
    }
    return result;
  }
  getPosition() {
    return { x: this.x, y: this.y };
  }
  destroy() {
    this.text.destroy();
  }
};

// ../../../../../tmp/tmplxgzdtdt/hud_system/systems/hud/tower_panel.ts
var TowerPanel = class {
  scene;
  container;
  titleText;
  infoText;
  buildButtons = [];
  upgradeButton;
  sellButton;
  towerTypes;
  onTowerSelect;
  onUpgrade;
  onSell;
  constructor(scene, opts) {
    this.scene = scene;
    this.towerTypes = opts.towerTypes;
    this.onTowerSelect = opts.onTowerSelect;
    this.onUpgrade = opts.onUpgrade;
    this.onSell = opts.onSell;
    this.container = scene.add.container(opts.x, opts.y).setScrollFactor(0).setDepth(1e3);
    const width = opts.width;
    const bg = scene.add.rectangle(0, 0, width, 320, 2236962, 0.85).setOrigin(0, 0).setStrokeStyle(2, 8947848);
    this.container.add(bg);
    this.titleText = scene.add.text(12, 10, "Selected Spot", {
      fontFamily: "Georgia, serif",
      fontSize: "16px",
      color: "#ffffff"
    }).setOrigin(0, 0);
    this.container.add(this.titleText);
    this.infoText = scene.add.text(12, 34, "", {
      fontFamily: "Georgia, serif",
      fontSize: "13px",
      color: "#cccccc",
      wordWrap: { width: width - 24 }
    }).setOrigin(0, 0);
    this.container.add(this.infoText);
    this.towerTypes.forEach((type, index) => {
      const btn = new HudButton(scene, {
        x: width / 2,
        y: 90 + index * 44,
        width: width - 24,
        height: 36,
        label: `Build ${type}`,
        onClick: () => this.onTowerSelect(type)
      });
      this.buildButtons.push(btn);
      this.container.add([btn.getRect(), btn.getText()]);
    });
    this.upgradeButton = new HudButton(scene, {
      x: width / 2,
      y: 90 + this.towerTypes.length * 44 + 8,
      width: width - 24,
      height: 36,
      label: "Upgrade",
      onClick: () => this.onUpgrade()
    });
    this.sellButton = new HudButton(scene, {
      x: width / 2,
      y: 90 + this.towerTypes.length * 44 + 52,
      width: width - 24,
      height: 36,
      label: "Sell",
      fillColor: 6697779,
      onClick: () => this.onSell()
    });
    this.container.add([this.upgradeButton.getRect(), this.upgradeButton.getText()]);
    this.container.add([this.sellButton.getRect(), this.sellButton.getText()]);
    this.container.setVisible(false);
  }
  /** Show the panel in "empty spot" mode: build options enabled. */
  showEmptySpot(spotId, costs, gold) {
    this.titleText.setText(`Spot: ${spotId}`);
    this.infoText.setText("Choose a tower to build.");
    this.buildButtons.forEach((btn, i) => {
      const type = this.towerTypes[i];
      const cost = costs[type];
      btn.setLabel(cost === void 0 ? `Build ${type} (?)` : `Build ${type} (${cost}g)`);
      btn.setEnabled(cost !== void 0 && cost <= gold);
    });
    this.upgradeButton.setVisible(false);
    this.sellButton.setVisible(false);
    this.container.setVisible(true);
  }
  /** Show the panel in "occupied spot" mode: upgrade/sell enabled. */
  showTowerSpot(spotId, towerType, tier, upgradeCost, sellRefund, gold, canUpgrade) {
    this.titleText.setText(`Spot: ${spotId}`);
    const tierLabel = tier === void 0 ? "?" : String(tier);
    this.infoText.setText(`${towerType} \u2014 Tier ${tierLabel}`);
    this.buildButtons.forEach((btn) => btn.setVisible(false));
    this.upgradeButton.setLabel(
      upgradeCost === void 0 ? "Upgrade (?)" : `Upgrade (${upgradeCost}g)`
    );
    this.upgradeButton.setEnabled(canUpgrade && upgradeCost !== void 0 && upgradeCost <= gold);
    this.upgradeButton.setVisible(true);
    this.sellButton.setLabel(
      sellRefund === void 0 ? "Sell (?)" : `Sell (+${sellRefund}g)`
    );
    this.sellButton.setVisible(true);
    this.container.setVisible(true);
  }
  hide() {
    this.container.setVisible(false);
  }
  isVisible() {
    return this.container.visible;
  }
  destroy() {
    this.buildButtons.forEach((btn) => btn.destroy());
    this.upgradeButton.destroy();
    this.sellButton.destroy();
    this.container.destroy();
  }
};

// ../../../../../tmp/tmplxgzdtdt/hud_system/systems/hud/hud_scene.ts
var HUD_TOWER_TYPES = ["gun", "cannon", "frost"];
var HudScene = class extends Phaser10.Scene {
  preload() {
    this.load.image(
      "enemy_boss",
      "asset_manifest/assets/downloaded/enemy_boss/towerDefense_tile271.png"
    );
    this.load.image(
      "enemy_brown",
      "asset_manifest/assets/downloaded/enemy_brown/towerDefense_tile247.png"
    );
    this.load.image(
      "enemy_green",
      "asset_manifest/assets/downloaded/enemy_green/towerDefense_tile245.png"
    );
    this.load.image(
      "enemy_grey",
      "asset_manifest/assets/downloaded/enemy_grey/towerDefense_tile248.png"
    );
    this.load.image(
      "enemy_red",
      "asset_manifest/assets/downloaded/enemy_red/towerDefense_tile246.png"
    );
    this.load.image(
      "enemy_tank_green",
      "asset_manifest/assets/downloaded/enemy_tank_green/towerDefense_tile268.png"
    );
    this.load.image(
      "enemy_tank_sand",
      "asset_manifest/assets/downloaded/enemy_tank_sand/towerDefense_tile269.png"
    );
    this.load.image(
      "explosion_1",
      "asset_manifest/assets/downloaded/explosion_1/towerDefense_tile019.png"
    );
  }
  create() {
    const width = this.scale.width;
    this.goldDisplay = new GoldDisplay(this, 16, 12);
    this.livesDisplay = new LivesDisplay(this, 16, 40);
    this.waveDisplay = new WaveDisplay(this, width - 16, 12);
    this.callWaveButton = new HudButton(this, {
      x: width - 90,
      y: 64,
      width: 140,
      height: 40,
      label: "Call Wave",
      onClick: createDebouncedClick(() => this.callbacks?.onCallWave())
    });
    this.pauseButton = new HudButton(this, {
      x: width - 90,
      y: 116,
      width: 140,
      height: 40,
      label: "Pause",
      onClick: createDebouncedClick(() => this.callbacks?.onPauseToggle())
    });
    this.pausedBanner = this.add.text(width / 2, this.scale.height / 2, "PAUSED", {
      fontFamily: "Georgia, serif",
      fontSize: "48px",
      color: "#ffffff",
      backgroundColor: "#000000aa",
      padding: { x: 24, y: 12 }
    }).setOrigin(0.5).setScrollFactor(0).setDepth(1100).setVisible(false);
    this.towerPanel = new TowerPanel(this, {
      x: width - 200,
      y: 160,
      width: 184,
      towerTypes: HUD_TOWER_TYPES,
      onTowerSelect: (type) => this.callbacks?.onTowerSelect(type),
      onUpgrade: () => this.callbacks?.onUpgrade(),
      onSell: () => this.callbacks?.onSell()
    });
  }
  update(_time, _delta) {
    const s = this.stateSource;
    if (!s) return;
    const gold = s.getGold();
    this.goldDisplay.setGold(gold);
    this.livesDisplay.setLives(s.getLives());
    this.waveDisplay.setWave(s.getCurrentWave(), s.getTotalWaves());
    this.callWaveButton.setEnabled(s.canCallWave());
    this.callWaveButton.setLabel(s.isWaveActive() ? "Wave Active" : "Call Wave");
    this.pauseButton.setLabel(s.isPaused() ? "Resume" : "Pause");
    this.pausedBanner.setVisible(s.isPaused());
    const spotId = s.getSelectedSpotId();
    if (spotId === null) {
      this.towerPanel.hide();
      return;
    }
    const towerType = s.getSelectedSpotTowerType();
    if (towerType === null) {
      const costs = {};
      for (const type of HUD_TOWER_TYPES) costs[type] = s.getTowerCost(type);
      this.towerPanel.showEmptySpot(spotId, costs, gold ?? 0);
    } else {
      this.towerPanel.showTowerSpot(
        spotId,
        towerType,
        s.getSelectedTowerTier(),
        s.getUpgradeCost(),
        s.getSellRefund(),
        gold ?? 0,
        s.getUpgradeCost() !== void 0
      );
    }
  }
  stateSource = null;
  callbacks = null;
  goldDisplay;
  livesDisplay;
  waveDisplay;
  towerPanel;
  callWaveButton;
  pauseButton;
  pausedBanner;
  constructor() {
    super({ key: "game" });
  }
  /** Wire the HUD to a live game state and callback set. */
  bind(stateSource, callbacks) {
    this.stateSource = stateSource;
    this.callbacks = callbacks;
  }
};

// ../../../../../tmp/tmplxgzdtdt/menu_system/systems/menu/how_to_play.ts
var DEFAULT_INSTRUCTIONS = [
  { text: "HOW TO PLAY", size: 28, color: "#ffffff" },
  { text: "", size: 12 },
  { text: "Move: Arrow keys / WASD", size: 18 },
  { text: "Jump: Space", size: 18 },
  { text: "Pause: P", size: 18 },
  { text: "Return to menu: Escape", size: 18 }
];
var HowToPlayOverlay = class {
  scene;
  container = null;
  open = false;
  constructor(scene) {
    this.scene = scene;
  }
  /** True while the overlay is visible. */
  isOpen() {
    return this.open;
  }
  /** Build (if needed) and reveal the overlay. Idempotent. */
  show() {
    if (this.open) return;
    if (!this.container) this.build();
    if (this.container && typeof this.container.setVisible === "function") {
      this.container.setVisible(true);
    }
    this.open = true;
  }
  /** Hide the overlay. Idempotent. */
  hide() {
    if (!this.open) return;
    if (this.container && typeof this.container.setVisible === "function") {
      this.container.setVisible(false);
    }
    this.open = false;
  }
  /** Toggle overlay visibility. */
  toggle() {
    if (this.open) {
      this.hide();
    } else {
      this.show();
    }
  }
  /** Tear down all display objects owned by the overlay. */
  destroy() {
    if (this.container && typeof this.container.destroy === "function") {
      this.container.destroy();
    }
    this.container = null;
    this.open = false;
  }
  /** Construct the panel display objects once. */
  build() {
    const { width, height } = this.scene.scale;
    const add = this.scene.add;
    let container = null;
    if (typeof add.container === "function") {
      container = add.container(width / 2, height / 2);
    }
    const panelW = Math.min(width * 0.7, 640);
    const panelH = Math.min(height * 0.7, 460);
    if (typeof add.rectangle === "function") {
      const backdrop = add.rectangle(width / 2, height / 2, width, height, 0);
      if (typeof backdrop.setDepth === "function") backdrop.setDepth(100);
      if (backdrop.setInteractive) backdrop.setInteractive();
      if (typeof backdrop.setAlpha === "function") backdrop.setAlpha(0.6);
      if (container && typeof container.add === "function") {
        container.add(backdrop);
      }
      if (typeof backdrop.on === "function") {
        backdrop.on("pointerdown", () => this.hide());
      }
      const panel = add.rectangle(0, 0, panelW, panelH, 1844273);
      if (typeof panel.setStrokeStyle === "function") {
        panel.setStrokeStyle(3, 14266986, 1);
      }
      if (container && typeof container.add === "function") {
        container.add(panel);
      }
    }
    if (typeof add.text === "function") {
      const lines = DEFAULT_INSTRUCTIONS;
      const startY = -panelH / 2 + 40;
      for (let i = 0; i < lines.length; i++) {
        const line = lines[i];
        const label = add.text(0, startY + i * 34, line.text, {
          fontFamily: "Arial, sans-serif",
          fontSize: `${line.size ?? 18}px`,
          color: line.color ?? "#e8e0c8",
          align: "center"
        });
        if (typeof label.setOrigin === "function") label.setOrigin(0.5, 0);
        if (container && typeof container.add === "function") {
          container.add(label);
        }
      }
      const hint = add.text(0, panelH / 2 - 40, "Press ESC or click to close", {
        fontFamily: "Arial, sans-serif",
        fontSize: "14px",
        color: "#9aa4b2"
      });
      if (typeof hint.setOrigin === "function") hint.setOrigin(0.5);
      if (container && typeof container.add === "function") {
        container.add(hint);
      }
    }
    this.container = container;
    if (this.container && typeof this.container.setDepth === "function") {
      this.container.setDepth(100);
    }
    if (this.container && typeof this.container.setVisible === "function") {
      this.container.setVisible(false);
    }
  }
};
var HowToPlayPanel = class extends HowToPlayOverlay {
  constructor(scene) {
    super(scene);
  }
};

// ../../../../../tmp/tmplxgzdtdt/shared_constants/systems/constants/enemies.ts
var ENEMIES = {
  green: {
    type: "green",
    displayName: "Scout",
    texture: "enemy_green",
    hp: 40,
    speed: 70,
    bounty: 6,
    armor: 0,
    damageToKeep: 1,
    speedVariance: 0.1,
    isBoss: false
  },
  brown: {
    type: "brown",
    displayName: "Raider",
    texture: "enemy_brown",
    hp: 70,
    speed: 58,
    bounty: 9,
    armor: 1,
    damageToKeep: 1,
    speedVariance: 0.12,
    isBoss: false
  },
  grey: {
    type: "grey",
    displayName: "Soldier",
    texture: "enemy_grey",
    hp: 120,
    speed: 48,
    bounty: 12,
    armor: 2,
    damageToKeep: 1,
    speedVariance: 0.08,
    isBoss: false
  },
  red: {
    type: "red",
    displayName: "Berserker",
    texture: "enemy_red",
    hp: 90,
    speed: 92,
    bounty: 14,
    armor: 0,
    damageToKeep: 2,
    speedVariance: 0.15,
    isBoss: false
  },
  tank_green: {
    type: "tank_green",
    displayName: "Ironclad",
    texture: "enemy_tank_green",
    hp: 260,
    speed: 34,
    bounty: 22,
    armor: 5,
    damageToKeep: 2,
    speedVariance: 0.05,
    isBoss: false
  },
  tank_sand: {
    type: "tank_sand",
    displayName: "Sandstorm Tank",
    texture: "enemy_tank_sand",
    hp: 380,
    speed: 30,
    bounty: 30,
    armor: 8,
    damageToKeep: 3,
    speedVariance: 0.05,
    isBoss: false
  },
  boss: {
    type: "boss",
    displayName: "Warlord",
    texture: "enemy_boss",
    hp: 2400,
    speed: 26,
    bounty: 250,
    armor: 12,
    damageToKeep: 10,
    speedVariance: 0,
    isBoss: true
  }
};
var ENEMY_TYPES = Object.keys(ENEMIES);

// ../../../../../tmp/tmplxgzdtdt/menu_system/systems/menu/scene_keys.ts
var SCENE_KEYS2 = {
  PRELOADER: "preloader",
  MAIN_MENU: "main_menu",
  GAME: "game",
  GAME_OVER: "game_over",
  VICTORY: "victory"
};
var ALL_SCENE_KEYS = [
  SCENE_KEYS2.PRELOADER,
  SCENE_KEYS2.MAIN_MENU,
  SCENE_KEYS2.GAME,
  SCENE_KEYS2.GAME_OVER,
  SCENE_KEYS2.VICTORY
];

// ../../../../../tmp/tmplxgzdtdt/shared_constants/systems/constants/path.ts
var TILE_SIZE = 64;
var WORLD_WIDTH = 1280;
var WORLD_HEIGHT = 720;
var PATH_WAYPOINTS = [
  { x: -32, y: 128 },
  { x: 256, y: 128 },
  { x: 256, y: 320 },
  { x: 96, y: 320 },
  { x: 96, y: 544 },
  { x: 512, y: 544 },
  { x: 512, y: 224 },
  { x: 768, y: 224 },
  { x: 768, y: 608 },
  { x: 1056, y: 608 },
  { x: 1056, y: 352 },
  { x: 1312, y: 352 }
];
var KEEP_POSITION = { x: 1248, y: 352 };
var BUILD_SPOTS = [
  { x: 160, y: 224 },
  { x: 352, y: 224 },
  { x: 352, y: 448 },
  { x: 224, y: 448 },
  { x: 224, y: 640 },
  { x: 416, y: 640 },
  { x: 608, y: 448 },
  { x: 608, y: 128 },
  { x: 864, y: 320 },
  { x: 864, y: 704 },
  { x: 1152, y: 512 },
  { x: 960, y: 256 }
];
function assert(cond, msg) {
  if (!cond) throw new Error(`[path] Invalid path data: ${msg}`);
}
function validatePath() {
  assert(PATH_WAYPOINTS.length >= 2, "path must have at least 2 waypoints");
  for (let i = 0; i < PATH_WAYPOINTS.length; i++) {
    const wp = PATH_WAYPOINTS[i];
    assert(Number.isFinite(wp.x) && Number.isFinite(wp.y), `waypoint ${i} must have finite coordinates`);
    if (i > 0) {
      const prev = PATH_WAYPOINTS[i - 1];
      const moved = wp.x !== prev.x || wp.y !== prev.y;
      assert(moved, `waypoint ${i} duplicates waypoint ${i - 1}`);
    }
  }
  for (let i = 0; i < BUILD_SPOTS.length; i++) {
    const spot = BUILD_SPOTS[i];
    assert(Number.isFinite(spot.x) && Number.isFinite(spot.y), `build spot ${i} must have finite coordinates`);
    assert(spot.x >= 0 && spot.x <= WORLD_WIDTH, `build spot ${i} x out of world bounds`);
    assert(spot.y >= 0 && spot.y <= WORLD_HEIGHT, `build spot ${i} y out of world bounds`);
  }
  assert(Number.isFinite(KEEP_POSITION.x) && Number.isFinite(KEEP_POSITION.y), "keep position must be finite");
  assert(TILE_SIZE > 0, "TILE_SIZE must be > 0");
}
validatePath();

// ../../../../../tmp/tmplxgzdtdt/shared_constants/systems/constants/waves.ts
var W = (wave, bonusGold, isBoss, ...groups) => ({ wave, groups, bonusGold, isBoss });
var g = (enemy, count, intervalMs, delayMs = 0) => ({
  enemy,
  count,
  intervalMs,
  delayMs
});
var WAVES = [
  W(1, 20, false, g("green", 8, 900)),
  W(2, 25, false, g("green", 10, 800), g("brown", 3, 1e3, 500)),
  W(3, 30, false, g("brown", 8, 800), g("green", 6, 600, 400)),
  W(4, 35, false, g("grey", 6, 1e3), g("brown", 5, 800, 600)),
  W(5, 45, false, g("red", 6, 700), g("grey", 5, 900, 500)),
  W(6, 50, false, g("grey", 8, 800), g("red", 5, 700, 400)),
  W(7, 60, false, g("tank_green", 3, 1500), g("grey", 6, 800, 800)),
  W(8, 70, false, g("red", 10, 600), g("tank_green", 3, 1400, 600)),
  W(9, 85, false, g("tank_green", 5, 1200), g("red", 8, 600, 500)),
  W(10, 100, false, g("tank_sand", 3, 1600), g("grey", 8, 700, 700)),
  W(11, 110, false, g("tank_sand", 4, 1500), g("red", 10, 550, 600)),
  W(12, 130, false, g("tank_green", 6, 1e3), g("tank_sand", 4, 1400, 500)),
  W(13, 150, false, g("red", 14, 500), g("tank_sand", 5, 1300, 600)),
  W(14, 175, false, g("tank_sand", 6, 1200), g("tank_green", 6, 900, 700)),
  W(15, 400, true, g("boss", 1, 0, 0), g("tank_sand", 4, 1500, 2e3))
];
var TOTAL_WAVES = WAVES.length;
var BOSS_WAVE_INDEX = WAVES.findIndex((w) => w.isBoss);

// ../../../../../tmp/tmplxgzdtdt/wave_director/systems/waves/wave_state.ts
var WAVES2 = [
  {
    index: 1,
    label: "First Contact",
    isBoss: false,
    groups: [
      { kind: "enemy_grunt", count: 6, delayMs: 0, intervalMs: 900 }
    ]
  },
  {
    index: 2,
    label: "Skirmish",
    isBoss: false,
    groups: [
      { kind: "enemy_grunt", count: 8, delayMs: 0, intervalMs: 750 },
      { kind: "enemy_runner", count: 4, delayMs: 4e3, intervalMs: 1200 }
    ]
  },
  {
    index: 3,
    label: "Pressure",
    isBoss: false,
    groups: [
      { kind: "enemy_grunt", count: 10, delayMs: 0, intervalMs: 650 },
      { kind: "enemy_runner", count: 6, delayMs: 3e3, intervalMs: 1e3 },
      { kind: "enemy_tank", count: 2, delayMs: 8e3, intervalMs: 2500 }
    ]
  },
  {
    index: 4,
    label: "The Gatekeeper",
    isBoss: true,
    groups: [
      { kind: "enemy_grunt", count: 8, delayMs: 0, intervalMs: 700 },
      { kind: "enemy_boss", count: 1, delayMs: 6e3, intervalMs: 0 }
    ]
  },
  {
    index: 5,
    label: "Onslaught",
    isBoss: false,
    groups: [
      { kind: "enemy_runner", count: 10, delayMs: 0, intervalMs: 600 },
      { kind: "enemy_tank", count: 4, delayMs: 5e3, intervalMs: 2e3 },
      { kind: "enemy_grunt", count: 12, delayMs: 9e3, intervalMs: 500 }
    ]
  },
  {
    index: 6,
    label: "Bastion Breaker",
    isBoss: true,
    groups: [
      { kind: "enemy_tank", count: 3, delayMs: 0, intervalMs: 2200 },
      { kind: "enemy_runner", count: 8, delayMs: 4e3, intervalMs: 800 },
      { kind: "enemy_boss", count: 1, delayMs: 12e3, intervalMs: 0 }
    ]
  }
];
var TOTAL_WAVES2 = WAVES2.length;
var BOSS_WAVE_INDEX2 = WAVES2.findIndex((w) => w.isBoss) + 1;

// ../../../../../tmp/tmplxgzdtdt/integration_pass/integration_pass/systems.ts
var HudScene2 = class extends HudScene {
  constructor(...args) {
    super(...args);
    this.sys.settings.key = "hud_scene";
  }
};
function createSystems(scene) {
  const sys = {};
  try {
    sys.assetLoader = new AssetLoader(scene);
  } catch (e) {
    console.error("[systems] AssetLoader failed", e);
  }
  try {
    sys.proceduralTextures = new ProceduralTextures(scene);
  } catch (e) {
    console.error("[systems] ProceduralTextures failed", e);
  }
  try {
    sys.audioManager = new AudioManager(scene);
  } catch (e) {
    console.error("[systems] AudioManager failed", e);
  }
  try {
    sys.gameStateMachine = new GameStateMachine(scene);
  } catch (e) {
    console.error("[systems] GameStateMachine failed", e);
  }
  try {
    sys.howToPlayOverlay = new HowToPlayOverlay(scene);
  } catch (e) {
    console.error("[systems] HowToPlayOverlay failed", e);
  }
  try {
    sys.howToPlayPanel = new HowToPlayPanel(scene);
  } catch (e) {
    console.error("[systems] HowToPlayPanel failed", e);
  }
  return sys;
}
var SIBLING_SCENES = {
  HudScene: "hud_scene"
};

// ../../../../../tmp/tmplxgzdtdt/integration_pass/integration_pass/glue.ts
import Phaser11 from "phaser";
var START_GOLD = 140;
var START_LIVES = 10;
var TILE = 64;
var NEXT_WAVE_DELAY_MS = 12e3;
var FIRST_WAVE_DELAY_MS = 9e3;
var WAYPOINTS = [
  { x: -32, y: 416 },
  { x: 256, y: 416 },
  { x: 256, y: 160 },
  { x: 640, y: 160 },
  { x: 640, y: 672 },
  { x: 1024, y: 672 },
  { x: 1024, y: 352 },
  { x: 1312, y: 352 }
];
var SPOT_XY = [
  { x: 192, y: 320 },
  { x: 192, y: 512 },
  { x: 320, y: 224 },
  { x: 320, y: 96 },
  { x: 448, y: 288 },
  { x: 576, y: 224 },
  { x: 576, y: 96 },
  { x: 704, y: 576 },
  { x: 704, y: 736 },
  { x: 832, y: 608 },
  { x: 960, y: 576 },
  { x: 960, y: 736 },
  { x: 1152, y: 288 },
  { x: 1152, y: 416 }
];
var TOWER_CFGS = {
  archer: { name: "ARCHER", range: 190, fireCooldown: 550, damage: 3, cost: 50, projectileSpeed: 420, splash: false, slow: false, turretKey: "turret_gun", projectileKey: "projectile_bullet" },
  cannon: { name: "CANNON", range: 160, fireCooldown: 1200, damage: 8, cost: 90, projectileSpeed: 300, splash: true, slow: false, turretKey: "turret_cannon", projectileKey: "projectile_shell" },
  frost: { name: "FROST", range: 170, fireCooldown: 800, damage: 2, cost: 70, projectileSpeed: 340, splash: false, slow: true, turretKey: "turret_frost", projectileKey: "projectile_rocket" }
};
var TYPE_ALIASES = { gun: "archer" };
var KIND_STATS = {
  green: { hp: 3, speed: 70, bounty: 8, livesCost: 1, texture: "enemy_green", scale: 1.1 },
  brown: { hp: 5, speed: 55, bounty: 10, livesCost: 1, texture: "enemy_brown", scale: 1.1 },
  red: { hp: 3, speed: 115, bounty: 12, livesCost: 1, texture: "enemy_red", scale: 1 },
  grey: { hp: 9, speed: 50, bounty: 15, livesCost: 1, texture: "enemy_tank_green", scale: 1 },
  tank: { hp: 20, speed: 40, bounty: 25, livesCost: 2, texture: "enemy_tank_sand", scale: 1.2 },
  boss: { hp: 130, speed: 30, bounty: 100, livesCost: 5, texture: "enemy_boss", scale: 2 }
};
var WAVES3 = [
  { entries: [{ kind: "green", count: 6, intervalMs: 1100 }], reward: 25 },
  { entries: [{ kind: "green", count: 8, intervalMs: 900 }, { kind: "brown", count: 3, intervalMs: 1500 }], reward: 30 },
  { entries: [{ kind: "red", count: 8, intervalMs: 750 }], reward: 35 },
  { entries: [{ kind: "brown", count: 6, intervalMs: 1e3 }, { kind: "grey", count: 4, intervalMs: 1600 }], reward: 40 },
  { entries: [{ kind: "red", count: 10, intervalMs: 650 }, { kind: "green", count: 6, intervalMs: 900 }], reward: 45 },
  { entries: [{ kind: "grey", count: 8, intervalMs: 900 }, { kind: "tank", count: 3, intervalMs: 2200 }], reward: 55 },
  { entries: [{ kind: "red", count: 12, intervalMs: 550 }, { kind: "tank", count: 4, intervalMs: 1800 }], reward: 65 },
  { entries: [{ kind: "green", count: 8, intervalMs: 800 }, { kind: "boss", count: 1, intervalMs: 0 }], reward: 150 }
];
var runs = /* @__PURE__ */ new WeakMap();
var segLens = [];
var cum = [0];
function buildPath() {
  segLens = [];
  cum = [0];
  for (let i = 0; i < WAYPOINTS.length - 1; i++) {
    const d = Phaser11.Math.Distance.Between(WAYPOINTS[i].x, WAYPOINTS[i].y, WAYPOINTS[i + 1].x, WAYPOINTS[i + 1].y);
    segLens.push(d);
    cum.push(cum[cum.length - 1] + d);
  }
  return cum[cum.length - 1];
}
function posAt(d) {
  const total = cum[cum.length - 1];
  const dd = Phaser11.Math.Clamp(d, 0, total);
  for (let i = 0; i < segLens.length; i++) {
    if (dd <= cum[i + 1] || i === segLens.length - 1) {
      const t = segLens[i] > 0 ? (dd - cum[i]) / segLens[i] : 0;
      return {
        x: Phaser11.Math.Linear(WAYPOINTS[i].x, WAYPOINTS[i + 1].x, t),
        y: Phaser11.Math.Linear(WAYPOINTS[i].y, WAYPOINTS[i + 1].y, t)
      };
    }
  }
  return { x: WAYPOINTS[0].x, y: WAYPOINTS[0].y };
}
function projectToPath(x, y) {
  let best = Infinity;
  let bestD = 0;
  for (let i = 0; i < segLens.length; i++) {
    const ax = WAYPOINTS[i].x, ay = WAYPOINTS[i].y;
    const bx = WAYPOINTS[i + 1].x, by = WAYPOINTS[i + 1].y;
    const dx = bx - ax, dy = by - ay;
    const len2 = dx * dx + dy * dy;
    const t = len2 > 0 ? Phaser11.Math.Clamp(((x - ax) * dx + (y - ay) * dy) / len2, 0, 1) : 0;
    const px = ax + dx * t, py = ay + dy * t;
    const dist = Phaser11.Math.Distance.Between(x, y, px, py);
    if (dist < best) {
      best = dist;
      bestD = cum[i] + t * segLens[i];
    }
  }
  return bestD;
}
function host(ctx) {
  return ctx.host;
}
function emit(ctx, event, ...args) {
  const h = host(ctx);
  if (h && typeof h.emit === "function") {
    try {
      h.emit(event, ...args);
    } catch {
    }
  }
}
function sfx(ctx, key, volume = 0.3) {
  const m = ctx.sys.audioManager;
  if (m) {
    try {
      m.playKey(key, volume);
    } catch {
    }
  }
}
function boom(ctx, x, y) {
  const scene = ctx.scene;
  if (!scene.textures.exists("explosion_1")) return;
  const fx = scene.add.image(x, y, "explosion_1").setDepth(20).setScale(0.5);
  scene.tweens.add({ targets: fx, alpha: 0, scale: 0.9, duration: 320, onComplete: () => fx.destroy() });
}
function banner(ctx, text, color = "#ffe47a") {
  const scene = ctx.scene;
  const t = scene.add.text(ctx.width / 2, ctx.height * 0.35, text, {
    fontFamily: "Arial Black, Arial, sans-serif",
    fontSize: "36px",
    color,
    stroke: "#1a1a1a",
    strokeThickness: 6
  }).setOrigin(0.5).setDepth(60).setAlpha(0);
  scene.tweens.add({ targets: t, alpha: 1, yoyo: true, hold: 700, duration: 200, onComplete: () => t.destroy() });
}
function setGold(ctx, n) {
  const run = runs.get(ctx);
  run.gold = Phaser11.Math.Clamp(Math.round(n), 0, 999999);
  ctx.state.gold = run.gold;
  emit(ctx, "gold_changed", run.gold);
  refreshHud(ctx);
}
function setLives(ctx, n) {
  const run = runs.get(ctx);
  run.lives = Phaser11.Math.Clamp(Math.round(n), 0, 999);
  ctx.state.lives = run.lives;
  emit(ctx, "lives_changed", run.lives);
  refreshHud(ctx);
}
function addScore(ctx, n) {
  const run = runs.get(ctx);
  run.score += Math.max(0, Math.round(n));
  ctx.state.score = run.score;
}
function refreshHud(ctx) {
  const run = runs.get(ctx);
  if (!run) return;
  run.goldText.setText("GOLD " + run.gold);
  run.livesText.setText("LIVES " + run.lives);
  run.waveText.setText("WAVE " + run.wave + "/" + run.totalWaves);
  if (run.waveInProgress) run.waveBtn.setText("WAVE IN PROGRESS");
  else if (run.wave >= run.totalWaves) run.waveBtn.setText(run.lives > 0 ? "VICTORY!" : "DEFEATED");
  else run.waveBtn.setText(run.wave === 0 ? "START WAVE 1" : "NEXT WAVE " + (run.wave + 1));
  for (const key of Object.keys(run.buttons)) {
    const cfg = run.extraTypes[key] ?? TOWER_CFGS[key];
    if (!cfg) continue;
    const sel = run.selectedType === key;
    const afford = run.gold >= cfg.cost;
    run.buttons[key].setText(cfg.name + " " + cfg.cost + "G").setColor(sel ? "#7fd8ff" : afford ? "#ffffff" : "#888888");
  }
}
function spawnEnemyInst(ctx, run, item) {
  const scene = ctx.scene;
  const texture = scene.textures.exists(item.texture) ? item.texture : "enemy_green";
  const start = posAt(item.dist ?? 0);
  const sprite = run.enemies.create(start.x, start.y, texture);
  if (!sprite) return null;
  sprite.setDepth(10).setScale(item.scale);
  sprite.setData("kind", item.kind);
  sprite.setData("hp", item.hp);
  sprite.setData("pathProgress", 0);
  const e = {
    sprite,
    kind: item.kind,
    hp: item.hp,
    maxHp: item.hp,
    speed: item.speed,
    bounty: item.bounty,
    livesCost: item.livesCost,
    dist: item.dist ?? 0,
    slowFactor: 1,
    slowUntil: 0
  };
  sprite.setData("inst", e);
  run.spawnedCount += 1;
  return e;
}
function killEnemy(ctx, run, e) {
  const gold = e.bounty;
  setGold(ctx, run.gold + gold);
  addScore(ctx, gold * 10);
  emit(ctx, "enemy_killed", e.sprite, e.kind, gold);
  sfx(ctx, "sfx_gold", 0.2);
  boom(ctx, e.sprite.x, e.sprite.y);
  e.sprite.destroy();
}
function leakEnemy(ctx, run, e) {
  emit(ctx, "enemy_leaked", e.sprite, e.kind);
  sfx(ctx, "sfx_explode", 0.3);
  e.sprite.destroy();
  setLives(ctx, run.lives - e.livesCost);
  banner(ctx, "BREACH! -" + e.livesCost + " LIVES", "#ff8a8a");
  if (run.lives <= 0 && !run.defeatFired) {
    run.defeatFired = true;
    run.over = true;
    emit(ctx, "level_complete", 1, false);
    ctx.gameOver({ score: run.score, won: false, message: "The keep has fallen!" });
  }
}
function startWave(ctx) {
  const run = runs.get(ctx);
  if (!run || run.over || run.waveInProgress) return;
  if (run.wave >= run.totalWaves) return;
  run.wave += 1;
  const def = WAVES3[Math.min(run.wave, WAVES3.length) - 1];
  run.queue = [];
  let t = 0;
  for (const entry of def.entries) {
    const stats = KIND_STATS[entry.kind] ?? KIND_STATS.green;
    for (let i = 0; i < entry.count; i++) {
      run.queue.push({
        kind: entry.kind,
        atMs: t,
        hp: stats.hp,
        speed: stats.speed,
        bounty: stats.bounty,
        livesCost: stats.livesCost,
        texture: stats.texture,
        scale: stats.scale,
        dist: 0
      });
      t += entry.intervalMs;
    }
  }
  run.waveInProgress = true;
  run.nextWaveAt = 0;
  banner(ctx, "WAVE " + run.wave, "#7fd8ff");
  sfx(ctx, "sfx_confirm", 0.3);
  emit(ctx, "wave_started", run.wave, { enemies: def.entries, goldReward: def.reward });
  refreshHud(ctx);
}
function clearWave(ctx, run) {
  const def = WAVES3[Math.min(run.wave, WAVES3.length) - 1];
  run.waveInProgress = false;
  setGold(ctx, run.gold + def.reward);
  addScore(ctx, def.reward * 5);
  emit(ctx, "wave_cleared", run.wave, def.reward);
  banner(ctx, "WAVE " + run.wave + " CLEARED +" + def.reward + "G", "#a5ff9a");
  sfx(ctx, "sfx_upgrade", 0.3);
  if (run.wave >= run.totalWaves) {
    run.over = true;
    emit(ctx, "level_complete", 1, true);
    ctx.gameOver({ score: run.score, won: true, message: "The pass is held. Victory!" });
    return;
  }
  run.nextWaveAt = ctx.scene.time.now + NEXT_WAVE_DELAY_MS;
  refreshHud(ctx);
}
function cfgFor(run, type) {
  const key = TYPE_ALIASES[type] ?? type;
  return run.extraTypes[key] ?? TOWER_CFGS[key] ?? null;
}
function placeTower(ctx, run, type, spot, requireGold = true) {
  const cfg = cfgFor(run, type);
  if (!cfg) return null;
  if (requireGold && run.gold < cfg.cost) {
    banner(ctx, "NOT ENOUGH GOLD", "#ff8a8a");
    sfx(ctx, "sfx_click", 0.15);
    return null;
  }
  const scene = ctx.scene;
  const canonical = TYPE_ALIASES[type] ?? type;
  const base = scene.add.image(spot.x, spot.y, "tower_base").setDepth(8).setScale(0.9);
  const turret = scene.add.image(spot.x, spot.y, cfg.turretKey).setDepth(9).setScale(0.9);
  const tower = {
    x: spot.x,
    y: spot.y,
    gx: spot.gx,
    gy: spot.gy,
    spotId: spot.id,
    type: canonical,
    level: 1,
    invested: cfg.cost,
    range: cfg.range,
    damage: cfg.damage,
    fireCooldown: cfg.fireCooldown,
    cd: 0,
    cost: cfg.cost,
    fireRate: cfg.fireCooldown,
    lastShot: 0,
    base,
    turret,
    sprite: turret,
    ring: null
  };
  run.towers.push(tower);
  spot.occupied = true;
  setGold(ctx, run.gold - cfg.cost);
  sfx(ctx, "sfx_click", 0.25);
  emit(ctx, "tower_placed", tower, canonical, spot.gx, spot.gy);
  return tower;
}
function upgradeCostOf(tower) {
  return Math.round(40 * tower.level + 20);
}
function upgradeTower(ctx, run, tower) {
  if (tower.level >= 3) {
    banner(ctx, "MAX LEVEL", "#ff8a8a");
    return;
  }
  const cost = upgradeCostOf(tower);
  if (run.gold < cost) {
    banner(ctx, "NOT ENOUGH GOLD", "#ff8a8a");
    return;
  }
  tower.level += 1;
  tower.invested += cost;
  tower.range = Math.round(tower.range * 1.15);
  tower.damage = Math.round(tower.damage * 1.4);
  tower.fireCooldown = Math.max(150, Math.round(tower.fireCooldown * 0.85));
  tower.fireRate = tower.fireCooldown;
  tower.turret.setScale(0.9 + tower.level * 0.12);
  setGold(ctx, run.gold - cost);
  sfx(ctx, "sfx_upgrade", 0.3);
  banner(ctx, "TOWER LEVEL " + tower.level, "#7fd8ff");
  emit(ctx, "tower_upgraded", tower, tower.type, tower.level);
}
function sellTower(ctx, run, tower) {
  const refund = Math.round(tower.invested * 0.5);
  tower.base.destroy();
  tower.turret.destroy();
  if (tower.ring) tower.ring.destroy();
  const spot = run.spots.find((s) => s.id === tower.spotId);
  if (spot) spot.occupied = false;
  run.towers.splice(run.towers.indexOf(tower), 1);
  setGold(ctx, run.gold + refund);
  sfx(ctx, "sfx_click", 0.2);
  banner(ctx, "SOLD +" + refund + "G", "#ffe47a");
  emit(ctx, "tower_sold", tower, tower.type, refund);
}
function fireProjectile(ctx, run, tower, target, cfg) {
  const scene = ctx.scene;
  const key = scene.textures.exists(cfg.projectileKey) ? cfg.projectileKey : "projectile_bullet";
  const sprite = run.projectiles.create(tower.x, tower.y - 12, key);
  if (!sprite) return;
  sprite.setDepth(12).setScale(0.5);
  const p = {
    sprite,
    target,
    damage: tower.damage,
    speed: cfg.projectileSpeed,
    splash: cfg.splash,
    slow: cfg.slow
  };
  sprite.setData("inst", p);
  sfx(ctx, "sfx_select", 0.12);
}
function damageEnemy(ctx, run, e, amount) {
  e.hp -= amount;
  if (e.sprite && e.sprite.active) e.sprite.setData("hp", e.hp);
  if (e.hp <= 0) killEnemy(ctx, run, e);
}
function applySplash(ctx, run, x, y, damage) {
  const radius = 80;
  for (const child of run.enemies.getChildren()) {
    const e = child.getData("inst");
    if (!e || e.hp <= 0) continue;
    if (Phaser11.Math.Distance.Between(x, y, e.sprite.x, e.sprite.y) <= radius) {
      damageEnemy(ctx, run, e, Math.round(damage * 0.7));
    }
  }
  boom(ctx, x, y);
  sfx(ctx, "sfx_explode", 0.25);
}
async function setup(ctx) {
  const scene = ctx.scene;
  const width = ctx.width;
  const height = ctx.height;
  scene.physics.world.setBounds(0, 0, width, height);
  scene.cameras.main.setBackgroundColor("#2d5a27");
  const pathLen = buildPath();
  const cols = Math.ceil(width / TILE);
  const rows = Math.ceil(height / TILE);
  for (let gy = 0; gy < rows; gy++) {
    for (let gx = 0; gx < cols; gx++) {
      scene.add.image(gx * TILE + TILE / 2, gy * TILE + TILE / 2, "tile_grass").setDepth(0).setDisplaySize(TILE, TILE);
    }
  }
  for (let d = 0; d < pathLen; d += TILE) {
    const p = posAt(d);
    scene.add.image(p.x, p.y, "tile_dirt_path").setDepth(1).setDisplaySize(TILE, TILE);
  }
  const decor = [
    ["tile_bush_a", [{ x: 128, y: 128 }, { x: 896, y: 224 }, { x: 384, y: 736 }]],
    ["tile_rock_a", [{ x: 768, y: 96 }, { x: 1200, y: 640 }]],
    ["tile_bush_b", [{ x: 64, y: 700 }, { x: 512, y: 512 }]],
    ["tile_rock_b", [{ x: 1088, y: 128 }]]
  ];
  for (const [key, pts] of decor) {
    if (!scene.textures.exists(key)) continue;
    for (const p of pts) scene.add.image(p.x, p.y, key).setDepth(2).setScale(0.9);
  }
  const spots = SPOT_XY.map((p, i) => ({
    id: "spot" + i,
    x: p.x,
    y: p.y,
    gx: Math.floor(p.x / TILE),
    gy: Math.floor(p.y / TILE),
    occupied: false
  }));
  for (const s of spots) {
    scene.add.image(s.x, s.y, "tile_build_pad").setDepth(3).setDisplaySize(TILE, TILE);
  }
  const keepKey = scene.textures.exists("hint_keep_sprite") ? "hint_keep_sprite" : "tower_base";
  scene.add.image(1248, 352, keepKey).setDepth(5).setScale(1.4);
  scene.add.image(1248, 288, "tower_base").setDepth(4).setScale(1.2);
  const enemies = scene.physics.add.group();
  const projectiles = scene.physics.add.group();
  const style = { fontFamily: "Arial Black, Arial, sans-serif", fontSize: "18px", color: "#ffffff", stroke: "#1a1a1a", strokeThickness: 4 };
  const goldText = scene.add.text(12, 12, "", style).setDepth(30);
  const livesText = scene.add.text(150, 12, "", style).setDepth(30);
  const waveText = scene.add.text(290, 12, "", style).setDepth(30);
  const credits = scene.add.text(width - 12, height - 10, "CC0 tower defense art", {
    fontFamily: "Arial, sans-serif",
    fontSize: "10px",
    color: "#cfe6cf"
  }).setOrigin(1, 1).setDepth(30);
  const waveBtn = scene.add.text(width / 2, height - 24, "START WAVE 1", {
    fontFamily: "Arial Black, Arial, sans-serif",
    fontSize: "18px",
    color: "#ffe47a",
    backgroundColor: "#333355",
    stroke: "#0b0820",
    strokeThickness: 2,
    padding: { x: 14, y: 6 }
  }).setOrigin(0.5).setInteractive({ pixelSniff: false }).setDepth(30).on("pointerdown", () => startWave(ctx));
  const buttons = {};
  const types = Object.keys(TOWER_CFGS);
  const startX = 90;
  types.forEach((t, i) => {
    const btn = scene.add.text(startX + i * 130, height - 24, "", {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "14px",
      color: "#ffffff",
      backgroundColor: "#333355",
      stroke: "#0b0820",
      strokeThickness: 2,
      padding: { x: 10, y: 6 }
    }).setOrigin(0.5).setInteractive({ pixelSniff: false }).setDepth(30).on("pointerdown", () => {
      selectType(ctx, t);
    });
    buttons[t] = btn;
  });
  const run = {
    gold: START_GOLD,
    lives: START_LIVES,
    score: 0,
    wave: 0,
    totalWaves: WAVES3.length,
    waveInProgress: false,
    over: false,
    defeatFired: false,
    enemies,
    projectiles,
    towers: [],
    spots,
    queue: [],
    nextWaveAt: scene.time.now + FIRST_WAVE_DELAY_MS,
    spawnedCount: 0,
    selectedType: "archer",
    extraTypes: {},
    buttons,
    waveBtn,
    goldText,
    livesText,
    waveText,
    pathLen
  };
  runs.set(ctx, run);
  ctx.state.score = 0;
  ctx.state.gold = run.gold;
  ctx.state.lives = run.lives;
  refreshHud(ctx);
  scene.input.on("pointerdown", (pointer) => {
    if (run.over) return;
    if (pointer.y > height - 48) return;
    const spot = run.spots.find((s) => Phaser11.Math.Distance.Between(pointer.x, pointer.y, s.x, s.y) < TILE * 0.7);
    if (!spot) return;
    const tower = run.towers.find((t) => t.spotId === spot.id);
    if (tower) {
      if (pointer.rightButtonDown()) sellTower(ctx, run, tower);
      else upgradeTower(ctx, run, tower);
    } else {
      placeTower(ctx, run, run.selectedType, spot);
    }
  });
  scene.input.mouse?.disableContextMenu();
  const keys = scene.input.keyboard;
  keys.on("keydown-ONE", () => selectType(ctx, "archer"));
  keys.on("keydown-TWO", () => selectType(ctx, "cannon"));
  keys.on("keydown-THREE", () => selectType(ctx, "frost"));
  keys.on("keydown-SPACE", () => startWave(ctx));
  provideCaps(ctx, run);
  emit(ctx, "level_started", 1);
  emit(ctx, "game_started");
}
function selectType(ctx, type) {
  const run = runs.get(ctx);
  if (!run || !cfgFor(run, type)) return;
  run.selectedType = type;
  sfx(ctx, "sfx_select", 0.2);
  banner(ctx, "SELECTED: " + type.toUpperCase(), "#7fd8ff");
  refreshHud(ctx);
}
function provideCaps(ctx, run) {
  const h = host(ctx);
  if (!h || typeof h.provide !== "function") return;
  const pathSystem = {
    waypoints: WAYPOINTS,
    getTileAt: (x, y) => {
      const gx = Math.floor(x / TILE), gy = Math.floor(y / TILE);
      const spot = run.spots.find((s) => s.gx === gx && s.gy === gy);
      return spot ? { gx, gy, x: spot.x, y: spot.y, type: "b" } : null;
    },
    getBuildPads: () => run.spots.map((s) => ({ x: s.x, y: s.y, gx: s.gx, gy: s.gy })),
    renderMap: () => {
    }
  };
  const towerSystem = {
    towers: run.towers,
    projectiles: run.projectiles,
    placeTower: (type, gx, gy, x, y) => {
      const spot = run.spots.find((s) => s.gx === gx && s.gy === gy) ?? run.spots.find((s) => Phaser11.Math.Distance.Between(x, y, s.x, s.y) < TILE * 1.2);
      if (!spot || spot.occupied) return null;
      return placeTower(ctx, run, type, spot, false);
    },
    getTowerAt: (gx, gy) => run.towers.find((t) => t.gx === gx && t.gy === gy) ?? null,
    upgradeTower: (t) => {
      upgradeTower(ctx, run, t);
    },
    sellTower: (t) => {
      sellTower(ctx, run, t);
    }
  };
  const waveSystem = {
    get currentWave() {
      return run.wave;
    },
    get totalWaves() {
      return run.totalWaves;
    },
    get waveInProgress() {
      return run.waveInProgress;
    },
    get enemiesSpawned() {
      return run.spawnedCount;
    },
    get enemiesRemaining() {
      return run.enemies.getLength() + run.queue.length;
    },
    /** Add-ons assign 0 here to drop what is still queued so the wave can close. */
    set enemiesRemaining(v) {
      if (!v) run.queue.length = 0;
    },
    startNextWave: () => startWave(ctx),
    isWaveComplete: () => !run.waveInProgress,
    /** Retire one enemy through the real kill path (add-ons call this). */
    killEnemy: (target) => {
      const e = enemyFromTarget(target);
      if (e) killEnemy(ctx, run, e);
    }
  };
  try {
    h.provide({
      scene: ctx.scene,
      waypoints: WAYPOINTS,
      enemies: run.enemies,
      pathSystem,
      towerSystem,
      waveSystem,
      addGold: (n) => setGold(ctx, run.gold + (Number(n) || 0)),
      getGold: () => run.gold,
      spendGold: (n) => {
        const amt = Number(n) || 0;
        if (amt <= 0) return true;
        if (run.gold < amt) return false;
        setGold(ctx, run.gold - amt);
        return true;
      },
      startNextWave: () => startWave(ctx),
      setTotalWaves: (n) => {
        const v = Math.max(1, Math.floor(Number(n) || WAVES3.length));
        run.totalWaves = v;
        refreshHud(ctx);
      },
      totalWaves: () => run.totalWaves,
      waveNumber: () => run.wave,
      totalWaveCount: () => run.totalWaves,
      isWaveInProgress: () => run.waveInProgress,
      addScore: (n) => addScore(ctx, n),
      buildPads: () => run.spots.map((s) => ({ x: s.x, y: s.y, gx: s.gx, gy: s.gy })),
      registerTowerType: (type, config2) => {
        if (!type || typeof type !== "string" || !config2) return;
        const cfg = {
          name: String(config2.name || type).toUpperCase(),
          range: Number(config2.range) || 180,
          fireCooldown: Number(config2.fireRate) || 700,
          damage: Number(config2.damage) || 3,
          cost: Number(config2.cost) || 60,
          projectileSpeed: Number(config2.projectileSpeed) || 320,
          splash: !!config2.splash,
          slow: !!config2.slow,
          turretKey: sceneTexture(ctx, config2.turretKey, "turret_gun"),
          projectileKey: sceneTexture(ctx, config2.projectileKey, "projectile_bullet")
        };
        run.extraTypes[type] = cfg;
        if (!run.buttons[type]) {
          const scene = ctx.scene;
          const i = Object.keys(run.buttons).length;
          const btn = scene.add.text(90 + i * 130, ctx.height - 52, "", {
            fontFamily: "Arial Black, Arial, sans-serif",
            fontSize: "14px",
            color: "#ffffff",
            backgroundColor: "#333355",
            stroke: "#0b0820",
            strokeThickness: 2,
            padding: { x: 10, y: 6 }
          }).setOrigin(0.5).setInteractive({ pixelSniff: false }).setDepth(30).on("pointerdown", () => selectType(ctx, type));
          run.buttons[type] = btn;
        }
        refreshHud(ctx);
      },
      selectTowerType: (type) => selectType(ctx, type),
      spawnEnemy: (kind, x, y, def) => {
        const stats = KIND_STATS[kind] ?? KIND_STATS.green;
        const item = {
          kind: String(kind || "green"),
          atMs: 0,
          hp: Number(def?.health) || stats.hp,
          speed: Number(def?.speed) || stats.speed,
          bounty: Number(def?.bounty) || stats.bounty,
          livesCost: Number(def?.livesCost) || stats.livesCost,
          texture: sceneTexture(ctx, def?.texture, stats.texture),
          scale: Number(def?.scale) || stats.scale,
          dist: projectToPath(Number(x) || 0, Number(y) || 0)
        };
        const e = spawnEnemyInst(ctx, run, item);
        return e ? e.sprite : null;
      },
      gameOver: (won, message) => {
        if (run.over) return;
        run.over = true;
        emit(ctx, "level_complete", 1, !!won);
        ctx.gameOver({ score: run.score, won: !!won, message: String(message || "") });
      },
      player: null
    });
  } catch {
  }
}
function sceneTexture(ctx, key, fallback) {
  const k = typeof key === "string" ? key : "";
  return ctx.scene.textures.exists(k) ? k : fallback;
}
function enemyFromTarget(target) {
  if (!target) return null;
  if (target.sprite && typeof target.getData === "function") {
    return target.getData("inst") ?? null;
  }
  if (target.sprite) return target;
  return null;
}
function tick(ctx, time, delta) {
  const run = runs.get(ctx);
  if (!run || run.over) return;
  const dt = Math.min(delta, 50);
  if (run.waveInProgress && run.queue.length > 0) {
    const remaining = [];
    for (const item of run.queue) {
      if (item.atMs <= 0) spawnEnemyInst(ctx, run, item);
      else remaining.push({ ...item, atMs: item.atMs - dt });
    }
    run.queue = remaining;
  }
  for (const child of run.enemies.getChildren()) {
    const e = child.getData("inst");
    if (!e || !child.active) continue;
    if (e.slowUntil > 0 && time >= e.slowUntil) {
      e.slowFactor = 1;
      e.slowUntil = 0;
    }
    e.dist += e.speed * e.slowFactor * (dt / 1e3);
    if (e.dist >= run.pathLen) {
      leakEnemy(ctx, run, e);
      continue;
    }
    const p = posAt(e.dist);
    child.setPosition(p.x, p.y);
    child.setData("pathProgress", e.dist);
  }
  for (const tower of run.towers) {
    tower.cd -= dt;
    if (tower.cd > 0) continue;
    let best = null;
    let bestDist = Infinity;
    for (const child of run.enemies.getChildren()) {
      const e = child.getData("inst");
      if (!e || e.hp <= 0 || !child.active) continue;
      const d = Phaser11.Math.Distance.Between(tower.x, tower.y, child.x, child.y);
      if (d <= tower.range && d < bestDist) {
        best = e;
        bestDist = d;
      }
    }
    if (best) {
      tower.cd = tower.fireCooldown;
      tower.lastShot += 1;
      const cfg = cfgFor(run, tower.type);
      if (cfg) {
        fireProjectile(ctx, run, tower, best, cfg);
        tower.turret.setRotation(Phaser11.Math.Angle.Between(tower.x, tower.y, best.sprite.x, best.sprite.y));
      }
    }
  }
  for (const child of run.projectiles.getChildren()) {
    const p = child.getData("inst");
    if (!p || !child.active) continue;
    const target = p.target;
    if (!target || target.hp <= 0 || !target.sprite.active) {
      child.destroy();
      continue;
    }
    const angle = Phaser11.Math.Angle.Between(child.x, child.y, target.sprite.x, target.sprite.y);
    const step = p.speed * (dt / 1e3);
    child.setPosition(child.x + Math.cos(angle) * step, child.y + Math.sin(angle) * step);
    child.setRotation(angle);
    if (Phaser11.Math.Distance.Between(child.x, child.y, target.sprite.x, target.sprite.y) < 14) {
      child.destroy();
      if (p.slow) {
        target.slowFactor = Math.max(0.35, target.slowFactor * 0.5);
        target.slowUntil = time + 2e3;
      }
      if (p.splash) applySplash(ctx, run, child.x, child.y, p.damage);
      else damageEnemy(ctx, run, target, p.damage);
    }
  }
  if (run.waveInProgress && run.queue.length === 0 && run.enemies.getLength() === 0) {
    clearWave(ctx, run);
  } else if (!run.waveInProgress && !run.over && run.nextWaveAt > 0 && time >= run.nextWaveAt) {
    startWave(ctx);
  }
  refreshHud(ctx);
}

// ../../../../../tmp/tmplxgzdtdt/integration_pass/integration_pass/addons/host.ts
import Phaser12 from "phaser";
var AddonHost = class {
  scene;
  ctx;
  caps = {};
  bus = new Phaser12.Events.EventEmitter();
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
  constructor(host2, list) {
    this.host = host2;
    this.entries = list.map(([mod, opts]) => ({ mod, opts, report: { id: mod.id, installed: false, missing: [] } }));
    const w = window;
    w.__prosperAddons = {
      ids: this.entries.map((e) => e.mod.id),
      reports: () => this.reports(),
      selfTest: (id) => this.selfTest(id),
      host: host2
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

// ../../../../../tmp/tmplxgzdtdt/integration_pass/integration_pass/addons/boss/bosskit.ts
function pickTexture(scene, keys, fallback) {
  for (const k of keys) if (scene.textures.exists(k)) return k;
  return scene.textures.exists(fallback) ? fallback : keys[0];
}
function sfx2(scene, key, volume) {
  try {
    if (scene.cache.audio.exists(key)) scene.sound.play(key, { volume });
  } catch {
  }
}
function telegraph(scene, x, y, color, label) {
  const ring = scene.add.circle(x, y, 90, color, 0.25).setDepth(24);
  const txt = scene.add.text(x, y, label, {
    fontFamily: "Arial Black, Arial, sans-serif",
    fontSize: "20px",
    color: "#ffffff",
    stroke: "#1a1a1a",
    strokeThickness: 5
  }).setOrigin(0.5).setDepth(45).setAlpha(0);
  scene.tweens.add({ targets: ring, radius: 4, alpha: 0.9, duration: 700, onComplete: () => ring.destroy() });
  scene.tweens.add({ targets: txt, alpha: 1, y: y - 46, duration: 300, hold: 500, yoyo: true, onComplete: () => txt.destroy() });
  try {
    scene.cameras.main.shake(220, 6e-3);
  } catch {
  }
}

// ../../../../../tmp/tmplxgzdtdt/integration_pass/integration_pass/addons/boss/index.ts
var addon = {
  id: "boss",
  needs: ["scene", "waypoints", "spawnEnemy", "waveSystem", "waveNumber", "addScore", "addGold"],
  install(host2, opts) {
    const scene = host2.scene;
    const waypoints = host2.cap("waypoints");
    const spawnEnemy = host2.cap("spawnEnemy");
    const waveSystem = host2.cap("waveSystem");
    const waveNumber = host2.cap("waveNumber");
    const addScore2 = host2.cap("addScore");
    const addGold = host2.cap("addGold");
    const cfg = {
      bossWave: opts && typeof opts.bossWave === "number" ? opts.bossWave : 8,
      bossHealth: opts && typeof opts.bossHealth === "number" ? opts.bossHealth : 40,
      bossSpeed: opts && typeof opts.bossSpeed === "number" ? opts.bossSpeed : 28,
      shieldHealth: opts && typeof opts.shieldHealth === "number" ? opts.shieldHealth : 15,
      minionCount: opts && typeof opts.minionCount === "number" ? opts.minionCount : 3,
      spawnInterval: opts && typeof opts.spawnInterval === "number" ? opts.spawnInterval : 9e3
    };
    const bossTex = pickTexture(scene, ["enemy_boss", "enemy_tank_sand", "enemy_tank_green"], "enemy_boss");
    const state = {
      sprite: null,
      hp: 0,
      maxHp: cfg.bossHealth,
      shield: cfg.shieldHealth,
      maxShield: cfg.shieldHealth,
      wave: 0,
      defeated: false,
      spawned: false
    };
    let bar = null;
    let barText = null;
    let minionTimer = null;
    let kills = 0;
    let selfTesting = false;
    const timers = [];
    function drawBar() {
      if (!bar) return;
      const s = state.sprite;
      bar.clear();
      if (!s || !s.active || state.defeated) {
        return;
      }
      const w = 260, h = 16, x = Math.max(6, Math.min(scene.scale.width - w - 6, s.x - w / 2));
      const y = Math.max(6, s.y - 92);
      bar.fillStyle(722976, 0.85);
      bar.fillRect(x - 3, y - 3, w + 6, h + 6);
      bar.lineStyle(2, 16777215, 0.8);
      bar.strokeRect(x - 3, y - 3, w + 6, h + 6);
      const ratio = Math.max(0, Math.min(1, state.hp / state.maxHp));
      bar.fillStyle(ratio > 0.35 ? 8257456 : ratio > 0.15 ? 16763972 : 16733525, 1);
      bar.fillRect(x, y, w * ratio, h);
      if (state.shield > 0) {
        const sRatio = Math.max(0, Math.min(1, state.shield / state.maxShield));
        bar.fillStyle(8378623, 1);
        bar.fillRect(x, y - 9, w * sRatio, 6);
      }
      if (barText) {
        barText.setPosition(x + w / 2, y + h / 2 + 1);
        barText.setText(`BOSS ${Math.ceil(state.hp)}/${state.maxHp}` + (state.shield > 0 ? ` +${Math.ceil(state.shield)}` : ""));
      }
    }
    function spawnMinions() {
      const s = state.sprite;
      if (!s || !s.active || state.defeated) return;
      const wp0 = waypoints[0] || { x: s.x, y: s.y };
      telegraph(scene, s.x, s.y, 16746496, "SPAWNING");
      sfx2(scene, "sfx_explode", 0.25);
      for (let i = 0; i < cfg.minionCount; i++) {
        scene.time.delayedCall(i * 260, () => {
          if (state.defeated) return;
          spawnEnemy("soldier", wp0.x, wp0.y, {
            health: 2,
            speed: 95,
            scale: 1.3,
            texture: "enemy_brown"
          });
        });
      }
    }
    function spawnBoss(wave) {
      const wp0 = waypoints[0];
      if (!wp0) return null;
      if (!scene.textures.exists(bossTex)) return null;
      const boss = spawnEnemy("boss", wp0.x, wp0.y, {
        health: cfg.bossHealth,
        speed: cfg.bossSpeed,
        scale: 2.4,
        texture: bossTex
      });
      if (!boss || !boss.active) return null;
      state.sprite = boss;
      state.hp = cfg.bossHealth;
      state.maxHp = cfg.bossHealth;
      state.shield = cfg.shieldHealth;
      state.maxShield = cfg.shieldHealth;
      state.wave = wave;
      state.defeated = false;
      state.spawned = true;
      boss.setDepth(8);
      boss.setData("isBoss", true);
      host2.emit("boss_spawned", boss, wave);
      boss.setAlpha(0).setScale(0.6);
      scene.tweens.add({ targets: boss, alpha: 1, scale: 2.4, duration: 700, ease: "Back.easeOut" });
      if (state.shield > 0) {
        const aura = scene.add.circle(boss.x, boss.y, 58, 8378623, 0.16).setDepth(7);
        boss.setData("aura", aura);
        scene.tweens.add({ targets: aura, scale: 1.12, alpha: 0.28, duration: 900, yoyo: true, repeat: -1 });
      }
      telegraph(scene, boss.x, boss.y, 16720469, "BOSS INCOMING");
      sfx2(scene, "sfx_explode", 0.4);
      if (minionTimer) {
        minionTimer.remove(false);
        minionTimer = null;
      }
      minionTimer = scene.time.addEvent({
        delay: cfg.spawnInterval,
        loop: true,
        callback: () => {
          if (!state.defeated) spawnMinions();
        }
      });
      timers.push(minionTimer);
      if (bar) bar.destroy();
      if (barText) barText.destroy();
      bar = scene.add.graphics().setDepth(50);
      barText = scene.add.text(0, 0, "", {
        fontFamily: "Arial Black, Arial, sans-serif",
        fontSize: "12px",
        color: "#ffffff",
        stroke: "#1a1a1a",
        strokeThickness: 3
      }).setOrigin(0.5).setDepth(51);
      drawBar();
      return boss;
    }
    function defeatBoss() {
      if (state.defeated) return;
      state.defeated = true;
      const s = state.sprite;
      kills += 1;
      if (minionTimer) {
        minionTimer.remove(false);
        minionTimer = null;
      }
      if (s) {
        sfx2(scene, "sfx_explode", 0.5);
        const aura = s.getData("aura");
        if (aura) {
          try {
            aura.destroy();
          } catch {
          }
          s.setData("aura", null);
        }
        const deathX = s.x;
        const deathY = s.y;
        try {
          waveSystem.killEnemy(s);
        } catch {
        }
        try {
          s.destroy();
        } catch {
        }
        state.sprite = null;
        for (let i = 0; i < 5; i++) {
          const ring = scene.add.circle(deathX, deathY, 10 + i * 4, 16765286, 0.9).setStrokeStyle(3, 16773810, 0.9).setDepth(30);
          scene.tweens.add({
            targets: ring,
            radius: 34 + i * 20,
            alpha: 0,
            duration: 420 + i * 110,
            delay: i * 120,
            onComplete: () => {
              try {
                ring.destroy();
              } catch {
              }
            }
          });
        }
        try {
          scene.cameras.main.shake(400, 0.012);
        } catch {
        }
      }
      if (bar) {
        bar.destroy();
        bar = null;
      }
      if (barText) {
        barText.destroy();
        barText = null;
      }
      state.hp = 0;
      addScore2(500);
      addGold(200);
      host2.emit("boss_defeated", state.wave);
    }
    function syncFromEnemy() {
      const s = state.sprite;
      if (!s || !s.active || state.defeated) return;
      const hp = Number(s.getData("hp")) || 0;
      const prev = state.hp;
      state.hp = hp;
      if (state.shield > 0 && hp < prev) {
        const absorbed = prev - hp;
        if (absorbed > 0) {
          state.shield = Math.max(0, state.shield - Math.ceil(absorbed * 0.5));
          if (s.getData("hp") !== void 0) s.setData("hp", hp + Math.ceil(absorbed * 0.5));
          state.hp = Number(s.getData("hp")) || 0;
        }
      }
      if (hp <= 0) {
        defeatBoss();
        return;
      }
      if (state.hp < prev) {
        s.setTintFill(16777215);
        scene.time.delayedCall(70, () => {
          if (s.active) s.clearTint();
        });
      }
      drawBar();
    }
    const onWaveStarted = (wave) => {
      if (state.spawned && !state.defeated) return;
      if (wave < cfg.bossWave) return;
      spawnBoss(wave);
    };
    host2.on("wave_started", onWaveStarted);
    const instance = {
      update(_time, _delta) {
        const s = state.sprite;
        if (!s || !s.active) {
          if (state.spawned && !state.defeated) {
            state.sprite = null;
            if (bar) {
              bar.destroy();
              bar = null;
            }
            if (barText) {
              barText.destroy();
              barText = null;
            }
          }
          return;
        }
        syncFromEnemy();
        const aura = s.getData("aura");
        if (aura && aura.active) aura.setPosition(s.x, s.y);
        if (bar && bar.active) drawBar();
      },
      destroy() {
        host2.off("wave_started", onWaveStarted);
        for (const t of timers) {
          try {
            t.remove(false);
          } catch {
          }
        }
        timers.length = 0;
        minionTimer = null;
        if (bar) {
          try {
            bar.destroy();
          } catch {
          }
          bar = null;
        }
        if (barText) {
          try {
            barText.destroy();
          } catch {
          }
          barText = null;
        }
        const s = state.sprite;
        if (s) {
          const aura = s.getData("aura");
          if (aura) {
            try {
              aura.destroy();
            } catch {
            }
          }
          if (s.active) {
            try {
              s.destroy();
            } catch {
            }
          }
        }
        state.sprite = null;
      },
      report() {
        return {
          bossSpawned: state.spawned && !state.defeated,
          bossHp: Math.max(0, Math.round(state.hp)),
          bossMaxHp: state.maxHp,
          bossShield: Math.max(0, Math.round(state.shield)),
          bossWave: state.wave || cfg.bossWave,
          bossesDefeated: kills
        };
      },
      selfTest() {
        return new Promise((resolve) => {
          let done = false;
          const finish = (ok, detail) => {
            if (done) return;
            done = true;
            selfTesting = false;
            resolve({ ok, detail });
          };
          selfTesting = true;
          const scoreBefore = Number(host2.state && host2.state.score || 0);
          const boss = state.defeated || !state.sprite ? spawnBoss(Math.max(cfg.bossWave, waveNumber() || cfg.bossWave)) : state.sprite;
          if (!boss || !boss.active) {
            finish(false, "boss did not spawn (missing texture or waypoints)");
            return;
          }
          if (!(boss.getData("hp") > 0)) {
            finish(false, "boss spawned with no hp");
            return;
          }
          const step = Math.max(1, Math.ceil(state.maxHp / 6));
          let ticks = 0;
          const hitter = scene.time.addEvent({
            delay: 320,
            loop: true,
            callback: () => {
              ticks += 1;
              if (!boss.active) {
                hitter.remove(false);
                return;
              }
              const hp = Number(boss.getData("hp")) || 0;
              const next = hp - step;
              boss.setData("hp", next);
              if (next <= 0) {
                hitter.remove(false);
                boss.setData("hp", 0);
                scene.time.delayedCall(200, () => {
                  const stillThere = state.sprite && state.sprite.active;
                  const gained = Number(host2.state && host2.state.score || 0) - scoreBefore;
                  if (state.defeated && !stillThere) {
                    finish(true, `boss spawned (hp ${state.maxHp}), damaged to 0, defeated; score +${gained}`);
                  } else if (state.defeated) {
                    finish(true, `boss defeated (score +${gained})`);
                  } else {
                    finish(false, "boss reached 0 hp but the defeat path did not run");
                  }
                });
              }
            }
          });
          timers.push(hitter);
          scene.time.delayedCall(2e4, () => {
            try {
              hitter.remove(false);
            } catch {
            }
            finish(false, "self-test timed out");
          });
        });
      }
    };
    return instance;
  }
};

// ../../../../../tmp/tmplxgzdtdt/integration_pass/integration_pass/addons/extra_waves/index.ts
var addon2 = {
  id: "extra_waves",
  needs: ["scene", "waypoints", "enemies", "waveSystem", "spawnEnemy", "setTotalWaves", "startNextWave", "isWaveInProgress", "waveNumber", "totalWaveCount"],
  install(host2, opts) {
    const { scene } = host2;
    const extraWaves = opts && typeof opts.extraWaves === "number" ? opts.extraWaves : 4;
    const fastHealth = opts && typeof opts.fastHealth === "number" ? opts.fastHealth : 2;
    const fastSpeed = opts && typeof opts.fastSpeed === "number" ? opts.fastSpeed : 130;
    const tankHealth = opts && typeof opts.tankHealth === "number" ? opts.tankHealth : 6;
    const tankSpeed = opts && typeof opts.tankSpeed === "number" ? opts.tankSpeed : 48;
    const waypoints = host2.cap("waypoints");
    const spawnEnemy = host2.cap("spawnEnemy");
    const setTotalWaves = host2.cap("setTotalWaves");
    const startNextWave = host2.cap("startNextWave");
    const isWaveInProgress = host2.cap("isWaveInProgress");
    const waveNumber = host2.cap("waveNumber");
    const totalWaveCount = host2.cap("totalWaveCount");
    const BASE_WAVES = 8;
    const newTotal = BASE_WAVES + extraWaves;
    setTotalWaves(newTotal);
    let started = 0;
    const state = { spawned: 0, active: false, testMode: false, testResolve: null };
    function scheduleExtraEnemies(wave) {
      const wp0 = waypoints[0] || { x: 0, y: 0 };
      const remaining = newTotal - BASE_WAVES;
      const waveIdx = wave - BASE_WAVES;
      if (waveIdx < 0 || waveIdx >= remaining) return;
      const intensity = waveIdx / Math.max(1, remaining - 1);
      const fastCount = Math.floor(4 + intensity * 8);
      const tankCount = Math.floor(1 + intensity * 3);
      let delay = 800;
      const interval = 550;
      for (let i = 0; i < fastCount; i++) {
        const d = delay + i * interval;
        scene.time.delayedCall(d, () => {
          spawnEnemy("soldier", wp0.x, wp0.y, {
            health: fastHealth,
            speed: fastSpeed,
            scale: 1.3,
            texture: "enemy_red"
          });
          state.spawned++;
        });
      }
      delay += fastCount * interval;
      for (let i = 0; i < tankCount; i++) {
        const d = delay + i * 1e3;
        scene.time.delayedCall(d, () => {
          spawnEnemy("tank", wp0.x, wp0.y, {
            health: tankHealth,
            speed: tankSpeed,
            scale: 1,
            texture: "enemy_tank_sand"
          });
          state.spawned++;
        });
      }
    }
    host2.on("wave_started", (wave) => {
      started = wave;
      if (wave > BASE_WAVES) {
        state.active = true;
        scheduleExtraEnemies(wave);
      }
    });
    host2.on("wave_cleared", (wave) => {
      state.active = false;
    });
    return {
      update(_time, _delta) {
      },
      destroy() {
        state.active = false;
      },
      report() {
        return {
          extraWaves,
          newTotalWaves: newTotal,
          currentWave: started,
          enemiesSpawned: state.spawned,
          testMode: state.testMode
        };
      },
      selfTest() {
        return new Promise((resolve) => {
          state.testMode = true;
          let resolved = false;
          const finish = (ok, detail) => {
            if (resolved) return;
            resolved = true;
            state.testMode = false;
            resolve({ ok, detail });
          };
          const totalW = totalWaveCount();
          if (totalW <= BASE_WAVES) {
            finish(false, `waves not extended: total ${totalW}`);
            return;
          }
          const target = BASE_WAVES + 1;
          const step = 300;
          let elapsed = 0;
          const beforeSpawned = Number(host2.cap("waveSystem").enemiesSpawned) || 0;
          const drive = () => {
            if (resolved) return;
            elapsed += step;
            if (elapsed > 22e3) {
              finish(false, `timed out reaching wave ${target} (at wave ${waveNumber()})`);
              return;
            }
            const w = waveNumber();
            if (w >= target) {
              verify();
              return;
            }
            if (isWaveInProgress()) {
              const enemies = host2.cap("enemies");
              const ws = host2.cap("waveSystem");
              const kids = enemies ? enemies.getChildren() : [];
              for (const e of kids) {
                if (!e || !e.active) continue;
                try {
                  e.setData("hp", 0);
                  if (ws.killEnemy) ws.killEnemy(e);
                  e.destroy();
                } catch {
                }
              }
              try {
                ws.enemiesRemaining = 0;
              } catch {
              }
            } else {
              startNextWave();
            }
            scene.time.delayedCall(step, drive);
          };
          const verify = () => {
            let seen = 0;
            let moved = 0;
            const enemies = host2.cap("enemies");
            const kids = enemies ? enemies.getChildren() : [];
            for (const e of kids) {
              if (e && e.active) {
                seen += 1;
                if (Number(e.getData("pathProgress")) > 0) moved += 1;
              }
            }
            const spawned = (Number(host2.cap("waveSystem").enemiesSpawned) || 0) - beforeSpawned;
            if (seen > 0) {
              finish(true, `waves extended ${BASE_WAVES} -> ${totalW}; reached wave ${waveNumber()}, ${seen} live enemies (${moved} advancing), ${spawned} spawned by the addon`);
            } else {
              scene.time.delayedCall(1800, () => {
                const kids2 = host2.cap("enemies").getChildren();
                const alive2 = kids2.filter((e) => e && e.active).length;
                const spawned2 = (Number(host2.cap("waveSystem").enemiesSpawned) || 0) - beforeSpawned;
                if (alive2 > 0) finish(true, `reached wave ${waveNumber()}: ${alive2} live enemies, ${spawned2} spawned`);
                else finish(false, `reached wave ${waveNumber()} but no enemies spawned (${spawned2} add-on spawns)`);
              });
            }
          };
          startNextWave();
          scene.time.delayedCall(step, drive);
        });
      }
    };
  }
};

// ../../../../../tmp/tmplxgzdtdt/integration_pass/integration_pass/addons/new_tower/index.ts
import Phaser13 from "phaser";
var addon3 = {
  id: "new_tower",
  needs: ["scene", "towerSystem", "enemies", "waypoints", "spawnEnemy", "registerTowerType", "selectTowerType", "getGold", "spendGold", "buildPads", "waveSystem"],
  install(host2, opts) {
    const scene = host2.scene;
    const towerSystem = host2.cap("towerSystem");
    const enemies = host2.cap("enemies");
    const registerTowerType = host2.cap("registerTowerType");
    const selectTowerType = host2.cap("selectTowerType");
    const getGold = host2.cap("getGold");
    const buildPads = host2.cap("buildPads");
    const typeId = opts && typeof opts.typeId === "string" ? opts.typeId : "tesla";
    const name = opts && typeof opts.name === "string" ? opts.name : "TESLA";
    const cost = opts && typeof opts.cost === "number" ? opts.cost : 85;
    const range = opts && typeof opts.range === "number" ? opts.range : 200;
    const fireRate = opts && typeof opts.fireRate === "number" ? opts.fireRate : 800;
    const damage = opts && typeof opts.damage === "number" ? opts.damage : 5;
    const chainTargets = opts && typeof opts.chainTargets === "number" ? opts.chainTargets : 3;
    const slowFactor = opts && typeof opts.slowFactor === "number" ? opts.slowFactor : 0.55;
    const turretKey = scene.textures.exists("turret_frost") ? "turret_frost" : scene.textures.exists("turret_gun") ? "turret_gun" : "tower_base";
    const projectileKey = scene.textures.exists("projectile_rocket") ? "projectile_rocket" : scene.textures.exists("projectile_bullet") ? "projectile_bullet" : "projectile_shell";
    registerTowerType(typeId, {
      name,
      cost,
      range,
      fireRate,
      damage,
      projectileSpeed: 420,
      splash: true,
      // hits a small cluster — reads as chain lightning
      slow: true,
      // and slows them
      turretKey,
      projectileKey
    });
    const btnW = 120, btnH = 36;
    const bx = Math.min(scene.scale.width - 70, scene.scale.width / 2 + 200);
    const by = scene.scale.height - 22;
    const btnBg = scene.add.rectangle(bx, by, btnW, btnH, 2763341, 0.95).setStrokeStyle(2, 8378623, 0.9).setDepth(30);
    const btn = scene.add.text(bx, by, `${name} (${cost}G)`, {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "16px",
      color: "#ffffff"
    }).setOrigin(0.5).setInteractive({ pixelSniff: false, useHandCursor: true }).setDepth(31);
    let selected = false;
    const setSel = (on) => {
      selected = on;
      btn.setColor(on ? "#7fd8ff" : "#ffffff");
      btnBg.setFillStyle(on ? 3822967 : 2763341, 0.95);
    };
    btn.on("pointerdown", () => {
      selectTowerType(typeId);
      setSel(true);
      try {
        if (scene.cache.audio.exists("sfx_select")) scene.sound.play("sfx_select", { volume: 0.25 });
      } catch {
      }
    });
    const arcs = [];
    const lastShot = {};
    let chains = 0;
    let arcsPool = scene.add.graphics().setDepth(15);
    function nearestEnemies(x, y, n, exclude) {
      const list = [];
      const kids = enemies ? enemies.getChildren() : [];
      for (const e of kids) {
        if (!e || !e.active) continue;
        if (exclude.indexOf(e) >= 0) continue;
        list.push(e);
      }
      list.sort((a, b) => Phaser13.Math.Distance.Between(x, y, a.x, a.y) - Phaser13.Math.Distance.Between(x, y, b.x, b.y));
      return list.slice(0, n);
    }
    function drawChain(from, targets) {
      const g2 = scene.add.graphics().setDepth(15);
      let prev = from;
      for (const t of targets) {
        const steps = 6;
        g2.lineStyle(2, 10479871, 0.9);
        g2.beginPath();
        g2.moveTo(prev.x, prev.y);
        for (let i = 1; i <= steps; i++) {
          const u = i / steps;
          const nx = prev.x + (t.x - prev.x) * u + (i % 2 ? 6 : -6);
          const ny = prev.y + (t.y - prev.y) * u + (i % 2 ? -5 : 5);
          g2.lineTo(nx, ny);
        }
        g2.strokePath();
        prev = t;
      }
      arcs.push(g2);
      chains += 1;
      scene.tweens.add({ targets: g2, alpha: 0, duration: 180, onComplete: () => {
        const i = arcs.indexOf(g2);
        if (i >= 0) arcs.splice(i, 1);
        try {
          g2.destroy();
        } catch {
        }
      } });
    }
    function updateArcs() {
      const towers = towerSystem.towers || [];
      for (const t of towers) {
        if (!t || t.type !== typeId || !t.sprite || !t.sprite.active) continue;
        const shot = t.lastShot || 0;
        if (lastShot[t.gx + "_" + t.gy] === shot) continue;
        lastShot[t.gx + "_" + t.gy] = shot;
        const first = nearestEnemies(t.x, t.y, 1, []);
        if (first.length) {
          const others = nearestEnemies(first[0].x, first[0].y, chainTargets, [first[0]]);
          drawChain(t, [first[0], ...others.slice(0, chainTargets - 1)]);
        }
      }
    }
    const instance = {
      update() {
        updateArcs();
      },
      destroy() {
        for (const g2 of arcs) {
          try {
            g2.destroy();
          } catch {
          }
        }
        arcs.length = 0;
        try {
          arcsPool.destroy();
        } catch {
        }
        try {
          btn.destroy();
        } catch {
        }
        try {
          btnBg.destroy();
        } catch {
        }
        if (selected) {
          try {
            selectTowerType("gun");
          } catch {
          }
        }
      },
      report() {
        const towers = towerSystem.towers || [];
        const teslas = towers.filter((t) => t && t.type === typeId);
        return {
          typeId,
          cost,
          registered: true,
          teslaTowers: teslas.length,
          chainsDrawn: chains,
          selected
        };
      },
      selfTest() {
        return new Promise((resolve) => {
          const towers = towerSystem.towers || [];
          let tesla = towers.find((t2) => t2 && t2.type === typeId);
          if (!tesla) {
            const pads = buildPads();
            const used = new Set(towers.map((t2) => `${t2.gx},${t2.gy}`));
            const pad = pads.find((p) => !used.has(`${p.gx},${p.gy}`));
            if (!pad) {
              resolve({ ok: false, detail: "no free build pad for the tesla tower" });
              return;
            }
            const spendGold = host2.cap("spendGold");
            if (!spendGold(cost)) {
              resolve({ ok: false, detail: `not enough gold (need ${cost}, have ${getGold()})` });
              return;
            }
            const placed = towerSystem.placeTower(typeId, pad.gx, pad.gy, pad.x, pad.y);
            if (!placed || !placed.sprite || !placed.sprite.active) {
              resolve({ ok: false, detail: "placeTower refused the new type" });
              return;
            }
            tesla = placed;
          }
          const t = tesla;
          if (!t.sprite || !t.sprite.active) {
            resolve({ ok: false, detail: "tesla tower is not active" });
            return;
          }
          const statsOk = Math.round(t.range) === range && Math.round(t.damage) === damage;
          if (!statsOk) {
            resolve({ ok: false, detail: `registered stats not applied: range ${t.range}/${range} damage ${t.damage}/${damage}` });
            return;
          }
          const wp0 = host2.cap("waypoints");
          const spawnEnemy = host2.cap("spawnEnemy");
          const start = wp0 && wp0[0] || { x: t.x, y: t.y };
          const prey = spawnEnemy("soldier", start.x, start.y, { health: 200, speed: 40, scale: 1.3, texture: "enemy_green" });
          if (!prey || !prey.active) {
            resolve({ ok: false, detail: "could not spawn a test enemy" });
            return;
          }
          const hpBefore = Number(prey.getData("hp")) || 0;
          const shotBefore = t.lastShot || 0;
          try {
            prey.setPosition(t.x + 40, t.y);
          } catch {
          }
          scene.time.delayedCall(60, () => {
            try {
              prey.setPosition(t.x + 40, t.y);
            } catch {
            }
          });
          const deadline = Date.now() + 12e3;
          const poll = () => {
            if (Date.now() > deadline) {
              resolve({ ok: false, detail: `tesla never fired (lastShot ${shotBefore}->${t.lastShot})` });
              return;
            }
            const fired = (t.lastShot || 0) !== shotBefore;
            const hpNow = Number(prey.getData("hp"));
            const dealt = hpNow < hpBefore;
            if (fired && dealt) {
              try {
                const ws = host2.cap("waveSystem");
                if (ws && ws.killEnemy) ws.killEnemy(prey);
              } catch {
              }
              try {
                if (prey.active) prey.destroy();
              } catch {
              }
              resolve({ ok: true, detail: `tesla placed, fired, damaged the test enemy ${hpBefore}->${hpNow}; chains=${chains}` });
              return;
            }
            if (fired || dealt) {
              scene.time.delayedCall(120, poll);
              return;
            }
            scene.time.delayedCall(120, poll);
          };
          scene.time.delayedCall(150, poll);
        });
      }
    };
    return instance;
  }
};

// ../../../../../tmp/tmplxgzdtdt/integration_pass/integration_pass/addons/tower_upgrades/index.ts
import Phaser14 from "phaser";

// ../../../../../tmp/tmplxgzdtdt/integration_pass/integration_pass/addons/tower_upgrades/pips.ts
function drawPips(scene, tower, level, maxLevel, container) {
  const existing = container.getData(`pips_${tower.gx}_${tower.gy}`);
  if (existing) {
    try {
      existing.destroy();
    } catch {
    }
  }
  const g2 = scene.add.graphics().setDepth(7);
  const n = Math.min(maxLevel, Math.max(0, level));
  const r = 4;
  const gap = 11;
  const startX = tower.x - (n - 1) * gap / 2;
  const y = tower.y + 26;
  for (let i = 0; i < n; i++) {
    g2.fillStyle(8378623, 1);
    g2.fillCircle(startX + i * gap, y, r);
    g2.lineStyle(1, 722976, 1);
    g2.strokeCircle(startX + i * gap, y, r);
  }
  container.setData(`pips_${tower.gx}_${tower.gy}`, g2);
}
function clearPips(container, tower) {
  const key = `pips_${tower.gx}_${tower.gy}`;
  const g2 = container.getData(key);
  if (g2) {
    try {
      g2.destroy();
    } catch {
    }
    container.setData(key, null);
  }
}

// ../../../../../tmp/tmplxgzdtdt/integration_pass/integration_pass/addons/tower_upgrades/index.ts
var PANEL_BG = 1776435;
var ACCENT = "#7fd8ff";
var addon4 = {
  id: "tower_upgrades",
  needs: ["scene", "towerSystem", "getGold", "spendGold", "addGold"],
  install(host2, opts) {
    const scene = host2.scene;
    const towerSystem = host2.cap("towerSystem");
    const getGold = host2.cap("getGold");
    const spendGold = host2.cap("spendGold");
    const maxLevel = opts && typeof opts.maxLevel === "number" ? opts.maxLevel : 5;
    const dmgMul = opts && typeof opts.damagePerLevel === "number" ? opts.damagePerLevel : 1.6;
    const rngMul = opts && typeof opts.rangePerLevel === "number" ? opts.rangePerLevel : 1.1;
    const rateMul = opts && typeof opts.fireRatePerLevel === "number" ? opts.fireRatePerLevel : 0.9;
    const layer = scene.add.container(0, 0).setDepth(60);
    const overlays = [];
    let selected = null;
    let upgrades = 0;
    function sfx3(key, vol) {
      try {
        if (scene.cache.audio.exists(key)) scene.sound.play(key, { volume: vol });
      } catch {
      }
    }
    function upgradeCost(t, kind) {
      const base = Math.max(20, Math.round((t.cost || 40) * 0.6));
      const lvl = Math.max(1, t.level || 1);
      return Math.round(base * lvl * (kind === "dmg" ? 1.1 : kind === "range" ? 0.8 : 1));
    }
    function stats(t) {
      return { dmg: Math.round(t.damage || 0), rng: Math.round(t.range || 0), rate: Math.round(t.fireRate || 0) };
    }
    function closePanel() {
      for (const o of overlays) {
        try {
          o.destroy();
        } catch {
        }
      }
      overlays.length = 0;
      if (selected) {
        try {
          selected.turret.setScale(0.85);
        } catch {
        }
      }
      selected = null;
    }
    function applyUpgrade(t, kind) {
      if ((t.level || 1) >= maxLevel) return false;
      const cost = upgradeCost(t, kind);
      if (!spendGold(cost)) {
        flashNoGold();
        return false;
      }
      t.level = (t.level || 1) + 1;
      if (kind === "dmg") t.damage = Math.round((t.damage || 1) * dmgMul);
      else if (kind === "range") t.range = Math.round((t.range || 100) * rngMul);
      else t.fireRate = Math.max(90, Math.round((t.fireRate || 500) * rateMul));
      upgrades += 1;
      t.turret.setTint(16777130);
      scene.time.delayedCall(160, () => {
        if (t.turret && t.turret.active) t.turret.clearTint();
      });
      sfx3("sfx_upgrade", 0.3);
      try {
        const label = scene.add.text(t.x, t.y - 40, kind === "dmg" ? "DMG UP" : kind === "range" ? "RANGE UP" : "RATE UP", {
          fontFamily: "Arial Black, Arial, sans-serif",
          fontSize: "14px",
          color: ACCENT,
          stroke: "#0b0820",
          strokeThickness: 4
        }).setOrigin(0.5).setDepth(70);
        scene.tweens.add({ targets: label, y: t.y - 70, alpha: 0, duration: 700, onComplete: () => label.destroy() });
      } catch {
      }
      host2.emit("tower_upgraded", t, t.type, t.level);
      return true;
    }
    function flashNoGold() {
      const label = scene.add.text(selected ? selected.x : 0, selected ? selected.y - 40 : 0, "NOT ENOUGH GOLD", {
        fontFamily: "Arial, sans-serif",
        fontSize: "13px",
        color: "#ff8a8a",
        stroke: "#0b0820",
        strokeThickness: 4
      }).setOrigin(0.5).setDepth(70);
      scene.tweens.add({ targets: label, y: (selected ? selected.y - 40 : 0) - 26, alpha: 0, duration: 600, onComplete: () => label.destroy() });
      sfx3("sfx_click", 0.15);
    }
    function mkBtn(x, y, w, h, label, onClick) {
      const bg = scene.add.rectangle(x + w / 2, y + h / 2, w, h, PANEL_BG, 0.95).setStrokeStyle(2, 8378623, 0.9).setOrigin(0, 0);
      const txt = scene.add.text(x + w / 2, y + h / 2, label, {
        fontFamily: "Arial, sans-serif",
        fontSize: "11px",
        color: "#ffffff"
      }).setOrigin(0.5).setInteractive({ useHandCursor: true });
      txt.on("pointerdown", (p, lx, ly) => {
        onClick();
        p.event && p.event.stopPropagation && p.event.stopPropagation();
      });
      overlays.push(bg, txt);
      return txt;
    }
    function openPanel(t) {
      closePanel();
      if (!t || !t.sprite || !t.sprite.active) return;
      selected = t;
      try {
        t.turret.setScale(1.05);
      } catch {
      }
      const s = stats(t);
      const lvl = t.level || 1;
      const maxed = lvl >= maxLevel;
      const w = 168, h = 116;
      const px = Phaser14.Math.Clamp(t.x - w / 2, 4, scene.scale.width - w - 4);
      const py = Phaser14.Math.Clamp(t.y - h - 34, 4, scene.scale.height - h - 40);
      const bg = scene.add.rectangle(px + w / 2, py + h / 2, w, h, 722976, 0.82).setStrokeStyle(2, 8378623, 0.9);
      overlays.push(bg);
      const title = scene.add.text(px + w / 2, py + 12, `${(t.type || "tower").toUpperCase()} LV${lvl}/${maxLevel}`, {
        fontFamily: "Arial Black, Arial, sans-serif",
        fontSize: "12px",
        color: ACCENT
      }).setOrigin(0.5);
      overlays.push(title);
      const info = scene.add.text(px + w / 2, py + 30, `DMG ${s.dmg}  RNG ${s.rng}  RT ${s.rate}`, {
        fontFamily: "Arial, sans-serif",
        fontSize: "10px",
        color: "#dddddd"
      }).setOrigin(0.5);
      overlays.push(info);
      const by = py + 44, bw = (w - 16) / 3;
      if (maxed) {
        const t2 = scene.add.text(px + w / 2, by + 22, "MAX LEVEL", {
          fontFamily: "Arial Black, Arial, sans-serif",
          fontSize: "14px",
          color: "#ffe47a"
        }).setOrigin(0.5);
        overlays.push(t2);
      } else {
        mkBtn(px + 6, by, bw, 34, `DMG
${upgradeCost(t, "dmg")}G`, () => {
          if (applyUpgrade(t, "dmg")) openPanel(t);
        });
        mkBtn(px + 8 + bw, by, bw, 34, `RNG
${upgradeCost(t, "range")}G`, () => {
          if (applyUpgrade(t, "range")) openPanel(t);
        });
        mkBtn(px + 10 + bw * 2, by, bw, 34, `RATE
${upgradeCost(t, "rate")}G`, () => {
          if (applyUpgrade(t, "rate")) openPanel(t);
        });
      }
      sfx3("sfx_click", 0.2);
    }
    function towerAt(px, py) {
      const towers = towerSystem.towers || [];
      for (const t of towers) {
        if (!t || !t.sprite || !t.sprite.active) continue;
        if (Phaser14.Math.Distance.Between(px, py, t.x, t.y) < 26) return t;
      }
      return null;
    }
    const onPointerDown = (pointer) => {
      if (!pointer) return;
      const t = towerAt(pointer.x, pointer.y);
      if (t) {
        openPanel(t);
        return;
      }
      if (selected) closePanel();
    };
    scene.input.on("pointerdown", onPointerDown);
    const onPlaced = (tower) => {
      if (tower) {
        tower.level = tower.level || 1;
        drawPips(scene, tower, tower.level, maxLevel, layer);
      }
    };
    const onUpgraded = (tower) => {
      if (tower) drawPips(scene, tower, tower.level || 1, maxLevel, layer);
    };
    const onSold = (tower) => {
      if (tower) clearPips(layer, tower);
      if (tower && tower === selected) closePanel();
    };
    host2.on("tower_placed", onPlaced);
    host2.on("tower_upgraded", onUpgraded);
    host2.on("tower_sold", onSold);
    for (const t of towerSystem.towers || []) onPlaced(t);
    const instance = {
      update() {
        const towers = towerSystem.towers || [];
        for (const t of towers) {
          if (!t || !t.sprite || !t.sprite.active) {
            clearPips(layer, t);
            continue;
          }
          const g2 = layer.getData(`pips_${t.gx}_${t.gy}`);
          if (g2 && g2.active) g2.setPosition(0, 0);
        }
      },
      destroy() {
        scene.input.off("pointerdown", onPointerDown);
        host2.off("tower_placed", onPlaced);
        host2.off("tower_upgraded", onUpgraded);
        host2.off("tower_sold", onSold);
        closePanel();
        try {
          layer.destroy(true);
        } catch {
        }
      },
      report() {
        const towers = towerSystem.towers || [];
        return {
          towers: towers.length,
          upgradesApplied: upgrades,
          maxLevel,
          selectedType: selected ? selected.type : null,
          selectedLevel: selected ? selected.level : 0
        };
      },
      selfTest() {
        return new Promise((resolve) => {
          const towers = towerSystem.towers || [];
          if (!towers.length) {
            const pads = typeof (host2.cap("buildPads") || (() => [])) === "function" ? host2.has("buildPads") ? host2.cap("buildPads")() : [] : [];
            if (!pads.length) {
              resolve({ ok: false, detail: "no towers placed and no build pads available" });
              return;
            }
            const pad = pads[0];
            const placed = towerSystem.placeTower("gun", pad.gx, pad.gy, pad.x, pad.y);
            if (!placed) {
              resolve({ ok: false, detail: "could not place a test tower" });
              return;
            }
            onPlaced(placed);
            towers.push(placed);
          }
          const t = towers[0];
          if (!t || !t.sprite || !t.sprite.active) {
            resolve({ ok: false, detail: "test tower is not active" });
            return;
          }
          const before = { level: t.level || 1, damage: t.damage, range: t.range, fireRate: t.fireRate };
          const addGold = host2.has("addGold") ? host2.cap("addGold") : null;
          if (addGold) addGold(2e3);
          const goldBefore = getGold();
          const cost = upgradeCost(t, "dmg") + upgradeCost(t, "range") + upgradeCost(t, "rate");
          const paid = spendGold(cost);
          if (!paid) {
            resolve({ ok: false, detail: `could not afford upgrades (need ${cost}, have ${getGold()})` });
            return;
          }
          const okD = applyUpgrade(t, "dmg");
          const okR = applyUpgrade(t, "range");
          const okF = applyUpgrade(t, "rate");
          if (!okD || !okR || !okF) {
            resolve({ ok: false, detail: "an upgrade was refused" });
            return;
          }
          const lvlOk = (t.level || 0) === before.level + 3;
          const dmgOk = t.damage > before.damage;
          const rngOk = t.range > before.range;
          const rateOk = t.fireRate < before.fireRate;
          const pips = layer.getData(`pips_${t.gx}_${t.gy}`);
          const pipOk = !!pips && pips.active;
          const goldSpent = getGold() <= goldBefore;
          if (lvlOk && dmgOk && rngOk && rateOk && pipOk && goldSpent) {
            resolve({
              ok: true,
              detail: `upgraded ${t.type} lv${before.level}->${t.level}; dmg ${before.damage}->${t.damage}, range ${before.range}->${t.range}, rate ${before.fireRate}->${t.fireRate}; pips=${pipOk ? "drawn" : "missing"}`
            });
          } else {
            resolve({
              ok: false,
              detail: `level ${lvlOk} dmg ${dmgOk} range ${rngOk} rate ${rateOk} pips ${pipOk} gold ${goldSpent}`
            });
          }
        });
      }
    };
    return instance;
  }
};

// ../../../../../tmp/tmplxgzdtdt/integration_pass/integration_pass/addons/index.ts
var ADDONS = [
  [addon, { "bossWave": 10, "bossHealth": 60, "bossSpeed": 26, "shieldHealth": 20, "minionCount": 5 }],
  [addon2, { "extraWaves": 10, "fastHealth": 3, "fastSpeed": 150, "tankHealth": 8, "tankSpeed": 50 }],
  [addon3, { "typeId": "tesla", "name": "TESLA", "cost": 80, "range": 215, "fireRate": 750, "damage": 6, "chainTargets": 4, "slowFactor": 0.5 }],
  [addon4, { "maxLevel": 6, "pips": true, "damagePerLevel": 1.7, "rangePerLevel": 1.12, "fireRatePerLevel": 0.88 }]
];

// ../../../../../tmp/tmplxgzdtdt/integration_pass/integration_pass/scenes/GameScene.ts
var OVERLAYS = ["hud_scene"];
var CLOCK_SYSTEMS = [];
var GameScene = class extends Phaser15.Scene {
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
      if (!s || s.sys.settings.status >= Phaser15.Scenes.RUNNING) return res();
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

// ../../../../../tmp/tmplxgzdtdt/integration_pass/integration_pass/main.ts
var config = {
  type: Phaser16.AUTO,
  width: 960,
  height: 540,
  backgroundColor: "#1d2b53",
  pixelArt: true,
  physics: { default: "arcade", arcade: { gravity: { x: 0, y: 0 }, debug: false } },
  scale: { mode: Phaser16.Scale.FIT, autoCenter: Phaser16.Scale.CENTER_BOTH },
  scene: [class _ProsperStep0 extends PreloaderScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }, class _ProsperStep1 extends MainMenuScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }, class _ProsperStep2 extends GameOverScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }, class _ProsperStep3 extends VictoryScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }, class _ProsperStep4 extends GameScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }, class _ProsperStep5 extends HudScene2 { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }]
};
var game = window.game = new Phaser16.Game(config);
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
