// ../../../../../tmp/tmp_agb6k54/integration_pass/integration_pass/main.ts
import Phaser12 from "phaser";

// ../../../../../tmp/tmp_agb6k54/integration_pass/integration_pass/scenes/PreloaderScene.ts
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
    this.load.image("player_idle", "asset_manifest/assets/downloaded/player_idle/character_beige_idle.png");
    this.load.image("player_walk_a", "asset_manifest/assets/downloaded/player_walk_a/character_beige_walk_a.png");
    this.load.image("player_walk_b", "asset_manifest/assets/downloaded/player_walk_b/character_beige_walk_b.png");
    this.load.image("player_jump", "asset_manifest/assets/downloaded/player_jump/character_beige_jump.png");
    this.load.image("player_hit", "asset_manifest/assets/downloaded/player_hit/character_beige_hit.png");
    this.load.image("enemy_walk_a", "asset_manifest/assets/downloaded/enemy_walk_a/slime_normal_walk_a.png");
    this.load.image("enemy_walk_b", "asset_manifest/assets/downloaded/enemy_walk_b/slime_normal_walk_b.png");
    this.load.image("enemy_flat", "asset_manifest/assets/downloaded/enemy_flat/slime_normal_flat.png");
    this.load.image("background", "asset_manifest/assets/downloaded/background/background_color_hills.png");
    this.load.image("background_sky", "asset_manifest/assets/downloaded/background_sky/background_solid_sky.png");
    this.load.image("coin", "asset_manifest/assets/downloaded/coin/coin_gold.png");
    this.load.image("coin_side", "asset_manifest/assets/downloaded/coin_side/coin_gold_side.png");
    this.load.image("spikes", "asset_manifest/assets/downloaded/spikes/spikes.png");
    this.load.image("ground_top", "asset_manifest/assets/downloaded/ground_top/terrain_grass_block_top.png");
    this.load.image("ground_fill", "asset_manifest/assets/downloaded/ground_fill/terrain_grass_block_center.png");
    this.load.image("platform_left", "asset_manifest/assets/downloaded/platform_left/terrain_grass_horizontal_left.png");
    this.load.image("platform_mid", "asset_manifest/assets/downloaded/platform_mid/terrain_grass_horizontal_middle.png");
    this.load.image("platform_right", "asset_manifest/assets/downloaded/platform_right/terrain_grass_horizontal_right.png");
    this.load.image("hud_heart", "asset_manifest/assets/downloaded/hud_heart/hud_heart.png");
    this.load.image("hud_heart_empty", "asset_manifest/assets/downloaded/hud_heart_empty/hud_heart_empty.png");
    this.load.audio("sfx_jump", "asset_manifest/assets/downloaded/sfx_jump/sfx_jump.ogg");
    this.load.audio("sfx_coin", "asset_manifest/assets/downloaded/sfx_coin/sfx_coin.ogg");
    this.load.audio("sfx_hurt", "asset_manifest/assets/downloaded/sfx_hurt/sfx_hurt.ogg");
    this.load.audio("sfx_bump", "asset_manifest/assets/downloaded/sfx_bump/sfx_bump.ogg");
    this.load.audio("sfx_select", "asset_manifest/assets/downloaded/sfx_select/sfx_select.ogg");
    this.load.image("flag_a", "asset_manifest/assets/downloaded/flag_a/flag_green_a.png");
    this.load.image("flag_b", "asset_manifest/assets/downloaded/flag_b/flag_green_b.png");
  }
  create() {
    this.scene.start("main_menu");
  }
  update() {
  }
};

// ../../../../../tmp/tmp_agb6k54/integration_pass/integration_pass/scenes/MainMenuScene.ts
import Phaser2 from "phaser";
var MainMenuScene = class extends Phaser2.Scene {
  constructor() {
    super("main_menu");
  }
  preload() {
  }
  create() {
    const { width, height } = this.scale;
    this.cameras.main.setBackgroundColor("#1d2b53");
    this.add.text(width / 2, height / 2 - 60, "Slime Hopper 4", { fontSize: "40px", color: "#ffffff" }).setOrigin(0.5);
    this.add.text(width / 2, height / 2 + 20, "Press SPACE or click to play", { fontSize: "20px", color: "#ffec27" }).setOrigin(0.5);
    const go = () => this.scene.start("game");
    this.input.keyboard?.once("keydown-SPACE", go);
    this.input.keyboard?.once("keydown-ENTER", go);
    this.input.once("pointerdown", go);
    this.input.keyboard?.on("keydown-1", () => this.scene.start("game_over"));
  }
  update() {
  }
};

// ../../../../../tmp/tmp_agb6k54/integration_pass/integration_pass/scenes/GameScene.ts
import Phaser10 from "phaser";

// ../../../../../tmp/tmp_agb6k54/audio_system/systems/audio_system/AudioManager.ts
import Phaser3 from "phaser";

// ../../../../../tmp/tmp_agb6k54/audio_system/systems/audio_system/sfx.ts
var SFX_CONFIG = {
  jump: { key: "sfx_jump", path: "assets/audio/jump.wav", volume: 0.7, cooldownMs: 100, rate: 1 },
  double_jump: { key: "sfx_double_jump", path: "assets/audio/double_jump.wav", volume: 0.7, cooldownMs: 120, rate: 1 },
  land: { key: "sfx_land", path: "assets/audio/land.wav", volume: 0.5, cooldownMs: 80, rate: 1 },
  collect: { key: "sfx_collect", path: "assets/audio/collect.wav", volume: 0.8, cooldownMs: 50, rate: 1 },
  gem: { key: "sfx_gem", path: "assets/audio/gem.wav", volume: 0.8, cooldownMs: 50, rate: 1 },
  defeat: { key: "sfx_defeat", path: "assets/audio/defeat.wav", volume: 0.75, cooldownMs: 150, rate: 1 },
  stomp: { key: "sfx_stomp", path: "assets/audio/stomp.wav", volume: 0.75, cooldownMs: 150, rate: 1 },
  hit: { key: "sfx_hit", path: "assets/audio/hit.wav", volume: 0.6, cooldownMs: 300, rate: 1 },
  flag: { key: "sfx_flag", path: "assets/audio/flag.wav", volume: 0.9, cooldownMs: 500, rate: 1 },
  spike: { key: "sfx_spike", path: "assets/audio/spike.wav", volume: 0.6, cooldownMs: 300, rate: 1 }
};
var SfxCooldownManager = class {
  lastPlayed = /* @__PURE__ */ new Map();
  canPlay(key, now = Date.now()) {
    const def = SFX_CONFIG[key];
    if (!def) return false;
    const last = this.lastPlayed.get(def.key) ?? 0;
    return now - last >= def.cooldownMs;
  }
  markPlayed(key, now = Date.now()) {
    const def = SFX_CONFIG[key];
    if (!def) return;
    this.lastPlayed.set(def.key, now);
  }
  reset(key) {
    if (key) {
      const def = SFX_CONFIG[key];
      if (def) this.lastPlayed.delete(def.key);
    } else {
      this.lastPlayed.clear();
    }
  }
  getRemainingCooldown(key, now = Date.now()) {
    const def = SFX_CONFIG[key];
    if (!def) return 0;
    const last = this.lastPlayed.get(def.key) ?? 0;
    const elapsed = now - last;
    return Math.max(0, def.cooldownMs - elapsed);
  }
};
function isValidSfxKey(key) {
  return key in SFX_CONFIG;
}

// ../../../../../tmp/tmp_agb6k54/audio_system/systems/audio_system/music.ts
var MUSIC_CONFIG = {
  bgm_main: { key: "bgm_main", path: "assets/audio/bgm_main.mp3", volume: 0.5, loop: true, rate: 1 },
  bgm_menu: { key: "bgm_menu", path: "assets/audio/bgm_menu.mp3", volume: 0.45, loop: true, rate: 1 },
  bgm_win: { key: "bgm_win", path: "assets/audio/bgm_win.mp3", volume: 0.6, loop: false, rate: 1 }
};
function isValidMusicKey(key) {
  return key in MUSIC_CONFIG;
}

// ../../../../../tmp/tmp_agb6k54/audio_system/systems/audio_system/AudioManager.ts
var STORAGE_MUTE_KEY = "slime_hopper_audio_mute";
var STORAGE_VOLUME_KEY = "slime_hopper_audio_volumes";
var DEFAULT_MASTER = 1;
var DEFAULT_SFX = 0.8;
var DEFAULT_MUSIC = 0.5;
var AudioManager = class {
  scene = null;
  sound = null;
  cooldowns = new SfxCooldownManager();
  currentMusic = null;
  currentMusicKey = null;
  isMutedState = false;
  masterVolume = DEFAULT_MASTER;
  sfxVolume = DEFAULT_SFX;
  musicVolume = DEFAULT_MUSIC;
  isSupported = true;
  isLocked = true;
  constructor(scene, options) {
    if (scene) {
      this.attachScene(scene);
    }
    if (options) {
      if (typeof options.muted === "boolean") this.isMutedState = options.muted;
      if (typeof options.masterVolume === "number") this.masterVolume = this.clamp01(options.masterVolume);
      if (typeof options.sfxVolume === "number") this.sfxVolume = this.clamp01(options.sfxVolume);
      if (typeof options.musicVolume === "number") this.musicVolume = this.clamp01(options.musicVolume);
    }
    this.loadPersistedSettings();
    this.detectSupport();
  }
  attachScene(scene) {
    this.scene = scene;
    this.sound = scene.sound;
    this.detectSupport();
    this.applyMuteState();
    this.applyVolumeState();
    if (this.sound && this.sound.locked) {
      this.isLocked = true;
      this.sound.once(Phaser3.Sound.Events.UNLOCKED, () => {
        this.isLocked = false;
      });
    } else {
      this.isLocked = false;
    }
  }
  detectSupport() {
    try {
      if (!this.sound) {
        this.isSupported = true;
        return;
      }
      const noAudio = this.sound.noAudio;
      const locked = this.sound.locked;
      if (noAudio === true) {
        this.isSupported = false;
      } else {
        this.isSupported = true;
      }
      if (typeof window !== "undefined" && !window.AudioContext && !window.webkitAudioContext) {
      }
    } catch {
      this.isSupported = false;
    }
  }
  /** Preload all audio assets. Call from Scene.preload() */
  preloadAssets(scene) {
    try {
      for (const key of Object.keys(SFX_CONFIG)) {
        const def = SFX_CONFIG[key];
        if (!scene.cache.audio.exists(def.key)) {
          scene.load.audio(def.key, [def.path]);
        }
      }
      for (const key of Object.keys(MUSIC_CONFIG)) {
        const def = MUSIC_CONFIG[key];
        if (!scene.cache.audio.exists(def.key)) {
          scene.load.audio(def.key, [def.path]);
        }
      }
      scene.load.on(Phaser3.Loader.Events.FILE_LOAD_ERROR, (file) => {
        console.warn(`[AudioManager] Failed to load audio: ${file.key}, degrading gracefully`);
      });
    } catch (e) {
      console.warn("[AudioManager] preloadAssets failed, degrading gracefully", e);
      this.isSupported = false;
    }
  }
  /** Play SFX with cooldown throttling and graceful degradation */
  playSfx(key, config2) {
    if (!key || typeof key !== "string") return false;
    const sanitized = key.trim().toLowerCase();
    if (!isValidSfxKey(sanitized)) {
      console.warn(`[AudioManager] Invalid SFX key: ${key}`);
      return false;
    }
    const sfxKey = sanitized;
    if (!this.cooldowns.canPlay(sfxKey)) {
      return false;
    }
    if (!this.isSupported || this.isMutedState || !this.sound) {
      this.cooldowns.markPlayed(sfxKey);
      return false;
    }
    if (this.isLocked) {
      this.cooldowns.markPlayed(sfxKey);
      return false;
    }
    try {
      const def = SFX_CONFIG[sfxKey];
      if (this.scene && !this.scene.cache.audio.exists(def.key)) {
        console.warn(`[AudioManager] SFX not loaded: ${def.key}`);
        this.cooldowns.markPlayed(sfxKey);
        return false;
      }
      const vol = this.clamp01(config2?.volume ?? def.volume) * this.sfxVolume * this.masterVolume;
      const rate = config2?.rate ?? def.rate;
      this.sound.play(def.key, {
        volume: this.isMutedState ? 0 : vol,
        rate,
        detune: config2?.detune ?? 0
      });
      this.cooldowns.markPlayed(sfxKey);
      return true;
    } catch (e) {
      console.warn(`[AudioManager] playSfx error for ${key}`, e);
      this.cooldowns.markPlayed(sfxKey);
      return false;
    }
  }
  /** Play background music, stopping previous track */
  playMusic(key, opts) {
    if (!key || typeof key !== "string") return false;
    const sanitized = key.trim().toLowerCase();
    if (!isValidMusicKey(sanitized)) {
      console.warn(`[AudioManager] Invalid music key: ${key}`);
      return false;
    }
    const musicKey = sanitized;
    if (!this.isSupported || !this.sound) {
      this.currentMusicKey = musicKey;
      return false;
    }
    try {
      const def = MUSIC_CONFIG[musicKey];
      if (this.scene && !this.scene.cache.audio.exists(def.key)) {
        console.warn(`[AudioManager] Music not loaded: ${def.key}`);
        return false;
      }
      if (this.currentMusicKey === musicKey && this.currentMusic && this.currentMusic.isPlaying) {
        return true;
      }
      this.stopMusic(opts?.fadeMs ? opts.fadeMs : 0);
      const vol = this.clamp01(opts?.volume ?? def.volume) * this.musicVolume * this.masterVolume;
      const loop = opts?.loop ?? def.loop;
      const music = this.sound.add(def.key, {
        volume: this.isMutedState ? 0 : vol,
        loop,
        rate: def.rate
      });
      music.play();
      this.currentMusic = music;
      this.currentMusicKey = musicKey;
      if (this.isLocked && this.sound) {
        this.sound.once(Phaser3.Sound.Events.UNLOCKED, () => {
          try {
            music.play();
          } catch {
          }
        });
      }
      return true;
    } catch (e) {
      console.warn(`[AudioManager] playMusic error for ${key}`, e);
      return false;
    }
  }
  stopMusic(fadeMs = 0) {
    if (!this.currentMusic) return;
    try {
      if (fadeMs > 0 && this.sound) {
        const music = this.currentMusic;
        if (this.scene && this.scene.tweens) {
          this.scene.tweens.add({
            targets: music,
            volume: 0,
            duration: fadeMs,
            onUpdate: () => {
              try {
                music.setVolume(music.volume);
              } catch {
              }
            },
            onComplete: () => {
              try {
                music.stop();
              } catch {
              }
            }
          });
        } else {
          music.stop();
        }
      } else {
        this.currentMusic.stop();
      }
    } catch (e) {
      console.warn("[AudioManager] stopMusic error", e);
    } finally {
      this.currentMusic = null;
      this.currentMusicKey = null;
    }
  }
  pauseMusic() {
    try {
      const m = this.currentMusic;
      if (m && m.pause && m.isPlaying) m.pause();
    } catch {
    }
  }
  resumeMusic() {
    if (this.isMutedState || !this.isSupported) return;
    try {
      const m = this.currentMusic;
      if (m && m.resume && m.isPaused) m.resume();
      else if (this.currentMusicKey) this.playMusic(this.currentMusicKey);
    } catch {
    }
  }
  toggleMute() {
    this.setMuted(!this.isMutedState);
    return this.isMutedState;
  }
  setMuted(muted) {
    const next = Boolean(muted);
    this.isMutedState = next;
    this.applyMuteState();
    this.persistSettings();
  }
  isMuted() {
    return this.isMutedState;
  }
  setMasterVolume(v) {
    this.masterVolume = this.clamp01(v);
    this.applyVolumeState();
    this.persistSettings();
  }
  setSfxVolume(v) {
    this.sfxVolume = this.clamp01(v);
    this.applyVolumeState();
    this.persistSettings();
  }
  setMusicVolume(v) {
    this.musicVolume = this.clamp01(v);
    this.applyVolumeState();
    this.persistSettings();
  }
  getVolumes() {
    return { master: this.masterVolume, sfx: this.sfxVolume, music: this.musicVolume };
  }
  getCurrentMusicKey() {
    return this.currentMusicKey;
  }
  isAudioSupported() {
    return this.isSupported;
  }
  /** For UI HUD: returns persisted mute state */
  getMuteState() {
    return this.isMutedState;
  }
  applyMuteState() {
    try {
      if (!this.sound) return;
      this.sound.mute = this.isMutedState;
      if (this.currentMusic) {
        const m = this.currentMusic;
        if (m.setMute) m.setMute(this.isMutedState);
        else if (this.currentMusicKey) {
          const def = MUSIC_CONFIG[this.currentMusicKey];
          const vol = def.volume * this.musicVolume * this.masterVolume;
          m.setVolume(this.isMutedState ? 0 : vol);
        }
      }
    } catch {
    }
  }
  applyVolumeState() {
    try {
      if (!this.sound) return;
      this.sound.volume = this.masterVolume;
      if (this.currentMusic && this.currentMusicKey && !this.isMutedState) {
        const def = MUSIC_CONFIG[this.currentMusicKey];
        const vol = def.volume * this.musicVolume * this.masterVolume;
        this.currentMusic.setVolume(vol);
      }
    } catch {
    }
  }
  clamp01(v) {
    if (typeof v !== "number" || isNaN(v)) return 0;
    return Math.max(0, Math.min(1, v));
  }
  loadPersistedSettings() {
    try {
      if (typeof window === "undefined" || !window.localStorage) return;
      const muteRaw = window.localStorage.getItem(STORAGE_MUTE_KEY);
      if (muteRaw !== null) {
        this.isMutedState = muteRaw === "true";
      }
      const volRaw = window.localStorage.getItem(STORAGE_VOLUME_KEY);
      if (volRaw) {
        const parsed = JSON.parse(volRaw);
        if (typeof parsed.masterVolume === "number") this.masterVolume = this.clamp01(parsed.masterVolume);
        if (typeof parsed.sfxVolume === "number") this.sfxVolume = this.clamp01(parsed.sfxVolume);
        if (typeof parsed.musicVolume === "number") this.musicVolume = this.clamp01(parsed.musicVolume);
      }
    } catch {
    }
  }
  persistSettings() {
    try {
      if (typeof window === "undefined" || !window.localStorage) return;
      window.localStorage.setItem(STORAGE_MUTE_KEY, String(this.isMutedState));
      const payload = {
        muted: this.isMutedState,
        masterVolume: this.masterVolume,
        sfxVolume: this.sfxVolume,
        musicVolume: this.musicVolume
      };
      window.localStorage.setItem(STORAGE_VOLUME_KEY, JSON.stringify(payload));
    } catch {
    }
  }
  /** Cleanup on scene shutdown */
  destroy() {
    try {
      this.stopMusic();
    } catch {
    }
    this.cooldowns.reset();
    this.scene = null;
    this.sound = null;
  }
  /** Expose cooldown manager for testing */
  getCooldownManager() {
    return this.cooldowns;
  }
};

// ../../../../../tmp/tmp_agb6k54/collectible_system/systems/collectible_system/Gem.ts
var Gem = class {
  constructor(opts) {
    this.opts = opts;
    const cfg = opts.config;
    this.id = opts.id;
    this.sprite = opts.scene.physics.add.staticImage(opts.x, opts.y, cfg.gem.textureKey);
    this.sprite.setScale(cfg.gem.scale).setDepth(5).refreshBody();
    const body = this.sprite.body;
    body.setCircle(cfg.gem.bodyRadius, cfg.gem.bodyOffset, cfg.gem.bodyOffset);
    opts.scene.tweens.add({
      targets: this.sprite,
      y: this.sprite.y - cfg.gem.bobDistance,
      duration: cfg.gem.bobDurationMs,
      yoyo: true,
      repeat: -1,
      ease: "Sine.inOut"
    });
  }
  id;
  sprite;
  collected = false;
  // Play pickup feedback and destroy the gem. Returns the points awarded.
  collect() {
    if (this.collected) return 0;
    this.collected = true;
    const scene = this.opts.scene;
    const cfg = this.opts.config;
    const body = this.sprite.body;
    body.enable = false;
    scene.tweens.killTweensOf(this.sprite);
    scene.tweens.add({
      targets: this.sprite,
      y: this.sprite.y - cfg.gem.collectTween.risePixels,
      alpha: 0,
      render: { preserveDrawingBuffer: true },
    scale: cfg.gem.collectTween.endScale,
      duration: cfg.gem.collectTween.durationMs,
      onComplete: () => this.sprite.destroy()
    });
    return cfg.score.gemPoints;
  }
  destroy() {
    this.opts.scene.tweens.killTweensOf(this.sprite);
    this.sprite.destroy();
  }
};

// ../../../../../tmp/tmp_agb6k54/collectible_system/systems/collectible_system/save_handler.ts
var ID_PATTERN = /^gem_[A-Za-z0-9_-]{1,61}$/;
function isValidGemId(id, config2) {
  if (typeof id !== "string") return false;
  if (id.length > config2.maxIdLength) return false;
  return ID_PATTERN.test(id);
}
var SaveHandler = class {
  constructor(config2) {
    this.config = config2;
  }
  storageKey(levelId) {
    return `${this.config.save.storageKey}.${levelId}`;
  }
  save(state) {
    try {
      const payload = {
        schemaVersion: this.config.save.schemaVersion,
        levelId: state.levelId,
        collectedIds: state.collectedIds.filter((id) => isValidGemId(id, this.config)),
        score: Number.isFinite(state.score) ? Math.max(0, Math.floor(state.score)) : 0
      };
      window.localStorage.setItem(this.storageKey(state.levelId), JSON.stringify(payload));
    } catch {
    }
  }
  load(levelId) {
    try {
      const raw = window.localStorage.getItem(this.storageKey(levelId));
      if (!raw) return null;
      const parsed = JSON.parse(raw);
      if (typeof parsed !== "object" || parsed === null) return null;
      const obj = parsed;
      if (obj.schemaVersion !== this.config.save.schemaVersion) return null;
      if (typeof obj.levelId !== "string" || obj.levelId !== levelId) return null;
      if (!Array.isArray(obj.collectedIds)) return null;
      const seen = /* @__PURE__ */ new Set();
      const collectedIds = [];
      for (const id of obj.collectedIds) {
        if (isValidGemId(id, this.config) && !seen.has(id)) {
          seen.add(id);
          collectedIds.push(id);
        }
      }
      const score = typeof obj.score === "number" && Number.isFinite(obj.score) ? Math.max(0, Math.floor(obj.score)) : 0;
      return { schemaVersion: this.config.save.schemaVersion, levelId, collectedIds, score };
    } catch {
      return null;
    }
  }
  clear(levelId) {
    try {
      window.localStorage.removeItem(this.storageKey(levelId));
    } catch {
    }
  }
};

// ../../../../../tmp/tmp_agb6k54/collectible_system/systems/collectible_system/collectible_config.json
var collectible_config_default = {
  version: 1,
  gem: {
    textureKey: "coin",
    spinTextureKey: "coin_side",
    scale: 0.75,
    bodyRadius: 18,
    bodyOffset: 14,
    bobDistance: 6,
    bobDurationMs: 700,
    bobStaggerMs: 90,
    collectTween: {
      risePixels: 40,
      durationMs: 250,
      endScale: 1.1
    }
  },
  score: {
    gemPoints: 10,
    allGemsBonus: 250
  },
  audio: {
    collectSfxKey: "sfx_coin",
    collectVolume: 0.5
  },
  save: {
    storageKey: "slime-hopper.collectibles",
    schemaVersion: 1
  },
  idPrefix: "gem_",
  maxIdLength: 64
};

// ../../../../../tmp/tmp_agb6k54/collectible_system/systems/collectible_system/CollectibleManager.ts
var CollectibleManager = class {
  constructor(scene, spawnPoints, levelId, events = {}) {
    this.scene = scene;
    this.levelId = levelId;
    this.events = events;
    this.config = collectible_config_default;
    this.group = scene.physics.add.staticGroup();
    this.saveHandler = new SaveHandler(this.config);
    let index = 0;
    for (const p of spawnPoints) {
      const id = this.makeId(p.id, index);
      const gem = new Gem({ scene, x: p.x, y: p.y, id, config: this.config });
      this.group.add(gem.sprite);
      this.gems.set(id, gem);
      index++;
    }
    this.total = this.gems.size;
    this.restore();
  }
  config;
  group;
  total;
  saveHandler;
  gems = /* @__PURE__ */ new Map();
  collectedIds = /* @__PURE__ */ new Set();
  score = 0;
  allCollectedFired = false;
  makeId(rawId, index) {
    const candidate = rawId ?? `${this.config.idPrefix}${index}`;
    return isValidGemId(candidate, this.config) ? candidate : `${this.config.idPrefix}${index}`;
  }
  // Re-apply a previous session's collected gems (persistence).
  restore() {
    const saved = this.saveHandler.load(this.levelId);
    if (!saved) return;
    for (const id of saved.collectedIds) {
      const gem = this.gems.get(id);
      if (gem && !gem.collected) {
        gem.collect();
        this.collectedIds.add(id);
      }
    }
    this.score = Math.min(saved.score, this.collectedIds.size * this.config.score.gemPoints);
    this.persist();
  }
  // Wire player overlap; call once after the player sprite exists.
  attach(player2) {
    this.scene.physics.add.overlap(player2, this.group, (_p, obj) => {
      const sprite = obj;
      const gem = this.findBySprite(sprite);
      if (gem) this.collect(gem.id);
    });
  }
  findBySprite(sprite) {
    for (const gem of this.gems.values()) {
      if (gem.sprite === sprite) return gem;
    }
    return void 0;
  }
  // Collect a gem by ID. IDs are validated against the spawn registry so
  // arbitrary/foreign IDs cannot inflate the score.
  collect(id) {
    const gem = this.gems.get(id);
    if (!gem || gem.collected || this.collectedIds.has(id)) return false;
    const points = gem.collect();
    this.collectedIds.add(id);
    this.score += points;
    if (this.scene.sound && this.scene.cache.audio.exists(this.config.audio.collectSfxKey)) {
      this.scene.sound.play(this.config.audio.collectSfxKey, { volume: this.config.audio.collectVolume });
    }
    this.persist();
    this.events.onCollect?.({
      id,
      gemCount: this.collectedIds.size,
      total: this.total,
      score: this.score,
      points
    });
    if (this.collectedIds.size >= this.total && this.total > 0 && !this.allCollectedFired) {
      this.allCollectedFired = true;
      this.score += this.config.score.allGemsBonus;
      this.persist();
      this.events.onAllCollected?.({
        gemCount: this.collectedIds.size,
        total: this.total,
        score: this.score
      });
    }
    return true;
  }
  persist() {
    this.saveHandler.save({
      schemaVersion: this.config.save.schemaVersion,
      levelId: this.levelId,
      collectedIds: [...this.collectedIds],
      score: this.score
    });
  }
  get gemCount() {
    return this.collectedIds.size;
  }
  get currentScore() {
    return this.score;
  }
  get allCollected() {
    return this.total > 0 && this.collectedIds.size >= this.total;
  }
  // Reset for a fresh run (level restart).
  reset() {
    for (const gem of this.gems.values()) {
      if (gem.collected) {
        const scene = this.scene;
        const sprite = gem.sprite;
        if (sprite.active) {
          scene.tweens.killTweensOf(sprite);
          sprite.destroy();
        }
      }
    }
    this.gems.clear();
    this.collectedIds.clear();
    this.score = 0;
    this.allCollectedFired = false;
    this.saveHandler.clear(this.levelId);
  }
  destroy() {
    for (const gem of this.gems.values()) gem.destroy();
    this.gems.clear();
  }
};

// ../../../../../tmp/tmp_agb6k54/enemy_system/systems/enemy_system/Beetle.ts
var DEFAULTS = { speed: 80, scale: 0.8 };
var Beetle = class {
  sprite;
  minX;
  maxX;
  speed;
  squashed = false;
  constructor(scene, cfg) {
    const speed = typeof cfg.speed === "number" && cfg.speed > 0 ? cfg.speed : DEFAULTS.speed;
    const scale = typeof cfg.scale === "number" && cfg.scale > 0 ? cfg.scale : DEFAULTS.scale;
    this.speed = speed;
    this.minX = Math.min(cfg.minX, cfg.maxX);
    this.maxX = Math.max(cfg.minX, cfg.maxX);
    const key = scene.textures.exists("enemy_walk_a") ? "enemy_walk_a" : "enemy_flat";
    this.sprite = scene.physics.add.sprite(cfg.x, cfg.y, key);
    this.sprite.setScale(scale).setDepth(8);
    const body = this.sprite.body;
    body.setSize(52, 36).setOffset(6, 28);
    body.setVelocityX(-speed);
    if (scene.textures.exists("enemy_walk_a") && scene.textures.exists("enemy_walk_b")) {
      if (!scene.anims.exists("enemy_walk")) {
        scene.anims.create({
          key: "enemy_walk",
          frames: [
            { key: "enemy_walk_a" },
            { key: "enemy_walk_b" }
          ],
          frameRate: 6,
          repeat: -1
        });
      }
      this.sprite.play("enemy_walk");
    }
  }
  /** Patrol AI: reverse direction at patrol bounds or when blocked by walls. */
  update() {
    if (this.squashed || !this.sprite.active) return;
    const body = this.sprite.body;
    if (!body.enable) return;
    if (this.sprite.x <= this.minX || body.blocked.left) body.setVelocityX(this.speed);
    else if (this.sprite.x >= this.maxX || body.blocked.right) body.setVelocityX(-this.speed);
    this.sprite.setFlipX(body.velocity.x > 0);
  }
  /** True if the player is landing on this beetle from above (a stomp). */
  isStompedBy(playerBody) {
    const eb = this.sprite.body;
    return playerBody.velocity.y > 0 && playerBody.bottom - eb.top < 22;
  }
  /** Squash the beetle: disable its body, show the flat frame, fade out. */
  squash(scene) {
    if (this.squashed) return;
    this.squashed = true;
    const body = this.sprite.body;
    body.enable = false;
    this.sprite.anims.stop();
    if (scene.textures.exists("enemy_flat")) this.sprite.setTexture("enemy_flat");
    if (scene.textures.exists("sfx_bump")) scene.sound.play("sfx_bump");
    scene.tweens.add({
      targets: this.sprite,
      alpha: 0,
      delay: 350,
      duration: 300,
      onComplete: () => this.sprite.destroy()
    });
  }
  destroy() {
    if (this.sprite.active) this.sprite.destroy();
  }
};

// ../../../../../tmp/tmp_agb6k54/enemy_system/systems/enemy_system/Spike.ts
var Spike = class {
  sprite;
  constructor(scene, cfg) {
    const scale = typeof cfg.scale === "number" && cfg.scale > 0 ? cfg.scale : 1;
    this.sprite = scene.physics.add.staticSprite(cfg.x, cfg.y, "spikes");
    this.sprite.setScale(scale).setDepth(6).refreshBody();
    const body = this.sprite.body;
    body.setSize(Math.floor(48 * scale), Math.floor(28 * scale));
    body.updateFromGameObject();
  }
  destroy() {
    if (this.sprite.active) this.sprite.destroy();
  }
};

// ../../../../../tmp/tmp_agb6k54/enemy_system/systems/enemy_system/enemy_config.json
var enemy_config_default = {
  beetle: {
    speed: 80,
    scale: 0.8,
    stompPoints: 50
  },
  spike: {
    scale: 1
  }
};

// ../../../../../tmp/tmp_agb6k54/enemy_system/systems/enemy_system/EnemyManager.ts
function readConfig() {
  if (!enemy_config_default || typeof enemy_config_default !== "object") return {};
  return enemy_config_default;
}
var EnemyManager = class {
  constructor(scene) {
    this.scene = scene;
    this.beetleGroup = scene.physics.add.group({ allowGravity: true });
    this.spikeGroup = scene.physics.add.staticGroup();
    if (this.cfg.beetle && typeof this.cfg.beetle.stompPoints === "number") {
      this.stompPoints = this.cfg.beetle.stompPoints;
    }
  }
  beetleGroup;
  spikeGroup;
  beetles = [];
  spikes = [];
  hooks = null;
  stompPoints = 50;
  cfg = readConfig();
  /** Spawn a batch of enemies from (possibly malformed) level data. */
  spawn(defs) {
    if (!Array.isArray(defs)) return;
    for (const d of defs) {
      if (!d || typeof d.x !== "number" || typeof d.y !== "number") continue;
      if (d.type === "beetle") this.spawnBeetle(d);
      else if (d.type === "spike") this.spawnSpike(d);
    }
  }
  spawnBeetle(d) {
    const minX = typeof d.minX === "number" ? d.minX : d.x - 128;
    const maxX = typeof d.maxX === "number" ? d.maxX : d.x + 128;
    const beetle = new Beetle(this.scene, {
      x: d.x,
      y: d.y,
      minX,
      maxX,
      speed: typeof d.speed === "number" ? d.speed : this.cfg.beetle?.speed,
      scale: this.cfg.beetle?.scale
    });
    this.beetleGroup.add(beetle.sprite);
    this.beetles.push(beetle);
  }
  spawnSpike(d) {
    const spike = new Spike(this.scene, { x: d.x, y: d.y, scale: this.cfg.spike?.scale });
    this.spikeGroup.add(spike.sprite);
    this.spikes.push(spike);
  }
  /**
   * Wire collisions: beetles collide with solids; the player overlaps beetles
   * (stomp from above, hurt otherwise) and spikes (always hurt).
   */
  attach(playerSprite, solids, hooks) {
    this.hooks = hooks;
    this.scene.physics.add.collider(this.beetleGroup, solids);
    this.scene.physics.add.overlap(playerSprite, this.beetleGroup, (_p, e) => {
      const beetle = this.beetles.find((b) => b.sprite === e);
      if (!beetle || beetle.squashed || !beetle.sprite.active) return;
      const pb = playerSprite.body;
      if (beetle.isStompedBy(pb)) {
        beetle.squash(this.scene);
        pb.setVelocityY(-480);
        hooks.onStomp(this.stompPoints);
      } else {
        hooks.onPlayerHurt(beetle.sprite.x);
      }
    });
    this.scene.physics.add.overlap(playerSprite, this.spikeGroup, (_p, s) => {
      hooks.onPlayerHurt(s.x);
    });
  }
  /** Per-frame patrol AI for every live beetle. */
  update() {
    for (const b of this.beetles) b.update();
  }
  /** Clear everything (level restart). Sprites are pooled via Phaser groups. */
  clear() {
    for (const b of this.beetles) b.destroy();
    for (const s of this.spikes) s.destroy();
    this.beetles = [];
    this.spikes = [];
    this.hooks = null;
  }
  get stompedCount() {
    return this.beetles.filter((b) => b.squashed).length;
  }
};

// ../../../../../tmp/tmp_agb6k54/level_system/systems/level_system/EntityFactory.ts
import Phaser4 from "phaser";
var EntityFactory = class {
  constructor(scene, tileSize = 64) {
    this.scene = scene;
    this.tileSize = tileSize;
  }
  cx(col) {
    return col * this.tileSize + this.tileSize / 2;
  }
  cy(row) {
    return row * this.tileSize + this.tileSize / 2;
  }
  build(data) {
    const T = this.tileSize;
    const solids = this.scene.physics.add.staticGroup();
    const oneWay = this.scene.physics.add.staticGroup();
    const spikeGroup = this.scene.physics.add.staticGroup();
    const gems = this.scene.physics.add.group({ allowGravity: false, immovable: true });
    const enemies = this.scene.physics.add.group();
    for (const span of data.ground) {
      for (let col = span.from; col < span.to; col++) {
        solids.create(this.cx(col), this.cy(data.groundRow), "ground_top");
        for (let row = data.groundRow + 1; row < data.heightTiles; row++) {
          solids.create(this.cx(col), this.cy(row), "ground_fill");
        }
      }
    }
    for (const p of data.platforms) {
      for (let i = 0; i < p.len; i++) {
        const key = p.len === 1 ? "platform_mid" : i === 0 ? "platform_left" : i === p.len - 1 ? "platform_right" : "platform_mid";
        const tile = oneWay.create(this.cx(p.col + i), this.cy(p.row), key);
        const body = tile.body;
        body.setSize(T, Math.floor(T * 0.45)).setOffset(0, 0);
      }
    }
    for (const col of data.spikes) {
      const s = spikeGroup.create(this.cx(col), this.cy(data.groundRow - 1), "spikes");
      const body = s.body;
      body.setSize(Math.floor(T * 0.8), Math.floor(T * 0.4)).setOffset(Math.floor(T * 0.1), Math.floor(T * 0.6));
    }
    for (const g of data.gems) {
      const gem = this.scene.physics.add.sprite(this.cx(g.col), this.cy(g.row), "coin");
      gem.setDepth(5);
      const body = gem.body;
      if (body && typeof body.setAllowGravity === "function") {
        body.setAllowGravity(false);
      } else if (body) {
        body.allowGravity = false;
      }
      gem.setData("collected", false);
      gems.add(gem);
    }
    for (const e of data.enemies) {
      const beetle = this.scene.physics.add.sprite(this.cx(e.col), this.cy(data.groundRow - 1), "enemy_walk_a");
      beetle.setDepth(5);
      beetle.setData("minX", e.minCol * T);
      beetle.setData("maxX", (e.maxCol + 1) * T);
      beetle.setData("dir", 1);
      beetle.setVelocityX(80);
      beetle.body.setSize(T * 0.8, T * 0.6).setOffset(T * 0.1, T * 0.35);
      enemies.add(beetle);
    }
    const flag = this.scene.physics.add.staticSprite(this.cx(data.flag.col), this.cy(data.flag.row), "flag_a");
    flag.setDepth(5);
    const goalHeight = (data.flag.row + 1) * T;
    const goal = this.scene.add.zone(this.cx(data.flag.col), goalHeight / 2, Math.floor(T * 0.5), goalHeight);
    this.scene.physics.add.existing(goal, true);
    return {
      solids,
      oneWay,
      spikes: spikeGroup,
      gems,
      enemies,
      flag,
      goal,
      spawn: new Phaser4.Math.Vector2(this.cx(data.playerStart.col), this.cy(data.playerStart.row)),
      worldWidth: data.widthTiles * T,
      worldHeight: data.heightTiles * T
    };
  }
  /** Simple patrol update for beetles created by this factory. */
  updateEnemies(enemies, delta) {
    const step = 80 * delta / 1e3;
    enemies.getChildren().forEach((obj) => {
      const b = obj;
      const minX = b.getData("minX");
      const maxX = b.getData("maxX");
      let dir = b.getData("dir");
      if (b.x <= minX) dir = 1;
      else if (b.x >= maxX) dir = -1;
      b.setData("dir", dir);
      b.x += dir * step;
      b.setFlipX(dir < 0);
      const body = b.body;
      if (body) body.reset(b.x, b.y);
    });
  }
};

// ../../../../../tmp/tmp_agb6k54/level_system/systems/level_system/LevelManager.ts
import Phaser5 from "phaser";

// ../../../../../tmp/tmp_agb6k54/level_system/systems/level_system/MapLoader.ts
var MapLoader = class _MapLoader {
  constructor(tileSize = 64) {
    this.tileSize = tileSize;
  }
  cache = [];
  /** Load levels from a parsed JSON config object. Returns validated levels. */
  loadFromConfig(config2) {
    try {
      const parsed = this.parseConfig(config2);
      const levels = parsed.map((l) => this.validate(l));
      if (levels.length === 0) throw new Error("no levels in config");
      this.cache = levels;
      return levels;
    } catch (err) {
      console.error("[MapLoader] config parse failed, using fallback level:", err);
      this.cache = [_MapLoader.fallbackLevel()];
      return [...this.cache];
    }
  }
  /** Load levels from a raw JSON string. */
  loadFromJson(json) {
    let parsed;
    try {
      parsed = JSON.parse(json);
    } catch (err) {
      console.error("[MapLoader] invalid JSON:", err);
      this.cache = [_MapLoader.fallbackLevel()];
      return [...this.cache];
    }
    return this.loadFromConfig(parsed);
  }
  getLevels() {
    return this.cache.length ? [...this.cache] : [_MapLoader.fallbackLevel()];
  }
  parseConfig(config2) {
    if (config2 === null || typeof config2 !== "object") {
      throw new Error("config is not an object");
    }
    const cfg = config2;
    if (!Array.isArray(cfg.levels) || cfg.levels.length === 0) {
      throw new Error("config.levels missing or empty");
    }
    return cfg.levels.map((raw) => this.parseLevel(raw));
  }
  parseLevel(raw) {
    if (raw === null || typeof raw !== "object") throw new Error("level entry is not an object");
    const l = raw;
    const num = (v, name) => {
      const n = Number(v);
      if (!Number.isFinite(n)) throw new Error(`level field "${name}" is not a finite number`);
      return n;
    };
    const int = (v, name) => {
      const n = num(v, name);
      if (!Number.isInteger(n)) throw new Error(`level field "${name}" is not an integer`);
      return n;
    };
    const spanArr = (v, name) => {
      if (!Array.isArray(v)) throw new Error(`level field "${name}" is not an array`);
      return v.map((s) => ({
        from: int(s.from, `${name}.from`),
        to: int(s.to, `${name}.to`)
      }));
    };
    const pointArr = (v, name) => {
      if (!Array.isArray(v)) throw new Error(`level field "${name}" is not an array`);
      return v.map((p) => ({
        col: int(p.col, `${name}.col`),
        row: int(p.row, `${name}.row`)
      }));
    };
    return {
      name: typeof l.name === "string" && l.name.length > 0 ? l.name.slice(0, 64) : "Unnamed",
      widthTiles: int(l.widthTiles, "widthTiles"),
      heightTiles: int(l.heightTiles, "heightTiles"),
      groundRow: int(l.groundRow, "groundRow"),
      ground: spanArr(l.ground, "ground"),
      platforms: Array.isArray(l.platforms) ? l.platforms.map((p) => ({
        row: int(p.row, "platforms.row"),
        col: int(p.col, "platforms.col"),
        len: int(p.len, "platforms.len")
      })) : [],
      spikes: Array.isArray(l.spikes) ? l.spikes.map((c) => int(c, "spikes")) : [],
      gems: pointArr(l.gems ?? l.coins, "gems"),
      enemies: Array.isArray(l.enemies) ? l.enemies.map((e) => ({
        col: int(e.col, "enemies.col"),
        minCol: int(e.minCol, "enemies.minCol"),
        maxCol: int(e.maxCol, "enemies.maxCol")
      })) : [],
      playerStart: {
        col: int(l.playerStart?.col, "playerStart.col"),
        row: int(l.playerStart?.row, "playerStart.row")
      },
      flag: {
        col: int(l.flag?.col, "flag.col"),
        row: int(l.flag?.row, "flag.row")
      }
    };
  }
  /** Throws on structurally broken or unwinnable layouts. */
  validate(level) {
    const { name } = level;
    if (level.widthTiles < 10 || level.widthTiles > 1e3) throw new Error(`${name}: bad widthTiles`);
    if (level.heightTiles < 5 || level.heightTiles > 100) throw new Error(`${name}: bad heightTiles`);
    if (level.groundRow <= 0 || level.groundRow >= level.heightTiles) throw new Error(`${name}: bad groundRow`);
    const sorted = [...level.ground].sort((a, b) => a.from - b.from);
    for (let i = 1; i < sorted.length; i++) {
      const gap = sorted[i].from - sorted[i - 1].to;
      if (gap > 3) throw new Error(`${name}: gap of ${gap} tiles at column ${sorted[i - 1].to}`);
    }
    const onGround = (col) => sorted.some((s) => col >= s.from && col < s.to);
    for (const c of level.spikes) {
      const span = sorted.find((s) => c >= s.from && c < s.to);
      if (!span) throw new Error(`${name}: spike at column ${c} is over a pit`);
      const nearPit = span.from > 0 && c - span.from < 3 || span.to < level.widthTiles && span.to - 1 - c < 3;
      if (nearPit) throw new Error(`${name}: spike at column ${c} within 3 tiles of a pit edge`);
    }
    for (const e of level.enemies) {
      const hit = level.spikes.find((c) => c >= e.minCol && c <= e.maxCol);
      if (hit !== void 0) throw new Error(`${name}: enemy patrol crosses spike column ${hit}`);
    }
    if (!onGround(level.playerStart.col) || !onGround(level.flag.col)) {
      throw new Error(`${name}: start and flag must stand on ground`);
    }
    return level;
  }
  /** Minimal guaranteed-playable level used when parsing fails. */
  static fallbackLevel() {
    return {
      name: "Safe Meadow (fallback)",
      widthTiles: 40,
      heightTiles: 9,
      groundRow: 7,
      ground: [{ from: 0, to: 40 }],
      platforms: [{ row: 5, col: 10, len: 3 }],
      spikes: [],
      gems: [
        { col: 5, row: 6 },
        { col: 10, row: 4 },
        { col: 11, row: 4 },
        { col: 12, row: 4 },
        { col: 20, row: 6 }
      ],
      enemies: [{ col: 25, minCol: 22, maxCol: 28 }],
      playerStart: { col: 2, row: 6 },
      flag: { col: 36, row: 6 }
    };
  }
};

// ../../../../../tmp/tmp_agb6k54/level_system/systems/level_system/LevelManager.ts
var SCENE_KEYS = {
  PRELOADER: "preloader",
  MAIN_MENU: "main_menu",
  GAME: "game",
  GAME_OVER: "game_over"
};
var LevelManager = class {
  constructor(scene, config2, tileSize = 64) {
    this.scene = scene;
    this.loader = new MapLoader(tileSize);
    this.levels = this.loader.loadFromConfig(config2);
    this.factory = new EntityFactory(scene, tileSize);
  }
  loader;
  factory = null;
  levels = [];
  levelIndex = 0;
  built = null;
  checkpoint = { levelIndex: 0, score: 0, lives: 3 };
  checkpointSaved = false;
  /** Load and build the current level. Returns built entity groups. */
  loadCurrentLevel() {
    return this.loadLevel(this.levelIndex);
  }
  loadLevel(index) {
    if (index < 0 || index >= this.levels.length) {
      console.error(`[LevelManager] level index ${index} out of range, falling back to level 0`);
      index = 0;
    }
    this.levelIndex = index;
    const data = this.levels[index];
    this.built = this.factory.build(data);
    this.scene.cameras.main.setBounds(0, 0, this.built.worldWidth, this.built.worldHeight);
    this.scene.physics.world.setBounds(0, 0, this.built.worldWidth, this.built.worldHeight + 256);
    return this.built;
  }
  getEntities() {
    return this.built;
  }
  getCurrentLevel() {
    return this.levels[this.levelIndex];
  }
  getLevelIndex() {
    return this.levelIndex;
  }
  getLevelCount() {
    return this.levels.length;
  }
  getSpawn() {
    return this.built ? this.built.spawn : new Phaser5.Math.Vector2(128, 384);
  }
  /** Save a checkpoint (respawn point) at the current progress. */
  saveCheckpoint(score, lives2) {
    this.checkpoint = { levelIndex: this.levelIndex, score, lives: lives2 };
    this.checkpointSaved = true;
  }
  getCheckpoint() {
    return { ...this.checkpoint };
  }
  hasCheckpoint() {
    return this.checkpointSaved;
  }
  /** Advance to the next level; returns false when the game is complete. */
  advanceLevel() {
    if (this.levelIndex + 1 >= this.levels.length) return false;
    this.levelIndex++;
    return true;
  }
  /** Transition to the game over scene, carrying final stats. */
  goToGameOver(finalScore, gemsCollected) {
    this.scene.scene.start(SCENE_KEYS.GAME_OVER, {
      score: finalScore,
      gems: gemsCollected,
      levelIndex: this.levelIndex
    });
  }
  /** Restart the game scene from the last checkpoint (or level 0). */
  restartFromCheckpoint() {
    this.levelIndex = this.checkpointSaved ? this.checkpoint.levelIndex : 0;
    this.scene.scene.start(SCENE_KEYS.GAME, {
      fromCheckpoint: true,
      score: this.checkpoint.score,
      lives: this.checkpoint.lives
    });
  }
  /** Per-frame update: patrol enemies built by the factory. */
  update(delta) {
    if (this.built) {
      this.factory.updateEnemies(this.built.enemies, delta);
    }
  }
  /** Tear down built entities (call on scene shutdown). */
  destroy() {
    if (this.built) {
      this.built.gems.clear(true, true);
      this.built.enemies.clear(true, true);
      this.built.solids.clear(true, true);
      this.built.oneWay.clear(true, true);
      this.built.spikes.clear(true, true);
      this.built.flag.destroy();
      this.built.goal.destroy();
      this.built = null;
    }
  }
};

// ../../../../../tmp/tmp_agb6k54/player_controller/systems/player_controller/PlayerController.ts
import Phaser6 from "phaser";

// ../../../../../tmp/tmp_agb6k54/player_controller/systems/player_controller/constants.ts
var PLAYER = {
  SCALE: 0.55,
  RUN_SPEED: 280,
  ACCEL: 2200,
  DRAG: 2600,
  JUMP_VELOCITY: -700,
  JUMP_CUT: 0.45,
  // fraction of upward velocity kept on early release
  COYOTE_MS: 90,
  // grace period to jump after leaving a ledge
  JUMP_BUFFER_MS: 120,
  // jump pressed slightly before landing still counts
  STOMP_BOUNCE: -480,
  HURT_KNOCKBACK_X: 260,
  HURT_KNOCKBACK_Y: -380,
  INVULNERABLE_MS: 1500,
  HURT_STUN_MS: 350,
  START_LIVES: 3,
  BODY_WIDTH: 64,
  BODY_HEIGHT: 96,
  BODY_OFFSET_X: 32,
  BODY_OFFSET_Y: 30,
  MAX_FALL_SPEED: 1200,
  WALK_ANIM_THRESHOLD: 20
};
var PLAYER_EVENTS = {
  JUMP: "player:jump",
  LAND: "player:land",
  DIE: "player:die",
  HURT: "player:hurt",
  COLLECT: "player:collect",
  STOMP: "player:stomp"
};
var DEPTH = {
  PLAYER: 10
};

// ../../../../../tmp/tmp_agb6k54/player_controller/systems/player_controller/input_schema.ts
var PADMAP = {
  left: [14],
  right: [15],
  jump: [0, 1]
};
function emptyActions() {
  return { left: false, right: false, jumpDown: false, jumpPressed: false };
}

// ../../../../../tmp/tmp_agb6k54/player_controller/systems/player_controller/animations.ts
var ANIMS = {
  PLAYER_WALK: "player_walk"
};
function createPlayerAnimations(scene) {
  if (scene.anims.exists(ANIMS.PLAYER_WALK)) return;
  scene.anims.create({
    key: ANIMS.PLAYER_WALK,
    frames: [
      { key: "player_walk_a" },
      { key: "player_walk_b" }
    ],
    frameRate: 10,
    repeat: -1
  });
}
function updatePlayerAnimation(sprite, state) {
  if (state.stunned) {
    sprite.anims.stop();
    if (sprite.texture.key !== "player_hit") sprite.setTexture("player_hit");
    return;
  }
  if (!state.onGround) {
    sprite.anims.stop();
    if (sprite.texture.key !== "player_jump") sprite.setTexture("player_jump");
    return;
  }
  if (Math.abs(state.speedX) > state.walkThreshold) {
    sprite.anims.play(ANIMS.PLAYER_WALK, true);
    return;
  }
  sprite.anims.stop();
  if (sprite.texture.key !== "player_idle") sprite.setTexture("player_idle");
}

// ../../../../../tmp/tmp_agb6k54/player_controller/systems/player_controller/PlayerController.ts
var PlayerController = class {
  constructor(scene, opts) {
    this.scene = scene;
    this.isCutscene = opts.isCutscene ?? (() => false);
    createPlayerAnimations(scene);
    this.sprite = scene.physics.add.sprite(opts.x, opts.y, "player_idle");
    this.sprite.setScale(PLAYER.SCALE).setDepth(DEPTH.PLAYER);
    const body = this.body;
    body.setSize(PLAYER.BODY_WIDTH, PLAYER.BODY_HEIGHT).setOffset(PLAYER.BODY_OFFSET_X, PLAYER.BODY_OFFSET_Y);
    body.setMaxVelocity(PLAYER.RUN_SPEED, PLAYER.MAX_FALL_SPEED);
    body.setDragX(PLAYER.DRAG);
    const kb = scene.input.keyboard;
    if (kb) {
      this.cursors = kb.createCursorKeys();
      this.keys = kb.addKeys("A,D,W,SPACE");
    } else {
      this.cursors = {};
      this.keys = {};
    }
    this.bindTouch();
  }
  sprite;
  events = new Phaser6.Events.EventEmitter();
  cursors;
  keys;
  touch = { left: false, right: false, jump: false, jumpEdge: false };
  lastGroundedAt = 0;
  jumpQueuedAt = -Infinity;
  jumping = false;
  wasOnGround = true;
  invulnerableUntil = 0;
  hurtUntil = 0;
  dead = false;
  isCutscene;
  cleanupFns = [];
  get body() {
    return this.sprite.body;
  }
  get invulnerable() {
    return this.scene.time.now < this.invulnerableUntil;
  }
  get isDead() {
    return this.dead;
  }
  get onGround() {
    return this.body.blocked.down || this.body.touching.down;
  }
  // Touch: hold left/right thirds of the screen to run, middle third to jump.
  bindTouch() {
    const input = this.scene.input;
    input.addPointer(1);
    const width = this.scene.scale.width / 3;
    const update = () => {
      this.touch.left = this.touch.right = false;
      let jump = false;
      for (const p of input.manager.pointers) {
        if (!p.isDown) continue;
        const third = p.x / width;
        if (third < 1) this.touch.left = true;
        else if (third >= 2) this.touch.right = true;
        else jump = true;
      }
      if (jump && !this.touch.jump) this.touch.jumpEdge = true;
      this.touch.jump = jump;
    };
    const events = [
      ["pointerdown", update],
      ["pointerup", update],
      ["pointermove", update]
    ];
    for (const [name, fn] of events) {
      input.on(name, fn);
      this.cleanupFns.push(() => input.off(name, fn));
    }
  }
  // Merge keyboard, gamepad, and touch into canonical Actions.
  // Input is suppressed entirely during cutscenes (spurious keys ignored).
  readActions() {
    const a = emptyActions();
    if (this.isCutscene() || this.dead) {
      this.touch.jumpEdge = false;
      return a;
    }
    const c = this.cursors;
    const k = this.keys;
    const pad = this.scene.input.gamepad?.getPad(0);
    a.left = !!(c.left?.isDown || k.A?.isDown || this.touch.left);
    a.right = !!(c.right?.isDown || k.D?.isDown || this.touch.right);
    a.jumpDown = !!(c.up?.isDown || k.W?.isDown || k.SPACE?.isDown || this.touch.jump);
    if (pad) {
      const axis = pad.axes.length > 0 ? pad.axes[0].getValue() : 0;
      if (axis < -0.4) a.left = true;
      if (axis > 0.4) a.right = true;
      for (const b of PADMAP.left) if (pad.buttons[b]?.pressed) a.left = true;
      for (const b of PADMAP.right) if (pad.buttons[b]?.pressed) a.right = true;
      for (const b of PADMAP.jump) {
        if (pad.buttons[b]?.pressed) a.jumpDown = true;
      }
    }
    a.jumpPressed = !!Phaser6.Input.Keyboard.JustDown(c.up) || !!Phaser6.Input.Keyboard.JustDown(k.W) || !!Phaser6.Input.Keyboard.JustDown(k.SPACE) || this.touch.jumpEdge || (pad ? PADMAP.jump.some((b, i) => pad.buttons[b]?.pressed && !this.prevPadJump[i]) : false);
    this.touch.jumpEdge = false;
    this.prevPadJump = PADMAP.jump.map((b) => !!pad?.buttons[b]?.pressed);
    return a;
  }
  prevPadJump = PADMAP.jump.map(() => false);
  update(time) {
    if (this.dead) return;
    const body = this.body;
    const ctl = this.readActions();
    const onGround = this.onGround;
    if (onGround) {
      this.lastGroundedAt = time;
      this.jumping = false;
      if (!this.wasOnGround) {
        this.events.emit(PLAYER_EVENTS.LAND, this.sprite.x, this.sprite.y);
      }
    }
    this.wasOnGround = onGround;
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
      this.events.emit(PLAYER_EVENTS.JUMP, this.sprite.x, this.sprite.y);
    }
    if (this.jumping && !ctl.jumpDown && body.velocity.y < 0) {
      body.setVelocityY(body.velocity.y * PLAYER.JUMP_CUT);
      this.jumping = false;
    }
    updatePlayerAnimation(this.sprite, {
      onGround,
      stunned,
      speedX: body.velocity.x,
      walkThreshold: PLAYER.WALK_ANIM_THRESHOLD
    });
    this.sprite.setAlpha(this.invulnerable ? Math.floor(time / 80) % 2 ? 0.35 : 1 : 1);
  }
  /** Upward bounce after stomping a beetle. */
  bounce() {
    this.body.setVelocityY(PLAYER.STOMP_BOUNCE);
    this.jumping = true;
    this.events.emit(PLAYER_EVENTS.STOMP, this.sprite.x, this.sprite.y);
  }
  /** Called when the player overlaps a collectible. */
  collect(collectible) {
    this.events.emit(PLAYER_EVENTS.COLLECT, collectible);
  }
  /** Knockback + invulnerability. Returns false if the hit was ignored. */
  hurt(fromX) {
    if (this.invulnerable || this.dead) return false;
    const now = this.scene.time.now;
    this.invulnerableUntil = now + PLAYER.INVULNERABLE_MS;
    this.hurtUntil = now + PLAYER.HURT_STUN_MS;
    const dir = this.sprite.x < fromX ? -1 : 1;
    this.body.setVelocity(dir * PLAYER.HURT_KNOCKBACK_X, PLAYER.HURT_KNOCKBACK_Y);
    this.events.emit(PLAYER_EVENTS.HURT, this.sprite.x, this.sprite.y);
    return true;
  }
  /** Kill the player: freeze input, play hit frame, emit die event. */
  kill() {
    if (this.dead) return;
    this.dead = true;
    this.body.setAcceleration(0, 0);
    this.body.setVelocity(0, 0);
    this.sprite.anims.stop();
    this.sprite.setTexture("player_hit");
    this.events.emit(PLAYER_EVENTS.DIE, this.sprite.x, this.sprite.y);
  }
  /** Teleport to a checkpoint/spawn (body.reset moves sprite AND body). */
  respawn(x, y) {
    this.dead = false;
    this.jumping = false;
    this.jumpQueuedAt = -Infinity;
    this.body.reset(x, y);
    this.body.setAcceleration(0, 0);
    this.invulnerableUntil = this.scene.time.now + PLAYER.INVULNERABLE_MS;
  }
  destroy() {
    this.events.removeAllListeners();
    for (const fn of this.cleanupFns) fn();
    this.cleanupFns = [];
    this.sprite.destroy();
  }
};

// ../../../../../tmp/tmp_agb6k54/ui_hud_system/systems/ui_hud_system/HudOverlay.ts
import * as Phaser7 from "phaser";
function sanitizeText(input) {
  if (typeof input !== "string") {
    if (input === null || input === void 0) return "";
    input = String(input);
  }
  let s = input;
  if (s.length > 100) s = s.slice(0, 100);
  s = s.replace(/[\x00-\x1F\x7F]/g, "");
  s = s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#x27;").replace(/\//g, "&#x2F;");
  s = s.trim().replace(/\s+/g, " ");
  return s;
}
var ALLOWED_SCENES = ["game", "game_over", "main_menu", "preloader"];
var HudOverlay = class extends Phaser7.Scene {
  preload() {
    this.load.image("player_idle", "asset_manifest/assets/downloaded/player_idle/character_beige_idle.png");
    this.load.image("player_walk_a", "asset_manifest/assets/downloaded/player_walk_a/character_beige_walk_a.png");
    this.load.image("player_walk_b", "asset_manifest/assets/downloaded/player_walk_b/character_beige_walk_b.png");
    this.load.image("player_jump", "asset_manifest/assets/downloaded/player_jump/character_beige_jump.png");
    this.load.image("player_hit", "asset_manifest/assets/downloaded/player_hit/character_beige_hit.png");
    this.load.image("enemy_walk_a", "asset_manifest/assets/downloaded/enemy_walk_a/slime_normal_walk_a.png");
    this.load.image("enemy_walk_b", "asset_manifest/assets/downloaded/enemy_walk_b/slime_normal_walk_b.png");
    this.load.image("enemy_flat", "asset_manifest/assets/downloaded/enemy_flat/slime_normal_flat.png");
    this.load.image("background", "asset_manifest/assets/downloaded/background/background_color_hills.png");
    this.load.image("background_sky", "asset_manifest/assets/downloaded/background_sky/background_solid_sky.png");
    this.load.image("coin", "asset_manifest/assets/downloaded/coin/coin_gold.png");
    this.load.image("coin_side", "asset_manifest/assets/downloaded/coin_side/coin_gold_side.png");
    this.load.image("spikes", "asset_manifest/assets/downloaded/spikes/spikes.png");
    this.load.image("ground_top", "asset_manifest/assets/downloaded/ground_top/terrain_grass_block_top.png");
    this.load.image("ground_fill", "asset_manifest/assets/downloaded/ground_fill/terrain_grass_block_center.png");
    this.load.image("platform_left", "asset_manifest/assets/downloaded/platform_left/terrain_grass_horizontal_left.png");
    this.load.image("platform_mid", "asset_manifest/assets/downloaded/platform_mid/terrain_grass_horizontal_middle.png");
    this.load.image("platform_right", "asset_manifest/assets/downloaded/platform_right/terrain_grass_horizontal_right.png");
    this.load.image("hud_heart", "asset_manifest/assets/downloaded/hud_heart/hud_heart.png");
    this.load.image("hud_heart_empty", "asset_manifest/assets/downloaded/hud_heart_empty/hud_heart_empty.png");
    this.load.audio("sfx_jump", "asset_manifest/assets/downloaded/sfx_jump/sfx_jump.ogg");
    this.load.audio("sfx_coin", "asset_manifest/assets/downloaded/sfx_coin/sfx_coin.ogg");
    this.load.audio("sfx_hurt", "asset_manifest/assets/downloaded/sfx_hurt/sfx_hurt.ogg");
    this.load.audio("sfx_bump", "asset_manifest/assets/downloaded/sfx_bump/sfx_bump.ogg");
    this.load.audio("sfx_select", "asset_manifest/assets/downloaded/sfx_select/sfx_select.ogg");
    this.load.image("flag_a", "asset_manifest/assets/downloaded/flag_a/flag_green_a.png");
    this.load.image("flag_b", "asset_manifest/assets/downloaded/flag_b/flag_green_b.png");
  }
  create() {
  }
  update(_time, _delta) {
  }
  gemsText;
  livesText;
  scoreText;
  playerNameText;
  hearts = [];
  state = { gems: 0, lives: 3, score: 0, playerName: "" };
  pauseKey;
  constructor() {
    super({ key: "game" });
  }
  preload() {
    this.load.image("player_idle", "asset_manifest/assets/downloaded/player_idle/character_beige_idle.png");
    this.load.image("player_walk_a", "asset_manifest/assets/downloaded/player_walk_a/character_beige_walk_a.png");
    this.load.image("player_walk_b", "asset_manifest/assets/downloaded/player_walk_b/character_beige_walk_b.png");
    this.load.image("player_jump", "asset_manifest/assets/downloaded/player_jump/character_beige_jump.png");
    this.load.image("player_hit", "asset_manifest/assets/downloaded/player_hit/character_beige_hit.png");
    this.load.image("enemy_walk_a", "asset_manifest/assets/downloaded/enemy_walk_a/slime_normal_walk_a.png");
    this.load.image("enemy_walk_b", "asset_manifest/assets/downloaded/enemy_walk_b/slime_normal_walk_b.png");
    this.load.image("enemy_flat", "asset_manifest/assets/downloaded/enemy_flat/slime_normal_flat.png");
    this.load.image("background", "asset_manifest/assets/downloaded/background/background_color_hills.png");
    this.load.image("background_sky", "asset_manifest/assets/downloaded/background_sky/background_solid_sky.png");
    this.load.image("coin", "asset_manifest/assets/downloaded/coin/coin_gold.png");
    this.load.image("coin_side", "asset_manifest/assets/downloaded/coin_side/coin_gold_side.png");
    this.load.image("spikes", "asset_manifest/assets/downloaded/spikes/spikes.png");
    this.load.image("ground_top", "asset_manifest/assets/downloaded/ground_top/terrain_grass_block_top.png");
    this.load.image("ground_fill", "asset_manifest/assets/downloaded/ground_fill/terrain_grass_block_center.png");
    this.load.image("platform_left", "asset_manifest/assets/downloaded/platform_left/terrain_grass_horizontal_left.png");
    this.load.image("platform_mid", "asset_manifest/assets/downloaded/platform_mid/terrain_grass_horizontal_middle.png");
    this.load.image("platform_right", "asset_manifest/assets/downloaded/platform_right/terrain_grass_horizontal_right.png");
    this.load.image("hud_heart", "asset_manifest/assets/downloaded/hud_heart/hud_heart.png");
  }
  create() {
    const { width } = this.scale;
    this.gemsText = this.add.text(16, 16, "Gems: 0", {
      fontFamily: "Arial",
      fontSize: "18px",
      color: "#ffffff",
      stroke: "#000000",
      strokeThickness: 3
    }).setScrollFactor(0).setDepth(100);
    this.scoreText = this.add.text(16, 40, "Score: 0", {
      fontFamily: "Arial",
      fontSize: "18px",
      color: "#ffffff",
      stroke: "#000000",
      strokeThickness: 3
    }).setScrollFactor(0).setDepth(100);
    this.livesText = this.add.text(width - 120, 16, "Lives: 3", {
      fontFamily: "Arial",
      fontSize: "18px",
      color: "#ffffff",
      stroke: "#000000",
      strokeThickness: 3
    }).setScrollFactor(0).setDepth(100);
    this.playerNameText = this.add.text(width / 2, 16, "", {
      fontFamily: "Arial",
      fontSize: "16px",
      color: "#ffff88",
      stroke: "#000000",
      strokeThickness: 3
    }).setOrigin(0.5, 0).setScrollFactor(0).setDepth(100);
    this.updateHearts();
    const pauseButton = this.add.text(width - 80, 50, "Pause", {
      fontFamily: "Arial",
      fontSize: "16px",
      color: "#ffffff",
      backgroundColor: "#333333",
      padding: { left: 8, right: 8, top: 4, bottom: 4 }
    }).setScrollFactor(0).setDepth(100).setInteractive({ useHandCursor: true });
    pauseButton.on("pointerdown", () => {
      this.handlePause();
    });
    if (this.input.keyboard) {
      this.pauseKey = this.input.keyboard.addKey(Phaser7.Input.Keyboard.KeyCodes.ESC);
      this.pauseKey.on("down", () => this.handlePause());
    }
    this.events.on("updateHud", (state) => {
      this.updateHud(state);
    });
    this.events.on("shutdown", () => {
      if (this.pauseKey) this.pauseKey.removeAllListeners();
    });
  }
  update() {
  }
  updateHud(state) {
    if (state.gems !== void 0) this.state.gems = Math.max(0, Math.floor(state.gems));
    if (state.lives !== void 0) this.state.lives = Math.max(0, Math.floor(state.lives));
    if (state.score !== void 0) this.state.score = Math.max(0, Math.floor(state.score));
    if (state.playerName !== void 0) this.state.playerName = sanitizeText(state.playerName);
    this.gemsText.setText(`Gems: ${this.state.gems}`);
    this.scoreText.setText(`Score: ${this.state.score}`);
    this.livesText.setText(`Lives: ${this.state.lives}`);
    this.playerNameText.setText(this.state.playerName ? sanitizeText(this.state.playerName) : "");
    this.updateHearts();
    if (this.state.lives <= 0) {
      this.scene.start("game_over", { score: this.state.score, playerName: this.state.playerName });
    }
  }
  updateHearts() {
    this.hearts.forEach((h) => h.destroy());
    this.hearts = [];
    for (let i = 0; i < this.state.lives; i++) {
      const heart = this.add.image(16 + i * 28, 80, "hud_heart").setScrollFactor(0).setDepth(100).setScale(0.8).setOrigin(0, 0);
      this.hearts.push(heart);
    }
  }
  handlePause() {
    if (this.scene.isPaused("game")) return;
    this.scene.pause("game");
    this.scene.launch("main_menu", { from: "game", score: this.state.score });
  }
  getState() {
    return { ...this.state };
  }
};

// ../../../../../tmp/tmp_agb6k54/ui_hud_system/systems/ui_hud_system/PauseMenu.ts
import * as Phaser8 from "phaser";
var ALLOWED_SCENES2 = ["game", "game_over", "main_menu", "preloader"];
var PauseMenu = class extends Phaser8.Scene {
  preload() {
    this.load.image("player_idle", "asset_manifest/assets/downloaded/player_idle/character_beige_idle.png");
    this.load.image("player_walk_a", "asset_manifest/assets/downloaded/player_walk_a/character_beige_walk_a.png");
    this.load.image("player_walk_b", "asset_manifest/assets/downloaded/player_walk_b/character_beige_walk_b.png");
    this.load.image("player_jump", "asset_manifest/assets/downloaded/player_jump/character_beige_jump.png");
    this.load.image("player_hit", "asset_manifest/assets/downloaded/player_hit/character_beige_hit.png");
    this.load.image("enemy_walk_a", "asset_manifest/assets/downloaded/enemy_walk_a/slime_normal_walk_a.png");
    this.load.image("enemy_walk_b", "asset_manifest/assets/downloaded/enemy_walk_b/slime_normal_walk_b.png");
    this.load.image("enemy_flat", "asset_manifest/assets/downloaded/enemy_flat/slime_normal_flat.png");
    this.load.image("background", "asset_manifest/assets/downloaded/background/background_color_hills.png");
    this.load.image("background_sky", "asset_manifest/assets/downloaded/background_sky/background_solid_sky.png");
    this.load.image("coin", "asset_manifest/assets/downloaded/coin/coin_gold.png");
    this.load.image("coin_side", "asset_manifest/assets/downloaded/coin_side/coin_gold_side.png");
    this.load.image("spikes", "asset_manifest/assets/downloaded/spikes/spikes.png");
    this.load.image("ground_top", "asset_manifest/assets/downloaded/ground_top/terrain_grass_block_top.png");
    this.load.image("ground_fill", "asset_manifest/assets/downloaded/ground_fill/terrain_grass_block_center.png");
    this.load.image("platform_left", "asset_manifest/assets/downloaded/platform_left/terrain_grass_horizontal_left.png");
    this.load.image("platform_mid", "asset_manifest/assets/downloaded/platform_mid/terrain_grass_horizontal_middle.png");
    this.load.image("platform_right", "asset_manifest/assets/downloaded/platform_right/terrain_grass_horizontal_right.png");
    this.load.image("hud_heart", "asset_manifest/assets/downloaded/hud_heart/hud_heart.png");
    this.load.image("hud_heart_empty", "asset_manifest/assets/downloaded/hud_heart_empty/hud_heart_empty.png");
    this.load.audio("sfx_jump", "asset_manifest/assets/downloaded/sfx_jump/sfx_jump.ogg");
    this.load.audio("sfx_coin", "asset_manifest/assets/downloaded/sfx_coin/sfx_coin.ogg");
    this.load.audio("sfx_hurt", "asset_manifest/assets/downloaded/sfx_hurt/sfx_hurt.ogg");
    this.load.audio("sfx_bump", "asset_manifest/assets/downloaded/sfx_bump/sfx_bump.ogg");
    this.load.audio("sfx_select", "asset_manifest/assets/downloaded/sfx_select/sfx_select.ogg");
    this.load.image("flag_a", "asset_manifest/assets/downloaded/flag_a/flag_green_a.png");
    this.load.image("flag_b", "asset_manifest/assets/downloaded/flag_b/flag_green_b.png");
  }
  create() {
  }
  update(_time, _delta) {
  }
  overlay;
  titleText;
  constructor() {
    super({ key: "main_menu" });
  }
  preload() {
    this.load.image("player_idle", "asset_manifest/assets/downloaded/player_idle/character_beige_idle.png");
    this.load.image("player_walk_a", "asset_manifest/assets/downloaded/player_walk_a/character_beige_walk_a.png");
    this.load.image("player_walk_b", "asset_manifest/assets/downloaded/player_walk_b/character_beige_walk_b.png");
    this.load.image("player_jump", "asset_manifest/assets/downloaded/player_jump/character_beige_jump.png");
    this.load.image("player_hit", "asset_manifest/assets/downloaded/player_hit/character_beige_hit.png");
    this.load.image("enemy_walk_a", "asset_manifest/assets/downloaded/enemy_walk_a/slime_normal_walk_a.png");
    this.load.image("enemy_walk_b", "asset_manifest/assets/downloaded/enemy_walk_b/slime_normal_walk_b.png");
    this.load.image("enemy_flat", "asset_manifest/assets/downloaded/enemy_flat/slime_normal_flat.png");
    this.load.image("background", "asset_manifest/assets/downloaded/background/background_color_hills.png");
    this.load.image("background_sky", "asset_manifest/assets/downloaded/background_sky/background_solid_sky.png");
    this.load.image("coin", "asset_manifest/assets/downloaded/coin/coin_gold.png");
    this.load.image("coin_side", "asset_manifest/assets/downloaded/coin_side/coin_gold_side.png");
    this.load.image("spikes", "asset_manifest/assets/downloaded/spikes/spikes.png");
    this.load.image("ground_top", "asset_manifest/assets/downloaded/ground_top/terrain_grass_block_top.png");
    this.load.image("ground_fill", "asset_manifest/assets/downloaded/ground_fill/terrain_grass_block_center.png");
    this.load.image("platform_left", "asset_manifest/assets/downloaded/platform_left/terrain_grass_horizontal_left.png");
    this.load.image("platform_mid", "asset_manifest/assets/downloaded/platform_mid/terrain_grass_horizontal_middle.png");
    this.load.image("platform_right", "asset_manifest/assets/downloaded/platform_right/terrain_grass_horizontal_right.png");
    this.load.image("hud_heart", "asset_manifest/assets/downloaded/hud_heart/hud_heart.png");
  }
  create(data) {
    const { width, height } = this.scale;
    this.overlay = this.add.rectangle(width / 2, height / 2, width, height, 0, 0.6).setScrollFactor(0).setDepth(200);
    const isPause = data && data.from === "game";
    this.titleText = this.add.text(width / 2, height / 2 - 120, isPause ? "Paused" : "Main Menu", {
      fontFamily: "Arial",
      fontSize: "36px",
      color: "#ffffff",
      stroke: "#000000",
      strokeThickness: 4
    }).setOrigin(0.5).setDepth(201);
    if (data && data.playerName) {
      const safeName = sanitizeText(data.playerName);
      this.add.text(width / 2, height / 2 - 80, safeName, {
        fontFamily: "Arial",
        fontSize: "18px",
        color: "#ffff88"
      }).setOrigin(0.5).setDepth(201);
    }
    if (data && typeof data.score === "number") {
      this.add.text(width / 2, height / 2 - 60, `Score: ${Math.floor(data.score)}`, {
        fontFamily: "Arial",
        fontSize: "20px",
        color: "#ffffff"
      }).setOrigin(0.5).setDepth(201);
    }
    const buttonStyle = {
      fontFamily: "Arial",
      fontSize: "22px",
      color: "#ffffff",
      backgroundColor: "#444444",
      padding: { left: 16, right: 16, top: 8, bottom: 8 }
    };
    if (isPause) {
      const resumeBtn = this.add.text(width / 2, height / 2 - 10, "Resume", buttonStyle).setOrigin(0.5).setDepth(201).setInteractive({ useHandCursor: true });
      resumeBtn.on("pointerdown", () => this.onResume());
      resumeBtn.on("pointerover", () => resumeBtn.setStyle({ backgroundColor: "#666666" }));
      resumeBtn.on("pointerout", () => resumeBtn.setStyle({ backgroundColor: "#444444" }));
    }
    const restartBtn = this.add.text(width / 2, height / 2 + 40, isPause ? "Restart" : "Play", buttonStyle).setOrigin(0.5).setDepth(201).setInteractive({ useHandCursor: true });
    restartBtn.on("pointerdown", () => this.onRestart());
    restartBtn.on("pointerover", () => restartBtn.setStyle({ backgroundColor: "#666666" }));
    restartBtn.on("pointerout", () => restartBtn.setStyle({ backgroundColor: "#444444" }));
    const menuBtn = this.add.text(width / 2, height / 2 + 90, "View Scores", buttonStyle).setOrigin(0.5).setDepth(201).setInteractive({ useHandCursor: true });
    menuBtn.on("pointerdown", () => this.onViewScores());
    menuBtn.on("pointerover", () => menuBtn.setStyle({ backgroundColor: "#666666" }));
    menuBtn.on("pointerout", () => menuBtn.setStyle({ backgroundColor: "#444444" }));
    if (isPause) {
      const quitBtn = this.add.text(width / 2, height / 2 + 140, "Quit to Menu", {
        fontFamily: "Arial",
        fontSize: "16px",
        color: "#cccccc",
        backgroundColor: "#222222",
        padding: { left: 12, right: 12, top: 6, bottom: 6 }
      }).setOrigin(0.5).setDepth(201).setInteractive({ useHandCursor: true });
      quitBtn.on("pointerdown", () => this.onQuitToMenu());
    }
    if (this.input.keyboard) {
      const esc = this.input.keyboard.addKey(Phaser8.Input.Keyboard.KeyCodes.ESC);
      esc.on("down", () => {
        if (isPause) this.onResume();
      });
    }
  }
  onResume() {
    this.scene.stop("main_menu");
    this.scene.resume("game");
  }
  onRestart() {
    this.scene.stop("main_menu");
    this.scene.stop("game");
    this.scene.start("game");
  }
  onViewScores() {
    this.scene.stop("main_menu");
    this.scene.stop("game");
    this.scene.start("game_over", { score: 0 });
  }
  onQuitToMenu() {
    this.scene.stop("game");
    this.scene.start("main_menu", { from: "preloader" });
    void this.scene.get("preloader");
  }
};

// ../../../../../tmp/tmp_agb6k54/ui_hud_system/systems/ui_hud_system/ScoreScreen.ts
import * as Phaser9 from "phaser";
var ALLOWED_SCENES3 = ["game", "game_over", "main_menu", "preloader"];
var ScoreScreen = class extends Phaser9.Scene {
  preload() {
    this.load.image("player_idle", "asset_manifest/assets/downloaded/player_idle/character_beige_idle.png");
    this.load.image("player_walk_a", "asset_manifest/assets/downloaded/player_walk_a/character_beige_walk_a.png");
    this.load.image("player_walk_b", "asset_manifest/assets/downloaded/player_walk_b/character_beige_walk_b.png");
    this.load.image("player_jump", "asset_manifest/assets/downloaded/player_jump/character_beige_jump.png");
    this.load.image("player_hit", "asset_manifest/assets/downloaded/player_hit/character_beige_hit.png");
    this.load.image("enemy_walk_a", "asset_manifest/assets/downloaded/enemy_walk_a/slime_normal_walk_a.png");
    this.load.image("enemy_walk_b", "asset_manifest/assets/downloaded/enemy_walk_b/slime_normal_walk_b.png");
    this.load.image("enemy_flat", "asset_manifest/assets/downloaded/enemy_flat/slime_normal_flat.png");
    this.load.image("background", "asset_manifest/assets/downloaded/background/background_color_hills.png");
    this.load.image("background_sky", "asset_manifest/assets/downloaded/background_sky/background_solid_sky.png");
    this.load.image("coin", "asset_manifest/assets/downloaded/coin/coin_gold.png");
    this.load.image("coin_side", "asset_manifest/assets/downloaded/coin_side/coin_gold_side.png");
    this.load.image("spikes", "asset_manifest/assets/downloaded/spikes/spikes.png");
    this.load.image("ground_top", "asset_manifest/assets/downloaded/ground_top/terrain_grass_block_top.png");
    this.load.image("ground_fill", "asset_manifest/assets/downloaded/ground_fill/terrain_grass_block_center.png");
    this.load.image("platform_left", "asset_manifest/assets/downloaded/platform_left/terrain_grass_horizontal_left.png");
    this.load.image("platform_mid", "asset_manifest/assets/downloaded/platform_mid/terrain_grass_horizontal_middle.png");
    this.load.image("platform_right", "asset_manifest/assets/downloaded/platform_right/terrain_grass_horizontal_right.png");
    this.load.image("hud_heart", "asset_manifest/assets/downloaded/hud_heart/hud_heart.png");
    this.load.image("hud_heart_empty", "asset_manifest/assets/downloaded/hud_heart_empty/hud_heart_empty.png");
    this.load.audio("sfx_jump", "asset_manifest/assets/downloaded/sfx_jump/sfx_jump.ogg");
    this.load.audio("sfx_coin", "asset_manifest/assets/downloaded/sfx_coin/sfx_coin.ogg");
    this.load.audio("sfx_hurt", "asset_manifest/assets/downloaded/sfx_hurt/sfx_hurt.ogg");
    this.load.audio("sfx_bump", "asset_manifest/assets/downloaded/sfx_bump/sfx_bump.ogg");
    this.load.audio("sfx_select", "asset_manifest/assets/downloaded/sfx_select/sfx_select.ogg");
    this.load.image("flag_a", "asset_manifest/assets/downloaded/flag_a/flag_green_a.png");
    this.load.image("flag_b", "asset_manifest/assets/downloaded/flag_b/flag_green_b.png");
  }
  create() {
  }
  update(_time, _delta) {
  }
  score = 0;
  playerName = "";
  constructor() {
    super({ key: "game_over" });
  }
  preload() {
    this.load.image("background", "asset_manifest/assets/downloaded/background/background_color_hills.png");
    this.load.image("background_sky", "asset_manifest/assets/downloaded/background_sky/background_solid_sky.png");
    this.load.image("coin", "asset_manifest/assets/downloaded/coin/coin_gold.png");
    this.load.image("hud_heart", "asset_manifest/assets/downloaded/hud_heart/hud_heart.png");
  }
  create(data) {
    const { width, height } = this.scale;
    this.score = typeof data.score === "number" ? Math.max(0, Math.floor(data.score)) : 0;
    this.playerName = sanitizeText(data.playerName ?? "");
    this.add.rectangle(width / 2, height / 2, width, height, 1710638, 1).setDepth(0);
    this.add.text(width / 2, height / 2 - 140, "Game Over", {
      fontFamily: "Arial",
      fontSize: "42px",
      color: "#ffffff",
      stroke: "#000000",
      strokeThickness: 5
    }).setOrigin(0.5).setDepth(1);
    if (this.playerName) {
      this.add.text(width / 2, height / 2 - 90, this.playerName, {
        fontFamily: "Arial",
        fontSize: "20px",
        color: "#ffff88",
        stroke: "#000000",
        strokeThickness: 3
      }).setOrigin(0.5).setDepth(1);
    }
    this.add.text(width / 2, height / 2 - 50, `Final Score: ${this.score}`, {
      fontFamily: "Arial",
      fontSize: "28px",
      color: "#ffd700",
      stroke: "#000000",
      strokeThickness: 4
    }).setOrigin(0.5).setDepth(1);
    if (typeof data.gems === "number") {
      this.add.text(width / 2, height / 2 - 20, `Gems Collected: ${Math.floor(data.gems)}`, {
        fontFamily: "Arial",
        fontSize: "18px",
        color: "#ffffff"
      }).setOrigin(0.5).setDepth(1);
    }
    const buttonStyle = {
      fontFamily: "Arial",
      fontSize: "22px",
      color: "#ffffff",
      backgroundColor: "#444444",
      padding: { left: 16, right: 16, top: 8, bottom: 8 }
    };
    const restartBtn = this.add.text(width / 2, height / 2 + 40, "Play Again", buttonStyle).setOrigin(0.5).setDepth(1).setInteractive({ useHandCursor: true });
    restartBtn.on("pointerdown", () => this.onRestart());
    restartBtn.on("pointerover", () => restartBtn.setStyle({ backgroundColor: "#666666" }));
    restartBtn.on("pointerout", () => restartBtn.setStyle({ backgroundColor: "#444444" }));
    const menuBtn = this.add.text(width / 2, height / 2 + 90, "Main Menu", buttonStyle).setOrigin(0.5).setDepth(1).setInteractive({ useHandCursor: true });
    menuBtn.on("pointerdown", () => this.onMainMenu());
    menuBtn.on("pointerover", () => menuBtn.setStyle({ backgroundColor: "#666666" }));
    menuBtn.on("pointerout", () => menuBtn.setStyle({ backgroundColor: "#444444" }));
    const preloaderBtn = this.add.text(width / 2, height / 2 + 140, "Reload", {
      fontFamily: "Arial",
      fontSize: "14px",
      color: "#aaaaaa",
      backgroundColor: "#222222",
      padding: { left: 10, right: 10, top: 6, bottom: 6 }
    }).setOrigin(0.5).setDepth(1).setInteractive({ useHandCursor: true });
    preloaderBtn.on("pointerdown", () => this.onPreloader());
    this.input.keyboard?.once("keydown-SPACE", () => this.onRestart());
    this.input.keyboard?.once("keydown-ENTER", () => this.onRestart());
    this.input.keyboard?.once("keydown-ESC", () => this.onMainMenu());
  }
  onRestart() {
    this.scene.start("game");
  }
  onMainMenu() {
    this.scene.start("main_menu");
  }
  onPreloader() {
    this.scene.start("preloader");
  }
};

// ../../../../../tmp/tmp_agb6k54/integration_pass/integration_pass/systems.ts
var HudOverlay2 = class extends HudOverlay {
  constructor(...args) {
    super(...args);
    this.sys.settings.key = "hud_overlay";
  }
};
var PauseMenu2 = class extends PauseMenu {
  constructor(...args) {
    super(...args);
    this.sys.settings.key = "pause_menu";
  }
};
var ScoreScreen2 = class extends ScoreScreen {
  constructor(...args) {
    super(...args);
    this.sys.settings.key = "score_screen";
  }
};
function createSystems(scene) {
  const sys = {};
  try {
    sys.audioManager = new AudioManager(scene);
  } catch (e) {
    console.error("[systems] AudioManager failed", e);
  }
  try {
    sys.enemyManager = new EnemyManager(scene);
  } catch (e) {
    console.error("[systems] EnemyManager failed", e);
  }
  try {
    sys.entityFactory = new EntityFactory(scene);
  } catch (e) {
    console.error("[systems] EntityFactory failed", e);
  }
  try {
    sys.levelManager = new LevelManager(scene);
  } catch (e) {
    console.error("[systems] LevelManager failed", e);
  }
  return sys;
}
var SIBLING_SCENES = {
  HudOverlay: "hud_overlay",
  PauseMenu: "pause_menu",
  ScoreScreen: "score_screen"
};

// ../../../../../tmp/tmp_agb6k54/integration_pass/integration_pass/glue.ts
var ctxRef = null;
var player = null;
var collectibles = null;
var lives = 3;
var bonusScore = 0;
var finished = false;
var worldHeight = 0;
var hud = null;
var START_LIVES = 3;
function totalScore(c) {
  return (c ? c.currentScore : 0) + bonusScore;
}
function pushHud() {
  if (!ctxRef || !hud) return;
  ctxRef.state.score = totalScore(collectibles);
  hud.updateHud({
    gems: collectibles ? collectibles.gemCount : 0,
    lives,
    score: ctxRef.state.score,
    playerName: "Slime"
  });
}
function endRun(won) {
  if (finished || !ctxRef) return;
  finished = true;
  if (ctxRef.sys.audioManager) {
    ctxRef.sys.audioManager.playSfx(won ? "sfx_select" : "sfx_hurt");
  }
  ctxRef.state.score = totalScore(collectibles);
  ctxRef.gameOver({ won });
}
function hurtPlayer(sourceX) {
  if (!ctxRef || !player || finished) return;
  const accepted = player.hurt(sourceX);
  if (!accepted) return;
  lives -= 1;
  if (ctxRef.sys.audioManager) ctxRef.sys.audioManager.playSfx("sfx_hurt");
  ctxRef.scene.cameras.main.shake(150, 6e-3);
  pushHud();
  if (lives <= 0) {
    endRun(false);
  }
}
async function setup(ctx) {
  ctxRef = ctx;
  lives = START_LIVES;
  bonusScore = 0;
  finished = false;
  collectibles = null;
  player = null;
  hud = null;
  const scene = ctx.scene;
  const hudKey = ctx.siblingScenes.HudOverlay;
  if (hudKey) {
    const hudScene = scene.scene.get(hudKey);
    if (hudScene && typeof hudScene.updateHud === "function") hud = hudScene;
  }
  scene.physics.world.gravity.y = 900;
  const level = ctx.sys.levelManager.loadCurrentLevel();
  worldHeight = level.worldHeight;
  scene.physics.world.setBounds(0, 0, level.worldWidth, level.worldHeight + 256);
  scene.cameras.main.setBounds(0, 0, level.worldWidth, level.worldHeight);
  scene.physics.world.checkCollision.down = false;
  player = new PlayerController(scene, { x: level.spawn.x, y: level.spawn.y });
  player.sprite.setCollideWorldBounds(true);
  scene.cameras.main.startFollow(player.sprite, true, 0.1, 0.1);
  scene.physics.add.collider(player.sprite, level.solids);
  scene.physics.add.collider(player.sprite, level.oneWay);
  scene.physics.add.overlap(player.sprite, level.spikes, (_p, spikeObj) => {
    const src = spikeObj.x;
    hurtPlayer(typeof src === "number" ? src : player.sprite.x);
  });
  const spawnPoints = level.gems.getChildren().map((g, i) => ({
    x: g.x,
    y: g.y,
    id: `gem-${i}`
  }));
  level.gems.clear(true, true);
  const levelId = `level-${ctx.sys.levelManager.getLevelIndex()}`;
  collectibles = new CollectibleManager(scene, spawnPoints, levelId, {
    onCollect: () => {
      if (ctx.sys.audioManager) ctx.sys.audioManager.playSfx("sfx_coin");
      pushHud();
    },
    onAllCollected: () => {
      bonusScore += 500;
      pushHud();
    }
  });
  collectibles.attach(player.sprite);
  const data = ctx.sys.levelManager.getCurrentLevel();
  const defs = data && Array.isArray(data.enemies) ? data.enemies.map((e) => ({
    type: "beetle",
    x: Number(e.x),
    y: Number(e.y),
    minX: e.minX !== void 0 ? Number(e.minX) : Number(e.x) - 128,
    maxX: e.maxX !== void 0 ? Number(e.maxX) : Number(e.x) + 128,
    speed: e.speed !== void 0 ? Number(e.speed) : 60
  })) : [];
  ctx.sys.enemyManager.spawn(defs);
  ctx.sys.enemyManager.attach(player.sprite, level.solids, {
    onStomp: (points) => {
      bonusScore += points;
      if (ctx.sys.audioManager) ctx.sys.audioManager.playSfx("sfx_bump");
      pushHud();
    },
    onPlayerHurt: (sourceX) => hurtPlayer(sourceX)
  });
  scene.physics.add.overlap(player.sprite, level.flag, () => endRun(true));
  if (level.goal) {
    scene.physics.add.overlap(player.sprite, level.goal, () => endRun(true));
  }
  pushHud();
}
function tick(ctx, time, _delta) {
  if (finished || !player) return;
  ctxRef = ctx;
  player.update(time);
  if (ctx.sys.enemyManager) ctx.sys.enemyManager.update();
  ctx.state.score = totalScore(collectibles);
  if (player.sprite.y > worldHeight + 128) {
    lives -= 1;
    pushHud();
    if (lives <= 0) {
      endRun(false);
      return;
    }
    const spawn = ctx.sys.levelManager.getSpawn();
    player.respawn(spawn.x, spawn.y);
  }
  if (player.isDead) {
    endRun(false);
  }
}

// ../../../../../tmp/tmp_agb6k54/integration_pass/integration_pass/scenes/GameScene.ts
var OVERLAYS = ["hud_overlay"];
var GameScene = class extends Phaser10.Scene {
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
      if (!s || s.sys.settings.status >= Phaser10.Scenes.RUNNING) return res();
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

// ../../../../../tmp/tmp_agb6k54/integration_pass/integration_pass/scenes/GameOverScene.ts
import Phaser11 from "phaser";
var GameOverScene = class extends Phaser11.Scene {
  constructor() {
    super("game_over");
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

// ../../../../../tmp/tmp_agb6k54/integration_pass/integration_pass/main.ts
var config = {
  type: Phaser12.AUTO,
  width: 960,
  height: 540,
  backgroundColor: "#1d2b53",
  pixelArt: true,
  physics: { default: "arcade", arcade: { gravity: { x: 0, y: 0 }, debug: false } },
  scale: { mode: Phaser12.Scale.FIT, autoCenter: Phaser12.Scale.CENTER_BOTH },
  scene: [class _ProsperStep0 extends PreloaderScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }, class _ProsperStep1 extends MainMenuScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }, class _ProsperStep2 extends GameScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }, class _ProsperStep3 extends GameOverScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }, class _ProsperStep4 extends HudOverlay2 { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }, class _ProsperStep5 extends PauseMenu2 { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }, class _ProsperStep6 extends ScoreScreen2 { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }]
};
var game = window.game = new Phaser12.Game(config);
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
