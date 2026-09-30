// ../../../../../tmp/tmpontuem0m/integration_pass/integration_pass/main.ts
import Phaser16 from "phaser";

// ../../../../../tmp/tmpontuem0m/integration_pass/integration_pass/scenes/PreloaderScene.ts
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
    this.load.image("card_back", "asset_manifest/assets/downloaded/card_back/card_back.png");
    this.load.image("card_club_10", "asset_manifest/assets/downloaded/card_club_10/card_clubs_10.png");
    this.load.image("card_club_5", "asset_manifest/assets/downloaded/card_club_5/card_clubs_05.png");
    this.load.image("card_club_a", "asset_manifest/assets/downloaded/card_club_a/card_clubs_A.png");
    this.load.image("card_club_k", "asset_manifest/assets/downloaded/card_club_k/card_clubs_K.png");
    this.load.image("card_diamond_10", "asset_manifest/assets/downloaded/card_diamond_10/card_diamonds_10.png");
    this.load.image("card_diamond_5", "asset_manifest/assets/downloaded/card_diamond_5/card_diamonds_05.png");
    this.load.image("card_diamond_a", "asset_manifest/assets/downloaded/card_diamond_a/card_diamonds_A.png");
    this.load.image("card_diamond_k", "asset_manifest/assets/downloaded/card_diamond_k/card_diamonds_K.png");
    this.load.image("card_empty", "asset_manifest/assets/downloaded/card_empty/card_empty.png");
    this.load.image("card_heart_10", "asset_manifest/assets/downloaded/card_heart_10/card_hearts_10.png");
    this.load.image("card_heart_5", "asset_manifest/assets/downloaded/card_heart_5/card_hearts_05.png");
    this.load.image("card_heart_a", "asset_manifest/assets/downloaded/card_heart_a/card_hearts_A.png");
    this.load.image("card_heart_k", "asset_manifest/assets/downloaded/card_heart_k/card_hearts_K.png");
    this.load.image("card_joker", "asset_manifest/assets/downloaded/card_joker/card_joker_black.png");
    this.load.image("card_spade_10", "asset_manifest/assets/downloaded/card_spade_10/card_spades_10.png");
    this.load.image("card_spade_5", "asset_manifest/assets/downloaded/card_spade_5/card_spades_05.png");
    this.load.image("card_spade_a", "asset_manifest/assets/downloaded/card_spade_a/card_spades_A.png");
    this.load.image("card_spade_k", "asset_manifest/assets/downloaded/card_spade_k/card_spades_K.png");
    this.load.image("background", "asset_manifest/assets/downloaded/background/cardBack_red1.png");
    this.load.image("card_slot", "asset_manifest/assets/downloaded/card_slot/cardBack_blue1.png");
    this.load.image("enemy_die", "asset_manifest/assets/downloaded/enemy_die/dieRed1.png");
    this.load.image("enemy_die_boss", "asset_manifest/assets/downloaded/enemy_die_boss/dieRed_border6.png");
    this.load.image("intent_attack", "asset_manifest/assets/downloaded/intent_attack/dieWhite1.png");
    this.load.image("intent_block", "asset_manifest/assets/downloaded/intent_block/dieWhite_border1.png");
    this.load.image("intent_buff", "asset_manifest/assets/downloaded/intent_buff/dieWhite_border3.png");
    this.load.image("player_energy", "asset_manifest/assets/downloaded/player_energy/chipBlue.png");
    this.load.image("player_health", "asset_manifest/assets/downloaded/player_health/chipRedWhite.png");
    this.load.image("reward_card_1", "asset_manifest/assets/downloaded/reward_card_1/cardBack_green1.png");
    this.load.image("reward_card_2", "asset_manifest/assets/downloaded/reward_card_2/cardBack_red2.png");
    this.load.image("reward_card_3", "asset_manifest/assets/downloaded/reward_card_3/cardBack_blue2.png");
    this.load.audio("sfx_attack", "asset_manifest/assets/downloaded/sfx_attack/dieThrow1.ogg");
    this.load.audio("sfx_block", "asset_manifest/assets/downloaded/sfx_block/chipsCollide1.ogg");
    this.load.audio("sfx_card_play", "asset_manifest/assets/downloaded/sfx_card_play/cardSlide1.ogg");
    this.load.audio("sfx_draw", "asset_manifest/assets/downloaded/sfx_draw/cardSlide2.ogg");
    this.load.audio("sfx_enemy_hit", "asset_manifest/assets/downloaded/sfx_enemy_hit/chipsCollide2.ogg");
    this.load.audio("sfx_heal", "asset_manifest/assets/downloaded/sfx_heal/cardPlace1.ogg");
    this.load.audio("sfx_select", "asset_manifest/assets/downloaded/sfx_select/dieShuffle1.ogg");
    this.load.audio("sfx_end_turn", "asset_manifest/assets/downloaded/sfx_end_turn/confirmation_001.ogg");
    this.load.audio("sfx_lose", "asset_manifest/assets/downloaded/sfx_lose/error_008.ogg");
    this.load.audio("sfx_win", "asset_manifest/assets/downloaded/sfx_win/confirmation_004.ogg");
    this.load.image("hint_background_crypt", "asset_manifest/assets/downloaded/hint_background_crypt/dannorder-crypt_of_dracula-cc0_0.png");
    this.load.image("hint_energy_icon", "asset_manifest/assets/downloaded/hint_energy_icon/icon_repeat_outline.png");
  }
  create() {
    this.scene.start("main_menu");
  }
  update() {
  }
};

// ../../../../../tmp/tmpontuem0m/integration_pass/integration_pass/scenes/MainMenuScene.ts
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
    this.add.text(width / 2, height / 2 - 60, "Grave Hand", { fontSize: "40px", color: "#ffffff" }).setOrigin(0.5);
    this.add.text(width / 2, height / 2 + 20, "Press SPACE or click to play", { fontSize: "20px", color: "#ffec27" }).setOrigin(0.5);
    const go = () => this.scene.start("battle_field");
    this.input.keyboard?.once("keydown-SPACE", go);
    this.input.keyboard?.once("keydown-ENTER", go);
    this.input.once("pointerdown", go);
    this.input.keyboard?.on("keydown-1", () => this.scene.start("deck_builder"));
  }
  update() {
  }
};

// ../../../../../tmp/tmpontuem0m/integration_pass/integration_pass/scenes/DeckBuilderScene.ts
import Phaser3 from "phaser";
var DeckBuilderScene = class extends Phaser3.Scene {
  constructor() {
    super("deck_builder");
  }
  preload() {
  }
  create() {
    const { width, height } = this.scale;
    this.cameras.main.setBackgroundColor("#1d2b53");
    this.add.text(width / 2, height / 2 - 60, "Deck Builder", { fontSize: "40px", color: "#ffffff" }).setOrigin(0.5);
    this.add.text(width / 2, height / 2 + 20, "Press SPACE or click to play", { fontSize: "20px", color: "#ffec27" }).setOrigin(0.5);
    const go = () => this.scene.start("main_menu");
    this.input.keyboard?.once("keydown-SPACE", go);
    this.input.keyboard?.once("keydown-ENTER", go);
    this.input.once("pointerdown", go);
  }
  update() {
  }
};

// ../../../../../tmp/tmpontuem0m/integration_pass/integration_pass/scenes/GameScene.ts
import Phaser13 from "phaser";

// ../../../../../tmp/tmpontuem0m/audio_feedback/src/systems/audio/AudioManager.ts
import Phaser4 from "phaser";

// ../../../../../tmp/tmpontuem0m/scene_boot/src/assets/AssetManifest.ts
var IMG = "asset_manifest/assets/downloaded";
var ASSET_MANIFEST = [
  { key: "card_back", path: `${IMG}/card_back/card_back.png`, type: "image", width: 64, height: 64 },
  { key: "card_club_10", path: `${IMG}/card_club_10/card_clubs_10.png`, type: "image", width: 64, height: 64 },
  { key: "card_club_5", path: `${IMG}/card_club_5/card_clubs_05.png`, type: "image", width: 64, height: 64 },
  { key: "card_club_a", path: `${IMG}/card_club_a/card_clubs_A.png`, type: "image", width: 64, height: 64 },
  { key: "card_club_k", path: `${IMG}/card_club_k/card_clubs_K.png`, type: "image", width: 64, height: 64 },
  { key: "card_diamond_10", path: `${IMG}/card_diamond_10/card_diamonds_10.png`, type: "image", width: 64, height: 64 },
  { key: "card_diamond_5", path: `${IMG}/card_diamond_5/card_diamonds_05.png`, type: "image", width: 64, height: 64 },
  { key: "card_diamond_a", path: `${IMG}/card_diamond_a/card_diamonds_A.png`, type: "image", width: 64, height: 64 },
  { key: "card_diamond_k", path: `${IMG}/card_diamond_k/card_diamonds_K.png`, type: "image", width: 64, height: 64 },
  { key: "card_empty", path: `${IMG}/card_empty/card_empty.png`, type: "image", width: 64, height: 64 },
  { key: "card_heart_10", path: `${IMG}/card_heart_10/card_hearts_10.png`, type: "image", width: 64, height: 64 },
  { key: "card_heart_5", path: `${IMG}/card_heart_5/card_hearts_05.png`, type: "image", width: 64, height: 64 },
  { key: "card_heart_a", path: `${IMG}/card_heart_a/card_hearts_A.png`, type: "image", width: 64, height: 64 },
  { key: "card_heart_k", path: `${IMG}/card_heart_k/card_hearts_K.png`, type: "image", width: 64, height: 64 },
  { key: "card_joker", path: `${IMG}/card_joker/card_joker_black.png`, type: "image", width: 64, height: 64 },
  { key: "card_spade_10", path: `${IMG}/card_spade_10/card_spades_10.png`, type: "image", width: 64, height: 64 },
  { key: "card_spade_5", path: `${IMG}/card_spade_5/card_spades_05.png`, type: "image", width: 64, height: 64 },
  { key: "card_spade_a", path: `${IMG}/card_spade_a/card_spades_A.png`, type: "image", width: 64, height: 64 },
  { key: "card_spade_k", path: `${IMG}/card_spade_k/card_spades_K.png`, type: "image", width: 64, height: 64 },
  { key: "background", path: `${IMG}/background/cardBack_red1.png`, type: "image", width: 140, height: 190 },
  { key: "card_slot", path: `${IMG}/card_slot/cardBack_blue1.png`, type: "image", width: 140, height: 190 },
  { key: "enemy_die", path: `${IMG}/enemy_die/dieRed1.png`, type: "image", width: 64, height: 64 },
  { key: "enemy_die_boss", path: `${IMG}/enemy_die_boss/dieRed_border6.png`, type: "image", width: 68, height: 68 },
  { key: "intent_attack", path: `${IMG}/intent_attack/dieWhite1.png`, type: "image", width: 64, height: 64 },
  { key: "intent_block", path: `${IMG}/intent_block/dieWhite_border1.png`, type: "image", width: 68, height: 68 },
  { key: "intent_buff", path: `${IMG}/intent_buff/dieWhite_border3.png`, type: "image", width: 68, height: 68 },
  { key: "player_energy", path: `${IMG}/player_energy/chipBlue.png`, type: "image", width: 64, height: 64 },
  { key: "player_health", path: `${IMG}/player_health/chipRedWhite.png`, type: "image", width: 64, height: 64 },
  { key: "reward_card_1", path: `${IMG}/reward_card_1/cardBack_green1.png`, type: "image", width: 140, height: 190 },
  { key: "reward_card_2", path: `${IMG}/reward_card_2/cardBack_red2.png`, type: "image", width: 140, height: 190 },
  { key: "reward_card_3", path: `${IMG}/reward_card_3/cardBack_blue2.png`, type: "image", width: 140, height: 190 },
  { key: "hint_background_crypt", path: `${IMG}/hint_background_crypt/dannorder-crypt_of_dracula-cc0_0.png`, type: "image" },
  { key: "hint_energy_icon", path: `${IMG}/hint_energy_icon/icon_repeat_outline.png`, type: "image" },
  { key: "sfx_attack", path: `${IMG}/sfx_attack/dieThrow1.ogg`, type: "audio" },
  { key: "sfx_block", path: `${IMG}/sfx_block/chipsCollide1.ogg`, type: "audio" },
  { key: "sfx_card_play", path: `${IMG}/sfx_card_play/cardSlide1.ogg`, type: "audio" },
  { key: "sfx_draw", path: `${IMG}/sfx_draw/cardSlide2.ogg`, type: "audio" },
  { key: "sfx_enemy_hit", path: `${IMG}/sfx_enemy_hit/chipsCollide2.ogg`, type: "audio" },
  { key: "sfx_heal", path: `${IMG}/sfx_heal/cardPlace1.ogg`, type: "audio" },
  { key: "sfx_select", path: `${IMG}/sfx_select/dieShuffle1.ogg`, type: "audio" },
  { key: "sfx_end_turn", path: `${IMG}/sfx_end_turn/confirmation_001.ogg`, type: "audio" },
  { key: "sfx_lose", path: `${IMG}/sfx_lose/error_008.ogg`, type: "audio" },
  { key: "sfx_win", path: `${IMG}/sfx_win/confirmation_004.ogg`, type: "audio" }
];
var KEY_PATTERN = /^[a-z0-9_]+$/;
function validateManifest(manifest = ASSET_MANIFEST) {
  const errors = [];
  const duplicates = [];
  const seen = /* @__PURE__ */ new Set();
  for (const entry of manifest) {
    if (!KEY_PATTERN.test(entry.key)) {
      errors.push(`invalid key format: "${entry.key}"`);
    }
    if (seen.has(entry.key)) {
      duplicates.push(entry.key);
    }
    seen.add(entry.key);
    if (typeof entry.path !== "string" || entry.path.length === 0) {
      errors.push(`missing path for key "${entry.key}"`);
    }
    if (entry.type !== "image" && entry.type !== "audio") {
      errors.push(`unknown type "${entry.type}" for key "${entry.key}"`);
    }
  }
  return { valid: errors.length === 0 && duplicates.length === 0, errors, duplicates };
}

// ../../../../../tmp/tmpontuem0m/audio_feedback/src/systems/audio/SfxRegistry.ts
var DEFAULTS = { volume: 0.3, throttleMs: 60 };
function fromManifest(entityId, overrides = {}) {
  const entry = ASSET_MANIFEST[entityId];
  return {
    key: entry ? entry.key : entityId,
    volume: overrides.volume ?? DEFAULTS.volume,
    throttleMs: overrides.throttleMs ?? DEFAULTS.throttleMs
  };
}
var SFX_REGISTRY = {
  attack: fromManifest("sfx_attack", { volume: 0.35, throttleMs: 80 }),
  block: fromManifest("sfx_block", { volume: 0.3 }),
  heal: fromManifest("sfx_heal", { volume: 0.3 }),
  card_play: fromManifest("sfx_card_play", { volume: 0.35 }),
  draw: fromManifest("sfx_draw", { volume: 0.25, throttleMs: 40 }),
  enemy_hit: fromManifest("sfx_enemy_hit", { volume: 0.35, throttleMs: 80 }),
  select: fromManifest("sfx_select", { volume: 0.3 }),
  end_turn: fromManifest("sfx_end_turn", { volume: 0.35 }),
  win: fromManifest("sfx_win", { volume: 0.5, throttleMs: 500 }),
  lose: fromManifest("sfx_lose", { volume: 0.5, throttleMs: 500 })
};
function getSfxEntry(name) {
  return SFX_REGISTRY[name];
}
function getSfxKeys() {
  return Object.values(SFX_REGISTRY).map((entry) => entry.key);
}

// ../../../../../tmp/tmpontuem0m/audio_feedback/src/systems/audio/AudioManager.ts
var AudioManager = class {
  scene;
  masterVolume;
  throttleMs;
  lastPlayed = /* @__PURE__ */ new Map();
  locked = true;
  muted = false;
  constructor(scene, config2 = {}) {
    this.scene = scene;
    this.masterVolume = Phaser4.Math.Clamp(config2.masterVolume ?? 0.5, 0, 1);
    this.throttleMs = Math.max(0, config2.throttleMs ?? 60);
    const ctx = this.scene.sound.context;
    if (ctx && ctx.state === "running") this.locked = false;
    this.scene.input.on(Phaser4.Input.Events.POINTER_DOWN, this.unlock, this);
    this.scene.input.keyboard?.on("keydown", this.unlock, this);
    this.scene.sound.once(Phaser4.Sound.Events.UNLOCKED, () => {
      this.locked = false;
    });
    this.scene.sound.on(Phaser4.Sound.Events.UNLOCKED, () => {
      this.locked = false;
    });
  }
  /** Called on first user gesture; resumes the audio context if locked. */
  unlock() {
    if (!this.locked) return;
    try {
      this.scene.sound.unlockAudio();
      const ctx = this.scene.sound.context;
      if (ctx && typeof ctx.resume === "function") ctx.resume();
      this.locked = false;
    } catch {
    }
  }
  /** True while the browser audio context has not yet been unlocked. */
  isLocked() {
    return this.locked;
  }
  setMasterVolume(volume) {
    this.masterVolume = Phaser4.Math.Clamp(volume, 0, 1);
    if (this.scene.sound.volume !== this.masterVolume) {
      this.scene.sound.setVolume(this.masterVolume);
    }
  }
  getMasterVolume() {
    return this.masterVolume;
  }
  setMuted(muted) {
    this.muted = muted;
    this.scene.sound.mute = muted;
  }
  isMuted() {
    return this.muted;
  }
  /**
   * Play a logical SFX name. Unknown names, missing audio cache entries,
   * locked audio contexts, and throttled repeats are all skipped silently.
   */
  play(name) {
    if (this.locked || this.muted) return;
    const entry = getSfxEntry(name);
    if (!entry) return;
    if (!this.scene.cache.audio.exists(entry.key)) return;
    const now = this.scene.time.now;
    const last = this.lastPlayed.get(entry.key) ?? -Infinity;
    const throttle = Math.max(this.throttleMs, entry.throttleMs);
    if (now - last < throttle) return;
    this.lastPlayed.set(entry.key, now);
    try {
      this.scene.sound.play(entry.key, { volume: entry.volume });
    } catch {
    }
  }
  /** All Phaser audio cache keys this manager may play (for preload checks). */
  keys() {
    return getSfxKeys();
  }
  destroy() {
    this.scene.input.off(Phaser4.Input.Events.POINTER_DOWN, this.unlock, this);
    this.scene.input.keyboard?.off("keydown", this.unlock, this);
    this.scene.sound.off(Phaser4.Sound.Events.UNLOCKED);
    this.lastPlayed.clear();
  }
};

// ../../../../../tmp/tmpontuem0m/audio_feedback/src/systems/feedback/DamagePopups.ts
var STYLES = {
  damage: { color: 16733525, prefix: "-", stroke: 3342336 },
  block: { color: 8378623, prefix: "+", stroke: 8755 },
  heal: { color: 8388511, prefix: "+", stroke: 13073 }
};
var DamagePopups = class {
  scene;
  maxPopups;
  active = [];
  constructor(scene, maxPopups = 24) {
    this.scene = scene;
    this.maxPopups = Math.max(1, maxPopups);
  }
  /** Show a popup of the given kind at (x, y) with the given amount. */
  show(x, y, amount, kind = "damage") {
    if (!Number.isFinite(amount) || amount <= 0) return;
    if (!Number.isFinite(x) || !Number.isFinite(y)) return;
    if (this.active.length >= this.maxPopups) {
      const oldest = this.active.shift();
      oldest?.destroy();
    }
    const style = STYLES[kind];
    const text = this.scene.add.text(x, y, `${style.prefix}${Math.round(amount)}`, {
      fontFamily: "Georgia, serif",
      fontSize: "28px",
      color: `#${style.color.toString(16).padStart(6, "0")}`,
      stroke: `#${style.stroke.toString(16).padStart(6, "0")}`,
      strokeThickness: 4
    }).setOrigin(0.5).setDepth(900);
    this.active.push(text);
    this.scene.tweens.add({
      targets: text,
      y: y - 60,
      alpha: { from: 1, to: 0 },
      scale: { from: 1.15, to: 1 },
      duration: 800,
      ease: "Quad.out",
      onComplete: () => {
        const idx = this.active.indexOf(text);
        if (idx >= 0) this.active.splice(idx, 1);
        text.destroy();
      }
    });
  }
  showDamage(x, y, amount, color) {
    this.show(x, y, amount, "damage");
    if (color !== void 0) {
      const last = this.active[this.active.length - 1];
      last?.setColor(`#${color.toString(16).padStart(6, "0")}`);
    }
  }
  showBlock(x, y, amount) {
    this.show(x, y, amount, "block");
  }
  showHeal(x, y, amount) {
    this.show(x, y, amount, "heal");
  }
  /** Remove all live popups immediately (e.g. on scene shutdown). */
  clear() {
    for (const t of this.active) t.destroy();
    this.active.length = 0;
  }
  destroy() {
    this.clear();
  }
};

// ../../../../../tmp/tmpontuem0m/audio_feedback/src/systems/feedback/ScreenShake.ts
import Phaser5 from "phaser";
var ScreenShake = class {
  scene;
  reducedMotion;
  baseDuration = 220;
  baseIntensity = 8e-3;
  constructor(scene, reducedMotion = false) {
    this.scene = scene;
    this.reducedMotion = reducedMotion;
  }
  setReducedMotion(reduced) {
    this.reducedMotion = reduced;
    if (reduced) this.stop();
  }
  isReducedMotion() {
    return this.reducedMotion;
  }
  /**
   * Trigger a shake scaled by intensity (1 = normal enemy attack).
   * No-op when reduced motion is enabled or the camera is missing.
   */
  kick(intensity = 1) {
    if (this.reducedMotion) return;
    const cam = this.scene.cameras.main;
    if (!cam) return;
    const i = Phaser5.Math.Clamp(intensity, 0, 4);
    cam.shake(
      this.baseDuration * (0.6 + 0.4 * i),
      this.baseIntensity * i,
      true
    );
  }
  /** Heavy shake, e.g. boss attacks. */
  kickHeavy() {
    this.kick(2);
  }
  /** Light nudge, e.g. card impacts. */
  kickLight() {
    this.kick(0.4);
  }
  stop() {
    this.scene.cameras.main?.shakeEffect.reset();
  }
};

// ../../../../../tmp/tmpontuem0m/audio_feedback/src/systems/feedback/FeedbackBus.ts
var FeedbackBus = class {
  scene;
  audio;
  shake;
  popups;
  reducedMotion;
  flashRect = null;
  constructor(scene, audio, reducedMotion = false) {
    this.scene = scene;
    this.audio = audio;
    this.shake = new ScreenShake(scene, reducedMotion);
    this.popups = new DamagePopups(scene);
    this.reducedMotion = reducedMotion;
  }
  setReducedMotion(reduced) {
    this.reducedMotion = reduced;
    this.shake.setReducedMotion(reduced);
  }
  isReducedMotion() {
    return this.reducedMotion;
  }
  /** Emit a feedback event with optional payload (positions, amounts). */
  emit(event, payload = {}) {
    const { x, y, amount, target, intensity } = payload;
    switch (event) {
      case "attack":
        this.audio.playAttack();
        if (target === "enemy") this.hitFlash(16724787);
        this.shake.kick((intensity ?? 1) * 0.6);
        if (amount && amount > 0 && x !== void 0 && y !== void 0) {
          this.popups.showDamage(x, y, amount);
        }
        break;
      case "enemy_hit":
        this.audio.playEnemyHit();
        this.hitFlash(16720418);
        this.shake.kick(intensity ?? 1);
        if (amount && amount > 0 && x !== void 0 && y !== void 0) {
          this.popups.showDamage(x, y, amount, 16737894);
        }
        break;
      case "block":
        this.audio.playBlock();
        if (amount && amount > 0 && x !== void 0 && y !== void 0) {
          this.popups.showBlock(x, y, amount);
        }
        break;
      case "heal":
        this.audio.playHeal();
        if (amount && amount > 0 && x !== void 0 && y !== void 0) {
          this.popups.showHeal(x, y, amount);
        }
        break;
      case "card_play":
        this.audio.playCardPlay();
        break;
      case "draw":
        this.audio.playDraw();
        break;
      case "select":
        this.audio.playSelect();
        break;
      case "end_turn":
        this.audio.playEndTurn();
        break;
      case "win":
        this.audio.playWin();
        break;
      case "lose":
        this.audio.playLose();
        break;
    }
  }
  /**
   * Full-screen color flash. Skipped entirely in reduced-motion mode.
   */
  hitFlash(color) {
    if (this.reducedMotion) return;
    const cam = this.scene.cameras.main;
    if (!this.flashRect) {
      this.flashRect = this.scene.add.rectangle(
        cam.width / 2,
        cam.height / 2,
        cam.width,
        cam.height,
        color,
        0
      ).setDepth(1e3).setScrollFactor(0);
    }
    const rect = this.flashRect;
    rect.setFillStyle(color, 0.35);
    this.scene.tweens.add({
      targets: rect,
      alpha: { from: 1, to: 0 },
      duration: 180,
      ease: "Quad.out",
      onComplete: () => {
        rect.setFillStyle(color, 0);
      }
    });
  }
  /** Direct access for scenes that want popup/shake primitives. */
  getPopups() {
    return this.popups;
  }
  getShake() {
    return this.shake;
  }
  getAudio() {
    return this.audio;
  }
  destroy() {
    this.popups.destroy();
    this.flashRect?.destroy();
    this.flashRect = null;
  }
};

// ../../../../../tmp/tmpontuem0m/core_config/src/config/CardsConfig.ts
var CARD_DEFINITIONS = [
  {
    id: "strike",
    name: "Strike",
    type: "attack",
    cost: 1,
    value: 6,
    assetKey: "card_spade_a",
    description: "Deal 6 damage."
  },
  {
    id: "heavy_strike",
    name: "Heavy Strike",
    type: "attack",
    cost: 2,
    value: 12,
    assetKey: "card_spade_k",
    description: "Deal 12 damage."
  },
  {
    id: "cleave",
    name: "Cleave",
    type: "attack",
    cost: 3,
    value: 18,
    assetKey: "card_spade_10",
    description: "Deal 18 damage."
  },
  {
    id: "guard",
    name: "Guard",
    type: "block",
    cost: 1,
    value: 5,
    assetKey: "card_heart_a",
    description: "Gain 5 block."
  },
  {
    id: "bulwark",
    name: "Bulwark",
    type: "block",
    cost: 2,
    value: 11,
    assetKey: "card_heart_k",
    description: "Gain 11 block."
  },
  {
    id: "fortify",
    name: "Fortify",
    type: "block",
    cost: 3,
    value: 16,
    assetKey: "card_heart_10",
    description: "Gain 16 block."
  },
  {
    id: "mend",
    name: "Mend",
    type: "heal",
    cost: 1,
    value: 4,
    assetKey: "card_diamond_a",
    description: "Heal 4 HP."
  },
  {
    id: "salve",
    name: "Salve",
    type: "heal",
    cost: 2,
    value: 9,
    assetKey: "card_diamond_k",
    description: "Heal 9 HP."
  },
  {
    id: "dark_prayer",
    name: "Dark Prayer",
    type: "heal",
    cost: 3,
    value: 14,
    assetKey: "card_diamond_10",
    description: "Heal 14 HP."
  },
  {
    id: "wild_swing",
    name: "Wild Swing",
    type: "attack",
    cost: 1,
    value: 4,
    assetKey: "card_club_a",
    description: "Deal 4 damage. Draw 1 card."
  },
  {
    id: "heavy_blow",
    name: "Heavy Blow",
    type: "attack",
    cost: 2,
    value: 14,
    assetKey: "card_spade_q",
    description: "Deal 14 damage."
  },
  {
    id: "grave_slash",
    name: "Grave Slash",
    type: "attack",
    cost: 1,
    value: 8,
    assetKey: "card_spade_j",
    description: "Deal 8 damage."
  },
  {
    id: "entomb",
    name: "Entomb",
    type: "block",
    cost: 2,
    value: 13,
    assetKey: "card_heart_q",
    description: "Gain 13 block."
  },
  {
    id: "crypt_wall",
    name: "Crypt Wall",
    type: "block",
    cost: 1,
    value: 7,
    assetKey: "card_heart_j",
    description: "Gain 7 block."
  },
  {
    id: "dark_pact",
    name: "Dark Pact",
    type: "heal",
    cost: 1,
    value: 6,
    assetKey: "card_diamond_q",
    description: "Heal 6 HP."
  },
  {
    id: "blood_communion",
    name: "Blood Communion",
    type: "heal",
    cost: 2,
    value: 11,
    assetKey: "card_diamond_j",
    description: "Heal 11 HP."
  },
  {
    id: "shovel_bash",
    name: "Shovel Bash",
    type: "attack",
    cost: 1,
    value: 5,
    assetKey: "card_club_k",
    description: "Deal 5 damage."
  },
  {
    id: "lucky_charm",
    name: "Lucky Charm",
    type: "block",
    cost: 0,
    value: 3,
    assetKey: "card_club_q",
    description: "Gain 3 block."
  },
  {
    id: "jokers_favor",
    name: "Joker's Favor",
    type: "attack",
    cost: 1,
    value: 7,
    assetKey: "card_joker",
    description: "Deal 7 damage."
  }
];
var CARDS = Object.freeze(
  Object.fromEntries(CARD_DEFINITIONS.map((c) => [c.id, c]))
);

// ../../../../../tmp/tmpontuem0m/scene_boot/src/assets/PlaceholderFactory.ts
var PLACEHOLDER_COLORS = {
  card: 4872826,
  background: 3811882,
  chip: 8014410,
  die: 8006186,
  hint: 2767434
};
function colorFor(entry) {
  if (entry.key.startsWith("card_")) return PLACEHOLDER_COLORS.card;
  if (entry.key.startsWith("background") || entry.key.startsWith("reward_card")) return PLACEHOLDER_COLORS.background;
  if (entry.key.startsWith("player_")) return PLACEHOLDER_COLORS.chip;
  if (entry.key.startsWith("enemy_") || entry.key.startsWith("intent_")) return PLACEHOLDER_COLORS.die;
  return PLACEHOLDER_COLORS.hint;
}
var PlaceholderFactory = class {
  /** Returns true if a placeholder was created, false if one already existed. */
  static createPlaceholder(scene, entry) {
    if (entry.type !== "image") {
      console.warn(`[PlaceholderFactory] audio asset "${entry.key}" failed; no placeholder possible (skipping gracefully).`);
      return false;
    }
    if (scene.textures.exists(entry.key)) {
      return false;
    }
    const w = entry.width ?? 64;
    const h = entry.height ?? 64;
    const g = scene.make.graphics({ x: 0, y: 0 }, false);
    const fill = colorFor(entry);
    g.fillStyle(fill, 1);
    g.fillRect(0, 0, w, h);
    g.lineStyle(2, 16777215, 0.8);
    g.strokeRect(1, 1, w - 2, h - 2);
    g.lineStyle(1, 0, 0.4);
    for (let y = 8; y < h; y += 8) {
      g.beginPath();
      g.moveTo(4, y);
      g.lineTo(w - 4, y);
      g.strokePath();
    }
    g.generateTexture(entry.key, w, h);
    g.destroy();
    console.warn(`[PlaceholderFactory] generated placeholder texture for "${entry.key}" (${w}x${h}).`);
    return true;
  }
  /** Ensures every image key in the manifest has SOME texture available. */
  static ensureAllPlaceholders(scene, entries) {
    let created = 0;
    for (const entry of entries) {
      if (entry.type === "image" && !scene.textures.exists(entry.key)) {
        if (this.createPlaceholder(scene, entry)) created++;
      }
    }
    return created;
  }
};

// ../../../../../tmp/tmpontuem0m/scene_boot/src/scenes/BootScene.ts
import Phaser6 from "phaser";

// ../../../../../tmp/tmpontuem0m/scene_boot/src/scenes/sceneKeys.ts
var SCENE_KEYS = {
  PRELOADER: "preloader",
  MAIN_MENU: "main_menu",
  DECK_BUILDER: "deck_builder",
  BATTLE_FIELD: "battle_field",
  GAME_OVER: "game_over",
  VICTORY: "victory"
};

// ../../../../../tmp/tmpontuem0m/scene_boot/src/scenes/PreloadScene.ts
var MAX_RETRIES = 2;
var PreloadScene = class {
  scene;
  failed = /* @__PURE__ */ new Map();
  // key -> retry count
  queued = false;
  constructor(scene) {
    this.scene = scene;
  }
  /** Queue every manifest asset. Call from the host scene's preload(). */
  loadAll(callbacks = {}) {
    const validation = validateManifest();
    if (!validation.valid) {
      console.warn("[PreloadScene] manifest issues:", validation.errors, "duplicates:", validation.duplicates);
    }
    this.scene.load.on("progress", (pct) => {
      if (callbacks.onProgress) callbacks.onProgress(pct);
    });
    this.scene.load.on("loaderror", (file) => {
      const key = file.key;
      const retries = this.failed.get(key) ?? 0;
      this.failed.set(key, retries + 1);
      if (callbacks.onFileError) callbacks.onFileError(key);
      console.warn(`[PreloadScene] failed to load "${key}" (attempt ${retries + 1}).`);
    });
    this.scene.load.once("complete", () => {
      const failedKeys = Array.from(this.failed.keys());
      if (callbacks.onComplete) callbacks.onComplete(failedKeys);
    });
    for (const entry of ASSET_MANIFEST) {
      this.queueEntry(entry);
    }
  }
  /** Queue a single entry with double-load prevention. */
  queueEntry(entry) {
    const alreadyLoaded = entry.type === "image" ? this.scene.textures.exists(entry.key) : this.scene.cache.audio.exists(entry.key);
    if (alreadyLoaded) {
      console.warn(`[PreloadScene] skipping double-load of "${entry.key}" (already cached).`);
      return;
    }
    if (entry.type === "image") {
      this.scene.load.image(entry.key, entry.path);
    } else {
      this.scene.load.audio(entry.key, entry.path);
    }
  }
  /**
   * Retry failed loads (with cache-busting) outside preload; call from the
   * host scene's create(). Returns keys that still need placeholder fallback.
   */
  retryFailed() {
    const toRetry = [];
    for (const [key, retries] of this.failed) {
      if (retries <= MAX_RETRIES) {
        const entry = ASSET_MANIFEST.find((e) => e.key === key);
        if (entry) toRetry.push(entry);
      }
    }
    if (toRetry.length === 0) return [];
    this.queued = true;
    this.scene.load.once("complete", () => {
      this.queued = false;
      this.applyPlaceholders();
    });
    for (const entry of toRetry) {
      const bust = entry.path + (entry.path.includes("?") ? "&" : "?") + "r=" + (this.failed.get(entry.key) ?? 1);
      if (entry.type === "image") {
        this.scene.load.image(entry.key, bust);
      } else {
        this.scene.load.audio(entry.key, bust);
      }
    }
    this.scene.load.start();
    return toRetry.map((e) => e.key);
  }
  /** Final safety net: placeholder textures for anything still missing. */
  applyPlaceholders() {
    const stillFailed = Array.from(this.failed.keys()).filter((key) => {
      const entry = ASSET_MANIFEST.find((e) => e.key === key);
      return !!entry && entry.type === "image" && !this.scene.textures.exists(key);
    });
    let created = 0;
    for (const key of stillFailed) {
      const entry = ASSET_MANIFEST.find((e) => e.key === key);
      if (entry && PlaceholderFactory.createPlaceholder(this.scene, entry)) created++;
    }
    return created;
  }
  get isRetrying() {
    return this.queued;
  }
  get failedKeys() {
    return Array.from(this.failed.keys());
  }
};

// ../../../../../tmp/tmpontuem0m/scene_boot/src/scenes/BootScene.ts
var BootScene = class extends Phaser6.Scene {
  preload() {
    const w = this.scale.width;
    const h = this.scale.height;
    this.progressBox = this.add.graphics();
    this.progressBox.fillStyle(2236962, 0.8);
    this.progressBox.fillRect(w / 2 - 210, h / 2 - 40, 420, 60);
    this.progressBar = this.add.graphics();
    this.loadingText = this.add.text(w / 2, h / 2 - 70, "Summoning the crypt...", {
      fontFamily: "Georgia, serif",
      fontSize: "22px",
      color: "#c9b98a"
    }).setOrigin(0.5);
    this.pctText = this.add.text(w / 2, h / 2 + 40, "0%", {
      fontFamily: "Georgia, serif",
      fontSize: "14px",
      color: "#8a8a8a"
    }).setOrigin(0.5);
    this.pipeline = new PreloadScene(this);
    this.pipeline.loadAll({
      onProgress: (pct) => {
        this.progressBar.clear();
        this.progressBar.fillStyle(9050650, 1);
        this.progressBar.fillRect(w / 2 - 200, h / 2 - 30, 400 * pct, 40);
        this.pctText.setText(`${Math.round(pct * 100)}%`);
      },
      onFileError: (key) => {
        this.loadingText.setText(`Missing relic: ${key} \u2014 improvising...`);
      },
      onComplete: (failedKeys) => {
        this.loadDone = true;
        if (failedKeys.length > 0) {
          console.warn("[BootScene] assets failed, will retry:", failedKeys);
        }
      }
    });
  }
  create() {
    if (this.pipeline.failedKeys.length > 0) {
      this.pipeline.retryFailed();
      this.retryTimer = this.time.delayedCall(2500, () => {
        this.pipeline.applyPlaceholders();
        this.finishBoot();
      });
    } else {
      this.finishBoot();
    }
  }
  update(time, delta) {
    if (!this.loadDone || this.pipeline.isRetrying) {
      const pulse = 0.6 + 0.4 * Math.sin(time / 250);
      this.loadingText.setAlpha(pulse);
    } else {
      this.loadingText.setAlpha(1);
    }
    if (this.progressBar) {
      this.progressBar.setDepth(10);
    }
  }
  pipeline;
  progressBar;
  progressBox;
  loadingText;
  pctText;
  loadDone = false;
  retryTimer = 0;
  constructor() {
    super(SCENE_KEYS.PRELOADER);
  }
  finishBoot() {
    const created = PlaceholderFactory.ensureAllPlaceholders(this, ASSET_MANIFEST);
    if (created > 0) {
      console.warn(`[BootScene] created ${created} placeholder textures for missing assets.`);
    }
    this.cameras.main.fadeOut(300, 0, 0, 0);
    this.cameras.main.once(Phaser6.Cameras.Scene2D.EFFECT_COMPLETE, () => {
      this.scene.start(SCENE_KEYS.MAIN_MENU);
    });
  }
};

// ../../../../../tmp/tmpontuem0m/scenes_flow/src/scenes/BattleScene.ts
import Phaser7 from "phaser";
var SkirmishBattle = class {
  st;
  constructor(run) {
    const rng = new Phaser7.Math.RandomDataGenerator([String(run.seed + run.battleIndex)]);
    this.st = {
      hp: run.playerHp,
      maxHp: run.maxHp,
      enemyHp: 30 + run.battleIndex * 10,
      enemyMaxHp: 30 + run.battleIndex * 10,
      energy: 3,
      hand: [],
      intent: { kind: "attack", value: 6 },
      turn: 0,
      rng
    };
    this.st.hand = this.drawHand();
    this.rollIntent();
  }
  drawHand() {
    const pool = ["strike", "strike", "block", "heal"];
    return Array.from({ length: 5 }, () => pool[Math.floor(this.st.rng.frac() * pool.length)]);
  }
  rollIntent() {
    const r = this.st.rng.frac();
    if (r < 0.6) this.st.intent = { kind: "attack", value: 5 + this.st.turn * 2 };
    else if (r < 0.85) this.st.intent = { kind: "block", value: 6 };
    else this.st.intent = { kind: "buff", value: 3 };
  }
  startBattle(_run) {
  }
  getHand() {
    return this.st.hand;
  }
  getEnergy() {
    return this.st.energy;
  }
  getPlayerHp() {
    return this.st.hp;
  }
  getEnemyHp() {
    return this.st.enemyHp;
  }
  getEnemyMaxHp() {
    return this.st.enemyMaxHp;
  }
  getIntent() {
    return this.st.intent;
  }
  playCard(index) {
    if (index < 0 || index >= this.st.hand.length) {
      return { applied: false, message: "Invalid card." };
    }
    if (this.st.energy <= 0) {
      return { applied: false, message: "Not enough energy." };
    }
    const card = this.st.hand[index];
    this.st.hand.splice(index, 1);
    this.st.energy -= 1;
    if (card === "strike") {
      this.st.enemyHp = Math.max(0, this.st.enemyHp - 6);
      return { applied: true, message: "Strike for 6!" };
    }
    if (card === "block") {
      return { applied: true, message: "You brace (block 5)." };
    }
    if (card === "heal") {
      this.st.hp = Math.min(this.st.maxHp, this.st.hp + 4);
      return { applied: true, message: "Heal 4." };
    }
    return { applied: false, message: "Unknown card." };
  }
  endTurn() {
    if (this.st.intent.kind === "attack") {
      this.st.hp = Math.max(0, this.st.hp - this.st.intent.value);
    }
    if (this.st.enemyHp <= 0) {
      return { playerHp: this.st.hp, enemyHp: 0, message: "Enemy defeated!", ended: "win" };
    }
    if (this.st.hp <= 0) {
      return { playerHp: 0, enemyHp: this.st.enemyHp, message: "You fall...", ended: "lose" };
    }
    this.st.turn += 1;
    this.st.energy = 3;
    this.st.hand = this.drawHand();
    this.rollIntent();
    return { playerHp: this.st.hp, enemyHp: this.st.enemyHp, message: "Enemy turn resolved.", ended: "none" };
  }
};
var BattleScene = class extends Phaser7.Scene {
  preload() {
    this.load.image("card_back", "asset_manifest/assets/downloaded/card_back/card_back.png");
    this.load.image("card_club_10", "asset_manifest/assets/downloaded/card_club_10/card_clubs_10.png");
    this.load.image("card_club_5", "asset_manifest/assets/downloaded/card_club_5/card_clubs_05.png");
    this.load.image("card_club_a", "asset_manifest/assets/downloaded/card_club_a/card_clubs_A.png");
    this.load.image("card_club_k", "asset_manifest/assets/downloaded/card_club_k/card_clubs_K.png");
    this.load.image("card_diamond_10", "asset_manifest/assets/downloaded/card_diamond_10/card_diamonds_10.png");
    this.load.image("card_diamond_5", "asset_manifest/assets/downloaded/card_diamond_5/card_diamonds_05.png");
    this.load.image("card_diamond_a", "asset_manifest/assets/downloaded/card_diamond_a/card_diamonds_A.png");
    this.load.image("card_diamond_k", "asset_manifest/assets/downloaded/card_diamond_k/card_diamonds_K.png");
    this.load.image("card_empty", "asset_manifest/assets/downloaded/card_empty/card_empty.png");
    this.load.image("card_heart_10", "asset_manifest/assets/downloaded/card_heart_10/card_hearts_10.png");
    this.load.image("card_heart_5", "asset_manifest/assets/downloaded/card_heart_5/card_hearts_05.png");
    this.load.image("card_heart_a", "asset_manifest/assets/downloaded/card_heart_a/card_hearts_A.png");
    this.load.image("card_heart_k", "asset_manifest/assets/downloaded/card_heart_k/card_hearts_K.png");
    this.load.image("card_joker", "asset_manifest/assets/downloaded/card_joker/card_joker_black.png");
    this.load.image("card_spade_10", "asset_manifest/assets/downloaded/card_spade_10/card_spades_10.png");
    this.load.image("card_spade_5", "asset_manifest/assets/downloaded/card_spade_5/card_spades_05.png");
    this.load.image("card_spade_a", "asset_manifest/assets/downloaded/card_spade_a/card_spades_A.png");
    this.load.image("card_spade_k", "asset_manifest/assets/downloaded/card_spade_k/card_spades_K.png");
    this.load.image("background", "asset_manifest/assets/downloaded/background/cardBack_red1.png");
    this.load.image("card_slot", "asset_manifest/assets/downloaded/card_slot/cardBack_blue1.png");
    this.load.image("enemy_die", "asset_manifest/assets/downloaded/enemy_die/dieRed1.png");
    this.load.image("enemy_die_boss", "asset_manifest/assets/downloaded/enemy_die_boss/dieRed_border6.png");
    this.load.image("intent_attack", "asset_manifest/assets/downloaded/intent_attack/dieWhite1.png");
    this.load.image("intent_block", "asset_manifest/assets/downloaded/intent_block/dieWhite_border1.png");
    this.load.image("intent_buff", "asset_manifest/assets/downloaded/intent_buff/dieWhite_border3.png");
    this.load.image("player_energy", "asset_manifest/assets/downloaded/player_energy/chipBlue.png");
    this.load.image("player_health", "asset_manifest/assets/downloaded/player_health/chipRedWhite.png");
    this.load.image("reward_card_1", "asset_manifest/assets/downloaded/reward_card_1/cardBack_green1.png");
    this.load.image("reward_card_2", "asset_manifest/assets/downloaded/reward_card_2/cardBack_red2.png");
    this.load.image("reward_card_3", "asset_manifest/assets/downloaded/reward_card_3/cardBack_blue2.png");
    this.load.audio("sfx_attack", "asset_manifest/assets/downloaded/sfx_attack/dieThrow1.ogg");
    this.load.audio("sfx_block", "asset_manifest/assets/downloaded/sfx_block/chipsCollide1.ogg");
    this.load.audio("sfx_card_play", "asset_manifest/assets/downloaded/sfx_card_play/cardSlide1.ogg");
    this.load.audio("sfx_draw", "asset_manifest/assets/downloaded/sfx_draw/cardSlide2.ogg");
    this.load.audio("sfx_enemy_hit", "asset_manifest/assets/downloaded/sfx_enemy_hit/chipsCollide2.ogg");
    this.load.audio("sfx_heal", "asset_manifest/assets/downloaded/sfx_heal/cardPlace1.ogg");
    this.load.audio("sfx_select", "asset_manifest/assets/downloaded/sfx_select/dieShuffle1.ogg");
    this.load.audio("sfx_end_turn", "asset_manifest/assets/downloaded/sfx_end_turn/confirmation_001.ogg");
    this.load.audio("sfx_lose", "asset_manifest/assets/downloaded/sfx_lose/error_008.ogg");
    this.load.audio("sfx_win", "asset_manifest/assets/downloaded/sfx_win/confirmation_004.ogg");
    this.load.image("hint_background_crypt", "asset_manifest/assets/downloaded/hint_background_crypt/dannorder-crypt_of_dracula-cc0_0.png");
    this.load.image("hint_energy_icon", "asset_manifest/assets/downloaded/hint_energy_icon/icon_repeat_outline.png");
  }
  create() {
    const { width, height } = this.scale;
    this.hpText = this.add.text(20, 20, "", { fontFamily: "Arial", fontSize: "20px", color: "#ff8888" });
    this.enemyText = this.add.text(width - 220, 20, "", { fontFamily: "Arial", fontSize: "20px", color: "#88ff88" });
    this.energyText = this.add.text(width / 2, 20, "", { fontFamily: "Arial", fontSize: "20px", color: "#ffee88" }).setOrigin(0.5, 0);
    this.logText = this.add.text(width / 2, height - 40, "", { fontFamily: "Arial", fontSize: "18px", color: "#cccccc" }).setOrigin(0.5);
    this.handContainer = this.add.container(0, 0);
    const endTurnBtn = this.add.text(width - 120, height / 2, "End Turn", {
      fontFamily: "Arial",
      fontSize: "22px",
      color: "#aaaaff"
    }).setOrigin(0.5).setInteractive({ useHandCursor: true });
    endTurnBtn.on("pointerover", () => endTurnBtn.setColor("#ffffff"));
    endTurnBtn.on("pointerout", () => endTurnBtn.setColor("#aaaaff"));
    endTurnBtn.on("pointerdown", () => this.endTurn());
    this.refresh();
  }
  update(_time, _delta) {
  }
  run;
  ctrl;
  hpText;
  enemyText;
  energyText;
  logText;
  handContainer;
  lockInput = false;
  constructor() {
    super({ key: "battle_field" });
  }
  init(data) {
    this.run = data?.run ?? {
      seed: 1234,
      battleIndex: 0,
      playerHp: 50,
      maxHp: 50,
      deck: ["strike", "strike", "block", "heal"]
    };
    this.ctrl = data?.controller ?? new SkirmishBattle(this.run);
    this.ctrl.startBattle(this.run);
    this.lockInput = false;
  }
  refresh(message) {
    this.hpText.setText(`HP: ${this.ctrl.getPlayerHp()}`);
    this.enemyText.setText(`Enemy: ${this.ctrl.getEnemyHp()} / ${this.ctrl.getEnemyMaxHp()}`);
    this.energyText.setText(`Energy: ${this.ctrl.getEnergy()}`);
    const intent = this.ctrl.getIntent();
    this.logText.setText(message ?? `Intent: ${intent.kind} ${intent.value}`);
    this.handContainer.removeAll(true);
    const hand = this.ctrl.getHand();
    const { width, height } = this.scale;
    hand.forEach((card, i) => {
      const x = width / 2 - (hand.length - 1) * 40 + i * 80;
      const label = this.add.text(x, height - 110, card, {
        fontFamily: "Arial",
        fontSize: "18px",
        color: "#ffffff",
        backgroundColor: "#333366",
        padding: { x: 8, y: 6 }
      }).setOrigin(0.5).setInteractive({ useHandCursor: true });
      label.on("pointerdown", () => this.playCard(i));
      this.handContainer.add(label);
    });
  }
  playCard(index) {
    if (this.lockInput) return;
    const res = this.ctrl.playCard(index);
    this.refresh(res.message);
  }
  endTurn() {
    if (this.lockInput) return;
    this.lockInput = true;
    const res = this.ctrl.endTurn();
    this.refresh(res.message);
    if (res.ended === "win") {
      this.time.delayedCall(400, () => {
        this.run.playerHp = res.playerHp;
        this.scene.start("deck_builder", { run: this.run });
      });
      return;
    }
    if (res.ended === "lose") {
      this.time.delayedCall(400, () => {
        this.scene.start("game_over", { run: this.run });
      });
      return;
    }
    this.lockInput = false;
  }
};

// ../../../../../tmp/tmpontuem0m/scenes_flow/src/scenes/MenuScene.ts
import Phaser8 from "phaser";
var NEW_RUN_STATE = {
  seed: 0,
  battleIndex: 0,
  playerHp: 50,
  maxHp: 50,
  deckIds: ["strike", "strike", "strike", "strike", "block", "block", "heal"]
};
var DEBOUNCE_MS = 350;
var MenuScene = class extends Phaser8.Scene {
  preload() {
    if (!this.textures.exists("background")) {
      this.load.image("background", "asset_manifest/assets/downloaded/background/cardBack_red1.png");
    }
    if (!this.textures.exists("card_joker") && this.cache.audio.exists === void 0) {
    }
    if (!this.textures.exists("card_joker")) {
      this.load.image("card_joker", "asset_manifest/assets/downloaded/card_joker/card_joker_black.png");
    }
  }
  create() {
    const { width, height } = this.scale;
    this.lastClickTime = 0;
    this.buttons = [];
    this.title = this.add.image(width / 2, height * 0.3, "background");
    this.title.setDisplaySize(180, 244);
    this.title.setTint(5579298);
    const joker = this.add.image(width / 2, height * 0.3, "card_joker");
    joker.setDisplaySize(96, 96);
    this.subtitle = this.add.text(width / 2, height * 0.52, "GRAVE HAND", {
      fontFamily: "Georgia, serif",
      fontSize: "48px",
      color: "#e8d8b0"
    }).setOrigin(0.5);
    this.add.text(width / 2, height * 0.6, "A crypt-delve deckbuilder", {
      fontFamily: "Georgia, serif",
      fontSize: "16px",
      color: "#9a8a6a"
    }).setOrigin(0.5);
    this.makeButton(width / 2, height * 0.7, "NEW RUN", () => this.startNewRun());
    this.makeButton(width / 2, height * 0.82, "HOW TO PLAY", () => this.showHelp());
    this.input.keyboard?.on("keydown-ENTER", () => this.startNewRun());
    this.events.once(Phaser8.Scenes.Events.SHUTDOWN, () => this.cleanup());
  }
  update(time, delta) {
    if (this.title && this.subtitle) {
      const bob = Math.sin(time * 2e-3) * 6;
      this.title.y = this.scale.height * 0.3 + bob * 0.5;
      this.subtitle.y = this.scale.height * 0.52 + bob;
    }
  }
  lastClickTime = 0;
  title;
  subtitle;
  buttons = [];
  constructor() {
    super({ key: "main_menu" });
  }
  makeButton(x, y, label, onClick) {
    const btn = this.add.container(x, y);
    const bg = this.add.image(0, 0, "card_slot").setDisplaySize(220, 48).setTint(3359795);
    const txt = this.add.text(0, 0, label, {
      fontFamily: "Georgia, serif",
      fontSize: "22px",
      color: "#e8d8b0"
    }).setOrigin(0.5);
    btn.add([bg, txt]);
    btn.setSize(220, 48);
    btn.setInteractive({ useHandCursor: true });
    btn.on("pointerover", () => bg.setTint(4478276));
    btn.on("pointerout", () => bg.setTint(3359795));
    btn.on("pointerdown", () => {
      const now = this.time.now;
      if (now - this.lastClickTime < DEBOUNCE_MS) return;
      this.lastClickTime = now;
      if (this.cache.audio.exists("sfx_select")) {
        this.sound.play("sfx_select", { volume: 0.3 });
      }
      onClick();
    });
    this.buttons.push(btn);
  }
  startNewRun() {
    const run = { ...NEW_RUN_STATE, seed: Date.now() & 2147483647 };
    this.scene.start("battle_field", { run });
  }
  showHelp() {
    const { width, height } = this.scale;
    const help = this.add.container(0, 0).setDepth(50);
    const dim = this.add.rectangle(width / 2, height / 2, width, height, 0, 0.75);
    const panel = this.add.text(
      width / 2,
      height / 2,
      "Draw 5 cards each turn.\nSpend 3 energy on attacks, blocks and heals.\nThe crypt monster telegraphs its next move \u2014 plan ahead.\n\nClick to close.",
      { fontFamily: "Georgia, serif", fontSize: "20px", color: "#e8d8b0", align: "center" }
    ).setOrigin(0.5);
    help.add([dim, panel]);
    dim.setInteractive();
    dim.on("pointerdown", () => help.destroy(true));
  }
  cleanup() {
    this.buttons.length = 0;
    this.input.keyboard?.removeAllListeners();
  }
};

// ../../../../../tmp/tmpontuem0m/scenes_flow/src/scenes/RewardScene.ts
import Phaser9 from "phaser";

// ../../../../../tmp/tmpontuem0m/scenes_flow/src/scenes/SceneRouter.ts
var RUN_STATE_SCENES = /* @__PURE__ */ new Set(["battle_field", "reward", "victory"]);
function isValidRunState(data) {
  if (!data || typeof data !== "object") return false;
  const d = data;
  return Array.isArray(d.deckIds) && typeof d.hp === "number" && Number.isFinite(d.hp) && typeof d.maxHp === "number" && Number.isFinite(d.maxHp) && typeof d.battleIndex === "number" && Number.isFinite(d.battleIndex) && typeof d.totalBattles === "number" && Number.isFinite(d.totalBattles) && typeof d.rewardsTaken === "number" && Number.isFinite(d.rewardsTaken);
}
var SceneRouter = class _SceneRouter {
  scene;
  /** Timestamps of last transition per target key, for debouncing. */
  lastTransition = /* @__PURE__ */ new Map();
  static DEBOUNCE_MS = 350;
  constructor(scene) {
    this.scene = scene;
  }
  /** Debounce guard for rapid double-clicks on menu/transition buttons. */
  isDebounced(targetKey, now) {
    const last = this.lastTransition.get(targetKey) ?? 0;
    if (now - last < _SceneRouter.DEBOUNCE_MS) return true;
    this.lastTransition.set(targetKey, now);
    return false;
  }
  /**
   * Transition to `targetKey`. If the target requires a run state and the
   * supplied data is missing/invalid, the transition is blocked and an
   * error is logged. Returns true when the transition was initiated.
   */
  goTo(targetKey, data, now = Date.now()) {
    if (this.isDebounced(targetKey, now)) {
      return false;
    }
    if (RUN_STATE_SCENES.has(targetKey) && !isValidRunState(data)) {
      console.error(
        `[SceneRouter] Transition to '${targetKey}' BLOCKED: missing or invalid run state.`,
        data
      );
      return false;
    }
    try {
      this.scene.game.registry.remove("hudRefs");
      this.scene.game.registry.remove("activeHud");
    } catch {
    }
    this.scene.scene.start(targetKey, data ?? {});
    return true;
  }
};

// ../../../../../tmp/tmpontuem0m/scenes_flow/src/scenes/RewardScene.ts
var REWARD_TEXTURES = ["reward_card_1", "reward_card_2", "reward_card_3"];
var REWARD_CARD_IDS = ["card_heart_a", "card_spade_k", "card_diamond_10"];
var RewardScene = class extends Phaser9.Scene {
  preload() {
    this.load.image("card_back", "asset_manifest/assets/downloaded/card_back/card_back.png");
    this.load.image("card_club_10", "asset_manifest/assets/downloaded/card_club_10/card_clubs_10.png");
    this.load.image("card_club_5", "asset_manifest/assets/downloaded/card_club_5/card_clubs_05.png");
    this.load.image("card_club_a", "asset_manifest/assets/downloaded/card_club_a/card_clubs_A.png");
    this.load.image("card_club_k", "asset_manifest/assets/downloaded/card_club_k/card_clubs_K.png");
    this.load.image("card_diamond_10", "asset_manifest/assets/downloaded/card_diamond_10/card_diamonds_10.png");
    this.load.image("card_diamond_5", "asset_manifest/assets/downloaded/card_diamond_5/card_diamonds_05.png");
    this.load.image("card_diamond_a", "asset_manifest/assets/downloaded/card_diamond_a/card_diamonds_A.png");
    this.load.image("card_diamond_k", "asset_manifest/assets/downloaded/card_diamond_k/card_diamonds_K.png");
    this.load.image("card_empty", "asset_manifest/assets/downloaded/card_empty/card_empty.png");
    this.load.image("card_heart_10", "asset_manifest/assets/downloaded/card_heart_10/card_hearts_10.png");
    this.load.image("card_heart_5", "asset_manifest/assets/downloaded/card_heart_5/card_hearts_05.png");
    this.load.image("card_heart_a", "asset_manifest/assets/downloaded/card_heart_a/card_hearts_A.png");
    this.load.image("card_heart_k", "asset_manifest/assets/downloaded/card_heart_k/card_hearts_K.png");
    this.load.image("card_joker", "asset_manifest/assets/downloaded/card_joker/card_joker_black.png");
    this.load.image("card_spade_10", "asset_manifest/assets/downloaded/card_spade_10/card_spades_10.png");
    this.load.image("card_spade_5", "asset_manifest/assets/downloaded/card_spade_5/card_spades_05.png");
    this.load.image("card_spade_a", "asset_manifest/assets/downloaded/card_spade_a/card_spades_A.png");
    this.load.image("card_spade_k", "asset_manifest/assets/downloaded/card_spade_k/card_spades_K.png");
  }
  create() {
    const { width, height } = this.scale;
    this.add.text(width / 2, 60, "Choose a Reward", {
      fontFamily: "Arial",
      fontSize: "32px",
      color: "#ffffff"
    }).setOrigin(0.5);
    const cardW = 120;
    const gap = 40;
    const startX = width / 2 - (cardW * 3 + gap * 2) / 2 + cardW / 2;
    REWARD_TEXTURES.forEach((tex, i) => {
      const x = startX + i * (cardW + gap);
      const cardId = REWARD_CARD_IDS[i % REWARD_CARD_IDS.length];
      const card = this.add.image(x, height / 2, tex).setDisplaySize(cardW, 168).setInteractive({ useHandCursor: true });
      card.on("pointerover", () => card.setScale(1.06));
      card.on("pointerout", () => card.setScale(1));
      card.on("pointerdown", () => this.pickCard(cardId));
    });
    const skipBtn = this.add.text(width / 2, height - 80, "Skip", {
      fontFamily: "Arial",
      fontSize: "24px",
      color: "#aaaaaa"
    }).setOrigin(0.5).setInteractive({ useHandCursor: true });
    skipBtn.on("pointerover", () => skipBtn.setColor("#ffffff"));
    skipBtn.on("pointerout", () => skipBtn.setColor("#aaaaaa"));
    skipBtn.on("pointerdown", () => this.skip());
  }
  update(_time, _delta) {
  }
  run;
  lockInput = false;
  constructor() {
    super({ key: "deck_builder" });
  }
  init(data) {
    if (isValidRunState(data?.run)) {
      this.run = data.run;
    } else {
      this.run = SceneRouter.defaultRunState();
    }
    this.lockInput = false;
  }
  pickCard(cardId) {
    if (this.lockInput) return;
    this.lockInput = true;
    this.run.deck = [...this.run.deck, cardId];
    this.proceed();
  }
  skip() {
    if (this.lockInput) return;
    this.lockInput = true;
    this.proceed();
  }
  proceed() {
    this.run.battleIndex = this.run.battleIndex + 1;
    this.cameras.main.fadeOut(250, 0, 0, 0);
    this.cameras.main.once("camerafadeoutcomplete", () => {
      this.scene.start("battle_field", { run: this.run });
    });
  }
};

// ../../../../../tmp/tmpontuem0m/ui_hud/src/ui/hud/IntentIcon.ts
var INTENT_TEXTURES = {
  attack: "intent_attack",
  block: "intent_block",
  buff: "intent_buff",
  unknown: "intent_attack"
};
var INTENT_LABELS = {
  attack: "ATTACK",
  block: "DEFEND",
  buff: "BUFF",
  unknown: "???"
};
var IntentIcon = class {
  scene;
  icon;
  label;
  valueLabel;
  current = "unknown";
  swapTween = null;
  constructor(scene) {
    this.scene = scene;
  }
  build(x, y) {
    this.icon = this.scene.add.image(x, y, INTENT_TEXTURES.unknown).setScale(0.6).setDepth(18).setAlpha(0);
    this.label = this.scene.add.text(x, y + 30, INTENT_LABELS.unknown, {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "13px",
      color: "#ffffff",
      stroke: "#1a0808",
      strokeThickness: 4
    }).setOrigin(0.5).setDepth(19).setAlpha(0);
    this.valueLabel = this.scene.add.text(x, y - 30, "", {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "16px",
      color: "#ffe47a",
      stroke: "#1a0808",
      strokeThickness: 4
    }).setOrigin(0.5).setDepth(19).setAlpha(0);
  }
  setPosition(x, y) {
    this.icon.setPosition(x, y);
    this.label.setPosition(x, y + 30);
    this.valueLabel.setPosition(x, y - 30);
  }
  /**
   * Set the telegraphed intent. If the kind changed, plays a swap animation:
   * old icon shrinks/fades out, new icon grows/fades in.
   */
  setIntent(kind, value) {
    const safeKind = INTENT_TEXTURES[kind] ? kind : "unknown";
    const changed = safeKind !== this.current;
    this.current = safeKind;
    const newText = INTENT_LABELS[safeKind] + (typeof value === "number" && value > 0 ? ` ${Math.floor(value)}` : "");
    if (!changed) {
      this.valueLabel.setText(newText);
      this.icon.setAlpha(1);
      this.label.setAlpha(1);
      this.valueLabel.setAlpha(1);
      return;
    }
    if (this.swapTween && this.swapTween.isPlaying()) {
      this.swapTween.stop();
    }
    this.icon.setAlpha(0);
    this.label.setText(newText);
    this.label.setAlpha(0);
    this.valueLabel.setText(newText);
    this.valueLabel.setAlpha(0);
    this.swapTween = this.scene.tweens.add({
      targets: [this.icon, this.label, this.valueLabel],
      alpha: { from: 0, to: 1 },
      scale: { from: 0.2, to: 1 },
      duration: 260,
      ease: "Back.easeOut",
      onStart: () => {
        this.icon.setTexture(INTENT_TEXTURES[safeKind]);
        this.icon.setScale(0.6);
      }
    });
    this.scene.time.delayedCall(280, () => this.icon.setScale(0.6));
  }
  /** Hide the telegraph (e.g. during enemy turn or on death). */
  hide() {
    if (this.swapTween && this.swapTween.isPlaying()) {
      this.swapTween.stop();
    }
    this.scene.tweens.add({
      targets: [this.icon, this.label, this.valueLabel],
      alpha: 0,
      duration: 150
    });
  }
};

// ../../../../../tmp/tmpontuem0m/ui_hud/src/ui/hud/PileCounters.ts
var PileCounters = class {
  scene;
  drawImage;
  drawCount;
  drawLabel;
  discardImage;
  discardCount;
  discardLabel;
  lastDraw = -1;
  lastDiscard = -1;
  constructor(scene) {
    this.scene = scene;
  }
  build(width, height) {
    const pileY = height - 60;
    const style = {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "18px",
      color: "#ffe47a",
      stroke: "#1a1208",
      strokeThickness: 4
    };
    this.drawImage = this.scene.add.image(50, pileY, "card_back").setScale(0.8).setDepth(20).setInteractive({ useHandCursor: true });
    this.drawCount = this.scene.add.text(50, pileY - 4, "0", style).setOrigin(0.5).setDepth(21);
    this.drawLabel = this.scene.add.text(50, pileY + 34, "DRAW", {
      fontFamily: "Arial, sans-serif",
      fontSize: "11px",
      color: "#c9d6e8",
      stroke: "#1a1208",
      strokeThickness: 3
    }).setOrigin(0.5).setDepth(21);
    const dx = width - 50;
    this.discardImage = this.scene.add.image(dx, pileY, "card_back").setScale(0.8).setFlipX(true).setDepth(20).setInteractive({ useHandCursor: true });
    this.discardCount = this.scene.add.text(dx, pileY - 4, "0", style).setOrigin(0.5).setDepth(21);
    this.discardLabel = this.scene.add.text(dx, pileY + 34, "DISCARD", {
      fontFamily: "Arial, sans-serif",
      fontSize: "11px",
      color: "#c9d6e8",
      stroke: "#1a1208",
      strokeThickness: 3
    }).setOrigin(0.5).setDepth(21);
  }
  /** Update both counters; animates only the pile that actually changed. */
  setCounts(draw, discard) {
    const d = Math.max(0, Math.floor(draw));
    const dis = Math.max(0, Math.floor(discard));
    if (d !== this.lastDraw) {
      this.drawCount.setText(String(d));
      this.pulse(this.drawImage, this.drawCount);
      this.lastDraw = d;
    }
    if (dis !== this.lastDiscard) {
      this.discardCount.setText(String(dis));
      this.pulse(this.discardImage, this.discardCount);
      this.lastDiscard = dis;
    }
  }
  pulse(img, txt) {
    this.scene.tweens.killTweensOf(img);
    this.scene.tweens.killTweensOf(txt);
    this.scene.tweens.add({
      targets: img,
      scale: { from: 0.95, to: 0.8 },
      duration: 180,
      ease: "Back.easeOut"
    });
    this.scene.tweens.add({
      targets: txt,
      scale: { from: 1.3, to: 1 },
      duration: 180,
      ease: "Back.easeOut"
    });
  }
  /** Optional hover inspection callbacks wired by the battle scene. */
  onDrawHover(callback) {
    this.drawImage.on("pointerover", () => callback(true));
    this.drawImage.on("pointerout", () => callback(false));
  }
  onDiscardHover(callback) {
    this.discardImage.on("pointerover", () => callback(true));
    this.discardImage.on("pointerout", () => callback(false));
  }
};

// ../../../../../tmp/tmpontuem0m/ui_hud/src/ui/hud/StatBars.ts
import Phaser10 from "phaser";
var StatBars = class {
  scene;
  playerHpBar;
  playerHpText;
  blockIcon;
  blockText;
  energyOrb;
  energyText;
  enemyHpBar;
  enemyHpText;
  playerMaxHp = 1;
  enemyMaxHp = 1;
  constructor(scene) {
    this.scene = scene;
  }
  build(width, height) {
    const style = {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "16px",
      color: "#e8d8c4",
      stroke: "#1a1208",
      strokeThickness: 4
    };
    const hpX = 90;
    const hpY = height - 150;
    this.playerHpBar = this.scene.add.image(hpX, hpY, "player_health").setOrigin(0, 0.5).setScale(2.4, 0.6).setDepth(30);
    this.playerHpText = this.scene.add.text(hpX + 4, hpY, "0/0", style).setOrigin(0, 0.5).setDepth(31);
    this.blockIcon = this.scene.add.image(hpX + 190, hpY, "intent_block").setScale(0.45).setDepth(30).setAlpha(0);
    this.blockText = this.scene.add.text(hpX + 190, hpY, "0", { ...style, color: "#9fd8ff" }).setOrigin(0.5).setDepth(31).setAlpha(0);
    const orbX = width - 60;
    const orbY = height - 140;
    this.energyOrb = this.scene.add.image(orbX, orbY, "player_energy").setScale(1.4).setDepth(30);
    this.energyText = this.scene.add.text(orbX, orbY, "0/0", { ...style, color: "#7fd8ff", fontSize: "18px" }).setOrigin(0.5).setDepth(31);
  }
  /** Position of the enemy HP bar anchor, so callers can align other elements. */
  setEnemyBarPosition(x, y) {
    this.enemyHpBar.setPosition(x, y);
    this.enemyHpText.setPosition(x, y + 24);
  }
  /** Creates the enemy HP bar at the given location (call after build). */
  buildEnemyBar(x, y) {
    this.enemyHpBar = this.scene.add.image(x, y, "player_health").setOrigin(0.5).setScale(3, 0.5).setDepth(16).setTint(16746632);
    this.enemyHpText = this.scene.add.text(x, y + 24, "0/0", {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "16px",
      color: "#ff8a8a",
      stroke: "#1a0808",
      strokeThickness: 4
    }).setOrigin(0.5).setDepth(30);
  }
  setPlayerHp(current, max) {
    const cur = Phaser10.Math.Clamp(Math.floor(current), 0, Math.max(1, Math.floor(max)));
    this.playerMaxHp = Math.max(1, Math.floor(max));
    this.playerHpText.setText(`${cur}/${this.playerMaxHp}`);
    const ratio = cur / this.playerMaxHp;
    this.playerHpBar.setScale(2.4 * ratio, 0.6);
    this.playerHpBar.setTint(ratio > 0.5 ? 16777215 : ratio > 0.25 ? 16764006 : 16733525);
  }
  setBlock(block) {
    const b = Math.max(0, Math.floor(block));
    const show = b > 0;
    this.blockIcon.setAlpha(show ? 1 : 0);
    this.blockText.setAlpha(show ? 1 : 0);
    this.blockText.setText(String(b));
    if (show) {
      this.scene.tweens.add({
        targets: [this.blockIcon, this.blockText],
        scale: { from: show ? 1.15 : 0.45, to: show ? 1 : 0.45 },
        duration: 150,
        ease: "Back.easeOut"
      });
    }
  }
  setEnergy(current, max) {
    const cur = Phaser10.Math.Clamp(Math.floor(current), 0, Math.max(0, Math.floor(max)));
    const mx = Math.max(0, Math.floor(max));
    this.energyText.setText(`${cur}/${mx}`);
    this.energyOrb.setTint(cur > 0 ? 16777215 : 5592405);
    if (cur === 0) {
      this.scene.tweens.add({
        targets: this.energyOrb,
        alpha: { from: 0.6, to: 1 },
        duration: 400,
        yoyo: true
      });
    }
  }
  setEnemyHp(current, max) {
    const cur = Phaser10.Math.Clamp(Math.floor(current), 0, Math.max(1, Math.floor(max)));
    this.enemyMaxHp = Math.max(1, Math.floor(max));
    this.enemyHpText.setText(`${cur}/${this.enemyMaxHp}`);
    const ratio = cur / this.enemyMaxHp;
    this.enemyHpBar.setScale(3 * ratio, 0.5);
  }
  flashEnemyHit() {
    this.scene.tweens.add({
      targets: this.enemyHpBar,
      alpha: { from: 0.3, to: 1 },
      duration: 120,
      yoyo: true
    });
  }
};

// ../../../../../tmp/tmpontuem0m/integration_pass/integration_pass/systems.ts
var BattleScene2 = class extends BattleScene {
  constructor(...args) {
    super(...args);
    this.sys.settings.key = "battle_scene";
  }
};
var MenuScene2 = class extends MenuScene {
  constructor(...args) {
    super(...args);
    this.sys.settings.key = "menu_scene";
  }
};
var RewardScene2 = class extends RewardScene {
  constructor(...args) {
    super(...args);
    this.sys.settings.key = "reward_scene";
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
    sys.damagePopups = new DamagePopups(scene);
  } catch (e) {
    console.error("[systems] DamagePopups failed", e);
  }
  try {
    sys.screenShake = new ScreenShake(scene);
  } catch (e) {
    console.error("[systems] ScreenShake failed", e);
  }
  try {
    sys.preloadScene = new PreloadScene(scene);
  } catch (e) {
    console.error("[systems] PreloadScene failed", e);
  }
  try {
    sys.sceneRouter = new SceneRouter(scene);
  } catch (e) {
    console.error("[systems] SceneRouter failed", e);
  }
  try {
    sys.intentIcon = new IntentIcon(scene);
  } catch (e) {
    console.error("[systems] IntentIcon failed", e);
  }
  try {
    sys.pileCounters = new PileCounters(scene);
  } catch (e) {
    console.error("[systems] PileCounters failed", e);
  }
  try {
    sys.statBars = new StatBars(scene);
  } catch (e) {
    console.error("[systems] StatBars failed", e);
  }
  return sys;
}
var SIBLING_SCENES = {
  BattleScene: "battle_scene",
  MenuScene: "menu_scene",
  RewardScene: "reward_scene"
};

// ../../../../../tmp/tmpontuem0m/integration_pass/integration_pass/glue.ts
import Phaser11 from "phaser";
var ENERGY_PER_TURN = 3;
var DRAW_PER_TURN = 5;
var PLAYER_MAX_HP = 60;
var ENEMY_TURN_DELAY = 1100;
var CATALOG = {
  strike: { id: "strike", name: "Strike", kind: "attack", cost: 1, value: 6, texture: "card_spade_a", description: "Deal 6 damage." },
  heavy_strike: { id: "heavy_strike", name: "Heavy Strike", kind: "attack", cost: 2, value: 11, texture: "card_spade_10", description: "Deal 11 damage." },
  jab: { id: "jab", name: "Quick Jab", kind: "attack", cost: 0, value: 4, texture: "card_spade_5", description: "Deal 4 damage." },
  bash: { id: "bash", name: "Crypt Bash", kind: "attack", cost: 2, value: 9, texture: "card_spade_k", description: "Deal 9 damage." },
  block: { id: "block", name: "Block", kind: "block", cost: 1, value: 6, texture: "card_club_5", description: "Gain 6 block." },
  wall: { id: "wall", name: "Bone Wall", kind: "block", cost: 2, value: 11, texture: "card_club_10", description: "Gain 11 block." },
  guard: { id: "guard", name: "Guard", kind: "block", cost: 0, value: 4, texture: "card_club_a", description: "Gain 4 block." },
  mend: { id: "mend", name: "Mend", kind: "heal", cost: 1, value: 5, texture: "card_heart_a", description: "Heal 5 HP." },
  heal_big: { id: "heal_big", name: "Dark Prayer", kind: "heal", cost: 2, value: 10, texture: "card_heart_10", description: "Heal 10 HP." },
  fury: { id: "fury", name: "Fury", kind: "strength", cost: 1, value: 2, texture: "card_diamond_k", description: "Gain 2 strength." }
};
var STARTING_DECK = [
  "strike",
  "strike",
  "strike",
  "strike",
  "block",
  "block",
  "block",
  "guard",
  "mend",
  "heavy_strike"
];
var REWARD_POOL = [
  "strike",
  "heavy_strike",
  "jab",
  "bash",
  "block",
  "wall",
  "guard",
  "mend",
  "heal_big",
  "fury"
];
var ENEMIES = [
  {
    id: "crypt_rat",
    name: "Crypt Rat",
    maxHp: 24,
    texture: "enemy_die",
    isBoss: false,
    pattern: [{ kind: "attack", value: 6 }, { kind: "attack", value: 6 }, { kind: "block", value: 5 }]
  },
  {
    id: "bone_soldier",
    name: "Bone Soldier",
    maxHp: 34,
    texture: "enemy_die",
    isBoss: false,
    pattern: [{ kind: "attack", value: 8 }, { kind: "block", value: 6 }, { kind: "attack", value: 10 }]
  },
  {
    id: "ghoul",
    name: "Grave Ghoul",
    maxHp: 42,
    texture: "enemy_die",
    isBoss: false,
    pattern: [{ kind: "attack", value: 7 }, { kind: "buff", value: 2 }, { kind: "attack", value: 9 }]
  },
  {
    id: "wraith",
    name: "Crypt Wraith",
    maxHp: 50,
    texture: "enemy_die",
    isBoss: false,
    pattern: [{ kind: "block", value: 8 }, { kind: "attack", value: 11 }, { kind: "attack", value: 11 }]
  },
  {
    id: "crypt_horror",
    name: "The Grave Hand",
    maxHp: 90,
    texture: "enemy_die_boss",
    isBoss: true,
    pattern: [{ kind: "attack", value: 9 }, { kind: "buff", value: 2 }, { kind: "attack", value: 12 }, { kind: "block", value: 10 }]
  }
];
var runs = /* @__PURE__ */ new WeakMap();
var liveCaps = null;
function host(ctx) {
  const h = ctx.host;
  return h && typeof h.provide === "function" && typeof h.emit === "function" ? h : null;
}
function emit(g, ctx, event, ...args) {
  const h = host(ctx);
  if (h) h.emit(event, ...args);
}
function shuffle(arr) {
  for (let i = arr.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    const t = arr[i];
    arr[i] = arr[j];
    arr[j] = t;
  }
  return arr;
}
var RELIC_IDS = ["energy_turn1", "heal_after_fight", "first_attack_bonus"];
function configureAddons(scene) {
  const runner = scene.addons;
  const entries = runner && runner.entries;
  if (!Array.isArray(entries)) return;
  for (const e of entries) {
    if (!e || !e.opts || !e.mod || e.mod.id !== "relics") continue;
    if (!Array.isArray(e.opts.relics) || e.opts.relics.length === 0) e.opts.relics = RELIC_IDS.slice();
    if (!(Number(e.opts.maxRelics) > 0)) e.opts.maxRelics = RELIC_IDS.length;
  }
}
async function setup(ctx) {
  const scene = ctx.scene;
  const width = ctx.width;
  const height = ctx.height;
  const sys = ctx.sys;
  configureAddons(scene);
  scene.physics.world.setBounds(0, 0, width, height);
  scene.cameras.main.setBounds(0, 0, width, height);
  scene.cameras.main.setBackgroundColor("#120a14");
  const bg = scene.add.image(width / 2, height / 2, "background");
  const bgScale = Math.max(width / bg.width, height / bg.height);
  bg.setScale(bgScale).setAlpha(0.35).setDepth(-10);
  const bus = new FeedbackBus(scene, sys.audioManager, false);
  const player = scene.physics.add.sprite(width * 0.22, height * 0.52, "player_health");
  player.setCollideWorldBounds(true);
  player.setDepth(5);
  player.setScale(1.2);
  const g = {
    scene,
    bus,
    width,
    height,
    player,
    enemy: null,
    enemyBaseY: height * 0.42,
    enemyName: "",
    enemyId: "",
    enemyIsBoss: false,
    cursors: scene.input.keyboard.createCursorKeys(),
    wasd: scene.input.keyboard.addKeys("W,A,S,D"),
    hp: PLAYER_MAX_HP,
    maxHp: PLAYER_MAX_HP,
    block: 0,
    energy: ENERGY_PER_TURN,
    strength: 0,
    enemyHp: 0,
    enemyMaxHp: 1,
    enemyBlock: 0,
    enemyStrength: 0,
    pattern: [],
    patternIdx: 0,
    drawPile: shuffle(STARTING_DECK.slice()),
    discardPile: [],
    hand: [],
    handViews: [],
    rewardViews: [],
    rewardSkip: null,
    fight: 1,
    totalFights: ENEMIES.length,
    phase: "player_select",
    turn: 1,
    enemyTimer: 0,
    score: 0,
    banner: null,
    endTurnBtn: null,
    specFactory: null,
    shutdown: false,
    playerInfo: {},
    battleInfo: {},
    enemyInfo: {},
    deckInfo: {},
    hudInfo: {}
  };
  runs.set(ctx, g);
  bindCtx(g, ctx);
  sys.statBars.build(width, height);
  sys.statBars.buildEnemyBar(width * 0.72, height * 0.26);
  sys.pileCounters.build(width, height);
  sys.intentIcon.build(width * 0.72, height * 0.26 - 78);
  const btnRoot = scene.add.container(width - 90, height - 60);
  const btnFace = scene.add.image(0, 0, "card_slot").setScale(0.55, 0.28).setTint(3824186);
  const btnText = scene.add.text(0, 0, "END TURN\n[E]", { fontFamily: "monospace", fontSize: "14px", color: "#ffffff", align: "center" }).setOrigin(0.5);
  btnRoot.add([btnFace, btnText]);
  btnRoot.setSize(120, 48).setInteractive({ useHandCursor: true }).setDepth(20);
  btnRoot.on("pointerdown", () => endPlayerTurn(g, ctx));
  g.endTurnBtn = btnRoot;
  const keys = scene.input.keyboard;
  keys?.on("keydown-ONE", () => tryPlayCard(g, ctx, 0));
  keys?.on("keydown-TWO", () => tryPlayCard(g, ctx, 1));
  keys?.on("keydown-THREE", () => tryPlayCard(g, ctx, 2));
  keys?.on("keydown-FOUR", () => tryPlayCard(g, ctx, 3));
  keys?.on("keydown-FIVE", () => tryPlayCard(g, ctx, 4));
  keys?.on("keydown-E", () => endPlayerTurn(g, ctx));
  keys?.on("keydown-SPACE", () => endPlayerTurn(g, ctx));
  scene.input.once("pointerdown", () => sys.audioManager.unlock());
  scene.input.keyboard?.once("keydown", () => sys.audioManager.unlock());
  scene.events.once("shutdown", () => {
    g.shutdown = true;
    g.handViews.forEach((v) => {
      try {
        v.root.destroy();
      } catch {
      }
    });
    g.rewardViews.forEach((v) => {
      try {
        v.root.destroy();
      } catch {
      }
    });
    g.handViews = [];
    g.rewardViews = [];
    g.banner = null;
    g.endTurnBtn = null;
    g.enemy = null;
  });
  provideHostCaps(g, ctx);
  startFight(g, ctx, 1);
}
function provideHostCaps(g, ctx) {
  const h = host(ctx);
  if (!h) return;
  g.playerInfo = {
    get hp() {
      return g.hp;
    },
    get maxHp() {
      return g.maxHp;
    },
    get block() {
      return g.block;
    },
    get energy() {
      return g.energy;
    },
    get maxEnergy() {
      return ENERGY_PER_TURN;
    },
    hp: () => g.hp,
    maxHp: () => g.maxHp,
    block: () => g.block,
    energy: () => g.energy,
    maxEnergy: () => ENERGY_PER_TURN,
    getHp: () => g.hp,
    getMaxHp: () => g.maxHp
  };
  g.enemyInfo = {
    id: g.enemyId,
    health: g.enemyHp,
    maxHealth: g.enemyMaxHp,
    intent: "attack",
    intentValue: 0,
    texture: "enemy_die",
    isBoss: false,
    pips: 0
  };
  g.battleInfo = {
    fight: g.fight,
    totalFights: g.totalFights,
    phase: g.phase,
    enemy: g.enemyInfo,
    turnNumber: g.turn
  };
  g.deckInfo = {
    size: g.drawPile.length + g.discardPile.length,
    drawPile: g.drawPile.length,
    discardPile: g.discardPile.length,
    addToDeck: (cardDef) => {
      const id = cardDef && typeof cardDef.id === "string" && CATALOG[cardDef.id] ? cardDef.id : "strike";
      g.discardPile.push(id);
    },
    shuffle: () => {
      shuffle(g.drawPile);
    }
  };
  g.hudInfo = {
    showEnemyHp: () => refresh(g),
    showIntent: (kind, value) => ctx.sys.intentIcon.setIntent(kind, value),
    // Add-ons pass the colour as either a CSS string or a 0xRRGGBB number.
    showPhaseBanner: (text, color) => showBanner(g, text, typeof color === "string" ? color : typeof color === "number" ? "#" + color.toString(16).padStart(6, "0") : "#ffffff"),
    hidePhaseBanner: () => hideBanner(g),
    updateStats: () => refresh(g)
  };
  h.provide({
    scene: g.scene,
    state: ctx.state,
    width: g.width,
    height: g.height,
    addScore: (n) => {
      g.score += n;
      ctx.state.score = g.score;
    },
    player: g.playerInfo,
    hurtPlayer: (amount) => {
      damagePlayer(g, ctx, Math.max(0, amount | 0));
    },
    healPlayer: (amount) => {
      healPlayer(g, ctx, Math.max(0, amount | 0));
    },
    gainBlock: (amount) => {
      g.block += Math.max(0, amount | 0);
      refresh(g);
    },
    gainEnergy: (amount) => {
      g.energy += Math.max(0, amount | 0);
      refresh(g);
    },
    maxEnergy: ENERGY_PER_TURN,
    battle: g.battleInfo,
    setEnemyIntent: (kind, value) => {
      g.pattern = [{ kind, value }];
      g.patternIdx = 0;
      ctx.sys.intentIcon.setIntent(kind, value);
    },
    dealEnemyDamage: (damage) => {
      const dealt = damageEnemy(g, ctx, Math.max(0, damage | 0));
      if (g.enemyHp <= 0) onEnemyDefeated(g, ctx);
      return dealt;
    },
    setEnemyHp: (hp, maxHp) => {
      g.enemyHp = Math.max(0, hp | 0);
      if (maxHp && maxHp > 0) g.enemyMaxHp = maxHp | 0;
      refresh(g);
    },
    enemySprite: g.enemy,
    enemies: g.enemy ? [g.enemy] : [],
    deck: g.deckInfo,
    setEnemySpec: (factory) => {
      g.specFactory = typeof factory === "function" ? factory : null;
    },
    setTotalFights: (n) => {
      if (n && n > 0) {
        g.totalFights = n | 0;
        refresh(g);
      }
    },
    // Add-ons index fights from ZERO (startFight(totalFights - 1) is the boss),
    // the game's own fight counter is 1-based: convert and clamp.
    startFight: (fightIndex) => startFight(g, ctx, Phaser11.Math.Clamp((fightIndex | 0) + 1, 1, g.totalFights)),
    endTurn: () => endPlayerTurn(g, ctx),
    startPlayerTurn: () => startPlayerTurn(g, ctx),
    isPlayerTurn: g.phase === "player_select",
    turnPhase: g.phase,
    totalFights: () => g.totalFights,
    currentFight: () => g.fight,
    isBossFight: g.enemyIsBoss,
    hud: g.hudInfo,
    enemyDefeated: g.enemyHp <= 0 && g.enemyName !== "",
    playerWon: g.phase === "victory",
    playerLost: g.phase === "defeat",
    turnNumber: g.turn
  });
  liveCaps = () => ({
    enemySprite: g.enemy,
    enemies: g.enemy ? [g.enemy] : [],
    isPlayerTurn: g.phase === "player_select",
    turnPhase: g.phase,
    totalFights: () => g.totalFights,
    currentFight: () => g.fight,
    isBossFight: g.enemyIsBoss,
    enemyDefeated: g.enemyHp <= 0 && g.enemyName !== "",
    playerWon: g.phase === "victory",
    playerLost: g.phase === "defeat",
    turnNumber: g.turn
  });
}
function startFight(g, ctx, fightIndex) {
  if (g.shutdown) return;
  clearHand(g);
  clearRewards(g);
  if (g.enemy) {
    try {
      g.enemy.destroy();
    } catch {
    }
    g.enemy = null;
  }
  g.fight = fightIndex;
  const isBoss = fightIndex >= g.totalFights;
  let def = ENEMIES[Math.min(fightIndex, ENEMIES.length) - 1] || ENEMIES[ENEMIES.length - 1];
  let texture = def.texture;
  let tint;
  if (g.specFactory) {
    try {
      const spec = g.specFactory(fightIndex, isBoss);
      if (spec) {
        const hp = Number(spec.health) || Number(spec.maxHealth) || def.maxHp;
        g.enemyMaxHp = Number(spec.maxHealth) || hp;
        g.enemyHp = hp;
        g.enemyId = String(spec.id || def.id);
        g.enemyName = String(spec.name || def.name);
        g.enemyIsBoss = Boolean(spec.isBoss);
        texture = String(spec.texture || def.texture);
        if (typeof spec.tint === "number") tint = spec.tint;
        const pips = Array.isArray(spec.pips) ? spec.pips : null;
        g.pattern = pips && pips.length ? pips.map((p) => ({
          kind: ["attack", "block", "buff"].includes(String(p.kind)) ? p.kind : "attack",
          value: Number(p.value) || 0
        })) : def.pattern.slice();
      } else {
        applyDefaultEnemy(g, def, isBoss);
      }
    } catch {
      applyDefaultEnemy(g, def, isBoss);
    }
  } else {
    applyDefaultEnemy(g, def, isBoss);
  }
  if (!g.pattern.length) g.pattern = [{ kind: "attack", value: 6 }];
  g.patternIdx = 0;
  const enemy = g.scene.physics.add.image(g.width * 0.72, g.height * 0.42, texture);
  enemy.setDepth(4);
  if (g.enemyIsBoss) enemy.setScale(2.2);
  else enemy.setScale(1.6);
  if (tint !== void 0) enemy.setTint(tint);
  g.enemy = enemy;
  g.enemyBaseY = enemy.y;
  g.block = 0;
  g.enemyBlock = 0;
  g.enemyStrength = 0;
  g.energy = ENERGY_PER_TURN;
  g.turn = 1;
  g.phase = "player_select";
  g.patternIdx = 0;
  shuffle(g.drawPile.concat(g.discardPile.splice(0)));
  drawCards(g, DRAW_PER_TURN);
  const intent = g.pattern[0];
  ctx.sys.intentIcon.setIntent(intent.kind, intent.value);
  showBanner(g, `FIGHT ${g.fight}/${g.totalFights}: ${g.enemyName}`, "#e8d8b0");
  ctx.sys.audioManager.play("sfx_select");
  emit(g, ctx, "fight_start", g.fight, g.enemyIsBoss);
  emit(g, ctx, "turn_start", "player", g.turn);
  refresh(g);
}
function applyDefaultEnemy(g, def, isBoss) {
  g.enemyMaxHp = def.maxHp;
  g.enemyHp = def.maxHp;
  g.enemyId = def.id;
  g.enemyName = def.name;
  g.enemyIsBoss = def.isBoss || isBoss;
  g.pattern = def.pattern.slice();
}
function startPlayerTurn(g, ctx) {
  if (g.shutdown || g.phase === "defeat" || g.phase === "victory" || g.phase === "reward") return;
  g.block = 0;
  g.energy = ENERGY_PER_TURN;
  g.turn += 1;
  g.phase = "player_select";
  drawCards(g, DRAW_PER_TURN);
  const intent = g.pattern[g.patternIdx % g.pattern.length];
  ctx.sys.intentIcon.setIntent(intent.kind, intent.value);
  showBanner(g, "YOUR TURN", "#9fe89f");
  ctx.sys.audioManager.play("sfx_draw");
  emit(g, ctx, "turn_start", "player", g.turn);
  refresh(g);
}
function endPlayerTurn(g, ctx) {
  if (g.shutdown || g.phase !== "player_select") return;
  emit(g, ctx, "turn_end", "player", g.turn);
  g.discardPile.push(...g.hand.splice(0).map((c) => c.def.id));
  clearHand(g);
  g.phase = "enemy_turn";
  g.enemyTimer = ENEMY_TURN_DELAY;
  if (g.endTurnBtn) g.endTurnBtn.setAlpha(0.4);
  showBanner(g, "ENEMY TURN", "#ff9f9f");
  ctx.sys.audioManager.play("sfx_end_turn");
  refresh(g);
}
function resolveEnemyTurn(g, ctx) {
  if (g.shutdown) return;
  emit(g, ctx, "turn_start", "enemy", g.turn);
  g.enemyBlock = 0;
  const intent = g.pattern[g.patternIdx % g.pattern.length];
  g.patternIdx += 1;
  if (intent.kind === "attack") {
    const dmg = intent.value + g.enemyStrength;
    damagePlayer(g, ctx, dmg);
    showBanner(g, `${g.enemyName} ATTACKS FOR ${dmg}!`, "#ff9f9f");
  } else if (intent.kind === "block") {
    g.enemyBlock += intent.value;
    ctx.sys.audioManager.play("sfx_block");
    showBanner(g, `${g.enemyName} GAINS ${intent.value} BLOCK`, "#9fd8ff");
  } else {
    g.enemyStrength += intent.value;
    ctx.sys.audioManager.play("sfx_enemy_hit");
    showBanner(g, `${g.enemyName} GROWS STRONGER (+${intent.value})`, "#ff9f9f");
    emit(g, ctx, "enemy_buff", "strength", intent.value);
  }
  emit(g, ctx, "turn_end", "enemy", g.turn);
  refresh(g);
  if (g.hp <= 0) {
    g.phase = "defeat";
    showBanner(g, "DEFEAT...", "#ff6f6f");
    ctx.sys.audioManager.play("sfx_lose");
    emit(g, ctx, "level_lost", g.score);
    g.scene.time.delayedCall(1100, () => {
      if (!g.shutdown) ctx.gameOver({ score: g.score, won: false, message: "The crypt claims you." });
    });
    return;
  }
  startPlayerTurn(g, ctx);
}
function tryPlayCard(g, ctx, index) {
  if (g.shutdown || g.phase !== "player_select") return;
  const card = g.hand[index];
  if (!card) return;
  if (card.def.cost > g.energy) {
    ctx.sys.audioManager.play("sfx_lose");
    return;
  }
  g.energy -= card.def.cost;
  const def = card.def;
  ctx.sys.audioManager.play("sfx_card_play");
  if (def.kind === "attack") {
    const dmg = def.value + g.strength;
    damageEnemy(g, ctx, dmg);
    ctx.sys.audioManager.play("sfx_attack");
    ctx.sys.screenShake.kickLight();
    emit(g, ctx, "card_played", def.id, def.cost, def.kind, def.value, true);
  } else if (def.kind === "block") {
    g.block += def.value;
    ctx.sys.audioManager.play("sfx_block");
    emit(g, ctx, "card_played", def.id, def.cost, def.kind, def.value, false);
  } else if (def.kind === "heal") {
    healPlayer(g, ctx, def.value);
    ctx.sys.audioManager.play("sfx_heal");
    emit(g, ctx, "card_played", def.id, def.cost, def.kind, def.value, false);
  } else {
    g.strength += def.value;
    emit(g, ctx, "card_played", def.id, def.cost, def.kind, def.value, false);
  }
  g.hand.splice(index, 1);
  g.discardPile.push(def.id);
  layoutHand(g);
  refresh(g);
  if (g.enemyHp <= 0) onEnemyDefeated(g, ctx);
}
function damageEnemy(g, ctx, amount) {
  const absorbed = Math.min(g.enemyBlock, amount);
  g.enemyBlock -= absorbed;
  const dealt = amount - absorbed;
  g.enemyHp = Math.max(0, g.enemyHp - dealt);
  if (g.enemy) {
    const ex = g.enemy.x;
    const ey = g.enemy.y - 40;
    if (absorbed > 0) ctx.sys.damagePopups.showBlock(ex, ey, absorbed);
    if (dealt > 0) ctx.sys.damagePopups.showDamage(ex, ey, dealt);
    ctx.sys.statBars.flashEnemyHit();
  }
  emit(g, ctx, "enemy_hurt", dealt, g.enemyHp, g.enemyMaxHp);
  return dealt;
}
function damagePlayer(g, ctx, amount) {
  const absorbed = Math.min(g.block, amount);
  g.block -= absorbed;
  const dealt = amount - absorbed;
  g.hp = Math.max(0, g.hp - dealt);
  const px = g.player.x;
  const py = g.player.y - 40;
  if (absorbed > 0) ctx.sys.damagePopups.showBlock(px, py, absorbed);
  if (dealt > 0) {
    ctx.sys.damagePopups.showDamage(px, py, dealt);
    ctx.sys.audioManager.play("sfx_enemy_hit");
    ctx.sys.screenShake.kick(g.enemyIsBoss ? 1.5 : 1);
  } else {
    ctx.sys.audioManager.play("sfx_block");
  }
  emit(g, ctx, "player_hurt", dealt, g.hp, g.maxHp);
  refresh(g);
  return dealt;
}
function healPlayer(g, ctx, amount) {
  const before = g.hp;
  g.hp = Math.min(g.maxHp, g.hp + amount);
  const healed = g.hp - before;
  if (healed > 0) ctx.sys.damagePopups.showHeal(g.player.x, g.player.y - 40, healed);
  emit(g, ctx, "player_heal", healed, g.hp, g.maxHp);
  refresh(g);
  return healed;
}
function onEnemyDefeated(g, ctx) {
  if (g.shutdown || g.phase === "victory" || g.phase === "defeat" || g.phase === "reward") return;
  emit(g, ctx, "enemy_defeated", g.fight, g.enemyIsBoss);
  ctx.sys.audioManager.play("sfx_win");
  ctx.sys.screenShake.kickLight();
  g.score = g.fight;
  ctx.state.score = g.score;
  clearHand(g);
  ctx.sys.intentIcon.hide();
  if (g.fight >= g.totalFights) {
    g.phase = "victory";
    showBanner(g, "THE GRAVE HAND FALLS!", "#ffe89f");
    emit(g, ctx, "level_won", g.score);
    g.scene.time.delayedCall(4e3, () => {
      if (!g.shutdown) ctx.gameOver({ score: g.score, won: true, message: "Crypt cleared!" });
    });
    refresh(g);
    return;
  }
  g.phase = "reward";
  showBanner(g, "CHOOSE A REWARD", "#9fd8ff");
  offerRewards(g, ctx);
  refresh(g);
}
function offerRewards(g, ctx) {
  clearRewards(g);
  const pool = shuffle(REWARD_POOL.slice()).slice(0, 3);
  const choices = pool.map((id) => ({ card: CATALOG[id], label: CATALOG[id].name }));
  const cx = g.width / 2;
  const cy = g.height * 0.42;
  pool.forEach((id, i) => {
    const x = cx + (i - 1) * 170;
    const view = makeCardView(g, CATALOG[id], x, cy, () => pickReward(g, ctx, i));
    view.setEnabled(999, true);
    g.rewardViews.push(view);
  });
  const skip = g.scene.add.text(cx, cy + 130, "[ SKIP ]", { fontFamily: "monospace", fontSize: "18px", color: "#bbbbbb" }).setOrigin(0.5).setInteractive({ useHandCursor: true }).setDepth(20);
  skip.on("pointerdown", () => finishReward(g, ctx, null));
  g.rewardSkip = skip;
  emit(g, ctx, "reward_offered", choices);
}
function pickReward(g, ctx, index) {
  if (g.phase !== "reward") return;
  const view = g.rewardViews[index];
  if (!view) return;
  finishReward(g, ctx, view.card);
}
function finishReward(g, ctx, card) {
  if (g.phase !== "reward") return;
  if (card) {
    g.discardPile.push(card.id);
    emit(g, ctx, "reward_selected", g.rewardViews.findIndex((v) => v.card === card), card);
  }
  clearRewards(g);
  hideBanner(g);
  ctx.sys.audioManager.play("sfx_select");
  startFight(g, ctx, g.fight + 1);
}
function drawCards(g, count) {
  for (let i = 0; i < count; i++) {
    if (g.drawPile.length === 0) {
      if (g.discardPile.length === 0) break;
      g.drawPile = shuffle(g.discardPile.splice(0));
    }
    const id = g.drawPile.shift();
    if (!id) break;
    g.hand.push({ def: CATALOG[id] || CATALOG.strike });
  }
  layoutHand(g);
}
function clearHand(g) {
  g.handViews.forEach((v) => {
    try {
      v.root.destroy();
    } catch {
    }
  });
  g.handViews = [];
}
function clearRewards(g) {
  g.rewardViews.forEach((v) => {
    try {
      v.root.destroy();
    } catch {
    }
  });
  g.rewardViews = [];
  if (g.rewardSkip) {
    try {
      g.rewardSkip.destroy();
    } catch {
    }
    g.rewardSkip = null;
  }
}
function layoutHand(g) {
  clearHand(g);
  const n = g.hand.length;
  if (n === 0) return;
  const spacing = Math.min(110, (g.width - 120) / Math.max(1, n - 1) || 110);
  const startX = g.width / 2 - (n - 1) * spacing / 2;
  g.hand.forEach((card, i) => {
    const view = makeCardView(g, card.def, startX + i * spacing, g.height - 80, () => tryPlayCard(g, ctxFrom(g), i));
    g.handViews.push(view);
  });
  refreshHandAvailability(g);
}
var ctxMap = /* @__PURE__ */ new WeakMap();
function ctxFrom(g) {
  return ctxMap.get(g);
}
function bindCtx(g, ctx) {
  ctxMap.set(g, ctx);
}
function hostOf(g) {
  return host(ctxFrom(g));
}
function makeCardView(g, card, x, y, onPick) {
  const scene = g.scene;
  const root = scene.add.container(x, y);
  const face = scene.add.image(0, 0, card.texture).setScale(1.5);
  const cost = scene.add.text(-28, -42, String(card.cost), { fontFamily: "monospace", fontSize: "18px", color: "#ffe89f", stroke: "#000000", strokeThickness: 3 }).setOrigin(0.5);
  const desc = scene.add.text(0, 6, card.description, { fontFamily: "monospace", fontSize: "10px", color: "#ffffff", align: "center", wordWrap: { width: 84 } }).setOrigin(0.5);
  const name = scene.add.text(0, 40, card.name, { fontFamily: "monospace", fontSize: "11px", color: "#ffffff", stroke: "#000000", strokeThickness: 2 }).setOrigin(0.5);
  root.add([face, cost, desc, name]);
  root.setSize(96, 96).setInteractive({ useHandCursor: true }).setDepth(15);
  root.on("pointerdown", () => onPick());
  const view = {
    root,
    face,
    card,
    setEnabled: (energy, isTurn) => {
      const ok = isTurn && card.cost <= energy;
      face.setTint(ok ? 16777215 : 7829367);
      root.setAlpha(isTurn ? 1 : 0.6);
    }
  };
  return view;
}
function refreshHandAvailability(g) {
  const isTurn = g.phase === "player_select";
  g.handViews.forEach((v) => v.setEnabled(g.energy, isTurn));
}
function refresh(g) {
  const sys = (ctxFrom(g) || {}).sys;
  if (!sys || g.shutdown) return;
  sys.statBars.setPlayerHp(g.hp, g.maxHp);
  sys.statBars.setBlock(g.block);
  sys.statBars.setEnergy(g.energy, ENERGY_PER_TURN);
  sys.statBars.setEnemyHp(g.enemyHp, g.enemyMaxHp);
  sys.pileCounters.setCounts(g.drawPile.length, g.discardPile.length);
  if (g.endTurnBtn) g.endTurnBtn.setAlpha(g.phase === "player_select" ? 1 : 0.4);
  const pi = g.playerInfo;
  const ei = g.enemyInfo;
  ei.id = g.enemyId;
  ei.health = g.enemyHp;
  ei.maxHealth = g.enemyMaxHp;
  ei.isBoss = g.enemyIsBoss;
  ei.texture = g.enemy ? g.enemy.texture.key : "enemy_die";
  const bi = g.battleInfo;
  bi.fight = g.fight;
  bi.totalFights = g.totalFights;
  bi.phase = g.phase;
  bi.turnNumber = g.turn;
  const di = g.deckInfo;
  di.size = g.drawPile.length + g.discardPile.length + g.hand.length;
  di.drawPile = g.drawPile.length;
  di.discardPile = g.discardPile.length;
  refreshHandAvailability(g);
  if (liveCaps) {
    const hh = hostOf(g);
    if (hh) hh.provide(liveCaps());
  }
}
function showBanner(g, text, color = "#ffffff") {
  if (g.shutdown) return;
  if (!g.banner || !g.banner.active) {
    g.banner = g.scene.add.text(g.width / 2, g.height * 0.16, text, {
      fontFamily: "monospace",
      fontSize: "26px",
      color,
      stroke: "#000000",
      strokeThickness: 4
    }).setOrigin(0.5).setDepth(30);
  } else {
    g.banner.setText(text).setColor(color).setAlpha(1).setVisible(true);
  }
  g.scene.tweens.killTweensOf(g.banner);
  g.scene.tweens.add({ targets: g.banner, alpha: 0.25, delay: 1200, duration: 700 });
}
function hideBanner(g) {
  if (g.banner) g.banner.setVisible(false);
}
function tick(ctx, time, delta) {
  const g = runs.get(ctx);
  if (!g || g.shutdown) return;
  bindCtx(g, ctx);
  const speed = 220;
  let vx = 0;
  let vy = 0;
  if (g.cursors.left?.isDown || g.wasd.A?.isDown) vx = -speed;
  else if (g.cursors.right?.isDown || g.wasd.D?.isDown) vx = speed;
  if (g.cursors.up?.isDown || g.wasd.W?.isDown) vy = -speed;
  else if (g.cursors.down?.isDown || g.wasd.S?.isDown) vy = speed;
  g.player.setVelocity(vx, vy);
  g.player.x = Phaser11.Math.Clamp(g.player.x, 40, g.width * 0.45);
  g.player.y = Phaser11.Math.Clamp(g.player.y, g.height * 0.3, g.height * 0.72);
  if (g.enemy) {
    g.enemy.y = g.enemyBaseY + Math.sin(time / 320) * 7;
  }
  if (g.enemyTimer > 0) {
    g.enemyTimer -= delta;
    if (g.enemyTimer <= 0) {
      g.enemyTimer = 0;
      resolveEnemyTurn(g, ctx);
    }
  }
}

// ../../../../../tmp/tmpontuem0m/integration_pass/integration_pass/addons/host.ts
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

// ../../../../../tmp/tmpontuem0m/integration_pass/integration_pass/addons/boss/index.ts
function getTexture(scene, boss) {
  if (boss && scene.textures.exists("enemy_die_boss")) return "enemy_die_boss";
  return "enemy_die";
}
var addon = {
  id: "boss",
  needs: ["setEnemySpec", "battle", "setEnemyHp", "dealEnemyDamage", "addScore", "scene", "width", "height", "hud", "setEnemyIntent", "startFight"],
  install(host2, opts) {
    const o = { hp: 30, phases: 2, phaseHpMult: 1, multiAttack: 2, summonTurn: 0, buffAmount: 1, phaseEffect: "flash", ...opts || {} };
    const s = {
      phase: 1,
      maxPhase: o.phases,
      currentMaxHp: o.hp,
      phaseThresholds: [],
      summonCount: 0,
      defeated: false,
      spawned: false
    };
    s.phaseThresholds = [];
    for (let i = 0; i < o.phases; i++) {
      s.phaseThresholds.push(Math.ceil(o.hp * Math.pow(o.phaseHpMult, i)));
    }
    let minions = [];
    host2.cap("setEnemySpec")((fightIndex, isBoss) => {
      if (!isBoss) return null;
      s.spawned = true;
      const health = s.phaseThresholds[0];
      return {
        id: "boss_phase1",
        health,
        maxHealth: health,
        pips: o.multiAttack,
        texture: getTexture(host2.scene, true),
        isBoss: true,
        tint: 16739179,
        name: "boss"
      };
    });
    const onEnemyHurt = (_dmg, newHp, maxHp) => {
      if (!s.spawned || s.defeated) return;
      s.currentMaxHp = maxHp;
      maybePhaseTransition(newHp);
    };
    function maybePhaseTransition(currentHp) {
      if (s.phase >= o.phases) return;
      const nextPhaseIdx = s.phase;
      if (currentHp > 0 && currentHp <= Math.ceil(s.phaseThresholds[nextPhaseIdx] * 0.5) && s.phase < o.phases) {
        s.phase += 1;
        const newMax = s.phaseThresholds[s.phase - 1];
        s.currentMaxHp = newMax;
        host2.cap("setEnemyHp")(newMax, newMax);
        host2.cap("hud").showPhaseBanner(`PHASE ${s.phase}!`, "#ff6b6b");
        doPhaseEffect();
        host2.cap("setEnemyIntent")("attack", o.multiAttack);
      }
    }
    function doPhaseEffect() {
      const { scene, width, height } = host2;
      if (o.phaseEffect === "shake") {
        scene.cameras.main.shake(600, 0.01);
      } else {
        scene.cameras.main.flash(500, 255, 100, 100, true);
      }
    }
    let turnCounter = 0;
    const onFightStart = (_fightIndex, isBoss) => {
      if (!isBoss) return;
      s.spawned = true;
      s.phase = 1;
      s.defeated = false;
      turnCounter = 0;
    };
    const onTurnStart = (phase, turnNum) => {
      if (!s.spawned) return;
      turnCounter = turnNum;
      if (o.summonTurn > 0 && turnNum >= o.summonTurn && turnNum % o.summonTurn === 0 && s.summonCount < 3) {
        spawnMinion();
      }
    };
    function spawnMinion() {
      const { scene, width, height } = host2;
      if (!scene) return;
      const tex = getTexture(scene, false);
      const x = width / 2 + 80 + Math.random() * 40;
      const y = height * 0.38 + (Math.random() - 0.5) * 60;
      const sprite = scene.add.image(x, y, tex).setScale(1.6).setTint(8947967);
      sprite.setDepth(14);
      const c = scene.add.container(0, 0, [sprite]);
      minions.push(c);
      s.summonCount += 1;
      host2.cap("hud").showPhaseBanner("SUMMON!", "#8888ff");
      scene.time.delayedCall(15e3, () => {
        try {
          sprite.destroy();
        } catch {
        }
        minions = minions.filter((m) => m !== c);
      });
    }
    const onEnemyDefeated2 = () => {
      if (!s.spawned) return;
      s.defeated = true;
      const { scene, width, height } = host2;
      if (scene && scene.add) {
        const gfx = scene.add.graphics({ lineWidth: 2 });
        gfx.setDepth(100);
        const circles = [];
        for (let i = 0; i < 24; i++) {
          circles.push({ x: width / 2, y: height * 0.42, r: 4, a: 1 });
        }
        scene.tweens.add({
          targets: circles,
          r: 24,
          a: 0,
          duration: 800,
          ease: "Quad.out",
          repeat: 3,
          onEach: () => {
            gfx.clear();
            circles.forEach((c) => {
              gfx.fillStyle(16755200, c.a);
              gfx.fillCircle(c.x, c.y, c.r);
            });
          },
          onComplete: () => {
            gfx.clear();
            try {
              gfx.destroy();
            } catch {
            }
          }
        });
      }
      host2.addScore(50);
    };
    host2.on("fight_start", onFightStart);
    host2.on("enemy_hurt", onEnemyHurt);
    host2.on("enemy_defeated", onEnemyDefeated2);
    host2.on("turn_start", onTurnStart);
    const update = () => {
    };
    const selfTest = async () => {
      try {
        const battle = host2.cap("battle");
        const total = battle.totalFights;
        host2.cap("startFight")(total - 1);
        await new Promise((r) => host2.scene.time.delayedCall(600, r));
        const b2 = host2.cap("battle");
        if (!b2.enemy || !b2.enemy.isBoss) {
          return { ok: false, detail: "boss did not spawn on last fight" };
        }
        const maxHp = b2.enemy.maxHealth;
        if (maxHp < 20) {
          return { ok: false, detail: `boss HP ${maxHp} too low, expected >= 20` };
        }
        host2.cap("dealEnemyDamage")(maxHp);
        await new Promise((r) => host2.scene.time.delayedCall(400, r));
        const b3 = host2.cap("battle");
        if (b3.enemy && b3.enemy.health > 0) {
          return { ok: false, detail: `boss still at ${b3.enemy.health} HP after full damage` };
        }
        return { ok: true, detail: `boss spawned HP=${maxHp}, phases=${o.phases}, defeated` };
      } catch (e) {
        return { ok: false, detail: "self-test error: " + (e.message || String(e)) };
      }
    };
    return {
      update,
      destroy() {
        minions.forEach((m) => {
          try {
            m.destroy();
          } catch {
          }
        });
        minions = [];
      },
      report() {
        return { bossSpawned: s.spawned, bossPhase: s.phase, bossHp: s.spawned ? host2.cap("battle")?.enemy?.health : 0 };
      },
      selfTest
    };
  }
};

// ../../../../../tmp/tmpontuem0m/integration_pass/integration_pass/addons/extra_fights/index.ts
function pickTexture(scene, boss) {
  if (boss) {
    if (scene.textures.exists("enemy_die_boss")) return "enemy_die_boss";
  }
  return "enemy_die";
}
function hpForFight(opts, fightIndex, total) {
  const isBoss = fightIndex >= total - 1;
  if (isBoss) return Math.max(22, opts.bossPhaseHp + Math.floor(fightIndex * 1.5));
  const elite = fightIndex >= total - opts.eliteFights - 1 && opts.eliteFights > 0;
  const base = opts.baseEnemyHp + fightIndex * opts.hpPerFight;
  return elite ? Math.round(base * opts.eliteHpMult) : base;
}
function pipsForFight(opts, fightIndex, total) {
  const isBoss = fightIndex >= total - 1;
  if (isBoss) return opts.bossPhasePips;
  const elite = fightIndex >= total - opts.eliteFights - 1 && opts.eliteFights > 0;
  return elite ? opts.elitePips : Math.min(1 + fightIndex, 6);
}
var addon2 = {
  id: "extra_fights",
  needs: ["setTotalFights", "setEnemySpec", "startFight"],
  install(host2, opts) {
    const o = {
      extraFights: 0,
      eliteFights: 0,
      bossPhases: 1,
      baseEnemyHp: 12,
      hpPerFight: 6,
      eliteHpMult: 1.5,
      elitePips: 3,
      bossPhaseHp: 22,
      bossPhasePips: 3,
      eliteRewardChance: 0,
      ...opts || {}
    };
    const state = { fightIndex: 0, totalFights: 0, isBossFight: false, enemyHp: 0, enemyMaxHp: 0 };
    const onFightStart = (fightIndex, isBoss) => {
      state.fightIndex = fightIndex;
      state.totalFights = host2.cap("totalFights") || o.extraFights + 4;
      state.isBossFight = isBoss;
    };
    const onEnemyHurt = (_dmg, newHp, maxHp) => {
      state.enemyHp = newHp;
      state.enemyMaxHp = maxHp;
    };
    host2.on("fight_start", onFightStart);
    host2.on("enemy_hurt", onEnemyHurt);
    const battle = host2.cap("battle");
    const total = (battle.totalFights || 4) + o.extraFights;
    host2.cap("setTotalFights")(total);
    state.totalFights = total;
    host2.cap("setEnemySpec")((fightIndex, isBoss) => {
      const hp = hpForFight(o, fightIndex, total);
      const pips = pipsForFight(o, fightIndex, total);
      const texture = pickTexture(host2.scene, isBoss);
      const tint = isBoss ? 16739179 : pips >= 3 ? 13395524 : 8952268;
      const name = isBoss ? "boss" : pips >= 3 ? "elite" : `fight${fightIndex}`;
      return {
        id: name + fightIndex,
        health: hp,
        maxHealth: hp,
        pips,
        texture,
        isBoss,
        tint,
        name
      };
    });
    const update = (_time, _delta) => {
    };
    const selfTest = async () => {
      try {
        const t = host2.cap("totalFights")();
        if (t < 4 + o.extraFights) {
          return { ok: false, detail: `totalFights ${t} < expected ${4 + o.extraFights}` };
        }
        host2.cap("startFight")(t - 1);
        await new Promise((r) => host2.scene.time.delayedCall(500, r));
        const b = host2.cap("battle");
        if (!b.enemy || b.enemy.health <= 0) {
          return { ok: false, detail: "boss enemy not spawned after startFight" };
        }
        const before = b.enemy.health;
        host2.cap("dealEnemyDamage")(before);
        await new Promise((r) => host2.scene.time.delayedCall(300, r));
        const after = host2.cap("battle");
        if (after.enemy && after.enemy.health > 0) {
          return { ok: false, detail: `enemy still alive at ${after.enemy.health} HP` };
        }
        host2.addScore(10);
        return { ok: true, detail: `totalFights=${t}, boss HP=${b.enemy.maxHealth}, defeated` };
      } catch (e) {
        return { ok: false, detail: "self-test error: " + (e.message || String(e)) };
      }
    };
    return {
      update,
      report() {
        return { totalFights: state.totalFights, extraFights: o.extraFights, currentFight: state.fightIndex };
      },
      selfTest
    };
  }
};

// ../../../../../tmp/tmpontuem0m/integration_pass/integration_pass/addons/map/index.ts
var NODE_COLORS = {
  fight: 8952268,
  elite: 16739179,
  rest: 5025616,
  shop: 12027662,
  boss: 16711935
};
function makeNodes(o, width, height) {
  const nodes = [];
  const cols = Math.max(2, o.nodesPerAct);
  const rows = cols;
  const xStep = width / (cols + 1);
  const yStep = height * 0.6 / (rows + 1);
  let id = 0;
  let hasRest = false;
  for (let col = 0; col <= cols; col++) {
    const row = col >= cols ? 0 : Math.floor(Math.random() * (rows - 1));
    let t;
    if (col === 0) {
      t = "fight";
    } else if (col === cols) {
      t = "boss";
    } else if (!hasRest && col >= cols - 1) {
      t = "rest";
      hasRest = true;
    } else if (Math.random() < 0.2) {
      t = "elite";
    } else if (Math.random() < 0.4) {
      t = "rest";
      hasRest = true;
    } else {
      t = "fight";
    }
    const n = {
      id,
      type: t,
      x: xStep * (col + 1),
      y: height * 0.2 + yStep * (row + 1),
      label: t.charAt(0).toUpperCase() + t.slice(1),
      color: NODE_COLORS[t],
      connectedTo: []
    };
    nodes.push(n);
    id++;
  }
  for (let i = 0; i < nodes.length - 1; i++) {
    nodes[i].connectedTo.push(nodes[i + 1].id);
  }
  return nodes;
}
var addon3 = {
  id: "map",
  needs: ["scene", "width", "height", "hurtPlayer", "healPlayer", "battle", "startFight", "hud", "addScore"],
  install(host2, opts) {
    const o = { nodesPerAct: 3, restHeal: 50, shopHeal: 0, showNodes: true, shopUpgrades: 1, ...opts || {} };
    const state = { active: false, nodes: [], current: 0, act: 1, totalActs: 1 };
    let mapGfx = null;
    let nodeSprites = [];
    let nodeLabels = [];
    const onFightStart = (_fi, _isBoss) => {
      if (mapGfx) {
        try {
          mapGfx.destroy();
        } catch {
        }
      }
      nodeSprites.forEach((s) => {
        try {
          s.destroy();
        } catch {
        }
      });
      nodeSprites = [];
      nodeLabels.forEach((l) => {
        try {
          l.destroy();
        } catch {
        }
      });
      nodeLabels = [];
      state.nodes = makeNodes(o, host2.width, host2.height);
      showMap();
    };
    const onEnemyDefeated2 = () => {
      if (o.showNodes) {
        state.active = true;
      }
    };
    function showMap() {
      if (!o.showNodes) return;
      const { scene, width, height } = host2;
      mapGfx = scene.add.graphics({ lineWidth: 2 });
      mapGfx.setDepth(50);
      mapGfx.lineStyle(2, 8378623, 0.6);
      for (const n of state.nodes) {
        for (const cid of n.connectedTo) {
          const target = state.nodes.find((x) => x.id === cid);
          if (target) mapGfx.lineBetween(n.x, n.y, target.x, target.y);
        }
      }
      const bgKey = scene.textures.exists("card_back") ? "card_back" : "player_energy";
      for (const n of state.nodes) {
        const s = scene.add.image(n.x, n.y, bgKey).setScale(1).setDepth(51);
        s.setTint(n.color);
        s.setInteractive({ pixelPerfect: false, useBounds: true });
        s.on("pointerdown", () => selectNode(n));
        nodeSprites.push(s);
        const lbl = scene.add.text(n.x, n.y, n.label, {
          fontFamily: "Arial, sans-serif",
          fontSize: "11px",
          color: "#ffffff",
          stroke: "#0b0820",
          strokeThickness: 3
        }).setOrigin(0.5).setDepth(52);
        nodeLabels.push(lbl);
      }
    }
    function selectNode(n) {
      const battle = host2.cap("battle");
      if (n.type === "rest") {
        host2.cap("healPlayer")(o.restHeal);
        host2.cap("hud").showPhaseBanner("RESTORED", 5025616);
      } else if (n.type === "shop") {
        host2.addScore(10);
        host2.cap("hud").showPhaseBanner("SHOP VISIT", 12027662);
      }
      const targetFi = Math.max(0, Math.min(n.id, battle.totalFights - 1));
      host2.cap("startFight")(targetFi);
      hideMap();
    }
    function hideMap() {
      state.active = false;
      if (mapGfx) {
        try {
          mapGfx.destroy();
        } catch {
        }
        mapGfx = null;
      }
      nodeSprites.forEach((s) => {
        try {
          s.destroy();
        } catch {
        }
      });
      nodeSprites = [];
      nodeLabels.forEach((l) => {
        try {
          l.destroy();
        } catch {
        }
      });
      nodeLabels = [];
    }
    host2.on("fight_start", onFightStart);
    host2.on("enemy_defeated", onEnemyDefeated2);
    const update = () => {
    };
    const selfTest = async () => {
      try {
        state.nodes = makeNodes(o, host2.width, host2.height);
        if (state.nodes.length < 2) {
          return { ok: false, detail: `only ${state.nodes.length} nodes generated` };
        }
        const hasFight = state.nodes.some((n) => n.type === "fight");
        const hasTerminal = state.nodes.some((n) => n.type === "boss");
        if (!hasFight || !hasTerminal) {
          return { ok: false, detail: `nodes missing fight or boss: ${state.nodes.map((n) => n.type).join(",")}` };
        }
        showMap();
        await new Promise((r) => host2.scene.time.delayedCall(200, r));
        if (nodeSprites.length !== state.nodes.length) {
          return { ok: false, detail: `sprite count ${nodeSprites.length} != node count ${state.nodes.length}` };
        }
        const restNode = state.nodes.find((n) => n.type === "rest");
        if (!restNode) {
          return { ok: false, detail: "no rest node to select" };
        }
        const player = host2.cap("player");
        host2.cap("hurtPlayer")(15);
        const hpBefore = player.hp();
        host2.cap("healPlayer")(o.restHeal);
        const hpAfter = host2.cap("player").hp();
        hideMap();
        if (hpAfter <= hpBefore) {
          return { ok: false, detail: `rest did not heal ${hpBefore} -> ${hpAfter}` };
        }
        hideMap();
        if (hpAfter <= hpBefore) {
          return { ok: false, detail: `rest did not heal ${hpBefore} -> ${hpAfter}` };
        }
        return { ok: true, detail: `nodes=${state.nodes.length}, types=${state.nodes.map((n) => n.type).join(",")}, rest heals ${o.restHeal}` };
      } catch (e) {
        return { ok: false, detail: "self-test error: " + (e.message || String(e)) };
      }
    };
    return {
      update,
      destroy: hideMap,
      report() {
        return { nodes: state.nodes.length, active: state.active, act: state.act };
      },
      selfTest
    };
  }
};

// ../../../../../tmp/tmpontuem0m/integration_pass/integration_pass/addons/relics/index.ts
function relicDefs(opts) {
  const defs = {
    energy_turn1: { name: "Energized Die", desc: "Gain +1 energy on turn 1 of each fight." },
    heal_after_fight: { name: "Staunching", desc: `Heal ${opts.healPerFight} HP after each fight.` },
    first_attack_bonus: { name: "Sharp Edge", desc: `First attack each turn deals +${opts.firstAttackBonus} damage.` }
  };
  const out = [];
  for (const id of opts.relics) {
    const d = defs[id];
    if (d) out.push({ id, name: d.name, desc: d.desc, iconKey: opts.iconKey, active: true });
  }
  return out;
}
var addon4 = {
  id: "relics",
  needs: ["scene", "width", "height", "player", "gainEnergy", "healPlayer", "battle", "dealEnemyDamage"],
  install(host2, opts) {
    const o = { relics: [], iconKey: "player_energy", maxRelics: 0, turn1Energy: 1, healPerFight: 5, firstAttackBonus: 3, ...opts || {} };
    const relics = relicDefs(o).slice(0, o.maxRelics);
    const icons = [];
    let turnInFight = 0;
    let firstAttackDone = false;
    const layout = () => {
      const { scene, height } = host2;
      const start = height * 0.52;
      relics.forEach((r, i) => {
        const y = start + i * 56;
        const bgKey = scene.textures.exists("player_health") ? "player_health" : scene.textures.exists("player_energy") ? "player_energy" : "card_back";
        const bg = scene.add.image(30, y, bgKey);
        bg.setScale(2.2).setDepth(35).setAlpha(0.5);
        const iconKey = scene.textures.exists(r.iconKey) ? r.iconKey : "player_energy";
        const icon = scene.add.image(30, y, iconKey).setScale(1.4).setDepth(36);
        const label = scene.add.text(60, y - 12, r.name, {
          fontFamily: "Arial, sans-serif",
          fontSize: "13px",
          color: "#e8d8c4",
          stroke: "#0b0820",
          strokeThickness: 3
        }).setOrigin(0, 0.5).setDepth(36).setAlpha(0);
        const desc = scene.add.text(60, y + 14, r.desc, {
          fontFamily: "Arial, sans-serif",
          fontSize: "11px",
          color: "#c9d6e8",
          stroke: "#0b0820",
          strokeThickness: 2
        }).setOrigin(0, 0.5).setDepth(36).setAlpha(0);
        const hover = scene.add.rectangle(30, y, 50, 50, 1714714, 0.01).setDepth(37).setStrokeStyle(2, 8378623).setVisible(false);
        hover.setInteractive({ pixelPerfect: false, useBounds: true });
        hover.on("pointerover", () => {
          bg.setAlpha(0.9);
          label.setAlpha(1);
          desc.setAlpha(1);
          hover.setVisible(true);
        });
        hover.on("pointerout", () => {
          bg.setAlpha(0.5);
          label.setAlpha(0);
          desc.setAlpha(0);
          hover.setVisible(false);
        });
        icons.push({ bg, icon, label, desc, hover });
      });
    };
    function bobIcons() {
      icons.forEach((ic, i) => {
        host2.scene.tweens.add({
          targets: ic.icon,
          y: `+=4`,
          duration: 1200 + i * 200,
          yoyo: true,
          repeat: -1,
          ease: "Sine.inOut"
        });
      });
    }
    const onFightStart = (_fi, _isBoss) => {
      turnInFight = 0;
      firstAttackDone = false;
      const hasEnergy = relics.some((r) => r.id === "energy_turn1");
      if (hasEnergy) {
        host2.cap("gainEnergy")(o.turn1Energy);
      }
    };
    const onEnemyDefeated2 = (_fi, isBoss) => {
      const hasHeal = relics.some((r) => r.id === "heal_after_fight");
      if (hasHeal && !isBoss) {
        host2.cap("healPlayer")(o.healPerFight);
        showLabel("HEALED", 5025616);
      }
    };
    const onCardPlayed = (_cardId, _cost, _type, _value, isAttack) => {
      const hasAttack = relics.some((r) => r.id === "first_attack_bonus");
      if (hasAttack && isAttack && !firstAttackDone) {
        firstAttackDone = true;
        const battle = host2.cap("battle");
        if (battle.enemy && battle.enemy.health > 0) {
          host2.cap("dealEnemyDamage")(o.firstAttackBonus);
        }
      }
    };
    const onTurnStart = (phase) => {
      if (phase === "player") {
        turnInFight += 1;
        firstAttackDone = false;
      }
    };
    function showLabel(text, color) {
      const { scene, width, height } = host2;
      const lbl = scene.add.text(width / 2, height * 0.38, text, {
        fontFamily: "Arial, sans-serif",
        fontSize: "16px",
        color: "#ffffff",
        stroke: "#0b0820",
        strokeThickness: 4
      }).setOrigin(0.5).setDepth(40);
      scene.tweens.add({
        targets: lbl,
        y: height * 0.34,
        alpha: 0,
        duration: 800,
        ease: "Quad.out",
        onComplete: () => {
          try {
            lbl.destroy();
          } catch {
          }
        }
      });
    }
    const onFightEnd = () => {
      turnInFight = 0;
      firstAttackDone = false;
    };
    const canLayout = () => host2.scene && host2.scene.add;
    if (canLayout()) {
      layout();
      bobIcons();
    }
    host2.on("fight_start", onFightStart);
    host2.on("enemy_defeated", onEnemyDefeated2);
    host2.on("card_played", onCardPlayed);
    host2.on("turn_start", onTurnStart);
    host2.on("fight_end", onFightEnd);
    const update = () => {
    };
    const selfTest = async () => {
      try {
        const active = relics.filter((r) => r.active);
        if (active.length === 0) {
          return { ok: false, detail: "no relics loaded" };
        }
        if (icons.length !== active.length) {
          return { ok: false, detail: `icon count ${icons.length} != relic count ${active.length}` };
        }
        const player = host2.cap("player");
        const eBefore = player.energy();
        host2.cap("gainEnergy")(1);
        const eAfter = host2.cap("player").energy();
        if (eAfter !== eBefore + 1) {
          return { ok: false, detail: `gainEnergy did not raise energy ${eBefore} -> ${eAfter}` };
        }
        host2.cap("hurtPlayer")(15);
        const hpBefore = player.hp();
        host2.cap("healPlayer")(o.healPerFight);
        const hpAfter = host2.cap("player").hp();
        if (hpAfter <= hpBefore) {
          return { ok: false, detail: `healPlayer did not increase HP ${hpBefore} -> ${hpAfter}` };
        }
        if (hpAfter <= hpBefore) {
          return { ok: false, detail: `healPlayer did not increase HP ${hpBefore} -> ${hpAfter}` };
        }
        return { ok: true, detail: `relics=${active.map((r) => r.id).join(",")}, ${icons.length} icons, energy+heal verified` };
      } catch (e) {
        return { ok: false, detail: "self-test error: " + (e.message || String(e)) };
      }
    };
    return {
      update,
      destroy() {
        icons.forEach((ic) => {
          for (const o2 of [ic.bg, ic.icon, ic.label, ic.desc, ic.hover]) {
            try {
              o2.destroy();
            } catch {
            }
          }
        });
        icons.length = 0;
      },
      report() {
        return { relics: relics.map((r) => r.id), iconCount: icons.length, active: relics.length };
      },
      selfTest
    };
  }
};

// ../../../../../tmp/tmpontuem0m/integration_pass/integration_pass/addons/index.ts
var ADDONS = [
  [addon, {}],
  [addon2, {}],
  [addon3, {}],
  [addon4, {}]
];

// ../../../../../tmp/tmpontuem0m/integration_pass/integration_pass/scenes/GameScene.ts
var OVERLAYS = [];
var CLOCK_SYSTEMS = [];
var GameScene = class extends Phaser13.Scene {
  ctx;
  ready = false;
  ended = false;
  addons;
  constructor() {
    super("battle_field");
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
      if (!s || s.sys.settings.status >= Phaser13.Scenes.RUNNING) return res();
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

// ../../../../../tmp/tmpontuem0m/integration_pass/integration_pass/scenes/GameOverScene.ts
import Phaser14 from "phaser";
var GameOverScene = class extends Phaser14.Scene {
  constructor() {
    super("game_over");
  }
  preload() {
  }
  create(data = {}) {
    const { width, height } = this.scale;
    const won = Boolean(data.won);
    this.cameras.main.setBackgroundColor("#0a1a0a");
    this.add.rectangle(0, 0, width, height, 2771498, 0.7).setOrigin(0);
    const head = data.message || (won ? "Victory!" : "Game Over");
    this.add.text(width / 2, height * 0.28, head, {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "52px",
      color: won ? "#7dffb0" : "#ff8a8a",
      stroke: "#0b0820",
      strokeThickness: 9
    }).setOrigin(0.5);
    this.add.text(width / 2, height * 0.44, "Fights Won " + (data.score ?? 0), {
      fontFamily: "Arial, sans-serif",
      fontSize: "30px",
      color: "#ffe47a",
      stroke: "#0b0820",
      strokeThickness: 5
    }).setOrigin(0.5);
    let best = 0;
    try {
      best = Number(localStorage.getItem("grave_hand_best")) || 0;
    } catch {
    }
    const newBest = Math.max(best, data.score ?? 0);
    if (newBest > best) {
      try {
        localStorage.setItem("grave_hand_best", String(newBest));
      } catch {
      }
    }
    this.add.text(width / 2, height * 0.52, "BEST " + newBest, {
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
      this.input.keyboard?.once("keydown-ENTER", go);
      this.input.once("pointerdown", go);
    });
  }
  update() {
  }
};

// ../../../../../tmp/tmpontuem0m/integration_pass/integration_pass/scenes/VictoryScene.ts
import Phaser15 from "phaser";
var VictoryScene = class extends Phaser15.Scene {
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

// ../../../../../tmp/tmpontuem0m/integration_pass/integration_pass/main.ts
var config = {
  type: Phaser16.AUTO,
  width: 960,
  height: 540,
  backgroundColor: "#1d2b53",
  pixelArt: true,
  render: { preserveDrawingBuffer: true },
  physics: { default: "arcade", arcade: { gravity: { x: 0, y: 0 }, debug: false } },
  scale: { mode: Phaser16.Scale.FIT, autoCenter: Phaser16.Scale.CENTER_BOTH },
  scene: [class _ProsperStep0 extends PreloaderScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }, class _ProsperStep1 extends MainMenuScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }, class _ProsperStep2 extends DeckBuilderScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }, class _ProsperStep3 extends GameScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }, class _ProsperStep4 extends GameOverScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }, class _ProsperStep5 extends VictoryScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }, class _ProsperStep6 extends BattleScene2 { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }, class _ProsperStep7 extends MenuScene2 { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }, class _ProsperStep8 extends RewardScene2 { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }]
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
