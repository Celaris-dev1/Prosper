// ../../../../../tmp/tmph_ypqpv4/integration_pass/integration_pass/main.ts
import Phaser19 from "phaser";

// ../../../../../tmp/tmph_ypqpv4/integration_pass/integration_pass/scenes/PreloaderScene.ts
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
    this.load.image("player_ship", "asset_manifest/assets/downloaded/player_ship/playerShip1_blue.png");
    this.load.image("player_ship_damaged", "asset_manifest/assets/downloaded/player_ship_damaged/playerShip1_damage2.png");
    this.load.image("player_shield", "asset_manifest/assets/downloaded/player_shield/shield1.png");
    this.load.image("thruster", "asset_manifest/assets/downloaded/thruster/fire08.png");
    this.load.image("background", "asset_manifest/assets/downloaded/background/darkPurple.png");
    this.load.image("background_alt", "asset_manifest/assets/downloaded/background_alt/blue.png");
    this.load.image("star_particle", "asset_manifest/assets/downloaded/star_particle/star1.png");
    this.load.image("explosion", "asset_manifest/assets/downloaded/explosion/fire17.png");
    this.load.image("meteor_big", "asset_manifest/assets/downloaded/meteor_big/meteorBrown_big1.png");
    this.load.image("meteor_med", "asset_manifest/assets/downloaded/meteor_med/meteorBrown_med1.png");
    this.load.image("meteor_small", "asset_manifest/assets/downloaded/meteor_small/meteorBrown_small1.png");
    this.load.image("enemy_fighter", "asset_manifest/assets/downloaded/enemy_fighter/enemyBlack1.png");
    this.load.image("enemy_scout", "asset_manifest/assets/downloaded/enemy_scout/enemyRed2.png");
    this.load.image("enemy_heavy", "asset_manifest/assets/downloaded/enemy_heavy/enemyGreen4.png");
    this.load.image("enemy_ufo", "asset_manifest/assets/downloaded/enemy_ufo/ufoRed.png");
    this.load.image("laser_player", "asset_manifest/assets/downloaded/laser_player/laserBlue01.png");
    this.load.image("laser_enemy", "asset_manifest/assets/downloaded/laser_enemy/laserRed01.png");
    this.load.image("laser_hit", "asset_manifest/assets/downloaded/laser_hit/laserBlue08.png");
    this.load.image("powerup_bolt", "asset_manifest/assets/downloaded/powerup_bolt/powerupBlue_bolt.png");
    this.load.image("powerup_shield", "asset_manifest/assets/downloaded/powerup_shield/powerupGreen_shield.png");
    this.load.image("powerup_star", "asset_manifest/assets/downloaded/powerup_star/star_gold.png");
    this.load.image("hud_life", "asset_manifest/assets/downloaded/hud_life/playerLife1_blue.png");
    this.load.audio("sfx_laser", "asset_manifest/assets/downloaded/sfx_laser/sfx_laser1.ogg");
    this.load.audio("sfx_enemy_laser", "asset_manifest/assets/downloaded/sfx_enemy_laser/sfx_laser2.ogg");
    this.load.audio("sfx_explode", "asset_manifest/assets/downloaded/sfx_explode/sfx_zap.ogg");
    this.load.audio("sfx_powerup", "asset_manifest/assets/downloaded/sfx_powerup/sfx_shieldUp.ogg");
    this.load.audio("sfx_hurt", "asset_manifest/assets/downloaded/sfx_hurt/sfx_shieldDown.ogg");
    this.load.audio("sfx_lose", "asset_manifest/assets/downloaded/sfx_lose/sfx_lose.ogg");
    this.load.audio("sfx_select", "asset_manifest/assets/downloaded/sfx_select/sfx_twoTone.ogg");
    this.load.image("hint_power_up_orb", "asset_manifest/assets/downloaded/hint_power_up_orb/itsmars_orb_back1.png");
  }
  create() {
    this.scene.start("main_menu");
  }
  update() {
  }
};

// ../../../../../tmp/tmph_ypqpv4/integration_pass/integration_pass/scenes/MainMenuScene.ts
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
    this.add.text(width / 2, height * 0.24, "VOID RUNNER", {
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

// ../../../../../tmp/tmph_ypqpv4/integration_pass/integration_pass/scenes/GameScene.ts
import Phaser17 from "phaser";

// ../../../../../tmp/tmph_ypqpv4/audio_manager/systems/audio_manager/constants.ts
var AUDIO_ASSETS = {
  sfx_laser: "asset_manifest/assets/downloaded/sfx_laser/sfx_laser1.ogg",
  sfx_enemy_laser: "asset_manifest/assets/downloaded/sfx_enemy_laser/sfx_laser2.ogg",
  sfx_explode: "asset_manifest/assets/downloaded/sfx_explode/sfx_zap.ogg",
  sfx_powerup: "asset_manifest/assets/downloaded/sfx_powerup/sfx_shieldUp.ogg",
  sfx_hurt: "asset_manifest/assets/downloaded/sfx_hurt/sfx_shieldDown.ogg",
  sfx_lose: "asset_manifest/assets/downloaded/sfx_lose/sfx_lose.ogg",
  sfx_select: "asset_manifest/assets/downloaded/sfx_select/sfx_twoTone.ogg"
};
var SFX_VOLUMES = {
  sfx_laser: 0.18,
  sfx_enemy_laser: 0.1,
  sfx_explode: 0.3,
  sfx_powerup: 0.4,
  sfx_hurt: 0.45,
  sfx_lose: 0.5,
  sfx_select: 0.35
};
var DEFAULT_SFX_VOLUME = 0.35;
var MASTER_VOLUME = 0.9;
var SFX_MIN_INTERVAL_MS = {
  sfx_laser: 60,
  sfx_enemy_laser: 90,
  sfx_explode: 40,
  sfx_hurt: 120
};
var DEFAULT_SFX_MIN_INTERVAL_MS = 0;
var MAX_CONCURRENT_SAME_KEY = 4;
var MUTE_STORAGE_KEY = "void_runner_muted";
var SFX_KEYS = Object.keys(AUDIO_ASSETS);
function isKnownSfxKey(key) {
  return Object.prototype.hasOwnProperty.call(AUDIO_ASSETS, key);
}
function volumeFor(key) {
  const v = SFX_VOLUMES[key];
  return typeof v === "number" && Number.isFinite(v) ? clampVolume(v) : DEFAULT_SFX_VOLUME;
}
function minIntervalFor(key) {
  const v = SFX_MIN_INTERVAL_MS[key];
  return typeof v === "number" && Number.isFinite(v) && v >= 0 ? v : DEFAULT_SFX_MIN_INTERVAL_MS;
}
function clampVolume(v) {
  if (!Number.isFinite(v)) return 0;
  return Math.min(1, Math.max(0, v));
}

// ../../../../../tmp/tmph_ypqpv4/audio_manager/systems/audio_manager/sfx_player.ts
var SfxPlayer = class {
  sound;
  existsFn;
  storage;
  nowFn;
  lastPlayedAt = /* @__PURE__ */ new Map();
  activeCounts = /* @__PURE__ */ new Map();
  muted = false;
  constructor(opts) {
    if (!opts || !opts.sound) throw new Error("SfxPlayer requires a sound manager");
    this.sound = opts.sound;
    this.existsFn = opts.exists ?? (() => true);
    this.storage = opts.storage === void 0 ? safeLocalStorage() : opts.storage;
    this.nowFn = opts.now ?? (() => Date.now());
    this.muted = this.readStoredMute();
  }
  /** Plays a known SFX key. Returns true if a sound actually started. */
  play(key, volumeOverride) {
    if (this.muted) return false;
    if (!isKnownSfxKey(key)) return false;
    if (!this.existsFn(key)) return false;
    const now = this.nowFn();
    const minInterval = minIntervalFor(key);
    const last = this.lastPlayedAt.get(key) ?? -Infinity;
    if (now - last < minInterval) return false;
    this.lastPlayedAt.set(key, now);
    this.trimActive(key);
    const vol = clampVolume(
      (typeof volumeOverride === "number" && Number.isFinite(volumeOverride) ? volumeOverride : volumeFor(key)) * MASTER_VOLUME
    );
    try {
      this.sound.play(key, { volume: vol });
      this.activeCounts.set(key, (this.activeCounts.get(key) ?? 0) + 1);
      return true;
    } catch {
      return false;
    }
  }
  /** Stop every playing sound (scene transitions). */
  stopAll() {
    this.lastPlayedAt.clear();
    this.activeCounts.clear();
    try {
      this.sound.stopAll?.();
    } catch {
    }
  }
  isMuted() {
    return this.muted;
  }
  /** Toggles mute and persists the new state. Returns the new muted value. */
  toggleMute() {
    return this.setMuted(!this.muted);
  }
  setMuted(muted) {
    this.muted = !!muted;
    this.writeStoredMute(this.muted);
    return this.muted;
  }
  /** How many instances of `key` we believe are still alive. */
  activeCount(key) {
    return this.activeCounts.get(key) ?? 0;
  }
  trimActive(key) {
    const count = this.activeCounts.get(key) ?? 0;
    if (count < MAX_CONCURRENT_SAME_KEY) return;
    try {
      const all = this.sound.getAll?.() ?? [];
      const mine = all.filter((s) => s && s.key === key);
      const excess = Math.max(0, count - MAX_CONCURRENT_SAME_KEY + 1);
      for (let i = 0; i < excess && i < mine.length; i++) mine[i].stop?.();
    } catch {
    }
    this.activeCounts.set(key, Math.min(count, MAX_CONCURRENT_SAME_KEY - 1));
  }
  readStoredMute() {
    try {
      return this.storage?.getItem(MUTE_STORAGE_KEY) === "1";
    } catch {
      return false;
    }
  }
  writeStoredMute(muted) {
    try {
      this.storage?.setItem(MUTE_STORAGE_KEY, muted ? "1" : "0");
    } catch {
    }
  }
};
function safeLocalStorage() {
  try {
    return typeof localStorage !== "undefined" ? localStorage : null;
  } catch {
    return null;
  }
}

// ../../../../../tmp/tmph_ypqpv4/boss_system/systems/boss_system/mothership.ts
import Phaser6 from "phaser";

// ../../../../../tmp/tmph_ypqpv4/boss_system/systems/boss_system/constants.ts
import Phaser4 from "phaser";
var BOSS_TEXTURE = "enemy_ufo";
var BOSS_LASER_TEXTURE = "laser_enemy";
var BOSS_EXPLOSION_TEXTURE = "explosion";
var BOSS_EXPLODE_SFX = "sfx_explode";
var BOSS_STATS = {
  maxHealth: 60,
  contactDamage: 2,
  projectileDamage: 1,
  projectileSpeed: 260,
  entryY: 120,
  entryDurationMs: 2500,
  swayAmplitude: 180,
  swayPeriodMs: 4200,
  scoreValue: 5e3
};
var BOSS_PHASES = [
  { healthThreshold: 1, moveSpeed: 90, fireInterval: 1100, patterns: ["aimed_shot"] },
  { healthThreshold: 0.66, moveSpeed: 130, fireInterval: 850, patterns: ["aimed_shot", "spread_shot"] },
  { healthThreshold: 0.33, moveSpeed: 170, fireInterval: 650, patterns: ["spread_shot", "radial_burst"] }
];
var BOSS_LIMITS = {
  minHealth: 0,
  maxHealth: 200,
  minFireInterval: 150,
  maxFireInterval: 5e3,
  minProjectilesPerVolley: 1,
  maxProjectilesPerVolley: 24,
  maxActiveProjectiles: 120,
  outOfBoundsMargin: 64
};
function clampFinite(value, min, max, fallback) {
  const n = Number(value);
  if (!Number.isFinite(n)) return fallback;
  return Phaser4.Math.Clamp(n, min, max);
}
function phaseIndexForHealth(health, maxHealth) {
  const frac = clampFinite(health, BOSS_LIMITS.minHealth, maxHealth, 0) / Math.max(1, maxHealth);
  let idx = 0;
  for (let i = 0; i < BOSS_PHASES.length; i++) {
    if (frac <= BOSS_PHASES[i].healthThreshold) idx = i;
  }
  return idx;
}

// ../../../../../tmp/tmph_ypqpv4/boss_system/systems/boss_system/attack_patterns.ts
import Phaser5 from "phaser";
function spawnShot(ctx, angle, speed) {
  const group = ctx.projectileGroup;
  if (!group || group.getLength() >= BOSS_LIMITS.maxActiveProjectiles) return null;
  const shot = ctx.scene.physics.add.image(ctx.x, ctx.y, BOSS_LASER_TEXTURE);
  group.add(shot);
  const body = shot.body;
  if (body) body.allowGravity = false;
  shot.setActive(true).setVisible(true).setDepth(5);
  shot.setData("damage", BOSS_STATS.projectileDamage);
  shot.setData("source", "boss");
  shot.setVelocity(Math.cos(angle) * speed, Math.sin(angle) * speed);
  shot.setCollideWorldBounds(false);
  return shot;
}
var aimedShot = {
  id: "aimed_shot",
  fire(ctx) {
    const speed = BOSS_STATS.projectileSpeed;
    let angle = Math.PI / 2;
    if (ctx.target && Number.isFinite(ctx.target.x) && Number.isFinite(ctx.target.y)) {
      angle = Phaser5.Math.Angle.Between(ctx.x, ctx.y, ctx.target.x, ctx.target.y);
    }
    const shot = spawnShot(ctx, angle, speed);
    return shot ? [shot] : [];
  }
};
function makeSpreadShot(count, spreadRad) {
  const n = Math.round(clampFinite(count, BOSS_LIMITS.minProjectilesPerVolley, BOSS_LIMITS.maxProjectilesPerVolley, 3));
  const spread = clampFinite(spreadRad, 0.05, Math.PI, Math.PI / 3);
  return {
    id: "spread_shot",
    fire(ctx) {
      const out = [];
      let base = Math.PI / 2;
      if (ctx.target && Number.isFinite(ctx.target.x) && Number.isFinite(ctx.target.y)) {
        base = Phaser5.Math.Angle.Between(ctx.x, ctx.y, ctx.target.x, ctx.target.y);
      }
      const step = n > 1 ? spread / (n - 1) : 0;
      const start = base - spread / 2;
      for (let i = 0; i < n; i++) {
        const shot = spawnShot(ctx, start + step * i, BOSS_STATS.projectileSpeed);
        if (shot) out.push(shot);
      }
      return out;
    }
  };
}
var spreadShot = makeSpreadShot(5, Math.PI / 3);
var radialBurst = {
  id: "radial_burst",
  fire(ctx) {
    const out = [];
    const count = 12;
    const offset = (ctx.rng ? ctx.rng() : Math.random()) * (Math.PI * 2 / count);
    for (let i = 0; i < count; i++) {
      const shot = spawnShot(ctx, offset + i * Math.PI * 2 / count, BOSS_STATS.projectileSpeed * 0.9);
      if (shot) out.push(shot);
    }
    return out;
  }
};
var ATTACK_PATTERNS = {
  [aimedShot.id]: aimedShot,
  [spreadShot.id]: spreadShot,
  [radialBurst.id]: radialBurst
};
function getPattern(id) {
  return Object.prototype.hasOwnProperty.call(ATTACK_PATTERNS, id) ? ATTACK_PATTERNS[id] : null;
}
function cullOutOfBounds(group, width, height, margin = BOSS_LIMITS.outOfBoundsMargin) {
  if (!group) return 0;
  let culled = 0;
  group.children.each((shot) => {
    if (!shot.active) return;
    if (shot.y < -margin || shot.y > height + margin || shot.x < -margin || shot.x > width + margin) {
      shot.destroy();
      culled++;
    }
    return true;
  });
  return culled;
}

// ../../../../../tmp/tmph_ypqpv4/boss_system/systems/boss_system/mothership.ts
var Mothership = class {
  scene;
  sprite;
  projectileGroup;
  maxHealth;
  health;
  phaseIndex;
  target;
  destroyed;
  entryStart;
  entered;
  lastFire;
  swayPhase;
  rng;
  deathTweens = [];
  constructor(opts) {
    this.scene = opts.scene;
    this.maxHealth = Math.round(clampFinite(
      opts.maxHealth ?? BOSS_STATS.maxHealth,
      1,
      BOSS_LIMITS.maxHealth,
      BOSS_STATS.maxHealth
    ));
    this.health = this.maxHealth;
    this.phaseIndex = 0;
    this.destroyed = false;
    this.entered = false;
    this.entryStart = opts.scene.time.now;
    this.lastFire = -Infinity;
    this.swayPhase = 0;
    this.rng = opts.rng ?? Math.random;
    this.target = opts.target ?? null;
    this.sprite = opts.scene.physics.add.image(opts.x, opts.y, BOSS_TEXTURE);
    const body = this.sprite.body;
    if (body) body.allowGravity = false;
    this.sprite.setDepth(6);
    this.sprite.setData("isBoss", true);
    this.sprite.setData("health", this.health);
    this.sprite.setData("maxHealth", this.maxHealth);
    this.sprite.setScale(2);
    this.projectileGroup = opts.projectileGroup ?? opts.scene.physics.add.group({
      allowGravity: false,
      runChildUpdate: false
    });
  }
  setTarget(target) {
    this.target = target;
  }
  /** Apply damage; returns true when a phase transition occurred. */
  takeDamage(amount) {
    if (this.destroyed) return false;
    const dmg = clampFinite(amount, 0, this.maxHealth, 0);
    this.health = Math.max(0, this.health - dmg);
    this.sprite.setData("health", this.health);
    const newPhase = phaseIndexForHealth(this.health, this.maxHealth);
    const transitioned = newPhase > this.phaseIndex;
    if (transitioned) {
      this.phaseIndex = newPhase;
      this.scene.events.emit("boss:phase", this.phaseIndex);
      this.flash();
    }
    if (this.health <= 0) {
      this.triggerDestruction();
    }
    return transitioned;
  }
  get healthFraction() {
    return this.health / Math.max(1, this.maxHealth);
  }
  flash() {
    this.sprite.setTintFill(16777215);
    this.scene.time.delayedCall(120, () => {
      if (this.sprite.active) this.sprite.clearTint();
    });
  }
  /** Begin the destruction sequence; emits boss:destroyed when done. */
  triggerDestruction() {
    if (this.destroyed) return;
    this.destroyed = true;
    this.sprite.setData("health", 0);
    this.scene.events.emit("boss:dying");
    const sfx = this.scene.sound;
    if (sfx) sfx.play(BOSS_EXPLODE_SFX);
    for (let i = 0; i < 8; i++) {
      const puff = this.scene.add.image(
        this.sprite.x + this.rng() * 120 - 60,
        this.sprite.y + this.rng() * 90 - 45,
        BOSS_EXPLOSION_TEXTURE
      ).setDepth(7);
      const tween = this.scene.tweens.add({
        targets: puff,
        alpha: 0,
        render: { preserveDrawingBuffer: true },
    scale: 2.5,
        duration: 400,
        delay: i * 90,
        onComplete: () => puff.destroy()
      });
      this.deathTweens.push(tween);
    }
    const fade = this.scene.tweens.add({
      targets: this.sprite,
      alpha: 0,
      scale: 3,
      duration: 900,
      onComplete: () => {
        this.cleanup();
        this.scene.events.emit("boss:destroyed", BOSS_STATS.scoreValue);
      }
    });
    this.deathTweens.push(fade);
  }
  /** Remove boss projectiles and stop tweens (also used on player death). */
  cleanup() {
    this.deathTweens.forEach((t) => {
      if (t && t.isPlaying()) t.stop();
    });
    this.deathTweens = [];
    this.projectileGroup.clear(true, true);
    if (this.sprite.active) this.sprite.destroy();
  }
  /** Per-frame update: entry, sway, firing, projectile culling. */
  update(time, delta) {
    if (this.destroyed) {
      cullOutOfBounds(this.projectileGroup, this.scene.scale.width, this.scene.scale.height);
      return;
    }
    const dt = clampFinite(delta, 0, 100, 16) / 1e3;
    const width = this.scene.scale.width;
    if (!this.entered) {
      const t = (time - this.entryStart) / BOSS_STATS.entryDurationMs;
      if (t >= 1) {
        this.entered = true;
        this.sprite.y = BOSS_STATS.entryY;
      } else {
        this.sprite.y = Phaser6.Math.Linear(this.sprite.y, BOSS_STATS.entryY, Math.min(1, t));
      }
      return;
    }
    this.swayPhase += dt * Math.PI * 2 * 1e3 / BOSS_STATS.swayPeriodMs;
    const phase = BOSS_PHASES[this.phaseIndex];
    const centerX = width / 2;
    const targetX = centerX + Math.sin(this.swayPhase) * BOSS_STATS.swayAmplitude;
    const dx = Phaser6.Math.Clamp(targetX - this.sprite.x, -phase.moveSpeed * dt, phase.moveSpeed * dt);
    this.sprite.x += dx;
    if (time - this.lastFire >= phase.fireInterval) {
      this.lastFire = time;
      this.firePatterns(phase.patterns);
    }
    cullOutOfBounds(this.projectileGroup, width, this.scene.scale.height);
  }
  firePatterns(ids) {
    const ctx = {
      scene: this.scene,
      x: this.sprite.x,
      y: this.sprite.y + 30,
      target: this.target,
      projectileGroup: this.projectileGroup,
      rng: this.rng
    };
    for (const id of ids) {
      const pattern = getPattern(id);
      if (!pattern) continue;
      const shots = pattern.fire(ctx);
      if (shots.length > 0 && this.scene.sound) {
        this.scene.sound.play("sfx_enemy_laser");
      }
    }
  }
};

// ../../../../../tmp/tmph_ypqpv4/combat_system/combat_system/CombatSystem.ts
import Phaser7 from "phaser";
var CombatSystem = class {
  scene;
  playerProjectiles;
  enemyProjectiles;
  options;
  player;
  enemies;
  health;
  shield;
  lastPlayerShot = -Infinity;
  lastEnemyShot = -Infinity;
  wiredTargets = /* @__PURE__ */ new WeakSet();
  destroyed = false;
  constructor(scene, options = {}) {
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
    if (this.enemies) this.connectEnemies(this.enemies);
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
      (a, b) => {
        const projectile = this.playerProjectiles.contains(a) ? a : b;
        const enemy = projectile === a ? b : a;
        this.hitEnemy(projectile, enemy);
      }
    );
    if (this.player) {
      this.scene.physics.add.overlap(
        this.enemyProjectiles,
        this.player,
        (a, b) => {
          const projectile = this.enemyProjectiles.contains(a) ? a : b;
          this.hitPlayer(projectile);
        }
      );
    }
  }
  /** Returns the spawned projectile, or null when throttled/unavailable. */
  firePlayer(source = this.player, targetX, targetY) {
    if (this.destroyed) return null;
    const now = this.scene.time.now;
    if (!source || now - this.lastPlayerShot < this.options.playerFireInterval) return null;
    this.lastPlayerShot = now;
    const x = Number(source.x);
    const y = Number(source.y) - Math.max(12, Number(source.displayHeight || 32) * 0.45);
    const projectile = this.spawnProjectile(this.playerProjectiles, x, y, "laser_player", 0, -this.options.projectileSpeed);
    projectile.setData("damage", this.options.playerDamage);
    projectile.setData("owner", "player");
    if (targetX !== void 0 && targetY !== void 0 && Number.isFinite(targetX) && Number.isFinite(targetY)) {
      const angle = Phaser7.Math.Angle.Between(x, y, targetX, targetY);
      projectile.setVelocity(
        Math.cos(angle) * this.options.projectileSpeed,
        Math.sin(angle) * this.options.projectileSpeed
      );
    }
    this.scene.events.emit("combat:player-fired", { x, y });
    return projectile;
  }
  fireEnemy(xOrEnemy, yOrTarget, target) {
    if (this.destroyed) return null;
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
      const angle = Phaser7.Math.Angle.Between(x, y, aimAt.x, aimAt.y);
      velocityX = Math.cos(angle) * this.options.projectileSpeed * 0.62;
      velocityY = Math.sin(angle) * this.options.projectileSpeed * 0.62;
    }
    const projectile = this.spawnProjectile(this.enemyProjectiles, x, y, "laser_enemy", velocityX, velocityY);
    projectile.setData("damage", this.options.enemyDamage);
    projectile.setData("owner", "enemy");
    this.scene.events.emit("combat:enemy-fired", { x, y });
    return projectile;
  }
  update(_time, _delta) {
    this.removeOutOfBounds(this.playerProjectiles);
    this.removeOutOfBounds(this.enemyProjectiles);
  }
  /** Shield absorbs first; overflow hits health. Returns true when health hits 0. */
  takeDamage(amount = 1) {
    const damage = Math.max(0, Number.isFinite(amount) ? amount : 0);
    const absorbed = Math.min(this.shield, damage);
    this.shield -= absorbed;
    const remainder = damage - absorbed;
    this.health = Math.max(0, this.health - remainder);
    this.scene.events.emit("combat:player-hit", { damage, shield: this.shield, health: this.health });
    if (this.health <= 0) {
      this.destroyed = true;
      this.scene.events.emit("combat:player-destroyed");
      return true;
    }
    return false;
  }
  restoreShield(amount) {
    if (Number.isFinite(amount)) {
      this.shield = Phaser7.Math.Clamp(this.shield + Math.max(0, amount), 0, this.options.maxShield);
    }
  }
  restoreHealth(amount = 1) {
    if (Number.isFinite(amount)) {
      this.health = Phaser7.Math.Clamp(this.health + Math.max(0, amount), 0, this.options.maxHealth);
      if (this.health > 0) this.destroyed = false;
    }
  }
  reset() {
    this.health = this.options.maxHealth;
    this.shield = this.options.maxShield;
    this.destroyed = false;
    this.lastPlayerShot = -Infinity;
    this.lastEnemyShot = -Infinity;
    this.playerProjectiles.clear(true, true);
    this.enemyProjectiles.clear(true, true);
  }
  spawnProjectile(group, x, y, texture, vx, vy) {
    const projectile = this.scene.physics.add.image(x, y, texture);
    group.add(projectile);
    projectile.setActive(true).setVisible(true);
    projectile.setDepth(5);
    const body = projectile.body;
    body.allowGravity = false;
    body.setSize(Math.max(4, projectile.width * 0.55), Math.max(8, projectile.height * 0.8), true);
    projectile.setVelocity(vx, vy);
    projectile.setCollideWorldBounds(false);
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
    const damage = Number(projectile.getData("damage")) || this.options.enemyDamage;
    this.takeDamage(damage);
  }
  removeOutOfBounds(group) {
    const bounds = this.scene.physics.world.bounds;
    group.children.iterate((child) => {
      if (!child || !child.active) return;
      if (child.y < -64 || child.y > bounds.height + 64 || child.x < -64 || child.x > bounds.width + 64) {
        child.destroy();
      }
      return true;
    });
  }
};

// ../../../../../tmp/tmph_ypqpv4/enemy_ai/enemy_ai/EnemyAI.ts
import Phaser9 from "phaser";

// ../../../../../tmp/tmph_ypqpv4/enemy_ai/enemy_ai/EnemyTypes.ts
import Phaser8 from "phaser";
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
function clampFinite2(value, min, max, fallback) {
  if (!Number.isFinite(value)) return fallback;
  return Phaser8.Math.Clamp(value, min, max);
}

// ../../../../../tmp/tmph_ypqpv4/enemy_ai/enemy_ai/EnemyAI.ts
var EnemyAI = class {
  scene;
  options;
  pool;
  states = /* @__PURE__ */ new Map();
  target = null;
  difficulty = 1;
  elapsed = 0;
  disposed = false;
  constructor(scene, options) {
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
      classType: Phaser9.Physics.Arcade.Image,
      maxSize: this.options.maxEnemies,
      runChildUpdate: false
    });
  }
  setTarget(target) {
    this.target = target;
  }
  setDifficulty(level) {
    this.difficulty = clampFinite2(level, 0.5, 5, 1);
  }
  getDifficulty() {
    return this.difficulty;
  }
  getGroup() {
    return this.pool;
  }
  getActiveEnemies() {
    const alive = [];
    this.states.forEach((state, enemy) => {
      if (enemy.active && state.health > 0) alive.push(enemy);
    });
    return alive;
  }
  getEnemyKind(enemy) {
    const state = this.states.get(enemy);
    return state ? state.kind : null;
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
    if (enemy.body) enemy.body.enable = true;
    this.states.set(enemy, {
      kind,
      health,
      maxHealth: health,
      patrolOriginX: spawn.x,
      patrolOriginY: spawn.y,
      phase: Math.random() * Math.PI * 2,
      nextShotAt: this.elapsed + Phaser9.Math.Between(400, this.options.baseFireIntervalMs),
      aggro: false
    });
    return enemy;
  }
  spawnWave(rows, columns, startX, startY, spacingX = 92, spacingY = 78) {
    const spawned = [];
    const rowCount = Phaser9.Math.Clamp(Math.floor(rows), 1, 8);
    const columnCount = Phaser9.Math.Clamp(Math.floor(columns), 1, this.options.maxEnemies);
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
  damage(enemy, amount) {
    const state = this.states.get(enemy);
    if (!state || !enemy.active || !Number.isFinite(amount) || amount <= 0) return false;
    state.health -= Math.floor(amount);
    enemy.setData("health", state.health);
    if (state.health <= 0) {
      this.destroy(enemy);
      return true;
    }
    return false;
  }
  destroy(enemy) {
    const state = this.states.get(enemy);
    if (!state) return;
    this.states.delete(enemy);
    enemy.setData("health", 0);
    if (enemy.body) enemy.body.enable = false;
    enemy.setActive(false).setVisible(false);
    this.pool.killAndHide(enemy);
    this.options.onDestroyed?.(enemy);
  }
  update(time, delta) {
    if (this.disposed) return;
    this.elapsed = Math.max(this.elapsed, Number.isFinite(time) ? time : this.elapsed);
    const dt = clampFinite2(delta / 1e3, 0, 0.05, 0);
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
        destinationX = Phaser9.Math.Clamp(
          targetPoint.x + Math.sin(state.phase * 1.7) * 86,
          28,
          this.options.width - 28
        );
        destinationY = Math.min(state.patrolOriginY + 42, targetPoint.y - 150);
      }
      const maxSpeed = stats.speed * this.difficulty;
      const desiredVelocity = new Phaser9.Math.Vector2(destinationX - enemy.x, destinationY - enemy.y);
      if (desiredVelocity.length() > 1) desiredVelocity.setLength(maxSpeed);
      else desiredVelocity.set(0, 0);
      const body = enemy.body;
      body.velocity.x = Phaser9.Math.Linear(body.velocity.x, desiredVelocity.x, Math.min(1, dt * 3.5));
      body.velocity.y = Phaser9.Math.Linear(body.velocity.y, desiredVelocity.y, Math.min(1, dt * 3.5));
      if (state.aggro && targetPoint && this.elapsed >= state.nextShotAt) {
        this.options.onShoot?.(enemy, this.target);
        const interval = this.options.baseFireIntervalMs * stats.fireScale / this.difficulty;
        state.nextShotAt = this.elapsed + Math.max(280, interval * Phaser9.Math.FloatBetween(0.82, 1.18));
      }
    }
  }
  getTargetPoint() {
    const target = this.target;
    if (!target || !target.active) return null;
    return new Phaser9.Math.Vector2(target.x, target.y);
  }
  dispose() {
    if (this.disposed) return;
    this.disposed = true;
    for (const enemy of Array.from(this.states.keys())) {
      this.destroy(enemy);
    }
    this.states.clear();
    this.target = null;
  }
};

// ../../../../../tmp/tmph_ypqpv4/player_controller/player_controller/PlayerController.ts
import Phaser10 from "phaser";
var PlayerLogic = {
  clampToBounds(value, min, max) {
    if (max < min) return min;
    return Phaser10.Math.Clamp(value, min, max);
  },
  buildDirection(left, right, up, down) {
    const v = new Phaser10.Math.Vector2(Number(right) - Number(left), Number(down) - Number(up));
    if (v.lengthSq() > 0) v.normalize();
    return v;
  },
  nextAnimationState(current, isMoving, isFiring, damagedUntil, now) {
    if (current === "dead") return "dead";
    if (current === "damaged" && now < damagedUntil) return "damaged";
    if (isFiring) return "firing";
    return isMoving ? "moving" : "idle";
  },
  validPositive(value, name) {
    if (!Number.isFinite(value) || value <= 0) {
      throw new RangeError(`${name} must be a finite positive number.`);
    }
    return value;
  }
};
var PlayerController = class {
  sprite;
  thruster;
  cursors;
  keys;
  state = "idle";
  scene;
  speed;
  bounds;
  fireCooldownMs;
  onFire;
  fireElapsed = 0;
  damagedUntil = 0;
  destroyed = false;
  constructor(options) {
    const keyboard = options.scene.input.keyboard;
    if (!keyboard) {
      throw new Error("PlayerController requires an active keyboard input plugin.");
    }
    if (!options.scene.textures.exists("player_ship")) {
      throw new Error("The player_ship texture must be loaded before creating PlayerController.");
    }
    this.scene = options.scene;
    this.speed = PlayerLogic.validPositive(options.speed ?? 320, "speed");
    this.fireCooldownMs = PlayerLogic.validPositive(options.fireCooldownMs ?? 180, "fireCooldownMs");
    this.onFire = options.onFire;
    this.bounds = options.bounds ?? new Phaser10.Geom.Rectangle(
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
    options.scene.events.once(Phaser10.Scenes.Events.SHUTDOWN, this.destroy, this);
    options.scene.events.once(Phaser10.Scenes.Events.DESTROY, this.destroy, this);
  }
  update(delta) {
    if (this.destroyed || !this.sprite.active) return;
    const elapsed = Phaser10.Math.Clamp(Number.isFinite(delta) ? delta : 0, 0, 100);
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
    const direction = PlayerLogic.buildDirection(left, right, up, down);
    const isMoving = direction.lengthSq() > 0;
    if (isMoving) {
      this.sprite.setVelocity(direction.x * this.speed, direction.y * this.speed);
    } else {
      this.sprite.setVelocity(0, 0);
    }
    this.sprite.x = PlayerLogic.clampToBounds(
      this.sprite.x,
      this.bounds.left + this.sprite.displayWidth / 2,
      this.bounds.right - this.sprite.displayWidth / 2
    );
    this.sprite.y = PlayerLogic.clampToBounds(
      this.sprite.y,
      this.bounds.top + this.sprite.displayHeight / 2,
      this.bounds.bottom - this.sprite.displayHeight / 2
    );
    const firing = this.scene.input.keyboard?.addKey(Phaser10.Input.Keyboard.KeyCodes.SPACE).isDown;
    if (firing && this.fireElapsed >= this.fireCooldownMs) {
      this.fireElapsed = 0;
      this.onFire?.(this.sprite.x, this.sprite.y - this.sprite.displayHeight / 2);
      if (this.state !== "damaged") this.setState("firing");
    } else if (this.state !== "damaged") {
      this.setState(isMoving ? "moving" : "idle");
    }
    this.thruster.setPosition(this.sprite.x, this.sprite.y + this.sprite.displayHeight * 0.34);
    this.thruster.setVisible(isMoving);
    this.thruster.setAlpha(isMoving ? 0.75 + Math.random() * 0.25 : 0);
  }
  takeDamage(durationMs = 350) {
    if (this.destroyed || this.state === "dead") return;
    const duration = PlayerLogic.validPositive(durationMs, "durationMs");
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
};

// ../../../../../tmp/tmph_ypqpv4/powerup_system/systems/powerup_system/constants.ts
var POWERUP_TYPES = ["shield", "double_shot", "star"];
var DURATIONS = {
  shield: 1e4,
  double_shot: 12e3,
  star: 0
  // star is an instant score pickup, no duration
};
var DROP_FALL_SPEED = 90;
var DROP_FALL_SPEED_VARIANCE = 40;
var DROP_SPIN_SPEED = 90;
var DROP_LIFETIME_MS = 12e3;
var DROP_TEXTURES = {
  shield: "powerup_shield",
  double_shot: "powerup_bolt",
  star: "powerup_star"
};
function isPowerupType(value) {
  return typeof value === "string" && POWERUP_TYPES.includes(value);
}

// ../../../../../tmp/tmph_ypqpv4/powerup_system/systems/powerup_system/drops.ts
var DropSpawner = class {
  scene;
  group;
  constructor(scene, group) {
    this.scene = scene;
    this.group = group ?? scene.physics.add.group({
      allowGravity: false,
      runChildUpdate: false
    });
  }
  get drops() {
    return this.group;
  }
  spawn(x, y, type) {
    if (!isPowerupType(type)) return null;
    const px = Number.isFinite(x) ? Phaser.Math.Clamp(x, 0, Number(this.scene.scale?.width ?? 800)) : 0;
    const py = Number.isFinite(y) ? y : 0;
    const drop = this.group.create(px, py, DROP_TEXTURES[type]);
    if (!drop) return null;
    drop.setData("powerupType", type);
    drop.setData("spawnedAt", this.scene.time.now);
    drop.setDepth(4);
    const body = drop.body;
    body.allowGravity = false;
    const speed = DROP_FALL_SPEED + rng01(this.scene) * DROP_FALL_SPEED_VARIANCE;
    drop.setVelocityY(speed);
    if (typeof drop.setAngularVelocity === "function") {
      drop.setAngularVelocity((rng01(this.scene) - 0.5) * 2 * DROP_SPIN_SPEED);
    }
    drop.setCollideWorldBounds(false);
    return drop;
  }
  /** Removes drops that fell off-screen or outlived DROP_LIFETIME_MS. */
  cull(now) {
    const height = Number(this.scene.scale?.height ?? 600);
    let culled = 0;
    const children = this.group.getChildren();
    for (const drop of children) {
      const spawnedAt = Number(drop.getData("spawnedAt")) || 0;
      const offScreen = drop.y > height + 64 || drop.y < -128;
      const tooOld = now - spawnedAt > DROP_LIFETIME_MS;
      if (!drop.active || offScreen || tooOld) {
        drop.destroy();
        culled++;
      }
    }
    return culled;
  }
};
function rng01(scene) {
  const v = scene.rnd ? scene.rnd.frac() : Math.random();
  return Number.isFinite(v) ? v : Math.random();
}

// ../../../../../tmp/tmph_ypqpv4/powerup_system/systems/powerup_system/effects.ts
var SHIELD = "shield";
var DOUBLE_SHOT = "double_shot";
var PlayerEffects = class {
  shieldUntil = 0;
  doubleShotUntil = 0;
  scene;
  constructor(scene) {
    this.scene = scene ?? null;
  }
  /** Applies an upgrade at time `now` (ms). Returns true if state changed. */
  apply(type, now) {
    if (!isPowerupType(type)) return false;
    const duration = DURATIONS[type];
    if (duration <= 0) {
      return false;
    }
    const until = now + duration;
    if (type === SHIELD) {
      const changed = !this.shieldActive;
      this.shieldUntil = Math.max(this.shieldUntil, until);
      this.shieldActive = true;
      return changed;
    }
    if (type === DOUBLE_SHOT) {
      const changed = !this.doubleShotActive;
      this.doubleShotUntil = Math.max(this.doubleShotUntil, until);
      this.doubleShotActive = true;
      return changed;
    }
    return false;
  }
  /** Advances timers. Returns the list of effects that expired this tick. */
  update(now) {
    const expired = [];
    if (this.shieldActive && now >= this.shieldUntil) {
      this.shieldActive = false;
      this.shieldUntil = 0;
      expired.push(SHIELD);
    }
    if (this.doubleShotActive && now >= this.doubleShotUntil) {
      this.doubleShotActive = false;
      this.doubleShotUntil = 0;
      expired.push(DOUBLE_SHOT);
    }
    return expired;
  }
  hasShield() {
    return this.shieldActive;
  }
  hasDoubleShot() {
    return this.doubleShotActive;
  }
  /** Remaining milliseconds for a timed effect (0 if inactive). */
  remaining(type, now) {
    if (type === SHIELD) {
      return this.shieldActive ? Math.max(0, this.shieldUntil - now) : 0;
    }
    if (type === DOUBLE_SHOT) {
      return this.doubleShotActive ? Math.max(0, this.doubleShotUntil - now) : 0;
    }
    return 0;
  }
  /** Snapshot of active flags (useful for HUD rendering). */
  getState() {
    return {
      shieldActive: this.shieldActive,
      doubleShotActive: this.doubleShotActive
    };
  }
  /** Clears all active effects without firing expiry events. */
  reset() {
    this.shieldActive = false;
    this.shieldUntil = 0;
    this.doubleShotActive = false;
    this.doubleShotUntil = 0;
  }
};

// ../../../../../tmp/tmph_ypqpv4/ui_hud/systems/ui_hud/hud/CombatHud.ts
import Phaser11 from "phaser";

// ../../../../../tmp/tmph_ypqpv4/ui_hud/systems/ui_hud/constants.ts
var HUD = {
  FONT_FAMILY: "monospace",
  FONT_SIZE: 20,
  COLOR: "#ffffff",
  BEST_COLOR: "#ffd700",
  LIVES_COLOR: "#66ccff",
  WARNING_COLOR: "#ff4444",
  // Layout
  MARGIN_X: 16,
  MARGIN_Y: 12,
  LIFE_ICON_SPACING: 40,
  MAX_LIFE_ICONS: 5,
  // Score formatting
  SCORE_LABEL: "SCORE",
  BEST_LABEL: "BEST",
  SCORE_PADDING: 6,
  MAX_SCORE: 999999999,
  // hard cap — anything beyond this clamps (overflow guard)
  // Refresh timing: HUD text is only rewritten when a value actually changes,
  // and at most once per this many ms when driven from update().
  REFRESH_MIN_INTERVAL_MS: 100,
  // Storage
  BEST_SCORE_STORAGE_KEY: "voidrunner.bestScore"
};
var TITLE_SCREEN = {
  GAME_TITLE: "VOID RUNNER",
  SUBTITLE: "Squadrons inbound. Rocks drifting. Hold the line.",
  PROMPT: "PRESS SPACE OR CLICK TO START",
  CONTROLS: "WASD / ARROWS to steer   -   SPACE to fire",
  CREDITS: "Art & SFX: CC0 assets (Kenney-style pack)",
  BLINK_INTERVAL_MS: 600
};
var GAME_OVER_SCREEN = {
  TITLE: "GAME OVER",
  FINAL_SCORE_LABEL: "FINAL SCORE",
  BEST_LABEL: "BEST",
  NEW_BEST_LABEL: "NEW BEST SCORE!",
  PROMPT: "PRESS SPACE OR CLICK TO RETRY",
  BLINK_INTERVAL_MS: 600
};
var SCENE_KEYS = {
  PRELOADER: "preloader",
  MAIN_MENU: "main_menu",
  GAME: "game",
  GAME_OVER: "game_over"
};
function clampScore(value) {
  const n = typeof value === "number" ? value : Number(value);
  if (!Number.isFinite(n) || n < 0) return 0;
  return Math.min(Math.floor(n), HUD.MAX_SCORE);
}
function formatScore(value) {
  return clampScore(value).toString().padStart(HUD.SCORE_PADDING, "0");
}

// ../../../../../tmp/tmph_ypqpv4/ui_hud/systems/ui_hud/hud/CombatHud.ts
var CombatHud = class {
  scene;
  lives;
  score;
  best;
  lastRefresh = 0;
  dirty = true;
  scoreText;
  bestText;
  lifeIcons = [];
  storage;
  constructor(options) {
    this.scene = options.scene;
    this.storage = options.storage ?? (typeof localStorage !== "undefined" ? localStorage : { getItem: () => null, setItem: () => void 0 });
    this.score = clampScore(options.initialScore ?? 0);
    this.lives = Math.max(0, Math.floor(options.initialLives ?? 3));
    this.best = this.loadBest();
    const { MARGIN_X, MARGIN_Y } = HUD;
    this.scoreText = options.scene.add.text(MARGIN_X, MARGIN_Y, this.scoreLine()).setFontSize(HUD.FONT_SIZE).setFontFamily(HUD.FONT_FAMILY).setColor(HUD.COLOR).setDepth(100).setScrollFactor(0);
    this.bestText = options.scene.add.text(MARGIN_X, MARGIN_Y + HUD.FONT_SIZE + 6, this.bestLine()).setFontSize(HUD.FONT_SIZE).setFontFamily(HUD.FONT_FAMILY).setColor(HUD.BEST_COLOR).setDepth(100).setScrollFactor(0);
    this.renderLives();
    this.refresh();
    options.scene.events.once(Phaser11.Scenes.Events.SHUTDOWN, this.destroy, this);
    options.scene.events.once(Phaser11.Scenes.Events.DESTROY, this.destroy, this);
  }
  get currentScore() {
    return this.score;
  }
  get currentBest() {
    return this.best;
  }
  get currentLives() {
    return this.lives;
  }
  /** Add points (clamped against overflow). Marks HUD dirty. */
  addScore(points) {
    const before = this.score;
    this.score = clampScore(this.score + (Number.isFinite(points) ? points : 0));
    if (this.score !== before) this.dirty = true;
    if (this.score > this.best) {
      this.best = this.score;
      this.persistBest();
      this.dirty = true;
    }
    return this.score;
  }
  /** Remove one life; returns remaining lives (never below 0). */
  loseLife() {
    return this.setLives(this.lives - 1);
  }
  setLives(lives) {
    const next = Math.max(0, Math.min(Math.floor(lives), HUD.MAX_LIFE_ICONS));
    if (next !== this.lives) this.dirty = true;
    this.lives = next;
    return this.lives;
  }
  /** Reset for a new run; keeps best score. */
  reset(initialLives = 3, initialScore = 0) {
    this.lives = Math.max(0, Math.min(Math.floor(initialLives), HUD.MAX_LIFE_ICONS));
    this.score = clampScore(initialScore);
    this.dirty = true;
    this.refresh(true);
  }
  /** Frame-driven refresh with throttling; force=true bypasses the throttle. */
  update(time, force = false) {
    if (!this.dirty) return;
    if (!force && time - this.lastRefresh < HUD.REFRESH_MIN_INTERVAL_MS) return;
    this.lastRefresh = time;
    this.refresh(true);
  }
  /** Immediately rewrite all HUD elements. */
  refresh(force = false) {
    if (!force && !this.dirty) return;
    this.scoreText.setText(this.scoreLine());
    this.bestText.setText(this.bestLine());
    this.renderLives();
    this.dirty = false;
  }
  scoreLine() {
    return `${HUD.SCORE_LABEL} ${formatScore(this.score)}`;
  }
  bestLine() {
    return `${HUD.BEST_LABEL} ${formatScore(this.best)}`;
  }
  renderLives() {
    const target = this.lives;
    while (this.lifeIcons.length < target) {
      const icon = this.scene.add.image(
        this.scene.scale.width - HUD.MARGIN_X - HUD.LIFE_ICON_SPACING * this.lifeIcons.length,
        HUD.MARGIN_Y + 13,
        "hud_life"
      ).setOrigin(1, 0.5).setDepth(100).setScrollFactor(0);
      this.lifeIcons.push(icon);
    }
    while (this.lifeIcons.length > target) {
      this.lifeIcons.pop().destroy();
    }
    const warn = target > 0 && target <= 1;
    this.lifeIcons.forEach((icon) => icon.setTint(warn ? 16729156 : 16777215));
  }
  loadBest() {
    try {
      const raw = this.storage.getItem(HUD.BEST_SCORE_STORAGE_KEY);
      return clampScore(raw === null ? 0 : Number(raw));
    } catch {
      return 0;
    }
  }
  persistBest() {
    try {
      this.storage.setItem(HUD.BEST_SCORE_STORAGE_KEY, String(this.best));
    } catch {
    }
  }
  destroy() {
    this.scoreText.destroy();
    this.bestText.destroy();
    this.lifeIcons.forEach((icon) => icon.destroy());
    this.lifeIcons.length = 0;
  }
};

// ../../../../../tmp/tmph_ypqpv4/ui_hud/systems/ui_hud/scenes/GameOverScreen.ts
import Phaser12 from "phaser";
var GameOverScreen = class extends Phaser12.Scene {
  preload() {
    this.load.image("background_alt", "asset_manifest/assets/downloaded/background_alt/blue.png");
  }
  create(data) {
    this.restarting = false;
    this.finalScore = Math.max(0, Math.floor(Number(data?.finalScore) || 0));
    this.bestScore = Math.max(this.finalScore, Math.floor(Number(data?.bestScore) || 0));
    this.isNewBest = Boolean(data?.isNewBest);
    const { width, height } = this.scale;
    this.add.tileSprite(0, 0, width, height, "background_alt").setOrigin(0, 0).setDepth(-10).setAlpha(0.6);
    this.add.text(width / 2, height * 0.3, GAME_OVER_SCREEN.TITLE).setFontSize(52).setFontFamily("monospace").setColor(HUD.WARNING_COLOR).setOrigin(0.5).setDepth(10);
    this.add.text(width / 2, height * 0.46, `${GAME_OVER_SCREEN.FINAL_SCORE_LABEL}  ${formatScore(this.finalScore)}`).setFontSize(28).setFontFamily("monospace").setColor(HUD.COLOR).setOrigin(0.5).setDepth(10);
    const bestLine = this.isNewBest ? GAME_OVER_SCREEN.NEW_BEST_LABEL : `${GAME_OVER_SCREEN.BEST_LABEL}  ${formatScore(this.bestScore)}`;
    this.add.text(width / 2, height * 0.56, bestLine).setFontSize(this.isNewBest ? 26 : 22).setFontFamily("monospace").setColor(HUD.BEST_COLOR).setOrigin(0.5).setDepth(10);
    this.promptText = this.add.text(width / 2, height * 0.74, GAME_OVER_SCREEN.PROMPT).setFontSize(22).setFontFamily("monospace").setColor("#ffd700").setOrigin(0.5).setDepth(10);
    this.blinkTimer = this.time.addEvent({
      delay: GAME_OVER_SCREEN.BLINK_INTERVAL_MS,
      loop: true,
      callback: () => this.promptText.setVisible(!this.promptText.visible)
    });
    const keyboard = this.input.keyboard;
    if (keyboard) {
      keyboard.once("keydown-SPACE", this.restart, this);
    }
    this.input.once("pointerdown", this.restart, this);
  }
  update(time, delta) {
    const bob = Math.sin(time / 500) * 5;
    this.promptText.y = this.scale.height * 0.74 + bob;
    const enter = this.input.keyboard?.addKey(Phaser12.Input.Keyboard.KeyCodes.ENTER);
    if (!this.restarting && enter && Phaser12.Input.Keyboard.JustDown(enter)) {
      this.restart();
    }
  }
  finalScore = 0;
  bestScore = 0;
  isNewBest = false;
  promptText;
  blinkTimer;
  restarting = false;
  constructor() {
    super(SCENE_KEYS.GAME_OVER);
  }
  restart() {
    if (this.restarting) return;
    this.restarting = true;
    this.blinkTimer.remove();
    if (this.cache.audio.exists("sfx_lose")) {
      this.sound.play("sfx_lose");
    }
    this.scene.start(SCENE_KEYS.GAME);
  }
};

// ../../../../../tmp/tmph_ypqpv4/ui_hud/systems/ui_hud/scenes/TitleScreen.ts
import Phaser13 from "phaser";
var TitleScreen = class extends Phaser13.Scene {
  preload() {
    this.load.image("background", "asset_manifest/assets/downloaded/background/darkPurple.png");
  }
  create() {
    this.started = false;
    const { width, height } = this.scale;
    this.add.tileSprite(0, 0, width, height, "background").setOrigin(0, 0).setDepth(-10).setAlpha(0.85);
    this.add.text(width / 2, height * 0.28, TITLE_SCREEN.GAME_TITLE).setFontSize(56).setFontFamily("monospace").setColor("#66ccff").setOrigin(0.5).setDepth(10);
    this.add.text(width / 2, height * 0.42, TITLE_SCREEN.SUBTITLE).setFontSize(18).setFontFamily("monospace").setColor("#aaaaaa").setOrigin(0.5).setDepth(10);
    this.add.text(width / 2, height * 0.55, TITLE_SCREEN.CONTROLS).setFontSize(18).setFontFamily("monospace").setColor("#ffffff").setOrigin(0.5).setDepth(10);
    this.promptText = this.add.text(width / 2, height * 0.72, TITLE_SCREEN.PROMPT).setFontSize(24).setFontFamily("monospace").setColor("#ffd700").setOrigin(0.5).setDepth(10);
    this.add.text(width / 2, height - 16, TITLE_SCREEN.CREDITS).setFontSize(12).setFontFamily("monospace").setColor("#666666").setOrigin(0.5, 1).setDepth(10);
    this.blinkTimer = this.time.addEvent({
      delay: TITLE_SCREEN.BLINK_INTERVAL_MS,
      loop: true,
      callback: () => {
        this.promptText.setVisible(!this.promptText.visible);
      }
    });
    const keyboard = this.input.keyboard;
    if (keyboard) {
      keyboard.once("keydown-SPACE", this.startGame, this);
    }
    this.input.once("pointerdown", this.startGame, this);
  }
  update(time, delta) {
    const bob = Math.sin(time / 600) * 6;
    this.promptText.y = this.scale.height * 0.72 + bob;
    if (!this.started && this.input.keyboard?.checkDown(
      this.input.keyboard.addKey(Phaser13.Input.Keyboard.KeyCodes.ENTER)
    )) {
      this.startGame();
    }
  }
  promptText;
  blinkTimer;
  started = false;
  constructor() {
    super(SCENE_KEYS.MAIN_MENU);
  }
  startGame() {
    if (this.started) return;
    this.started = true;
    this.blinkTimer.remove();
    if (this.sound && this.cache.audio.exists("sfx_select")) {
      this.sound.play("sfx_select");
    }
    this.scene.start(SCENE_KEYS.GAME);
  }
};

// ../../../../../tmp/tmph_ypqpv4/ui_hud/systems/ui_hud/scenes/title_screen.ts
import Phaser15 from "phaser";

// ../../../../../tmp/tmph_ypqpv4/ui_hud/systems/ui_hud/hud/combat_hud.ts
import Phaser14 from "phaser";
var HUD_CONSTANTS = {
  /** Maximum representable score (overflow is clamped, never wraps). */
  SCORE_MAX: 999999999,
  /** Maximum simultaneous life icons rendered in the HUD. */
  LIVES_MAX: 5,
  /** Starting lives for a fresh run. */
  LIVES_START: 3,
  /** Minimum ms between non-forced HUD refreshes (refresh timing). */
  REFRESH_MS: 100,
  /** localStorage key for the persistent best score. */
  BEST_SCORE_KEY: "voidrunner.best_score",
  /** Score text template. */
  SCORE_LABEL: "SCORE",
  BEST_LABEL: "BEST",
  /** Font config for HUD text. */
  FONT_FAMILY: "Arial, sans-serif",
  FONT_SIZE: 20,
  FONT_COLOR: "#ffffff",
  /** Spacing between life icons. */
  LIFE_SPACING: 40
};

// ../../../../../tmp/tmph_ypqpv4/ui_hud/systems/ui_hud/scenes/title_screen.ts
var TitleScreenScene = class extends Phaser15.Scene {
  preload() {
    this.load.image("background", "asset_manifest/assets/downloaded/background/darkPurple.png");
    this.load.image("star_particle", "asset_manifest/assets/downloaded/star_particle/star1.png");
    this.load.image("player_ship", "asset_manifest/assets/downloaded/player_ship/playerShip1_blue.png");
    this.load.audio("sfx_select", "asset_manifest/assets/downloaded/sfx_select/sfx_twoTone.ogg");
  }
  create() {
    const { width, height } = this.scale;
    this.background = this.add.tileSprite(0, 0, width, height, "background").setOrigin(0, 0).setDepth(0);
    for (let i = 0; i < 24; i += 1) {
      const star = this.add.image(Phaser15.Math.Between(0, width), Phaser15.Math.Between(0, height), "star_particle").setDepth(1).setAlpha(Phaser15.Math.FloatBetween(0.2, 0.9)).setScale(Phaser15.Math.FloatBetween(0.2, 0.6));
      this.stars.push(star);
    }
    this.add.image(width / 2, height * 0.32, "player_ship").setDepth(2).setScale(1.4);
    const style = {
      fontFamily: HUD_CONSTANTS.FONT_FAMILY,
      color: "#ffffff"
    };
    this.add.text(width / 2, height * 0.5, "VOID RUNNER", { ...style, fontSize: "48px" }).setOrigin(0.5).setDepth(3);
    this.add.text(width / 2, height * 0.6, "WASD / Arrows to move \u2014 hold SPACE to fire", { ...style, fontSize: "16px" }).setOrigin(0.5).setDepth(3);
    this.promptText = this.add.text(width / 2, height * 0.72, "PRESS SPACE TO START", { ...style, fontSize: "22px" }).setOrigin(0.5).setDepth(3);
    const keyboard = this.input.keyboard;
    if (keyboard) {
      keyboard.once("keydown-SPACE", this.startGame, this);
    }
    this.input.once("pointerdown", this.startGame, this);
  }
  update(time, _delta) {
    if (this.background) {
      this.background.tilePositionY -= 0.6;
    }
    for (let i = 0; i < this.stars.length; i += 1) {
      const star = this.stars[i];
      star.y += 0.4 + i % 3 * 0.25;
      if (star.y > this.scale.height) star.y = 0;
      star.setAlpha(0.25 + 0.65 * Math.abs(Math.sin(time / 500 + i)));
    }
    if (this.promptText) {
      this.promptText.setAlpha(0.5 + 0.5 * Math.abs(Math.sin(time / 400)));
    }
  }
  background;
  stars = [];
  promptText;
  started = false;
  constructor() {
    super("main_menu");
  }
  startGame() {
    if (this.started) return;
    this.started = true;
    this.sound.play("sfx_select");
    this.scene.start("game");
  }
};

// ../../../../../tmp/tmph_ypqpv4/integration_pass/integration_pass/systems.ts
var TitleScreenScene2 = class extends TitleScreenScene {
  constructor(...args) {
    super(...args);
    this.sys.settings.key = "title_screen_scene";
  }
};
function createSystems(scene) {
  const sys = {};
  try {
    sys.combatSystem = new CombatSystem(scene);
  } catch (e) {
    console.error("[systems] CombatSystem failed", e);
  }
  try {
    sys.dropSpawner = new DropSpawner(scene);
  } catch (e) {
    console.error("[systems] DropSpawner failed", e);
  }
  try {
    sys.playerEffects = new PlayerEffects(scene);
  } catch (e) {
    console.error("[systems] PlayerEffects failed", e);
  }
  return sys;
}
var SIBLING_SCENES = {
  TitleScreenScene: "title_screen_scene"
};

// ../../../../../tmp/tmph_ypqpv4/integration_pass/integration_pass/glue.ts
import Phaser16 from "phaser";
var LIVES = 3;
var WAVES = 5;
var INVULNERABLE_MS = 1600;
var SHIP_SCALE = 0.6;
var runs = /* @__PURE__ */ new WeakMap();
var isShot = (o) => /^laser_/.test(o?.texture?.key || "");
function sorted(a, b, first) {
  return first(a) ? [a, b] : [b, a];
}
function boom(scene, x, y, scale = 0.9) {
  const fx = scene.add.image(x, y, "explosion").setDepth(20).setScale(scale * 0.4).setAngle(Phaser16.Math.Between(0, 359));
  scene.tweens.add({ targets: fx, scale, alpha: 0, duration: 380, ease: "Quad.out", onComplete: () => fx.destroy() });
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
function addScore(ctx, pts) {
  const run = runs.get(ctx);
  if (!run) return;
  run.hud.addScore(pts);
  ctx.state.score = run.hud.currentScore;
}
async function setup(ctx) {
  const { scene, width, height } = ctx;
  scene.physics.world.setBounds(0, 0, width, height);
  scene.physics.world.gravity.y = 0;
  scene.cameras.main.setBackgroundColor("#0b0820");
  const bg = scene.add.tileSprite(0, 0, width, height, "background").setOrigin(0).setDepth(-10);
  const stars = Array.from({ length: 26 }, () => scene.add.image(
    Phaser16.Math.Between(0, width),
    Phaser16.Math.Between(0, height),
    "star_particle"
  ).setDepth(-9).setScale(Phaser16.Math.FloatBetween(0.25, 0.7)).setAlpha(Phaser16.Math.FloatBetween(0.3, 0.9)));
  const sfx = new SfxPlayer({
    sound: scene.sound,
    exists: (key) => scene.cache.audio.exists(key)
  });
  const combat = ctx.sys.combatSystem;
  if (combat) {
    Object.assign(combat.options ?? {}, { playerFireInterval: 170, enemyFireInterval: 240, projectileSpeed: 620 });
  }
  const pc = new PlayerController({
    scene,
    x: width / 2,
    y: height - 60,
    speed: 360,
    bounds: new Phaser16.Geom.Rectangle(16, height * 0.45, width - 32, height * 0.55 - 8),
    fireCooldownMs: 170,
    onFire: (x, y) => {
      const run2 = runs.get(ctx);
      if (!run2 || run2.over) return;
      const shot = combat ? combat.firePlayer(run2.ship) : null;
      if (shot) run2.playerShots.push(shot);
      const doubled = ctx.sys.playerEffects ? ctx.sys.playerEffects.hasDoubleShot() : false;
      if (doubled) {
        const twin = scene.physics.add.image(x + 16, y, "laser_player").setDepth(5);
        twin.body.allowGravity = false;
        twin.setVelocity(0, -620);
        run2.playerShots.push(twin);
      }
      sfx.play("sfx_laser");
    }
  });
  const ship = pc.sprite;
  ship.setScale(SHIP_SCALE);
  ship.body.setSize(ship.width * 0.7, ship.height * 0.6, true);
  scene.cameras.main.stopFollow();
  scene.cameras.main.setScroll(0, 0);
  if (combat) combat.setPlayer(ship);
  const enemies = new EnemyAI(scene, {
    width,
    height,
    maxEnemies: 40,
    baseFireIntervalMs: 1900,
    onShoot: (enemy) => {
      const run2 = runs.get(ctx);
      if (!run2 || run2.over || run2.betweenWaves) return;
      const shot = combat ? combat.fireEnemy(enemy.x, enemy.y + enemy.displayHeight / 2, ship) : null;
      if (shot) {
        run2.enemyShots.push(shot);
        sfx.play("sfx_enemy_laser");
      }
    },
    onDestroyed: (enemy) => {
      const run2 = runs.get(ctx);
      if (!run2) return;
      const kind = run2.enemies.getEnemyKind(enemy);
      const pts = kind === "ufo" ? 2e3 : kind === "heavy" ? 300 : kind === "scout" ? 150 : 100;
      addScore(ctx, pts);
      boom(scene, enemy.x, enemy.y, kind === "ufo" ? 1.6 : 0.9);
      sfx.play("sfx_explode");
      if (ctx.sys.dropSpawner && (kind === "ufo" || Math.random() < 0.14)) {
        const type = ["bolt", "shield", "star"][Phaser16.Math.Between(0, 2)];
        ctx.sys.dropSpawner.spawn(enemy.x, enemy.y, type);
      }
    }
  });
  enemies.setTarget(ship);
  const meteors = scene.physics.add.group({ allowGravity: false });
  const bossShots = scene.physics.add.group({ allowGravity: false });
  const hud = new CombatHud({ scene, lives: LIVES });
  hud.reset(LIVES, 0);
  const shield = scene.add.image(ship.x, ship.y, "player_shield").setDepth(11).setScale(0.62).setVisible(false);
  const run = {
    pc,
    ship,
    enemies,
    combat,
    hud,
    sfx,
    boss: null,
    bossSprite: null,
    bossAlive: false,
    bossShots,
    meteors,
    playerShots: [],
    enemyShots: [],
    bg,
    stars,
    shield,
    wave: 0,
    invulnerableUntil: 0,
    nextMeteorAt: scene.time.now + 2500,
    betweenWaves: true,
    over: false
  };
  runs.set(ctx, run);
  ctx.state.score = 0;
  scene.events.once("boss:destroyed", () => {
    const r = runs.get(ctx);
    if (!r) return;
    r.bossAlive = false;
    r.boss = null;
    r.bossSprite = null;
    addScore(ctx, 5e3);
    banner(scene, "BOSS DOWN!", "#7dffb0");
  });
  nextWave(ctx);
}
function nextWave(ctx) {
  const run = runs.get(ctx);
  if (!run || run.over) return;
  const { scene, width } = ctx;
  run.wave += 1;
  run.betweenWaves = true;
  banner(scene, run.wave === WAVES ? "FINAL WAVE" : "WAVE " + run.wave);
  scene.time.delayedCall(1500, () => {
    if (!runs.has(ctx) || run.over) return;
    const rows = Math.min(2 + Math.floor(run.wave / 2), 4);
    const cols = Math.min(4 + run.wave, 8);
    run.enemies.setDifficulty(0.7 + run.wave * 0.12);
    const spawned = run.enemies.spawnWave(rows, cols, width / 2, 70, 84, 58);
    if (run.wave === WAVES) {
      const boss = new Mothership({
        scene,
        x: width / 2,
        y: 70,
        projectileGroup: run.bossShots,
        target: run.ship,
        maxHealth: 40
      });
      boss.setTarget(run.ship);
      run.boss = boss;
      run.bossAlive = true;
      const bs = boss.sprite ?? boss.image ?? boss.gameObject ?? null;
      run.bossSprite = bs && bs.active !== void 0 ? bs : null;
      banner(scene, "MOTHERSHIP INBOUND", "#ff8a8a");
    }
    spawned.forEach((e, i) => {
      const s = e.getData("kind") === "ufo" ? 0.9 : 0.55;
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
  const m = run.meteors.create(x ?? Phaser16.Math.Between(40, width - 40), y ?? -40, "meteor_" + size);
  m.setDepth(4).setData("size", size).setData("hp", size === "big" ? 3 : 1);
  m.setVelocity(Phaser16.Math.Between(-60, 60), Phaser16.Math.Between(90, 150));
  m.setAngularVelocity(Phaser16.Math.Between(-90, 90));
  m.body.setCircle(m.width * 0.4, m.width * 0.1, m.height / 2 - m.width * 0.4);
}
function hurt(ctx) {
  const run = runs.get(ctx);
  if (!run || run.over || ctx.scene.time.now < run.invulnerableUntil) return;
  const { scene } = ctx;
  const effects = ctx.sys.playerEffects;
  if (effects && effects.hasShield()) {
    effects.reset();
    run.shield.setVisible(false);
    run.invulnerableUntil = scene.time.now + 600;
    sfxPlay(run, "sfx_hurt");
    return;
  }
  const dead = run.combat ? run.combat.takeDamage(1) : false;
  run.hud.loseLife();
  ctx.state.score = run.hud.currentScore;
  run.invulnerableUntil = scene.time.now + INVULNERABLE_MS;
  run.pc.takeDamage(INVULNERABLE_MS);
  scene.cameras.main.shake(180, 8e-3);
  sfxPlay(run, "sfx_hurt");
  boom(scene, run.ship.x, run.ship.y, 0.7);
  if (dead || run.hud.currentLives <= 0) {
    run.over = true;
    if (run.boss) run.boss.cleanup();
    run.pc.kill();
    run.ship.setVisible(false);
    boom(scene, run.ship.x, run.ship.y, 1.8);
    sfxPlay(run, "sfx_lose");
    ctx.state.score = run.hud.currentScore;
    scene.time.delayedCall(1300, () => ctx.gameOver({ won: false }));
    return;
  }
  scene.tweens.add({ targets: run.ship, alpha: 0.25, yoyo: true, repeat: 6, duration: 110, onComplete: () => run.ship.setAlpha(1) });
}
function sfxPlay(run, key) {
  run.sfx.play(key);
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
      s.x = Phaser16.Math.Between(0, width);
    }
  }
  if (run.over) return;
  run.pc.update(delta);
  run.enemies.update(time, delta);
  if (run.combat) run.combat.update(time, delta);
  run.hud.update(time);
  if (run.boss) run.boss.update(time, delta);
  const effects = ctx.sys.playerEffects;
  if (effects) effects.update(time);
  run.shield.setPosition(run.ship.x, run.ship.y);
  run.shield.setVisible(!!(effects && effects.hasShield()));
  run.playerShots = run.playerShots.filter((p) => p.active);
  run.enemyShots = run.enemyShots.filter((p) => p.active);
  const live = run.enemies.getActiveEnemies();
  if (run.playerShots.length && live.length) {
    scene.physics.overlap(run.playerShots, live, (a, b) => {
      const [shot, enemy] = sorted(a, b, isShot);
      if (!shot.active || !enemy.active) return;
      shot.destroy();
      const hit = scene.add.image(shot.x, shot.y, "laser_hit").setDepth(21).setScale(0.6);
      scene.tweens.add({ targets: hit, alpha: 0, duration: 120, onComplete: () => hit.destroy() });
      run.enemies.damage(enemy, 1);
    });
  }
  if (run.playerShots.length && run.bossSprite && run.boss) {
    const bs = run.bossSprite;
    scene.physics.overlap(run.playerShots, bs, (a, b) => {
      const [shot, bossObj] = sorted(a, b, isShot);
      if (!shot.active) return;
      shot.destroy();
      const hit = scene.add.image(shot.x, shot.y, "laser_hit").setDepth(21).setScale(0.8);
      scene.tweens.add({ targets: hit, alpha: 0, duration: 120, onComplete: () => hit.destroy() });
      run.boss.takeDamage(1);
      sfxPlay(run, "sfx_explode");
    });
  }
  if (run.playerShots.length) {
    scene.physics.overlap(run.playerShots, run.meteors, (a, b) => {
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
      sfxPlay(run, "sfx_explode");
      addScore(ctx, m.getData("size") === "big" ? 80 : 40);
      if (m.getData("size") === "big") {
        spawnMeteor(ctx, "med", m.x - 14, m.y);
        spawnMeteor(ctx, "med", m.x + 14, m.y);
      }
      m.destroy();
    });
  }
  if (run.enemyShots.length) {
    scene.physics.overlap(run.ship, run.enemyShots, (a, b) => {
      const shot = a === run.ship ? b : a;
      if (!shot.active) return;
      shot.destroy();
      hurt(ctx);
    });
  }
  scene.physics.overlap(run.ship, run.bossShots, (a, b) => {
    const shot = a === run.ship ? b : a;
    if (!shot.active) return;
    shot.destroy();
    hurt(ctx);
  });
  if (live.length) {
    scene.physics.overlap(run.ship, live, (a, b) => {
      const enemy = a === run.ship ? b : a;
      if (!enemy.active || scene.time.now < run.invulnerableUntil) return;
      run.enemies.damage(enemy, 99);
      hurt(ctx);
    });
  }
  scene.physics.overlap(run.ship, run.meteors, (a, b) => {
    const m = a === run.ship ? b : a;
    if (!m.active || scene.time.now < run.invulnerableUntil) return;
    boom(scene, m.x, m.y, 0.8);
    m.destroy();
    hurt(ctx);
  });
  if (ctx.sys.dropSpawner) {
    scene.physics.overlap(run.ship, ctx.sys.dropSpawner.drops, (a, b) => {
      const p = a === run.ship ? b : a;
      if (!p.active) return;
      const key = p.texture.key;
      p.destroy();
      sfxPlay(run, "sfx_powerup");
      if (key === "powerup_shield") {
        if (effects) effects.apply("shield", time);
        banner(scene, "SHIELD", "#7dffb0");
      } else if (key === "powerup_bolt") {
        if (effects) effects.apply("bolt", time);
        banner(scene, "DOUBLE SHOT", "#7fd8ff");
      } else {
        addScore(ctx, 250);
      }
    });
    ctx.sys.dropSpawner.cull(time);
  }
  if (time >= run.nextMeteorAt) {
    spawnMeteor(ctx, Math.random() < 0.45 ? "big" : Math.random() < 0.5 ? "med" : "small");
    run.nextMeteorAt = time + Phaser16.Math.Between(2600, 4200) - run.wave * 200;
  }
  for (const o of run.meteors.getChildren()) if (o.active && o.y > height + 80) o.destroy();
  if (!run.betweenWaves && live.length === 0 && !run.bossAlive) {
    addScore(ctx, 500 * run.wave);
    if (run.wave >= WAVES) {
      run.over = true;
      ctx.state.score = run.hud.currentScore;
      banner(scene, "SECTOR CLEAR!", "#7dffb0");
      scene.time.delayedCall(1600, () => ctx.gameOver({ won: true }));
    } else {
      nextWave(ctx);
    }
  }
}

// ../../../../../tmp/tmph_ypqpv4/integration_pass/integration_pass/scenes/GameScene.ts
var OVERLAYS = [];
var GameScene = class extends Phaser17.Scene {
  ctx;
  ready = false;
  ended = false;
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
      if (!s || s.sys.settings.status >= Phaser17.Scenes.RUNNING) return res();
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

// ../../../../../tmp/tmph_ypqpv4/integration_pass/integration_pass/scenes/GameOverScene.ts
import Phaser18 from "phaser";
var GameOverScene = class extends Phaser18.Scene {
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
      best = Number(localStorage.getItem("void_runner_best")) || 0;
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

// ../../../../../tmp/tmph_ypqpv4/integration_pass/integration_pass/main.ts
var config = {
  type: Phaser19.AUTO,
  width: 960,
  height: 540,
  backgroundColor: "#1d2b53",
  pixelArt: true,
  physics: { default: "arcade", arcade: { gravity: { x: 0, y: 0 }, debug: false } },
  scale: { mode: Phaser19.Scale.FIT, autoCenter: Phaser19.Scale.CENTER_BOTH },
  scene: [class _ProsperStep0 extends PreloaderScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }, class _ProsperStep1 extends MainMenuScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }, class _ProsperStep2 extends GameScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }, class _ProsperStep3 extends GameOverScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }, class _ProsperStep4 extends TitleScreenScene2 { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }]
};
var game = window.game = new Phaser19.Game(config);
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
