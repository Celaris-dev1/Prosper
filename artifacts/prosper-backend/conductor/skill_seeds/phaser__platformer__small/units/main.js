var __defProp = Object.defineProperty;
var __defNormalProp = (obj, key, value) => key in obj ? __defProp(obj, key, { enumerable: true, configurable: true, writable: true, value }) : obj[key] = value;
var __publicField = (obj, key, value) => __defNormalProp(obj, typeof key !== "symbol" ? key + "" : key, value);

// conductor/skill_seeds/phaser__platformer__small/units/integration_pass/main.ts
import Phaser8 from "phaser";

// conductor/skill_seeds/phaser__platformer__small/units/core_config/systems/core/config.ts
var GAME_WIDTH = 960;
var GAME_HEIGHT = 576;
var TILE = 64;
var SCENE_KEYS = {
  PRELOADER: "preloader",
  MAIN_MENU: "main_menu",
  GAME: "game",
  GAME_OVER: "game_over",
  OPTIONS_AUDIO: "options_audio"
};
var PHYSICS = {
  GRAVITY: 1500
};
var PLAYER = {
  SCALE: 0.55,
  RUN_SPEED: 280,
  ACCEL: 2200,
  DRAG: 2600,
  JUMP_VELOCITY: -700,
  JUMP_CUT: 0.45,
  // velocity kept when jump is released early
  COYOTE_MS: 90,
  // grace period to jump after leaving a ledge
  JUMP_BUFFER_MS: 120,
  // jump pressed slightly before landing still counts
  STOMP_BOUNCE: -480,
  HURT_KNOCKBACK_X: 260,
  HURT_KNOCKBACK_Y: -380,
  INVULNERABLE_MS: 1500,
  START_LIVES: 3
};
var ENEMY = {
  SCALE: 0.8,
  SPEED: 80
};
var SCORE = {
  COIN: 10,
  STOMP: 50,
  LIFE_BONUS: 250,
  GOAL_BONUS: 500
};
var REGISTRY = {
  LAST_RESULT: "lastResult"
};
var STORAGE = {
  BEST_SCORE: "coin-runner.best",
  MUTED: "coin-runner.muted"
};
var DEPTH = {
  BACKGROUND: -10,
  LEVEL: 0,
  PICKUPS: 5,
  ENEMIES: 8,
  PLAYER: 10,
  HUD: 100
};
function applyKnobs(c) {
  const n = (v, lo, hi, d) => typeof v === "number" && isFinite(v) ? Math.min(hi, Math.max(lo, v)) : d;
  PLAYER.START_LIVES = Math.round(n(c.lives, 1, 9, PLAYER.START_LIVES));
  PLAYER.INVULNERABLE_MS = Math.round(n(c.hurtGraceMs, 500, 3e3, PLAYER.INVULNERABLE_MS));
  SCORE.COIN = Math.round(n(c.coinPoints, 1, 50, SCORE.COIN));
  SCORE.STOMP = Math.round(n(c.stompPoints, 10, 200, SCORE.STOMP));
}

// conductor/skill_seeds/phaser__platformer__small/units/asset_system/systems/assets/preloader_scene.ts
import Phaser from "phaser";

// conductor/skill_seeds/phaser__platformer__small/units/asset_system/systems/assets/asset_keys.ts
var ASSET_ROOT = "asset_manifest/assets/downloaded";
var img = (key, file) => ({ key, path: `${ASSET_ROOT}/${key}/${file}` });
var IMAGE_ASSETS = [
  img("player_idle", "character_beige_idle.png"),
  img("player_walk_a", "character_beige_walk_a.png"),
  img("player_walk_b", "character_beige_walk_b.png"),
  img("player_jump", "character_beige_jump.png"),
  img("player_hit", "character_beige_hit.png"),
  img("enemy_walk_a", "slime_normal_walk_a.png"),
  img("enemy_walk_b", "slime_normal_walk_b.png"),
  img("enemy_flat", "slime_normal_flat.png"),
  img("coin", "coin_gold.png"),
  img("coin_side", "coin_gold_side.png"),
  img("spikes", "spikes.png"),
  img("ground_top", "terrain_grass_block_top.png"),
  img("ground_fill", "terrain_grass_block_center.png"),
  img("platform_left", "terrain_grass_horizontal_left.png"),
  img("platform_mid", "terrain_grass_horizontal_middle.png"),
  img("platform_right", "terrain_grass_horizontal_right.png"),
  img("background", "background_color_hills.png"),
  img("background_sky", "background_solid_sky.png"),
  img("hud_heart", "hud_heart.png"),
  img("hud_heart_empty", "hud_heart_empty.png"),
  img("flag_a", "flag_green_a.png"),
  img("flag_b", "flag_green_b.png")
];
var AUDIO_ASSETS = [
  { key: "sfx_jump", path: `${ASSET_ROOT}/sfx_jump/sfx_jump.ogg` },
  { key: "sfx_coin", path: `${ASSET_ROOT}/sfx_coin/sfx_coin.ogg` },
  { key: "sfx_hurt", path: `${ASSET_ROOT}/sfx_hurt/sfx_hurt.ogg` },
  { key: "sfx_bump", path: `${ASSET_ROOT}/sfx_bump/sfx_bump.ogg` },
  { key: "sfx_select", path: `${ASSET_ROOT}/sfx_select/sfx_select.ogg` }
];
var ANIMS = {
  PLAYER_WALK: "player-walk",
  ENEMY_WALK: "enemy-walk",
  COIN_SPIN: "coin-spin",
  FLAG_WAVE: "flag-wave"
};

// conductor/skill_seeds/phaser__platformer__small/units/asset_system/systems/assets/animations.ts
function registerAnimations(scene) {
  const a = scene.anims;
  if (!a.exists(ANIMS.PLAYER_WALK)) {
    a.create({
      key: ANIMS.PLAYER_WALK,
      frames: [{ key: "player_walk_a" }, { key: "player_walk_b" }],
      frameRate: 8,
      repeat: -1
    });
  }
  if (!a.exists(ANIMS.ENEMY_WALK)) {
    a.create({
      key: ANIMS.ENEMY_WALK,
      frames: [{ key: "enemy_walk_a" }, { key: "enemy_walk_b" }],
      frameRate: 4,
      repeat: -1
    });
  }
  if (!a.exists(ANIMS.COIN_SPIN)) {
    a.create({
      key: ANIMS.COIN_SPIN,
      frames: [{ key: "coin" }, { key: "coin_side" }],
      frameRate: 4,
      repeat: -1
    });
  }
  if (!a.exists(ANIMS.FLAG_WAVE)) {
    a.create({
      key: ANIMS.FLAG_WAVE,
      frames: [{ key: "flag_a" }, { key: "flag_b" }],
      frameRate: 3,
      repeat: -1
    });
  }
}

// conductor/skill_seeds/phaser__platformer__small/units/asset_system/systems/assets/audio.ts
function readStorage(key) {
  try {
    return window.localStorage.getItem(key);
  } catch {
    return null;
  }
}
function writeStorage(key, value) {
  try {
    window.localStorage.setItem(key, value);
  } catch {
  }
}
function isMuted() {
  return readStorage(STORAGE.MUTED) === "1";
}
function setMuted(scene, muted) {
  writeStorage(STORAGE.MUTED, muted ? "1" : "0");
  scene.sound.mute = muted;
}
function applyMute(scene) {
  scene.sound.mute = isMuted();
}
function playSfx(scene, key, volume = 0.6) {
  if (!scene.cache.audio.exists(key)) return;
  scene.sound.play(key, { volume });
}
function readBestScore() {
  return Number(readStorage(STORAGE.BEST_SCORE) || 0) || 0;
}
function writeBestScore(score) {
  writeStorage(STORAGE.BEST_SCORE, String(score));
}

// conductor/skill_seeds/phaser__platformer__small/units/player_controller/systems/player/hero.ts
var HERO_CHOICES = ["kenney", "penguin", "astronaut", "robot", "fox", "knight", "cat"];
var FRAME = 128;
var BODY = { x: 32, y: 30, w: 64, h: 96 };
var OUTLINE_PX = 2;
var INK = 1710638;
var TEXTURES = [
  ["player_idle", "idle"],
  ["player_walk_a", "walkA"],
  ["player_walk_b", "walkB"],
  ["player_jump", "jump"],
  ["player_hit", "hit"]
];
function applyHero(scene, hero) {
  if (!HERO_CHOICES.includes(hero) || hero === "kenney") return;
  for (const [key, pose] of TEXTURES) {
    const raw = `${key}__raw`;
    if (scene.textures.exists(raw)) scene.textures.remove(raw);
    const g = scene.make.graphics({}, false);
    drawHero(g, hero, BODY.x, BODY.y, BODY.w, BODY.h, pose);
    g.generateTexture(raw, FRAME, FRAME);
    g.destroy();
    const src = scene.textures.get(raw).getSourceImage();
    const copy = document.createElement("canvas");
    copy.width = FRAME;
    copy.height = FRAME;
    copy.getContext("2d").drawImage(src, 0, 0);
    scene.textures.remove(raw);
    if (scene.textures.exists(key)) scene.textures.remove(key);
    addOutlineAndShadow(scene, copy, key, pose);
  }
}
function drawHero(g, hero, x, y, w, h, pose = "idle") {
  const w0 = window;
  w0.__prosperKeepColours = true;
  try {
    drawBody(g, hero, x, y, w, h, pose);
  } finally {
    w0.__prosperKeepColours = false;
  }
}
function drawBody(g, hero, x0, y0, w, h, pose) {
  const jump = pose === "jump" ? -3 : 0;
  const x = x0 + (pose === "hit" ? -4 : 0), y = y0 + jump;
  const feetA = pose === "walkA" ? [-2, -6] : pose === "jump" ? [-1, -7] : pose === "hit" ? [-2, 0] : [0, 0];
  const feetB = pose === "walkB" ? [-2, -6] : pose === "jump" ? [1, -7] : pose === "hit" ? [2, 0] : [0, 0];
  const r = Math.min(w, h) * 0.35;
  const eye = (ex, ey, s = 3.2) => {
    if (pose === "hit") {
      g.lineStyle(2, INK, 1).lineBetween(ex - s, ey, ex + s, ey);
      return;
    }
    g.fillStyle(INK, 1).fillCircle(ex, ey, s);
    g.fillStyle(16777215, 1).fillCircle(ex + 1, ey - 1, s * 0.38);
  };
  const feet = (c) => {
    g.fillStyle(c, 1).fillRoundedRect(x + 2 + feetA[0], y + h - 12 + feetA[1], 12, 12, 5).fillRoundedRect(x + w - 12 + feetB[0], y + h - 12 + feetB[1], 12, 12, 5);
  };
  switch (hero) {
    case "penguin":
      feet(16752412);
      g.fillStyle(2040883, 1).fillRoundedRect(x, y, w, h - 8, r);
      g.fillStyle(16054011, 1).fillRoundedRect(x + w * 0.38, y + h * 0.3, w * 0.58, h * 0.58, r * 0.8);
      g.fillStyle(16054011, 1).fillCircle(x + w * 0.72, y + h * 0.2, w * 0.2);
      eye(x + w * 0.76, y + h * 0.19, 2.8);
      g.fillStyle(16752412, 1).fillTriangle(x + w - 2, y + h * 0.23, x + w + 8, y + h * 0.27, x + w - 2, y + h * 0.31);
      g.fillStyle(1382950, 1).fillRoundedRect(x - 3, y + h * 0.36, 8, h * 0.34, 4);
      break;
    case "astronaut":
      feet(9082024);
      g.fillStyle(12174035, 1).fillRoundedRect(x - 4, y + h * 0.28, 10, h * 0.4, 4);
      g.fillStyle(15922424, 1).fillRoundedRect(x + 2, y + h * 0.3, w - 4, h * 0.6, 8);
      g.fillStyle(15922424, 1).fillCircle(x + w / 2, y + h * 0.2, w * 0.48);
      g.fillStyle(2832999, 1).fillRoundedRect(x + w * 0.4, y + h * 0.1, w * 0.56, h * 0.18, 7);
      g.fillStyle(16777215, 0.7).fillRoundedRect(x + w * 0.5, y + h * 0.12, w * 0.18, 4, 2);
      g.fillStyle(16739146, 1).fillRect(x + w * 0.3, y + h * 0.5, w * 0.4, 5);
      break;
    case "robot":
      feet(4870758);
      g.fillStyle(10134712, 1).fillRoundedRect(x + 2, y + h * 0.34, w - 4, h * 0.54, 5);
      g.fillStyle(12963290, 1).fillRoundedRect(x + 3, y + 4, w - 6, h * 0.3, 5);
      g.lineStyle(2, 4870758, 1).lineBetween(x + w / 2, y + 4, x + w / 2, y - 4);
      g.fillStyle(16731501, 1).fillCircle(x + w / 2, y - 5, 3);
      g.fillStyle(INK, 1).fillRoundedRect(x + w * 0.45, y + h * 0.1, w * 0.48, h * 0.12, 3);
      g.fillStyle(8189951, 1).fillCircle(x + w * 0.62, y + h * 0.16, 2.5).fillCircle(x + w * 0.84, y + h * 0.16, 2.5);
      g.fillStyle(16762967, 1).fillCircle(x + w / 2, y + h * 0.58, 4);
      break;
    case "fox":
      feet(3810328);
      g.fillStyle(15234090, 1).fillTriangle(x - 10, y + h * 0.5, x + 4, y + h * 0.4, x + 4, y + h * 0.75);
      g.fillStyle(16774118, 1).fillTriangle(x - 10, y + h * 0.5, x - 4, y + h * 0.48, x - 4, y + h * 0.58);
      g.fillStyle(15234090, 1).fillRoundedRect(x, y + h * 0.15, w, h * 0.73, r);
      g.fillTriangle(x + w * 0.35, y + h * 0.2, x + w * 0.45, y - 2, x + w * 0.6, y + h * 0.18);
      g.fillTriangle(x + w * 0.65, y + h * 0.2, x + w * 0.8, y - 2, x + w * 0.92, y + h * 0.2);
      g.fillStyle(16774118, 1).fillRoundedRect(x + w * 0.5, y + h * 0.3, w * 0.5, h * 0.4, 8);
      eye(x + w * 0.72, y + h * 0.3, 2.8);
      g.fillStyle(INK, 1).fillCircle(x + w, y + h * 0.4, 2.5);
      break;
    case "knight":
      feet(3949136);
      g.fillStyle(11737908, 1).fillRoundedRect(x - 3, y + h * 0.3, 8, h * 0.5, 3);
      g.fillStyle(11121604, 1).fillRoundedRect(x + 2, y + h * 0.32, w - 4, h * 0.56, 6);
      g.fillStyle(13620962, 1).fillRoundedRect(x + 2, y + 2, w - 4, h * 0.32, 9);
      g.fillStyle(INK, 1).fillRect(x + w * 0.5, y + h * 0.15, w * 0.46, 4);
      g.fillStyle(14241628, 1).fillTriangle(x + w * 0.3, y + 3, x + w * 0.5, y - 9, x + w * 0.6, y + 3);
      g.fillStyle(16765286, 1).fillRect(x + w * 0.2, y + h * 0.55, w * 0.6, 4);
      g.fillStyle(15265269, 1).fillRect(x + w + 4, y + h * 0.08, 3.5, h * 0.52);
      g.fillStyle(16765286, 1).fillRect(x + w, y + h * 0.6, 12, 3.5);
      g.fillStyle(7031339, 1).fillRect(x + w + 5, y + h * 0.64, 3.5, h * 0.14);
      break;
    case "cat":
      feet(2960698);
      g.lineStyle(5, 6052976, 1).beginPath();
      g.moveTo(x + 3, y + h * 0.7);
      g.lineTo(x - 6, y + h * 0.45);
      g.lineTo(x - 3, y + h * 0.3);
      g.strokePath();
      g.fillStyle(6052976, 1).fillRoundedRect(x, y + h * 0.15, w, h * 0.73, r);
      g.fillTriangle(x + w * 0.3, y + h * 0.2, x + w * 0.38, y, x + w * 0.55, y + h * 0.17);
      g.fillTriangle(x + w * 0.7, y + h * 0.17, x + w * 0.88, y, x + w * 0.96, y + h * 0.22);
      g.fillStyle(15262959, 1).fillRoundedRect(x + w * 0.5, y + h * 0.4, w * 0.44, h * 0.38, 8);
      g.fillStyle(11992939, 1).fillCircle(x + w * 0.66, y + h * 0.3, 3).fillCircle(x + w * 0.88, y + h * 0.3, 3);
      g.fillStyle(INK, 1).fillRect(x + w * 0.65, y + h * 0.27, 1.5, 6).fillRect(x + w * 0.87, y + h * 0.27, 1.5, 6);
      break;
    default:
      break;
  }
}
function addOutlineAndShadow(scene, src, key, pose) {
  const sil = document.createElement("canvas");
  sil.width = FRAME;
  sil.height = FRAME;
  const sc = sil.getContext("2d");
  sc.drawImage(src, 0, 0);
  sc.globalCompositeOperation = "source-in";
  sc.fillStyle = "#1a1a2e";
  sc.fillRect(0, 0, FRAME, FRAME);
  const tex = scene.textures.createCanvas(key, FRAME, FRAME);
  if (!tex) return;
  const ctx = tex.getContext();
  ctx.fillStyle = pose === "jump" ? "rgba(20,20,40,0.12)" : "rgba(20,20,40,0.3)";
  ctx.beginPath();
  ctx.ellipse(FRAME / 2, BODY.y + BODY.h - 1, 24, 4, 0, 0, Math.PI * 2);
  ctx.fill();
  for (let i = 0; i < 16; i++) {
    const a = i / 16 * Math.PI * 2;
    ctx.drawImage(sil, Math.round(Math.cos(a) * OUTLINE_PX), Math.round(Math.sin(a) * OUTLINE_PX));
  }
  ctx.drawImage(src, 0, 0);
  tex.refresh();
}

// conductor/skill_seeds/phaser__platformer__small/units/asset_system/systems/assets/preloader_scene.ts
var PreloaderScene = class extends Phaser.Scene {
  constructor() {
    super(SCENE_KEYS.PRELOADER);
  }
  preload() {
    this.load.json("config", "asset_manifest/config.json");
    const barW = 420;
    const x = (GAME_WIDTH - barW) / 2;
    const y = GAME_HEIGHT / 2;
    this.add.text(GAME_WIDTH / 2, y - 48, "Loading\u2026", {
      fontFamily: "Arial, sans-serif",
      fontSize: "28px",
      color: "#ffffff"
    }).setOrigin(0.5);
    const frame = this.add.graphics();
    frame.lineStyle(3, 16777215, 1).strokeRect(x - 4, y - 4, barW + 8, 28);
    const bar = this.add.graphics();
    this.load.on("progress", (p) => {
      bar.clear().fillStyle(16765503, 1).fillRect(x, y, barW * p, 20);
    });
    this.load.on("loaderror", (file) => {
      console.error(`asset failed to load: ${file.key} (${file.src})`);
    });
    for (const a of IMAGE_ASSETS) this.load.image(a.key, a.path);
    for (const a of AUDIO_ASSETS) this.load.audio(a.key, a.path);
  }
  create() {
    applyKnobs(this.cache.json.get("config") || {});
    applyHero(this, String((this.cache.json.get("config") || {}).hero || "kenney"));
    keyOutWhite(this, "background", "background_hills");
    registerAnimations(this);
    applyMute(this);
    this.scene.start(SCENE_KEYS.MAIN_MENU);
  }
};
function keyOutWhite(scene, srcKey, outKey) {
  if (scene.textures.exists(outKey) || !scene.textures.exists(srcKey)) return;
  const img2 = scene.textures.get(srcKey).getSourceImage();
  const tex = scene.textures.createCanvas(outKey, img2.width, img2.height);
  if (!tex) return;
  const ctx = tex.getContext();
  ctx.drawImage(img2, 0, 0);
  const data = ctx.getImageData(0, 0, img2.width, img2.height);
  const px = data.data;
  for (let i = 0; i < px.length; i += 4) {
    if (px[i] > 245 && px[i + 1] > 245 && px[i + 2] > 245) px[i + 3] = 0;
  }
  ctx.putImageData(data, 0, 0);
  tex.refresh();
}

// conductor/skill_seeds/phaser__platformer__small/units/integration_pass/scenes/main_menu_scene.ts
import Phaser2 from "phaser";

// conductor/skill_seeds/phaser__platformer__small/units/level_system/systems/level/parallax.ts
var SCALE = GAME_HEIGHT / 256;
function addBackdrop(scene) {
  const sky = scene.add.tileSprite(0, 0, GAME_WIDTH, GAME_HEIGHT, "background_sky").setOrigin(0).setScrollFactor(0).setDepth(DEPTH.BACKGROUND - 1);
  const hillsKey = scene.textures.exists("background_hills") ? "background_hills" : "background";
  const hills = scene.add.tileSprite(0, 0, GAME_WIDTH, GAME_HEIGHT, hillsKey).setOrigin(0).setScrollFactor(0).setDepth(DEPTH.BACKGROUND);
  sky.setTileScale(SCALE);
  hills.setTileScale(SCALE);
  return { sky, hills };
}
var Parallax = class {
  constructor(scene) {
    this.scene = scene;
    __publicField(this, "hills");
    this.hills = addBackdrop(scene).hills;
  }
  update() {
    this.hills.tilePositionX = this.scene.cameras.main.scrollX * 0.3 / SCALE;
  }
};

// conductor/skill_seeds/phaser__platformer__small/units/integration_pass/scenes/main_menu_scene.ts
var TITLE = {
  fontFamily: "Arial Black, Arial, sans-serif",
  fontSize: "72px",
  color: "#ffd23f",
  stroke: "#2b2b44",
  strokeThickness: 10
};
var BODY2 = {
  fontFamily: "Arial, sans-serif",
  fontSize: "24px",
  color: "#ffffff",
  stroke: "#2b2b44",
  strokeThickness: 5,
  align: "center"
};
var MainMenuScene = class extends Phaser2.Scene {
  constructor() {
    super(SCENE_KEYS.MAIN_MENU);
    __publicField(this, "bg");
    __publicField(this, "starting", false);
  }
  create() {
    this.starting = false;
    this.bg = addBackdrop(this).hills;
    for (let x = 32; x < GAME_WIDTH; x += 64) this.add.image(x, GAME_HEIGHT - 32, "ground_top");
    this.add.text(GAME_WIDTH / 2, 130, (this.cache.json.get("config") || {}).title || "COIN RUNNER", TITLE).setOrigin(0.5);
    const hero = this.add.sprite(GAME_WIDTH / 2 - 90, GAME_HEIGHT - 110, "player_idle").setScale(0.6);
    hero.play("player-walk");
    this.tweens.add({
      targets: hero,
      x: GAME_WIDTH / 2 + 90,
      duration: 2200,
      yoyo: true,
      repeat: -1,
      ease: "Sine.inOut",
      onYoyo: () => hero.setFlipX(true),
      onRepeat: () => hero.setFlipX(false)
    });
    const coin = this.add.sprite(GAME_WIDTH / 2, 215, "coin").play("coin-spin");
    this.tweens.add({ targets: coin, y: 205, duration: 600, yoyo: true, repeat: -1, ease: "Sine.inOut" });
    const prompt = this.add.text(GAME_WIDTH / 2, 300, "Press SPACE / ENTER or tap to start", BODY2).setOrigin(0.5);
    this.tweens.add({ targets: prompt, alpha: 0.35, duration: 700, yoyo: true, repeat: -1 });
    this.add.text(
      GAME_WIDTH / 2,
      360,
      "\u2190/\u2192 or A/D run   \u2191/W/SPACE jump   stomp slimes, avoid spikes\nP pause   O sound options",
      { ...BODY2, fontSize: "18px" }
    ).setOrigin(0.5);
    const best = readBestScore();
    if (best > 0) this.add.text(GAME_WIDTH / 2, 420, `Best score: ${best}`, { ...BODY2, fontSize: "20px", color: "#ffd23f" }).setOrigin(0.5);
    const kb = this.input.keyboard;
    kb.once("keydown-SPACE", () => this.startGame());
    kb.once("keydown-ENTER", () => this.startGame());
    kb.once("keydown-O", () => this.scene.start(SCENE_KEYS.OPTIONS_AUDIO));
    this.input.once("pointerdown", () => this.startGame());
  }
  update(_t, dt) {
    this.bg.tilePositionX += dt * 0.02;
  }
  startGame() {
    if (this.starting) return;
    this.starting = true;
    playSfx(this, "sfx_select");
    this.cameras.main.fadeOut(250, 0, 0, 0);
    this.cameras.main.once("camerafadeoutcomplete", () => this.scene.start(SCENE_KEYS.GAME));
  }
};

// conductor/skill_seeds/phaser__platformer__small/units/integration_pass/scenes/options_audio_scene.ts
import Phaser3 from "phaser";
var STYLE = {
  fontFamily: "Arial Black, Arial, sans-serif",
  fontSize: "36px",
  color: "#ffffff",
  stroke: "#2b2b44",
  strokeThickness: 7,
  align: "center"
};
var OptionsAudioScene = class extends Phaser3.Scene {
  constructor() {
    super(SCENE_KEYS.OPTIONS_AUDIO);
    __publicField(this, "label");
  }
  create() {
    addBackdrop(this);
    this.add.text(GAME_WIDTH / 2, 140, "SOUND", { ...STYLE, fontSize: "56px", color: "#ffd23f" }).setOrigin(0.5);
    this.label = this.add.text(GAME_WIDTH / 2, 270, "", STYLE).setOrigin(0.5).setInteractive({ useHandCursor: true });
    this.add.text(GAME_WIDTH / 2, 380, "M or click to toggle   ESC / ENTER to go back", { ...STYLE, fontSize: "20px" }).setOrigin(0.5);
    this.refresh();
    this.label.on("pointerdown", () => this.toggle());
    const kb = this.input.keyboard;
    kb.on("keydown-M", () => this.toggle());
    kb.once("keydown-ESC", () => this.scene.start(SCENE_KEYS.MAIN_MENU));
    kb.once("keydown-ENTER", () => this.scene.start(SCENE_KEYS.MAIN_MENU));
  }
  toggle() {
    setMuted(this, !isMuted());
    this.refresh();
    playSfx(this, "sfx_select");
  }
  refresh() {
    this.label.setText(isMuted() ? "Sound: OFF" : "Sound: ON");
  }
};

// conductor/skill_seeds/phaser__platformer__small/units/integration_pass/scenes/game_scene.ts
import Phaser6 from "phaser";

// conductor/skill_seeds/phaser__platformer__small/units/level_system/systems/level/level_data.ts
var LEVEL_1 = {
  name: "Grassy Hills",
  widthTiles: 96,
  heightTiles: 9,
  groundRow: 7,
  ground: [
    { from: 0, to: 14 },
    { from: 17, to: 30 },
    { from: 33, to: 47 },
    { from: 50, to: 62 },
    { from: 65, to: 80 },
    { from: 83, to: 96 }
  ],
  platforms: [
    { row: 5, col: 3, len: 3 },
    { row: 5, col: 20, len: 3 },
    { row: 3, col: 24, len: 2 },
    { row: 5, col: 36, len: 3 },
    { row: 3, col: 40, len: 3 },
    { row: 5, col: 54, len: 3 },
    { row: 5, col: 69, len: 3 },
    { row: 5, col: 86, len: 2 }
  ],
  spikes: [10, 42, 55, 75, 76, 92],
  coins: [
    { col: 3, row: 4 },
    { col: 4, row: 4 },
    { col: 5, row: 4 },
    { col: 7, row: 6 },
    { col: 8, row: 6 },
    { col: 15, row: 5 },
    { col: 16, row: 5 },
    { col: 21, row: 4 },
    { col: 24, row: 2 },
    { col: 25, row: 2 },
    { col: 31, row: 5 },
    { col: 32, row: 5 },
    { col: 37, row: 4 },
    { col: 40, row: 2 },
    { col: 41, row: 2 },
    { col: 42, row: 2 },
    { col: 48, row: 5 },
    { col: 49, row: 5 },
    { col: 54, row: 4 },
    { col: 55, row: 4 },
    { col: 56, row: 4 },
    { col: 63, row: 5 },
    { col: 64, row: 5 },
    { col: 70, row: 4 },
    { col: 73, row: 6 },
    { col: 81, row: 5 },
    { col: 82, row: 5 },
    { col: 86, row: 4 },
    { col: 87, row: 4 }
  ],
  enemies: [
    { col: 20, minCol: 19, maxCol: 22 },
    { col: 37, minCol: 35, maxCol: 41 },
    { col: 59, minCol: 57, maxCol: 61 },
    { col: 69, minCol: 67, maxCol: 72 },
    { col: 88, minCol: 86, maxCol: 90 }
  ],
  playerStart: { col: 2, row: 6 },
  flag: { col: 93, row: 6 }
};
function runOffTiles(dropRows) {
  const drop = dropRows * TILE;
  return Math.ceil(PLAYER.RUN_SPEED * Math.sqrt(2 * drop / PHYSICS.GRAVITY) / TILE) + 1;
}
function validateLevel(level) {
  const sorted = [...level.ground].sort((a, b) => a.from - b.from);
  for (let i = 1; i < sorted.length; i++) {
    const gap = sorted[i].from - sorted[i - 1].to;
    if (gap > 3) throw new Error(`level ${level.name}: gap of ${gap} tiles at column ${sorted[i - 1].to}`);
  }
  const onGround = (col) => sorted.some((s) => col >= s.from && col < s.to);
  for (const c of level.spikes) {
    const span = sorted.find((s) => c >= s.from && c < s.to);
    if (!span) throw new Error(`level ${level.name}: spike at column ${c} is over a pit`);
    const nearPit = span.from > 0 && c - span.from < 3 || span.to < level.widthTiles && span.to - 1 - c < 3;
    if (nearPit) throw new Error(`level ${level.name}: spike at column ${c} is within 3 tiles of a pit edge`);
  }
  for (const e of level.enemies) {
    const hit = level.spikes.find((c) => c >= e.minCol && c <= e.maxCol);
    if (hit !== void 0) throw new Error(`level ${level.name}: enemy patrol ${e.minCol}-${e.maxCol} crosses spike column ${hit}`);
  }
  for (const p of level.platforms) {
    const reach = runOffTiles(level.groundRow - p.row);
    const zones = [
      Array.from({ length: reach }, (_, i) => p.col + p.len + i),
      Array.from({ length: reach }, (_, i) => p.col - 1 - i)
    ];
    for (const cols of zones) {
      const bad = cols.find((c) => !onGround(c) || level.spikes.includes(c));
      if (bad !== void 0) {
        throw new Error(`level ${level.name}: running off platform at row ${p.row}, columns ${p.col}-${p.col + p.len - 1} lands on column ${bad} (pit or spike)`);
      }
    }
  }
  if (!onGround(level.playerStart.col) || !onGround(level.flag.col)) {
    throw new Error(`level ${level.name}: start and flag must stand on ground`);
  }
}

// conductor/skill_seeds/phaser__platformer__small/units/level_system/systems/level/level_builder.ts
import Phaser4 from "phaser";
var cx = (col) => col * TILE + TILE / 2;
var cy = (row) => row * TILE + TILE / 2;
function buildLevel(scene, data) {
  validateLevel(data);
  const solids = scene.physics.add.staticGroup();
  const oneWay = scene.physics.add.staticGroup();
  const spikes = scene.physics.add.staticGroup();
  for (const span of data.ground) {
    for (let col = span.from; col < span.to; col++) {
      solids.create(cx(col), cy(data.groundRow), "ground_top").setDepth(DEPTH.LEVEL);
      for (let row = data.groundRow + 1; row < data.heightTiles; row++) {
        solids.create(cx(col), cy(row), "ground_fill").setDepth(DEPTH.LEVEL);
      }
    }
  }
  for (const p of data.platforms) {
    for (let i = 0; i < p.len; i++) {
      const key = p.len === 1 ? "platform_mid" : i === 0 ? "platform_left" : i === p.len - 1 ? "platform_right" : "platform_mid";
      const tile = oneWay.create(cx(p.col + i), cy(p.row), key);
      tile.setDepth(DEPTH.LEVEL);
      const body = tile.body;
      body.setSize(TILE, TILE * 0.45).setOffset(0, 0);
    }
  }
  for (const col of data.spikes) {
    const s = spikes.create(cx(col), cy(data.groundRow - 1), "spikes");
    s.setDepth(DEPTH.LEVEL);
    s.body.setSize(TILE * 0.8, TILE * 0.4).setOffset(TILE * 0.1, TILE * 0.6);
  }
  const flag = scene.physics.add.staticSprite(cx(data.flag.col), cy(data.flag.row), "flag_a");
  flag.play(ANIMS.FLAG_WAVE).setDepth(DEPTH.LEVEL);
  const goalHeight = (data.flag.row + 1) * TILE;
  const goal = scene.add.zone(cx(data.flag.col), goalHeight / 2, TILE * 0.5, goalHeight);
  scene.physics.add.existing(goal, true);
  return {
    data,
    solids,
    oneWay,
    spikes,
    flag,
    goal,
    worldWidth: data.widthTiles * TILE,
    worldHeight: data.heightTiles * TILE,
    spawn: new Phaser4.Math.Vector2(cx(data.playerStart.col), cy(data.playerStart.row))
  };
}
function oneWayProcess(obj, platform) {
  const body = obj.body;
  const top = platform.body.top;
  return body.velocity.y >= 0 && body.prev.y + body.height <= top + 4;
}

// conductor/skill_seeds/phaser__platformer__small/units/player_controller/systems/player/player.ts
import Phaser5 from "phaser";
var Player = class {
  constructor(scene, x, y) {
    this.scene = scene;
    __publicField(this, "sprite");
    __publicField(this, "cursors");
    __publicField(this, "keys");
    __publicField(this, "lastGroundedAt", 0);
    __publicField(this, "jumpQueuedAt", -Infinity);
    __publicField(this, "jumping", false);
    __publicField(this, "invulnerableUntil", 0);
    __publicField(this, "hurtUntil", 0);
    __publicField(this, "touch", { left: false, right: false, jump: false, jumpEdge: false });
    __publicField(this, "lastSafe");
    this.sprite = scene.physics.add.sprite(x, y, "player_idle");
    this.sprite.setScale(PLAYER.SCALE).setDepth(DEPTH.PLAYER).setCollideWorldBounds(false);
    const body = this.sprite.body;
    body.setSize(64, 96).setOffset(32, 30);
    body.setMaxVelocity(PLAYER.RUN_SPEED, 1200);
    body.setDragX(PLAYER.DRAG);
    this.lastSafe = new Phaser5.Math.Vector2(x, y);
    const kb = scene.input.keyboard;
    this.cursors = kb.createCursorKeys();
    this.keys = kb.addKeys("A,D,W,SPACE");
    this.bindTouch();
  }
  // Touch: hold the left/right thirds of the screen to run, tap the middle
  // third (or anywhere with a second finger) to jump.
  bindTouch() {
    const input = this.scene.input;
    input.addPointer(1);
    const update = () => {
      this.touch.left = this.touch.right = false;
      let jump = false;
      for (const p of input.manager.pointers) {
        if (!p.isDown) continue;
        const third = p.x / (GAME_WIDTH / 3);
        if (third < 1) this.touch.left = true;
        else if (third >= 2) this.touch.right = true;
        else jump = true;
      }
      if (jump && !this.touch.jump) this.touch.jumpEdge = true;
      this.touch.jump = jump;
    };
    input.on("pointerdown", update);
    input.on("pointerup", update);
    input.on("pointermove", update);
  }
  readControls() {
    const k = this.keys;
    const c = this.cursors;
    const jumpPressed = Phaser5.Input.Keyboard.JustDown(c.up) || Phaser5.Input.Keyboard.JustDown(k.W) || Phaser5.Input.Keyboard.JustDown(k.SPACE) || this.touch.jumpEdge;
    this.touch.jumpEdge = false;
    return {
      left: c.left.isDown || k.A.isDown || this.touch.left,
      right: c.right.isDown || k.D.isDown || this.touch.right,
      jumpDown: c.up.isDown || k.W.isDown || k.SPACE.isDown || this.touch.jump,
      jumpPressed
    };
  }
  get body() {
    return this.sprite.body;
  }
  get invulnerable() {
    return this.scene.time.now < this.invulnerableUntil;
  }
  update(time) {
    const body = this.body;
    const ctl = this.readControls();
    const onGround = body.blocked.down || body.touching.down;
    if (onGround) {
      this.lastGroundedAt = time;
      this.jumping = false;
    }
    const stunned = time < this.hurtUntil;
    if (!stunned) {
      if (ctl.left === ctl.right) body.setAccelerationX(0);
      else body.setAccelerationX(ctl.left ? -PLAYER.ACCEL : PLAYER.ACCEL);
      if (ctl.left !== ctl.right) this.sprite.setFlipX(ctl.left);
    } else {
      body.setAccelerationX(0);
    }
    if (ctl.jumpPressed) this.jumpQueuedAt = time;
    const canJump = time - this.lastGroundedAt <= PLAYER.COYOTE_MS && !this.jumping;
    if (!stunned && canJump && time - this.jumpQueuedAt <= PLAYER.JUMP_BUFFER_MS) {
      body.setVelocityY(PLAYER.JUMP_VELOCITY);
      this.jumping = true;
      this.jumpQueuedAt = -Infinity;
      playSfx(this.scene, "sfx_jump", 0.4);
    }
    if (this.jumping && !ctl.jumpDown && body.velocity.y < 0) {
      body.setVelocityY(body.velocity.y * PLAYER.JUMP_CUT);
      this.jumping = false;
    }
    this.animate(onGround, stunned);
    this.sprite.setAlpha(this.invulnerable ? Math.floor(time / 80) % 2 ? 0.35 : 1 : 1);
  }
  animate(onGround, stunned) {
    const s = this.sprite;
    if (stunned) {
      s.anims.stop();
      s.setTexture("player_hit");
    } else if (!onGround) {
      s.anims.stop();
      s.setTexture("player_jump");
    } else if (Math.abs(this.body.velocity.x) > 20) {
      s.anims.play(ANIMS.PLAYER_WALK, true);
    } else {
      s.anims.stop();
      s.setTexture("player_idle");
    }
  }
  // Record a respawn point while standing on solid ground away from edges.
  rememberSafeSpot(isSafe) {
    if (isSafe && this.body.blocked.down) this.lastSafe.set(this.sprite.x, this.sprite.y - 4);
  }
  bounce() {
    this.body.setVelocityY(PLAYER.STOMP_BOUNCE);
    this.jumping = true;
  }
  // Returns false when already invulnerable (hit ignored).
  hurt(fromX) {
    if (this.invulnerable) return false;
    const now = this.scene.time.now;
    this.invulnerableUntil = now + PLAYER.INVULNERABLE_MS;
    this.hurtUntil = now + 350;
    const dir = this.sprite.x < fromX ? -1 : 1;
    this.body.setVelocity(dir * PLAYER.HURT_KNOCKBACK_X, PLAYER.HURT_KNOCKBACK_Y);
    playSfx(this.scene, "sfx_hurt");
    return true;
  }
  respawn() {
    this.body.reset(this.lastSafe.x, this.lastSafe.y);
    this.body.setAcceleration(0, 0);
    this.invulnerableUntil = this.scene.time.now + PLAYER.INVULNERABLE_MS;
  }
};

// conductor/skill_seeds/phaser__platformer__small/units/collectibles_system/systems/collectibles/coins.ts
var CoinField = class {
  constructor(scene, points, onCollect) {
    this.scene = scene;
    this.onCollect = onCollect;
    __publicField(this, "group");
    __publicField(this, "total");
    __publicField(this, "collected", 0);
    this.group = scene.physics.add.staticGroup();
    points.forEach((p, i) => {
      const coin = this.group.create(p.col * TILE + TILE / 2, p.row * TILE + TILE / 2, "coin");
      coin.setScale(0.75).setDepth(DEPTH.PICKUPS).refreshBody();
      coin.body.setCircle(18, 14, 14);
      coin.play({ key: ANIMS.COIN_SPIN, startFrame: i % 2 });
      scene.tweens.add({ targets: coin, y: coin.y - 6, duration: 700, yoyo: true, repeat: -1, ease: "Sine.inOut", delay: i * 90 % 700 });
    });
    this.total = points.length;
  }
  attach(player) {
    this.scene.physics.add.overlap(player, this.group, (_p, c) => this.collect(c));
  }
  collect(coin) {
    if (!coin.active) return;
    coin.body.enable = false;
    this.collected++;
    playSfx(this.scene, "sfx_coin", 0.5);
    this.onCollect(SCORE.COIN);
    this.scene.tweens.killTweensOf(coin);
    this.scene.tweens.add({
      targets: coin,
      y: coin.y - 40,
      alpha: 0,
      scale: 1.1,
      duration: 250,
      onComplete: () => coin.destroy()
    });
  }
};

// conductor/skill_seeds/phaser__platformer__small/units/combat_system/systems/combat/enemies.ts
var EnemySquad = class {
  constructor(scene, defs, groundRow) {
    this.scene = scene;
    __publicField(this, "group");
    __publicField(this, "patrollers", []);
    __publicField(this, "stomps", 0);
    this.group = scene.physics.add.group({ allowGravity: true });
    for (const d of defs) {
      const sprite = this.group.create(d.col * TILE + TILE / 2, (groundRow - 1) * TILE + TILE / 2, "enemy_walk_a");
      sprite.setScale(ENEMY.SCALE).setDepth(DEPTH.ENEMIES);
      const body = sprite.body;
      body.setSize(52, 36).setOffset(6, 28);
      sprite.play(ANIMS.ENEMY_WALK);
      body.setVelocityX(-ENEMY.SPEED);
      this.patrollers.push({
        sprite,
        minX: d.minCol * TILE + TILE / 2,
        maxX: d.maxCol * TILE + TILE / 2
      });
    }
  }
  attach(player, solids, spikes, hooks) {
    this.scene.physics.add.collider(this.group, solids);
    this.scene.physics.add.overlap(player.sprite, this.group, (_p, e) => this.resolveContact(player, e, hooks));
    this.scene.physics.add.overlap(player.sprite, spikes, (_p, s) => {
      if (player.hurt(s.x)) hooks.onPlayerHurt();
    });
  }
  resolveContact(player, enemy, hooks) {
    if (!enemy.active || !enemy.body.enable) return;
    const pb = player.body;
    const eb = enemy.body;
    const fromAbove = pb.velocity.y > 0 && pb.bottom - eb.top < 22;
    if (fromAbove) {
      this.squash(enemy);
      player.bounce();
      this.stomps++;
      hooks.onStomp(SCORE.STOMP);
    } else if (player.hurt(enemy.x)) {
      hooks.onPlayerHurt();
    }
  }
  squash(enemy) {
    const body = enemy.body;
    body.enable = false;
    enemy.anims.stop();
    enemy.setTexture("enemy_flat");
    playSfx(this.scene, "sfx_bump");
    this.scene.tweens.add({ targets: enemy, alpha: 0, delay: 350, duration: 300, onComplete: () => enemy.destroy() });
  }
  update() {
    for (const p of this.patrollers) {
      const s = p.sprite;
      if (!s.active) continue;
      const body = s.body;
      if (!body.enable) continue;
      if (s.x <= p.minX || body.blocked.left) body.setVelocityX(ENEMY.SPEED);
      else if (s.x >= p.maxX || body.blocked.right) body.setVelocityX(-ENEMY.SPEED);
      s.setFlipX(body.velocity.x > 0);
    }
  }
};

// conductor/skill_seeds/phaser__platformer__small/units/hud_ui_system/systems/hud/hud.ts
var TEXT_STYLE = {
  fontFamily: "Arial Black, Arial, sans-serif",
  fontSize: "26px",
  color: "#ffffff",
  stroke: "#2b2b44",
  strokeThickness: 6
};
var Hud = class {
  constructor(scene, maxLives, totalCoins) {
    this.scene = scene;
    this.totalCoins = totalCoins;
    __publicField(this, "hearts", []);
    __publicField(this, "scoreText");
    __publicField(this, "coinText");
    __publicField(this, "banner");
    for (let i = 0; i < maxLives; i++) {
      this.hearts.push(scene.add.image(36 + i * 44, 36, "hud_heart").setScale(0.7).setScrollFactor(0).setDepth(DEPTH.HUD));
    }
    scene.add.image(GAME_WIDTH - 180, 36, "coin").setScale(0.6).setScrollFactor(0).setDepth(DEPTH.HUD);
    this.coinText = scene.add.text(GAME_WIDTH - 156, 36, "", TEXT_STYLE).setOrigin(0, 0.5).setScrollFactor(0).setDepth(DEPTH.HUD);
    this.scoreText = scene.add.text(GAME_WIDTH / 2, 36, "", TEXT_STYLE).setOrigin(0.5).setScrollFactor(0).setDepth(DEPTH.HUD);
    this.banner = scene.add.text(GAME_WIDTH / 2, GAME_HEIGHT / 2, "", { ...TEXT_STYLE, fontSize: "44px", align: "center" }).setOrigin(0.5).setScrollFactor(0).setDepth(DEPTH.HUD).setVisible(false);
    this.setScore(0);
    this.setCoins(0);
  }
  setLives(lives) {
    this.hearts.forEach((h, i) => h.setTexture(i < lives ? "hud_heart" : "hud_heart_empty"));
    const lost = this.hearts[lives];
    if (lost) this.scene.tweens.add({ targets: lost, scale: 1, duration: 120, yoyo: true });
  }
  setScore(score) {
    this.scoreText.setText(`SCORE ${score}`);
  }
  setCoins(collected) {
    this.coinText.setText(`${collected}/${this.totalCoins}`);
  }
  showBanner(text) {
    this.banner.setText(text ?? "").setVisible(!!text);
  }
  flashBanner(text, ms = 1200) {
    this.showBanner(text);
    this.scene.time.delayedCall(ms, () => this.showBanner(null));
  }
};

// conductor/skill_seeds/phaser__platformer__small/units/integration_pass/scenes/game_scene.ts
var GameScene = class extends Phaser6.Scene {
  constructor() {
    super(SCENE_KEYS.GAME);
    __publicField(this, "level");
    __publicField(this, "parallax");
    __publicField(this, "player");
    __publicField(this, "coins");
    __publicField(this, "enemies");
    __publicField(this, "hud");
    __publicField(this, "score", 0);
    __publicField(this, "lives", PLAYER.START_LIVES);
    __publicField(this, "startedAt", 0);
    __publicField(this, "finished", false);
    __publicField(this, "paused", false);
  }
  create() {
    this.score = 0;
    this.lives = PLAYER.START_LIVES;
    this.finished = false;
    this.paused = false;
    this.startedAt = this.time.now;
    this.parallax = new Parallax(this);
    this.level = buildLevel(this, LEVEL_1);
    const { worldWidth, worldHeight } = this.level;
    this.physics.world.setBounds(0, 0, worldWidth, worldHeight + TILE * 4);
    this.physics.world.checkCollision.down = false;
    this.player = new Player(this, this.level.spawn.x, this.level.spawn.y);
    this.player.sprite.setCollideWorldBounds(true);
    this.physics.add.collider(this.player.sprite, this.level.solids);
    this.physics.add.collider(this.player.sprite, this.level.oneWay, void 0, oneWayProcess, this);
    this.coins = new CoinField(this, LEVEL_1.coins, (pts) => this.addScore(pts));
    this.coins.attach(this.player.sprite);
    this.enemies = new EnemySquad(this, LEVEL_1.enemies, LEVEL_1.groundRow);
    this.enemies.attach(this.player, this.level.solids, this.level.spikes, {
      onStomp: (pts) => this.addScore(pts),
      onPlayerHurt: () => this.loseLife()
    });
    this.physics.add.overlap(this.player.sprite, this.level.goal, () => this.finish(true));
    const cam = this.cameras.main;
    cam.setBounds(0, 0, worldWidth, worldHeight);
    cam.startFollow(this.player.sprite, true, 0.12, 0.12);
    cam.setDeadzone(160, 120);
    cam.fadeIn(300);
    this.hud = new Hud(this, PLAYER.START_LIVES, this.coins.total);
    this.hud.setLives(this.lives);
    this.hud.flashBanner(LEVEL_1.name, 1400);
    this.input.keyboard.on("keydown-P", () => this.togglePause());
    this.input.keyboard.on("keydown-ESC", () => this.togglePause());
  }
  update(time) {
    if (this.finished || this.paused) return;
    this.player.update(time);
    this.enemies.update();
    this.parallax.update();
    const standingOnSpike = this.physics.overlap(this.player.sprite, this.level.spikes);
    this.player.rememberSafeSpot(!standingOnSpike && this.isOverSolidGround());
    if (this.player.sprite.y > this.level.worldHeight + TILE) {
      this.loseLife();
      if (!this.finished) this.player.respawn();
    }
  }
  // Safe respawn point: standing on the GROUND (not a floating platform —
  // respawning up there can drop the player straight back into a pit) with
  // solid ground under both feet, away from ledge edges.
  isOverSolidGround() {
    const b = this.player.body;
    if (Math.abs(b.bottom - LEVEL_1.groundRow * TILE) > 2) return false;
    const col = (x) => Math.floor(x / TILE);
    const onGround = (c) => LEVEL_1.ground.some((s) => c >= s.from + 1 && c < s.to - 1);
    return onGround(col(b.left)) && onGround(col(b.right));
  }
  addScore(points) {
    this.score += points;
    this.hud.setScore(this.score);
    this.hud.setCoins(this.coins.collected);
  }
  loseLife() {
    if (this.finished) return;
    this.lives -= 1;
    this.hud.setLives(this.lives);
    this.cameras.main.shake(150, 6e-3);
    if (this.lives <= 0) this.finish(false);
  }
  togglePause() {
    if (this.finished) return;
    this.paused = !this.paused;
    if (this.paused) this.physics.pause();
    else this.physics.resume();
    this.hud.showBanner(this.paused ? "PAUSED\nP to resume" : null);
  }
  finish(won) {
    if (this.finished) return;
    this.finished = true;
    if (won) {
      this.score += SCORE.GOAL_BONUS + this.lives * SCORE.LIFE_BONUS;
      this.hud.setScore(this.score);
      this.player.body.setVelocity(0, 0).setAcceleration(0, 0);
      this.hud.showBanner("LEVEL COMPLETE!");
    } else {
      this.hud.showBanner("GAME OVER");
    }
    this.physics.pause();
    const result = {
      won,
      score: this.score,
      coins: this.coins.collected,
      totalCoins: this.coins.total,
      stomps: this.enemies.stomps,
      timeMs: this.time.now - this.startedAt
    };
    this.registry.set(REGISTRY.LAST_RESULT, result);
    this.time.delayedCall(1300, () => {
      this.cameras.main.fadeOut(300, 0, 0, 0);
      this.cameras.main.once("camerafadeoutcomplete", () => this.scene.start(SCENE_KEYS.GAME_OVER));
    });
  }
  // Exposed for automated play-testing.
  get debugState() {
    return { score: this.score, lives: this.lives, coins: this.coins.collected, x: this.player.sprite.x, finished: this.finished };
  }
};
__publicField(GameScene, "VIEW_HEIGHT", GAME_HEIGHT);

// conductor/skill_seeds/phaser__platformer__small/units/integration_pass/scenes/game_over_scene.ts
import Phaser7 from "phaser";
var STYLE2 = {
  fontFamily: "Arial Black, Arial, sans-serif",
  fontSize: "28px",
  color: "#ffffff",
  stroke: "#2b2b44",
  strokeThickness: 6,
  align: "center"
};
var GameOverScene = class extends Phaser7.Scene {
  constructor() {
    super(SCENE_KEYS.GAME_OVER);
  }
  create() {
    const r = this.registry.get(REGISTRY.LAST_RESULT) ?? {
      won: false,
      score: 0,
      coins: 0,
      totalCoins: 0,
      stomps: 0,
      timeMs: 0
    };
    const best = readBestScore();
    const newBest = r.score > best;
    if (newBest) writeBestScore(r.score);
    addBackdrop(this);
    this.add.text(
      GAME_WIDTH / 2,
      110,
      r.won ? "LEVEL COMPLETE!" : "GAME OVER",
      { ...STYLE2, fontSize: "64px", color: r.won ? "#ffd23f" : "#ff6b6b", strokeThickness: 10 }
    ).setOrigin(0.5);
    this.add.image(GAME_WIDTH / 2, 210, r.won ? "player_jump" : "player_hit").setScale(0.7);
    const secs = (r.timeMs / 1e3).toFixed(1);
    this.add.text(
      GAME_WIDTH / 2,
      320,
      `Score ${r.score}${newBest ? "   NEW BEST!" : `   (best ${Math.max(best, r.score)})`}
Coins ${r.coins}/${r.totalCoins}   Slimes stomped ${r.stomps}   Time ${secs}s`,
      STYLE2
    ).setOrigin(0.5);
    const prompt = this.add.text(GAME_WIDTH / 2, 440, "SPACE / tap: play again     M: menu", { ...STYLE2, fontSize: "22px" }).setOrigin(0.5);
    this.tweens.add({ targets: prompt, alpha: 0.35, duration: 700, yoyo: true, repeat: -1 });
    this.cameras.main.fadeIn(300);
    const again = () => {
      playSfx(this, "sfx_select");
      this.scene.start(SCENE_KEYS.GAME);
    };
    const kb = this.input.keyboard;
    kb.once("keydown-SPACE", again);
    kb.once("keydown-ENTER", again);
    kb.once("keydown-M", () => this.scene.start(SCENE_KEYS.MAIN_MENU));
    this.input.once("pointerdown", again);
  }
};

// conductor/skill_seeds/phaser__platformer__small/units/integration_pass/main.ts
var config = {
  type: Phaser8.AUTO,
  parent: "game",
  width: GAME_WIDTH,
  height: GAME_HEIGHT,
  backgroundColor: "#8fd3ff",
  pixelArt: false,
  physics: {
    default: "arcade",
    arcade: { gravity: { x: 0, y: PHYSICS.GRAVITY }, debug: false }
  },
  scale: {
    mode: Phaser8.Scale.FIT,
    autoCenter: Phaser8.Scale.CENTER_BOTH
  },
  scene: [PreloaderScene, MainMenuScene, OptionsAudioScene, GameScene, GameOverScene]
};
var game = new Phaser8.Game(config);
window.game = game;
var main_default = game;
export {
  main_default as default
};
