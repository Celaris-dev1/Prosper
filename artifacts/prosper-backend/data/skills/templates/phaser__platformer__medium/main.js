var __defProp = Object.defineProperty;
var __defNormalProp = (obj, key, value) => key in obj ? __defProp(obj, key, { enumerable: true, configurable: true, writable: true, value }) : obj[key] = value;
var __publicField = (obj, key, value) => __defNormalProp(obj, typeof key !== "symbol" ? key + "" : key, value);

// conductor/skill_seeds/phaser__platformer__medium/units/integration_pass/integration_pass/main.ts
import Phaser11 from "phaser";

// conductor/skill_seeds/phaser__platformer__medium/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
import Phaser6 from "phaser";

// conductor/skill_seeds/phaser__platformer__medium/units/integration_pass/integration_pass/glue.ts
import Phaser5 from "phaser";

// conductor/skill_seeds/phaser__platformer__medium/units/collectibles_hud/systems/collectibles/PickupFactory.ts
var DEFAULT_TEXTURE = {
  crystal: "coin",
  heart: "hud_heart"
};
var ALLOWED_TEXTURES = /* @__PURE__ */ new Set(["coin", "coin_side", "hud_heart", "hud_heart_empty"]);
var PickupFactory = class _PickupFactory {
  constructor(scene) {
    this.scene = scene;
  }
  create(definition) {
    if (!_PickupFactory.isValidDefinition(definition)) return null;
    const pickup = definition;
    const texture = pickup.textureKey ?? DEFAULT_TEXTURE[pickup.kind];
    if (!ALLOWED_TEXTURES.has(texture)) return null;
    if (this.scene.textures?.exists && !this.scene.textures.exists(texture)) return null;
    const createPhysicsImage = this.scene.physics?.add?.image;
    if (typeof createPhysicsImage !== "function") return null;
    try {
      const sprite = createPhysicsImage.call(this.scene.physics?.add, pickup.x, pickup.y, texture);
      sprite.setData?.("collectible", true);
      sprite.setData?.("collectibleId", pickup.id);
      sprite.setData?.("collectibleKind", pickup.kind);
      sprite.setData?.("scoreValue", pickup.scoreValue ?? 10);
      sprite.setDepth?.(5);
      sprite.setImmovable?.(true);
      sprite.body?.setAllowGravity?.(false);
      return sprite;
    } catch {
      return null;
    }
  }
  static isValidDefinition(value) {
    if (!value || typeof value !== "object" || Array.isArray(value)) return false;
    const item = value;
    return typeof item.id === "string" && item.id.trim().length > 0 && item.id.length <= 160 && (item.kind === "crystal" || item.kind === "heart") && typeof item.x === "number" && Number.isFinite(item.x) && typeof item.y === "number" && Number.isFinite(item.y) && (item.textureKey === void 0 || typeof item.textureKey === "string" && ALLOWED_TEXTURES.has(item.textureKey)) && (item.scoreValue === void 0 || typeof item.scoreValue === "number" && Number.isFinite(item.scoreValue) && item.scoreValue >= 0);
  }
};

// conductor/skill_seeds/phaser__platformer__medium/units/collectibles_hud/systems/collectibles/CollectibleSystem.ts
var CollectibleSystem = class {
  constructor(scene, progress, callbacks = {}) {
    this.scene = scene;
    this.progress = progress;
    this.callbacks = callbacks;
    __publicField(this, "factory");
    this.factory = new PickupFactory(scene);
  }
  createPickup(definition) {
    return this.factory.create(definition);
  }
  collect(input) {
    if (!input || typeof input !== "object" || Array.isArray(input)) return false;
    const data = input;
    if (typeof data.id !== "string" || data.id.trim().length === 0 || data.id.length > 160 || data.kind !== "crystal" && data.kind !== "heart" || data.scoreValue !== void 0 && (typeof data.scoreValue !== "number" || !Number.isFinite(data.scoreValue) || data.scoreValue < 0)) return false;
    const event = {
      id: data.id,
      kind: data.kind,
      scoreValue: data.scoreValue
    };
    if (!this.progress.markCollected(event.id)) return false;
    if (event.kind === "crystal") this.progress.addCrystal(event.scoreValue ?? 10);
    else this.progress.addLife(1);
    try {
      this.callbacks.onCollected?.(event, this.progress);
    } catch {
    }
    return true;
  }
  loseLife(amount = 1) {
    if (typeof amount !== "number" || !Number.isFinite(amount) || amount <= 0 || this.progress.isGameOver) return false;
    const previousLives = this.progress.lives;
    this.progress.loseLife(amount);
    if (previousLives > 0 && this.progress.isGameOver) {
      try {
        this.callbacks.onGameOver?.(this.progress);
      } catch {
      }
    }
    return this.progress.lives !== previousLives;
  }
  restoreCheckpoint(snapshot) {
    return this.progress.restore(snapshot);
  }
  checkpoint() {
    return this.progress.snapshot();
  }
  collectPickup(definition) {
    if (!PickupFactory.isValidDefinition(definition)) return false;
    const item = definition;
    return this.collect({
      id: item.id,
      kind: item.kind,
      scoreValue: item.scoreValue
    });
  }
};

// conductor/skill_seeds/phaser__platformer__medium/units/collectibles_hud/systems/collectibles/HudOverlay.ts
var HudOverlay = class {
  constructor(scene, progress, options = {}) {
    this.scene = scene;
    this.progress = progress;
    __publicField(this, "textNodes", []);
    __publicField(this, "heartIcons", []);
    __publicField(this, "width");
    __publicField(this, "depth");
    this.width = Number.isFinite(options.width) ? Math.max(320, Number(options.width)) : 960;
    this.depth = Number.isFinite(options.depth) ? Number(options.depth) : 100;
    const addText = scene.add?.text;
    if (typeof addText !== "function") return;
    this.addText(24, 22, "");
    this.addText(this.width * 0.34, 22, "");
    this.addText(this.width * 0.58, 22, "");
    this.addText(this.width - 220, 22, "");
    const heartTextureExists = this.hasTexture("hud_heart");
    const emptyTextureExists = this.hasTexture("hud_heart_empty");
    const maxLives = Math.max(1, Math.min(20, Math.floor(options.maxLives ?? progress.maxLives)));
    const addImage = scene.add?.image;
    if (heartTextureExists && emptyTextureExists && typeof addImage === "function") {
      for (let i = 0; i < maxLives; i++) {
        try {
          const icon = addImage.call(scene.add, 26 + i * 28, 62, "hud_heart");
          icon.setOrigin?.(0, 0.5);
          icon.setScale?.(0.34);
          icon.setScrollFactor?.(0);
          icon.setDepth?.(this.depth);
          this.heartIcons.push(icon);
        } catch {
          this.heartIcons.length = 0;
          break;
        }
      }
    }
    this.refresh();
  }
  refresh() {
    const labels = [
      `SCORE ${this.progress.score}`,
      `CRYSTALS ${this.progress.crystals}`,
      `LIVES ${this.progress.lives}/${this.progress.maxLives}`,
      `LEVEL ${this.progress.level.toUpperCase()}`
    ];
    this.textNodes.forEach((node, index) => node.setText?.(labels[index] ?? ""));
    if (this.heartIcons.length > 0) {
      const fullExists = this.hasTexture("hud_heart");
      const emptyExists = this.hasTexture("hud_heart_empty");
      this.heartIcons.forEach((icon, index) => {
        if (fullExists && emptyExists) icon.setTexture?.(index < this.progress.lives ? "hud_heart" : "hud_heart_empty");
        icon.setVisible?.(true);
      });
    }
  }
  destroy() {
    for (const node of this.textNodes) node.destroy?.();
    for (const icon of this.heartIcons) icon.destroy?.();
    this.textNodes.length = 0;
    this.heartIcons.length = 0;
  }
  addText(x, y, text) {
    try {
      const node = this.scene.add?.text?.(x, y, text, {
        fontFamily: "Arial, sans-serif",
        fontSize: "18px",
        color: "#ffffff",
        stroke: "#20202a",
        strokeThickness: 4
      });
      if (!node) return;
      node.setOrigin?.(0, 0.5);
      node.setScrollFactor?.(0);
      node.setDepth?.(this.depth);
      this.textNodes.push(node);
    } catch {
    }
  }
  hasTexture(key) {
    try {
      return this.scene.textures?.exists?.(key) === true;
    } catch {
      return false;
    }
  }
};

// conductor/skill_seeds/phaser__platformer__medium/units/collectibles_hud/systems/collectibles/ProgressState.ts
var MAX_COUNTER = 2147483647;
var DEFAULT_MAX_LIVES = 9;
function clampInteger(value, minimum, maximum, fallback) {
  if (typeof value !== "number" || !Number.isFinite(value)) return fallback;
  return Math.min(maximum, Math.max(minimum, Math.floor(value)));
}
function validId(value) {
  return typeof value === "string" && value.trim().length > 0 && value.length <= 160;
}
var ProgressState = class {
  constructor(options = {}) {
    __publicField(this, "_score");
    __publicField(this, "_crystals");
    __publicField(this, "_lives");
    __publicField(this, "_level");
    __publicField(this, "_maxLives");
    __publicField(this, "_collectedIds", /* @__PURE__ */ new Set());
    this._maxLives = clampInteger(options.maxLives, 1, 99, DEFAULT_MAX_LIVES);
    this._score = clampInteger(options.score, 0, MAX_COUNTER, 0);
    this._crystals = clampInteger(options.crystals, 0, MAX_COUNTER, 0);
    this._lives = clampInteger(options.lives, 0, this._maxLives, this._maxLives);
    this._level = typeof options.level === "string" && options.level.trim() ? options.level.trim().slice(0, 80) : "surface";
    if (options.collectedIds && Symbol.iterator in Object(options.collectedIds)) {
      for (const id of options.collectedIds) {
        if (validId(id)) this._collectedIds.add(id);
      }
    }
  }
  get score() {
    return this._score;
  }
  get crystals() {
    return this._crystals;
  }
  get lives() {
    return this._lives;
  }
  get maxLives() {
    return this._maxLives;
  }
  get level() {
    return this._level;
  }
  get isGameOver() {
    return this._lives === 0;
  }
  setLevel(level) {
    if (typeof level !== "string" || !level.trim() || level.length > 80) return false;
    this._level = level.trim();
    return true;
  }
  hasCollected(id) {
    return validId(id) && this._collectedIds.has(id);
  }
  markCollected(id) {
    if (!validId(id) || this._collectedIds.has(id)) return false;
    this._collectedIds.add(id);
    return true;
  }
  addCrystal(scoreValue = 10) {
    this._crystals = clampInteger(this._crystals + 1, 0, MAX_COUNTER, MAX_COUNTER);
    this._score = clampInteger(this._score + clampInteger(scoreValue, 0, MAX_COUNTER, 10), 0, MAX_COUNTER, MAX_COUNTER);
  }
  addLife(amount = 1) {
    this._lives = clampInteger(this._lives + clampInteger(amount, 0, this._maxLives, 1), 0, this._maxLives, this._maxLives);
  }
  loseLife(amount = 1) {
    this._lives = clampInteger(this._lives - clampInteger(amount, 0, this._maxLives, 1), 0, this._maxLives, 0);
  }
  snapshot() {
    return {
      score: this._score,
      crystals: this._crystals,
      lives: this._lives,
      level: this._level,
      collectedIds: [...this._collectedIds]
    };
  }
  restore(snapshot) {
    if (!snapshot || typeof snapshot !== "object" || Array.isArray(snapshot)) return false;
    const candidate = snapshot;
    if (typeof candidate.score !== "number" || !Number.isFinite(candidate.score) || typeof candidate.crystals !== "number" || !Number.isFinite(candidate.crystals) || typeof candidate.lives !== "number" || !Number.isFinite(candidate.lives) || typeof candidate.level !== "string" || candidate.level.length > 80 || !Array.isArray(candidate.collectedIds) || candidate.collectedIds.some((id) => !validId(id))) return false;
    this._score = clampInteger(candidate.score, 0, MAX_COUNTER, this._score);
    this._crystals = clampInteger(candidate.crystals, 0, MAX_COUNTER, this._crystals);
    this._lives = clampInteger(candidate.lives, 0, this._maxLives, this._lives);
    this._level = candidate.level.trim() || this._level;
    this._collectedIds.clear();
    for (const id of candidate.collectedIds) this._collectedIds.add(id);
    return true;
  }
};

// conductor/skill_seeds/phaser__platformer__medium/units/combat_system/systems/combat/combatConfig.ts
var DEFAULT_COMBAT_TUNING = Object.freeze({
  walkerSpeed: 70,
  flyerSpeed: 95,
  stompBounceVelocity: 420,
  knockbackX: 260,
  knockbackY: 300,
  invulnerabilityMs: 1200,
  stompTopTolerance: 18,
  cleanupMargin: 256
});

// conductor/skill_seeds/phaser__platformer__medium/units/combat_system/systems/combat/EnemyBehaviors.ts
function updateWalker(enemy, deltaMs, tuning = DEFAULT_COMBAT_TUNING) {
  if (!isLiveEnemy(enemy) || !Number.isFinite(deltaMs) || deltaMs < 0) return false;
  const body = enemy.body;
  const direction = enemy.direction === -1 ? -1 : 1;
  const minX = finiteOr(enemy.minX, enemy.x - 128);
  const maxX = finiteOr(enemy.maxX, enemy.x + 128);
  let nextDirection = direction;
  if (enemy.x <= minX || body.blocked?.left) nextDirection = 1;
  else if (enemy.x >= maxX || body.blocked?.right) nextDirection = -1;
  body.setVelocityX?.(nextDirection * tuning.walkerSpeed);
  enemy.direction = nextDirection;
  enemy.setFlipX?.(nextDirection < 0);
  return true;
}
function updateFlyer(enemy, timeMs, tuning = DEFAULT_COMBAT_TUNING) {
  if (!isLiveEnemy(enemy) || !Number.isFinite(timeMs)) return false;
  const body = enemy.body;
  const minY = finiteOr(enemy.minY, enemy.y - 36);
  const maxY = finiteOr(enemy.maxY, enemy.y + 36);
  const center2 = (minY + maxY) / 2;
  const amplitude = Math.max(1, (maxY - minY) / 2);
  const targetY = center2 + Math.sin(timeMs / 450) * amplitude;
  body.setVelocity?.(0, Math.max(-tuning.flyerSpeed, Math.min(tuning.flyerSpeed, (targetY - enemy.y) * 3)));
  return true;
}
function isLiveEnemy(enemy) {
  return Boolean(
    enemy && enemy.active !== false && Number.isFinite(enemy.x) && Number.isFinite(enemy.y) && enemy.body && enemy.body.enable !== false
  );
}
function finiteOr(value, fallback) {
  return typeof value === "number" && Number.isFinite(value) ? value : fallback;
}

// conductor/skill_seeds/phaser__platformer__medium/units/combat_system/systems/combat/CombatSystem.ts
var CombatSystem = class {
  constructor(scene, player, hooks = {}, tuning = {}) {
    this.scene = scene;
    this.player = player;
    this.hooks = hooks;
    __publicField(this, "invulnerableUntil", 0);
    __publicField(this, "defeated", /* @__PURE__ */ new WeakSet());
    __publicField(this, "processedPairs", /* @__PURE__ */ new WeakMap());
    __publicField(this, "lastContactFrame", -1);
    __publicField(this, "tuning");
    __publicField(this, "currentEnemies", /* @__PURE__ */ new Set());
    this.tuning = resolveTuning(tuning);
  }
  resolveEnemyContact(enemy, now) {
    if (!isLiveEnemy(enemy) || !validActor(this.player) || !Number.isFinite(now)) return "ignored";
    if (this.defeated.has(enemy)) return "ignored";
    if (this.wasProcessed(this.player, enemy, now)) return "ignored";
    const playerBody = this.player.body;
    const enemyBody = enemy.body;
    const enemyTop = typeof enemyBody.top === "number" ? enemyBody.top : enemy.y;
    const stomp = playerBody.velocity.y > 0 && playerBody.bottom <= enemyTop + this.tuning.stompTopTolerance;
    if (stomp) {
      this.defeated.add(enemy);
      if (enemy.body) enemy.body.enable = false;
      enemy.active = false;
      playerBody.setVelocity?.(playerBody.velocity.x, -this.tuning.stompBounceVelocity);
      this.hooks.onStomp?.(enemy);
      this.hooks.onEnemyDefeated?.(enemy);
      return "stomp";
    }
    const damage = 1;
    if (!this.applyDamage(damage, enemy, now)) return "ignored";
    return "hurt";
  }
  applyDamage(damage, source, now) {
    if (!Number.isFinite(damage) || damage <= 0 || !validActor(this.player) || !Number.isFinite(now)) return false;
    if (now < this.invulnerableUntil) return false;
    if (source && typeof source === "object") {
      const hazard = source;
      if (hazard.active === false || hazard.body?.enable === false) return false;
    }
    this.invulnerableUntil = now + this.tuning.invulnerabilityMs;
    const direction = sourceX(source) < this.player.x ? 1 : -1;
    this.player.body.setVelocity?.(direction * this.tuning.knockbackX, -this.tuning.knockbackY);
    this.player.setTint?.(16742263);
    this.scene.time?.delayedCall?.(this.tuning.invulnerabilityMs, () => this.player.clearTint?.());
    this.hooks.onPlayerHurt?.(damage, source);
    return true;
  }
  update(now) {
    if (!validActor(this.player)) return;
    const bounds = this.scene.physics?.world?.bounds;
    if (!bounds) return;
    for (const candidate of this.currentEnemies) {
      const enemy = candidate;
      if (!enemy.active) continue;
      if (enemy.x < bounds.left - this.tuning.cleanupMargin || enemy.x > bounds.right + this.tuning.cleanupMargin || enemy.y < bounds.top - this.tuning.cleanupMargin || enemy.y > bounds.bottom + this.tuning.cleanupMargin) {
        enemy.active = false;
        if (enemy.body) enemy.body.enable = false;
      }
    }
  }
  trackEnemy(enemy) {
    if (!isLiveEnemy(enemy)) return false;
    this.currentEnemies.add(enemy);
    return true;
  }
  wasProcessed(player, enemy, now) {
    const frame = Math.floor(now);
    if (frame !== this.lastContactFrame) {
      this.lastContactFrame = frame;
      this.processedPairs = /* @__PURE__ */ new WeakMap();
    }
    let pairs = this.processedPairs.get(player);
    if (!pairs) {
      pairs = /* @__PURE__ */ new WeakSet();
      this.processedPairs.set(player, pairs);
    }
    if (pairs.has(enemy)) return true;
    pairs.add(enemy);
    return false;
  }
};
function validActor(actor) {
  return Boolean(actor && actor.active !== false && Number.isFinite(actor.x) && actor.body && actor.body.enable !== false && actor.body.velocity && Number.isFinite(actor.body.velocity.x) && Number.isFinite(actor.body.velocity.y) && Number.isFinite(actor.body.top) && Number.isFinite(actor.body.bottom));
}
function sourceX(source) {
  if (source && typeof source === "object" && Number.isFinite(source.x)) {
    return source.x;
  }
  return 0;
}
function resolveTuning(input) {
  const tuning = { ...DEFAULT_COMBAT_TUNING, ...input };
  for (const value of Object.values(tuning)) {
    if (!Number.isFinite(value) || value < 0) throw new RangeError("Combat tuning must be finite and non-negative");
  }
  return tuning;
}

// conductor/skill_seeds/phaser__platformer__medium/units/combat_system/systems/combat/EnemyFactory.ts
var EnemyFactory = class {
  constructor(scene, tuning = DEFAULT_COMBAT_TUNING) {
    this.scene = scene;
    this.tuning = tuning;
  }
  create(options) {
    validateSpawn(options);
    const enemy = this.scene.physics.add.sprite(options.x, options.y, options.texture);
    if (!enemy || !enemy.body) throw new Error("Enemy sprite must have an Arcade Physics body");
    enemy.setScale?.(0.8);
    enemy.setDepth?.(8);
    enemy.body.setSize?.(48, 36);
    enemy.body.setVelocityX?.(options.behavior === "flyer" ? 0 : -this.tuning.walkerSpeed);
    enemy.setData?.("combatType", options.behavior ?? "walker");
    enemy.setData?.("minX", options.minX ?? options.x - 128);
    enemy.setData?.("maxX", options.maxX ?? options.x + 128);
    enemy.setData?.("minY", options.minY ?? options.y - 36);
    enemy.setData?.("maxY", options.maxY ?? options.y + 36);
    enemy.setData?.("direction", -1);
    enemy.setData?.("defeated", false);
    return enemy;
  }
};
function validateSpawn(options) {
  if (!options || !Number.isFinite(options.x) || !Number.isFinite(options.y)) {
    throw new TypeError("Enemy coordinates must be finite numbers");
  }
  if (typeof options.texture !== "string" || !options.texture.trim()) {
    throw new TypeError("Enemy texture key is required");
  }
  for (const key of ["minX", "maxX", "minY", "maxY"]) {
    const value = options[key];
    if (value !== void 0 && !Number.isFinite(value)) throw new TypeError(`${key} must be finite`);
  }
  if (options.minX !== void 0 && options.maxX !== void 0 && options.minX > options.maxX) {
    throw new RangeError("minX cannot exceed maxX");
  }
  if (options.minY !== void 0 && options.maxY !== void 0 && options.minY > options.maxY) {
    throw new RangeError("minY cannot exceed maxY");
  }
}

// conductor/skill_seeds/phaser__platformer__medium/units/level_system/systems/levels/levelData.ts
var surface = {
  id: "surface",
  name: "Grassy Surface",
  widthTiles: 72,
  heightTiles: 12,
  groundRow: 9,
  ground: [
    { from: 0, to: 14 },
    { from: 17, to: 31 },
    { from: 34, to: 49 },
    { from: 52, to: 72 }
  ],
  platforms: [
    { col: 5, row: 6, length: 3 },
    { col: 21, row: 6, length: 3 },
    { col: 38, row: 6, length: 3 },
    { col: 56, row: 6, length: 3 },
    { col: 43, row: 4, length: 2, path: [{ col: 42, row: 4 }, { col: 46, row: 4 }], speed: 72 }
  ],
  spikes: [
    { col: 8, row: 8 },
    { col: 25, row: 8 },
    { col: 41, row: 8 },
    { col: 59, row: 8 }
  ],
  playerStart: { col: 2, row: 8 },
  checkpoint: { col: 36, row: 8 },
  goal: { col: 69, row: 8 }
};
var cave = {
  id: "cave",
  name: "Underground Cave",
  widthTiles: 80,
  heightTiles: 14,
  groundRow: 11,
  ground: [
    { from: 0, to: 16 },
    { from: 19, to: 34 },
    { from: 37, to: 52 },
    { from: 55, to: 69 },
    { from: 72, to: 80 }
  ],
  platforms: [
    { col: 5, row: 8, length: 3 },
    { col: 23, row: 7, length: 3 },
    { col: 41, row: 8, length: 3 },
    { col: 59, row: 7, length: 3 },
    { col: 30, row: 5, length: 2, path: [{ col: 29, row: 5 }, { col: 33, row: 5 }], speed: 82 },
    { col: 63, row: 5, length: 2, path: [{ col: 61, row: 5 }, { col: 65, row: 5 }], speed: 92 }
  ],
  spikes: [
    { col: 7, row: 10 },
    { col: 26, row: 10 },
    { col: 44, row: 10 },
    { col: 62, row: 10 },
    { col: 76, row: 10 }
  ],
  playerStart: { col: 2, row: 10 },
  checkpoint: { col: 40, row: 10 },
  goal: { col: 77, row: 10 }
};
var fortress = {
  id: "fortress",
  name: "Lava Fortress",
  widthTiles: 88,
  heightTiles: 15,
  groundRow: 12,
  ground: [
    { from: 0, to: 15 },
    { from: 18, to: 32 },
    { from: 35, to: 50 },
    { from: 53, to: 68 },
    { from: 71, to: 88 }
  ],
  platforms: [
    { col: 4, row: 9, length: 3 },
    { col: 21, row: 8, length: 3 },
    { col: 39, row: 9, length: 3 },
    { col: 57, row: 8, length: 3 },
    { col: 75, row: 9, length: 3 },
    { col: 26, row: 5, length: 2, path: [{ col: 25, row: 5 }, { col: 29, row: 5 }], speed: 105 },
    { col: 61, row: 5, length: 2, path: [{ col: 59, row: 5 }, { col: 64, row: 5 }], speed: 112 }
  ],
  spikes: [
    { col: 6, row: 11 },
    { col: 23, row: 11 },
    { col: 41, row: 11 },
    { col: 59, row: 11 },
    { col: 77, row: 11 }
  ],
  playerStart: { col: 2, row: 11 },
  checkpoint: { col: 45, row: 11 },
  goal: { col: 85, row: 11 }
};
var LEVELS = Object.freeze({
  surface,
  cave,
  fortress
});
function getLevelDefinition(id) {
  const level = LEVELS[id];
  if (!level) throw new Error(`Unknown level id: ${String(id)}`);
  return level;
}
function validateLevel(level) {
  if (!level || typeof level !== "object") throw new Error("Level definition is required.");
  if (!["surface", "cave", "fortress"].includes(level.id)) throw new Error("Level id is invalid.");
  if (!Number.isInteger(level.widthTiles) || level.widthTiles < 8) throw new Error(`${level.id}: widthTiles must be at least 8.`);
  if (!Number.isInteger(level.heightTiles) || level.heightTiles < 4) throw new Error(`${level.id}: heightTiles must be at least 4.`);
  if (!Number.isInteger(level.groundRow) || level.groundRow < 1 || level.groundRow >= level.heightTiles) {
    throw new Error(`${level.id}: groundRow is outside the level.`);
  }
  const spans = [...level.ground].sort((a, b) => a.from - b.from);
  if (spans.length === 0) throw new Error(`${level.id}: ground layout is empty.`);
  for (let i = 0; i < spans.length; i += 1) {
    const span = spans[i];
    if (!Number.isInteger(span.from) || !Number.isInteger(span.to) || span.from < 0 || span.to > level.widthTiles || span.from >= span.to) {
      throw new Error(`${level.id}: invalid ground span.`);
    }
    if (i > 0) {
      if (span.from < spans[i - 1].to) throw new Error(`${level.id}: ground spans overlap.`);
      if (span.from - spans[i - 1].to > 3) throw new Error(`${level.id}: ground gap exceeds three tiles.`);
    }
  }
  const isGroundedColumn = (col) => spans.some((span) => col >= span.from && col < span.to);
  const validatePoint = (point, label) => {
    if (!point || !Number.isInteger(point.col) || !Number.isInteger(point.row) || point.col < 0 || point.col >= level.widthTiles || point.row < 0 || point.row >= level.heightTiles) {
      throw new Error(`${level.id}: ${label} has invalid tile coordinates.`);
    }
  };
  validatePoint(level.playerStart, "playerStart");
  validatePoint(level.checkpoint, "checkpoint");
  validatePoint(level.goal, "goal");
  if (![level.playerStart, level.checkpoint, level.goal].every((point) => isGroundedColumn(point.col) && point.row === level.groundRow - 1)) {
    throw new Error(`${level.id}: start, checkpoint, and goal must sit on ground.`);
  }
  for (const spike of level.spikes) {
    validatePoint(spike, "spike");
    if (!isGroundedColumn(spike.col) || spike.row !== level.groundRow - 1) throw new Error(`${level.id}: spike must sit on a ground tile.`);
  }
  for (const platform of level.platforms) {
    if (!Number.isInteger(platform.col) || !Number.isInteger(platform.row) || !Number.isInteger(platform.length) || platform.length < 1 || platform.col < 0 || platform.col + platform.length > level.widthTiles || platform.row < 0 || platform.row >= level.groundRow) {
      throw new Error(`${level.id}: platform has invalid tile coordinates.`);
    }
    if (platform.path) {
      if (platform.path.length < 2) throw new Error(`${level.id}: moving platform path needs at least two points.`);
      if (!Number.isFinite(platform.speed) || (platform.speed ?? 0) <= 0) throw new Error(`${level.id}: moving platform speed must be positive.`);
      for (const point of platform.path) {
        validatePoint(point, "platform path point");
        if (point.row >= level.groundRow) throw new Error(`${level.id}: platform path must remain above the ground.`);
      }
    }
  }
}
for (const level of Object.values(LEVELS)) validateLevel(level);

// conductor/skill_seeds/phaser__platformer__medium/units/level_system/systems/levels/PlatformHazards.ts
var PlatformHazards = class {
  constructor(tileSize = 64) {
    __publicField(this, "tileSize");
    if (!Number.isFinite(tileSize) || tileSize <= 0) throw new Error("tileSize must be a positive number.");
    this.tileSize = tileSize;
  }
  updateMovingPlatforms(platforms, deltaMs) {
    if (!Number.isFinite(deltaMs) || deltaMs < 0) return;
    const elapsedSeconds = Math.min(deltaMs, 100) / 1e3;
    for (const runtime of platforms) {
      const path = runtime.definition.path;
      if (!path || path.length < 2) continue;
      const from = path[runtime.segment];
      const nextIndex = runtime.segment + runtime.direction;
      const to = path[nextIndex];
      if (!from || !to) {
        runtime.direction = runtime.direction === 1 ? -1 : 1;
        runtime.segment = Math.max(0, Math.min(path.length - 1, runtime.segment));
        continue;
      }
      const startX = (from.col + runtime.definition.length / 2) * this.tileSize;
      const endX = (to.col + runtime.definition.length / 2) * this.tileSize;
      const startY = (from.row + 0.5) * this.tileSize;
      const endY = (to.row + 0.5) * this.tileSize;
      const distance = Math.hypot(endX - startX, endY - startY);
      const speed = runtime.definition.speed ?? 0;
      if (!Number.isFinite(speed) || speed <= 0 || distance <= 0) continue;
      runtime.segmentProgress += speed * elapsedSeconds / distance;
      while (runtime.segmentProgress >= 1) {
        runtime.segmentProgress -= 1;
        runtime.segment += runtime.direction;
        if (runtime.segment >= path.length - 1) {
          runtime.segment = path.length - 1;
          runtime.direction = -1;
        } else if (runtime.segment <= 0) {
          runtime.segment = 0;
          runtime.direction = 1;
        }
      }
      const segmentStart = path[runtime.segment];
      const segmentEnd = path[runtime.segment + runtime.direction];
      if (!segmentStart || !segmentEnd) continue;
      const t = Math.max(0, Math.min(1, runtime.segmentProgress));
      const x = (segmentStart.col + runtime.definition.length / 2) * this.tileSize + (segmentEnd.col - segmentStart.col) * this.tileSize * t;
      const y = (segmentStart.row + 0.5) * this.tileSize + (segmentEnd.row - segmentStart.row) * this.tileSize * t;
      runtime.sprite.setPosition(x, y);
    }
  }
  clampActor(actor, worldWidth) {
    if (!Number.isFinite(worldWidth) || worldWidth <= 0) return false;
    const body = actor.body;
    const halfWidth = body ? body.width / 2 : 0;
    const minX = halfWidth;
    const maxX = Math.max(minX, worldWidth - halfWidth);
    const clampedX = Math.max(minX, Math.min(maxX, actor.x));
    if (clampedX === actor.x) return false;
    actor.setPosition?.(clampedX, actor.y);
    if (body) body.x = clampedX - halfWidth;
    if (body?.prev) body.prev.x = body.x;
    return true;
  }
  isOutOfBounds(actor, worldHeight, margin = this.tileSize) {
    if (!Number.isFinite(worldHeight) || worldHeight <= 0) return false;
    const top = actor.body?.y ?? actor.y;
    return top > worldHeight + Math.max(0, margin);
  }
  static pathPointToPixels(point, tileSize = 64) {
    return { x: (point.col + 0.5) * tileSize, y: (point.row + 0.5) * tileSize };
  }
};

// conductor/skill_seeds/phaser__platformer__medium/units/level_system/systems/levels/LevelFactory.ts
var TILE_SIZE = 64;
var requiredTextures = ["ground_top", "ground_fill", "platform_left", "platform_mid", "platform_right", "spikes", "flag_a"];
function center(point) {
  return { x: (point.col + 0.5) * TILE_SIZE, y: (point.row + 0.5) * TILE_SIZE };
}
function requireTextures(scene) {
  if (!scene.textures?.exists) return;
  const missing = requiredTextures.filter((key) => !scene.textures?.exists?.(key));
  if (missing.length) throw new Error(`Missing level textures: ${missing.join(", ")}`);
}
function setDepth(sprite, depth) {
  sprite.setDepth?.(depth);
  sprite.setOrigin?.(0.5, 0.5);
}
function buildPlatformTiles(group, platform) {
  const tiles = [];
  for (let index = 0; index < platform.length; index += 1) {
    const texture = platform.length === 1 ? "platform_mid" : index === 0 ? "platform_left" : index === platform.length - 1 ? "platform_right" : "platform_mid";
    const point = { col: platform.col + index, row: platform.row };
    const position = center(point);
    const tile = group.create(position.x, position.y, texture);
    setDepth(tile, 10);
    tile.body?.setSize?.(TILE_SIZE, TILE_SIZE * 0.45);
    tile.body?.setOffset?.(0, 0);
    tiles.push(tile);
  }
  return tiles;
}
function createTrigger(scene, point, width, height) {
  const position = center(point);
  const zone = scene.add.zone(position.x, position.y - height / 2, width, height);
  zone.setOrigin?.(0.5, 0);
  scene.physics.add.existing?.(zone, true);
  return zone;
}
var LevelFactory = class {
  constructor(tileSize = TILE_SIZE) {
    __publicField(this, "hazards");
    this.hazards = new PlatformHazards(tileSize);
  }
  build(scene, definition) {
    try {
      validateLevel(definition);
      requireTextures(scene);
      const solids = scene.physics.add.staticGroup();
      const platforms = scene.physics.add.staticGroup();
      const spikes = scene.physics.add.staticGroup();
      const movingPlatforms = [];
      for (const span of definition.ground) {
        for (let col = span.from; col < span.to; col += 1) {
          const top = solids.create((col + 0.5) * TILE_SIZE, (definition.groundRow + 0.5) * TILE_SIZE, "ground_top");
          setDepth(top, 5);
          for (let row = definition.groundRow + 1; row < definition.heightTiles; row += 1) {
            const fill = solids.create((col + 0.5) * TILE_SIZE, (row + 0.5) * TILE_SIZE, "ground_fill");
            setDepth(fill, 5);
          }
        }
      }
      for (const platform of definition.platforms) {
        const targetGroup = platform.path && scene.physics.add.group ? scene.physics.add.group({ allowGravity: false, immovable: true }) : platforms;
        const tiles = buildPlatformTiles(targetGroup, platform);
        if (platform.path) {
          const pathStart = center(platform.path[0]);
          const sprite = tiles[0];
          sprite.setImmovable?.(true);
          movingPlatforms.push({
            sprite: {
              x: pathStart.x + (platform.length - 1) * TILE_SIZE / 2,
              y: pathStart.y,
              setPosition: (x, y) => {
                const dx = x - sprite.x;
                const dy = y - sprite.y;
                sprite.setPosition?.(x, y);
                for (const tile of tiles.slice(1)) tile.setPosition?.(tile.x + dx, tile.y + dy);
              }
            },
            definition: platform,
            segment: 0,
            segmentProgress: 0,
            direction: 1
          });
          const initialX = pathStart.x + (platform.length - 1) * TILE_SIZE / 2;
          const initialY = pathStart.y;
          const offsetX = initialX - center({ col: platform.col, row: platform.row }).x;
          const offsetY = initialY - center({ col: platform.col, row: platform.row }).y;
          tiles.forEach((tile, index) => tile.setPosition?.(
            initialX + (index - (platform.length - 1) / 2) * TILE_SIZE,
            initialY + offsetY
          ));
          if (offsetX !== 0) {
            const adjusted = initialX;
            movingPlatforms[movingPlatforms.length - 1].sprite.x = adjusted;
          }
        }
      }
      for (const point of definition.spikes) {
        const position = center(point);
        const spike = spikes.create(position.x, position.y, "spikes");
        setDepth(spike, 12);
        spike.body?.setSize?.(TILE_SIZE * 0.8, TILE_SIZE * 0.4);
        spike.body?.setOffset?.(TILE_SIZE * 0.1, TILE_SIZE * 0.6);
      }
      const checkpointTrigger = createTrigger(scene, definition.checkpoint, TILE_SIZE * 0.7, TILE_SIZE * 2);
      const goalTrigger = createTrigger(scene, definition.goal, TILE_SIZE, (definition.goal.row + 1) * TILE_SIZE);
      return {
        definition,
        worldWidth: definition.widthTiles * TILE_SIZE,
        worldHeight: definition.heightTiles * TILE_SIZE,
        spawn: center(definition.playerStart),
        solids,
        platforms,
        spikes,
        checkpointTrigger,
        goalTrigger,
        movingPlatforms,
        errorState: null
      };
    } catch (cause) {
      const message = cause instanceof Error ? cause.message : "Level could not be built.";
      return {
        definition,
        worldWidth: Math.max(0, (definition?.widthTiles ?? 0) * TILE_SIZE),
        worldHeight: Math.max(0, (definition?.heightTiles ?? 0) * TILE_SIZE),
        spawn: { x: 0, y: 0 },
        solids: { create: () => {
          throw new Error(message);
        } },
        platforms: { create: () => {
          throw new Error(message);
        } },
        spikes: { create: () => {
          throw new Error(message);
        } },
        checkpointTrigger: null,
        goalTrigger: null,
        movingPlatforms: [],
        errorState: { message, cause }
      };
    }
  }
  update(level, deltaMs) {
    if (level.errorState) return;
    this.hazards.updateMovingPlatforms(level.movingPlatforms, deltaMs);
  }
  clampActor(actor, level) {
    return this.hazards.clampActor(actor, level.worldWidth);
  }
  isOutOfBounds(actor, level) {
    return this.hazards.isOutOfBounds(actor, level.worldHeight);
  }
};

// conductor/skill_seeds/phaser__platformer__medium/units/level_system/systems/levels/LevelManager.ts
var LevelManager = class {
  constructor(factory = new LevelFactory()) {
    __publicField(this, "factory");
    __publicField(this, "current", null);
    __publicField(this, "checkpoint", null);
    __publicField(this, "checkpointActivated", false);
    __publicField(this, "goalTriggered", false);
    __publicField(this, "state", null);
    this.factory = factory;
  }
  load(scene, levelId) {
    this.checkpoint = null;
    this.checkpointActivated = false;
    this.goalTriggered = false;
    let definition;
    try {
      definition = getLevelDefinition(levelId);
      this.current = this.factory.build(scene, definition);
    } catch (error) {
      const message = error instanceof Error ? error.message : "Unable to load level.";
      this.state = { status: "error", levelId, message };
      throw error;
    }
    if (this.current.errorState) {
      this.state = { status: "error", levelId, message: this.current.errorState.message };
    } else {
      this.state = { status: "ready", levelId };
    }
    return this.current;
  }
  getState() {
    return this.state ? { ...this.state } : null;
  }
  getCurrentLevel() {
    return this.current;
  }
  getNextLevelId() {
    if (!this.current) return null;
    const order = ["surface", "cave", "fortress"];
    const index = order.indexOf(this.current.definition.id);
    return index >= 0 && index < order.length - 1 ? order[index + 1] : null;
  }
  update(deltaMs, actor) {
    if (!this.current || this.current.errorState) return;
    this.factory.update(this.current, deltaMs);
    if (!actor) return;
    this.factory.clampActor(actor, this.current);
    if (this.factory.isOutOfBounds(actor, this.current)) this.respawn(actor);
  }
  activateCheckpoint(actor) {
    if (!this.current || this.current.errorState || this.checkpointActivated) return false;
    const point = this.current.definition.checkpoint;
    const centerX = (point.col + 0.5) * 64;
    const centerY = (point.row + 0.5) * 64;
    if (actor && Math.hypot(actor.x - centerX, actor.y - centerY) > 64 * 1.1) return false;
    this.checkpoint = { x: centerX, y: centerY };
    this.checkpointActivated = true;
    return true;
  }
  respawn(actor) {
    if (!this.current || this.current.errorState) return null;
    const spawn = this.checkpoint ?? this.current.spawn;
    actor.setPosition?.(spawn.x, spawn.y);
    if (actor.body) {
      actor.body.x = spawn.x - actor.body.width / 2;
      actor.body.y = spawn.y - actor.body.height / 2;
      if (actor.body.velocity) {
        actor.body.velocity.x = 0;
        actor.body.velocity.y = 0;
      }
    }
    return { ...spawn };
  }
  triggerGoal() {
    if (!this.current || this.current.errorState || this.goalTriggered) return null;
    this.goalTriggered = true;
    return {
      levelId: this.current.definition.id,
      nextLevelId: this.getNextLevelId()
    };
  }
  resetTriggers() {
    this.checkpointActivated = false;
    this.goalTriggered = false;
  }
};

// conductor/skill_seeds/phaser__platformer__medium/units/player_controller/systems/player/PlayerController.ts
import Phaser from "phaser";

// conductor/skill_seeds/phaser__platformer__medium/units/player_controller/systems/player/PlayerState.ts
var PlayerState = class {
  constructor() {
    __publicField(this, "grounded", false);
    __publicField(this, "jumpsUsed", 0);
    __publicField(this, "lastGroundedAt", Number.NEGATIVE_INFINITY);
    __publicField(this, "jumpQueuedAt", Number.NEGATIVE_INFINITY);
    __publicField(this, "previousJumpDown", false);
  }
  updateGrounded(isGrounded, timeMs) {
    if (!Number.isFinite(timeMs)) return;
    if (isGrounded) {
      this.grounded = true;
      this.lastGroundedAt = timeMs;
      this.jumpsUsed = 0;
      return;
    }
    this.grounded = false;
  }
  queueJump(timeMs) {
    if (Number.isFinite(timeMs)) this.jumpQueuedAt = timeMs;
  }
  hasBufferedJump(timeMs, bufferMs) {
    if (!Number.isFinite(timeMs) || !Number.isFinite(bufferMs) || bufferMs < 0) {
      return false;
    }
    return timeMs >= this.jumpQueuedAt && timeMs - this.jumpQueuedAt <= bufferMs;
  }
  canJump(timeMs, coyoteTimeMs) {
    if (!Number.isFinite(timeMs) || !Number.isFinite(coyoteTimeMs)) return false;
    if (this.grounded && this.jumpsUsed === 0) return true;
    const withinCoyote = this.jumpsUsed === 0 && timeMs >= this.lastGroundedAt && timeMs - this.lastGroundedAt <= Math.max(0, coyoteTimeMs);
    return withinCoyote || !this.grounded && this.jumpsUsed === 1;
  }
  consumeJump() {
    if (this.jumpsUsed >= 2) return 0;
    this.jumpsUsed += 1;
    this.jumpQueuedAt = Number.NEGATIVE_INFINITY;
    return this.jumpsUsed;
  }
  consumeJumpEdge(jumpDown, explicitPressed) {
    const pressed = explicitPressed || jumpDown && !this.previousJumpDown;
    this.previousJumpDown = jumpDown;
    return pressed;
  }
  clearJumpBuffer() {
    this.jumpQueuedAt = Number.NEGATIVE_INFINITY;
  }
  reset() {
    this.grounded = false;
    this.jumpsUsed = 0;
    this.lastGroundedAt = Number.NEGATIVE_INFINITY;
    this.jumpQueuedAt = Number.NEGATIVE_INFINITY;
    this.previousJumpDown = false;
  }
};

// conductor/skill_seeds/phaser__platformer__medium/units/player_controller/systems/player/playerConfig.ts
var DEFAULT_PLAYER_CONFIG = Object.freeze({
  runSpeed: 280,
  acceleration: 2200,
  drag: 2600,
  jumpVelocity: -700,
  doubleJumpVelocity: -640,
  jumpCutMultiplier: 0.45,
  gravity: 1500,
  coyoteTimeMs: 90,
  jumpBufferMs: 120,
  bodyWidth: 64,
  bodyHeight: 96,
  bodyOffsetX: 32,
  bodyOffsetY: 30,
  scale: 0.55,
  textureKeys: Object.freeze({
    idle: "player_idle",
    walkA: "player_walk_a",
    walkB: "player_walk_b",
    jump: "player_jump"
  })
});
function finitePositive(value, fallback, minimum = 0.01) {
  return typeof value === "number" && Number.isFinite(value) && value >= minimum ? value : fallback;
}
function finiteNonNegative(value, fallback) {
  return typeof value === "number" && Number.isFinite(value) && value >= 0 ? value : fallback;
}
function textureKey(value, fallback) {
  return typeof value === "string" && value.trim().length > 0 ? value.trim() : fallback;
}
function createPlayerConfig(overrides = {}) {
  const base = DEFAULT_PLAYER_CONFIG;
  const rawBounds = overrides.bounds;
  let bounds;
  if (rawBounds && Number.isFinite(rawBounds.left) && Number.isFinite(rawBounds.right) && rawBounds.right > rawBounds.left) {
    bounds = { left: rawBounds.left, right: rawBounds.right };
  }
  const rawTextures = overrides.textureKeys ?? base.textureKeys;
  return {
    runSpeed: finitePositive(overrides.runSpeed, base.runSpeed),
    acceleration: finitePositive(overrides.acceleration, base.acceleration),
    drag: finitePositive(overrides.drag, base.drag),
    jumpVelocity: finitePositive(
      Math.abs(overrides.jumpVelocity ?? base.jumpVelocity),
      Math.abs(base.jumpVelocity)
    ) * -1,
    doubleJumpVelocity: finitePositive(
      Math.abs(overrides.doubleJumpVelocity ?? base.doubleJumpVelocity),
      Math.abs(base.doubleJumpVelocity)
    ) * -1,
    jumpCutMultiplier: typeof overrides.jumpCutMultiplier === "number" && Number.isFinite(overrides.jumpCutMultiplier) ? Math.min(1, Math.max(0, overrides.jumpCutMultiplier)) : base.jumpCutMultiplier,
    gravity: finitePositive(overrides.gravity, base.gravity),
    coyoteTimeMs: finiteNonNegative(overrides.coyoteTimeMs, base.coyoteTimeMs),
    jumpBufferMs: finiteNonNegative(overrides.jumpBufferMs, base.jumpBufferMs),
    bodyWidth: finitePositive(overrides.bodyWidth, base.bodyWidth),
    bodyHeight: finitePositive(overrides.bodyHeight, base.bodyHeight),
    bodyOffsetX: finiteNonNegative(overrides.bodyOffsetX, base.bodyOffsetX),
    bodyOffsetY: finiteNonNegative(overrides.bodyOffsetY, base.bodyOffsetY),
    scale: finitePositive(overrides.scale, base.scale),
    bounds,
    textureKeys: {
      idle: textureKey(rawTextures.idle, base.textureKeys.idle),
      walkA: textureKey(rawTextures.walkA, base.textureKeys.walkA),
      walkB: textureKey(rawTextures.walkB, base.textureKeys.walkB),
      jump: textureKey(rawTextures.jump, base.textureKeys.jump)
    }
  };
}

// conductor/skill_seeds/phaser__platformer__medium/units/player_controller/systems/player/playerAnimations.ts
var WALK_ANIMATION = "player_controller_walk";
function textureExists(scene, key) {
  try {
    return Boolean(scene.textures?.exists(key));
  } catch {
    return false;
  }
}
function ensurePlayerAnimations(scene, keys) {
  if (!scene.anims || !textureExists(scene, keys.walkA) || !textureExists(scene, keys.walkB)) {
    return;
  }
  try {
    if (!scene.anims.exists(WALK_ANIMATION)) {
      scene.anims.create({
        key: WALK_ANIMATION,
        frames: [{ key: keys.walkA }, { key: keys.walkB }],
        frameRate: 8,
        repeat: -1
      });
    }
  } catch {
  }
}
function updatePlayerAnimation(scene, sprite, keys, grounded, moving) {
  const texture = grounded ? keys.idle : keys.jump;
  const desiredTexture = moving && grounded ? null : texture;
  try {
    if (moving && grounded && scene.anims?.exists(WALK_ANIMATION)) {
      sprite.anims.play(WALK_ANIMATION, true);
      return;
    }
    sprite.anims.stop();
    if (desiredTexture && textureExists(scene, desiredTexture)) {
      sprite.setTexture(desiredTexture);
    } else if (textureExists(scene, keys.idle)) {
      sprite.setTexture(keys.idle);
    }
  } catch {
  }
}

// conductor/skill_seeds/phaser__platformer__medium/units/player_controller/systems/player/PlayerController.ts
var PlayerController = class {
  constructor(scene, x, y, options = {}) {
    this.scene = scene;
    __publicField(this, "sprite");
    __publicField(this, "state", new PlayerState());
    __publicField(this, "config");
    __publicField(this, "cursors", null);
    __publicField(this, "keyMap", {});
    __publicField(this, "touch", { left: false, right: false, jump: false, jumpEdge: false });
    __publicField(this, "jumpHeld", false);
    __publicField(this, "disposed", false);
    __publicField(this, "handlePointer", () => {
      const pointers = this.scene.input?.manager?.pointers ?? [];
      let left = false;
      let right = false;
      let jump = false;
      const width = Number(this.scene.scale?.width);
      for (const pointer of pointers) {
        if (!pointer?.isDown || !Number.isFinite(pointer.x)) continue;
        if (Number.isFinite(width) && width > 0) {
          const normalizedX = pointer.x / width;
          if (normalizedX < 1 / 3) left = true;
          else if (normalizedX > 2 / 3) right = true;
          else jump = true;
        } else {
          jump = true;
        }
      }
      if (jump && !this.touch.jump) this.touch.jumpEdge = true;
      this.touch.left = left;
      this.touch.right = right;
      this.touch.jump = jump;
    });
    this.config = createPlayerConfig(options);
    const initialTexture = this.textureExists(options.texture ?? this.config.textureKeys.idle) ? options.texture ?? this.config.textureKeys.idle : this.textureExists(this.config.textureKeys.jump) ? this.config.textureKeys.jump : "__MISSING";
    this.sprite = scene.physics.add.sprite(x, y, initialTexture);
    this.sprite.setScale(this.config.scale);
    this.sprite.setCollideWorldBounds(true);
    const body = this.body;
    body.setSize(this.config.bodyWidth, this.config.bodyHeight);
    body.setOffset(this.config.bodyOffsetX, this.config.bodyOffsetY);
    body.setMaxVelocity(this.config.runSpeed, Math.max(1200, Math.abs(this.config.jumpVelocity) * 2));
    body.setDragX(this.config.drag);
    body.setGravityY(this.config.gravity);
    this.bindKeyboard(scene.input?.keyboard ?? null);
    this.bindTouch();
    ensurePlayerAnimations(scene, this.config.textureKeys);
  }
  get body() {
    return this.sprite.body;
  }
  update(timeMs, deltaMs = 16.67) {
    if (this.disposed || !Number.isFinite(timeMs)) return;
    const body = this.body;
    const input = this.readInput();
    const groundedNow = Boolean(body.blocked.down || body.touching.down);
    this.state.updateGrounded(groundedNow, timeMs);
    const safeDelta = Number.isFinite(deltaMs) ? Math.min(50, Math.max(0, deltaMs)) : 0;
    if (safeDelta > 0) {
      const acceleration = input.left === input.right ? 0 : input.left ? -this.config.acceleration : this.config.acceleration;
      body.setAccelerationX(acceleration);
    } else {
      body.setAccelerationX(0);
    }
    if (input.left !== input.right) this.sprite.setFlipX(input.left);
    if (input.jumpPressed) this.state.queueJump(timeMs);
    const hasBufferedJump = this.state.hasBufferedJump(timeMs, this.config.jumpBufferMs);
    if (hasBufferedJump && this.state.canJump(timeMs, this.config.coyoteTimeMs)) {
      const jumpNumber = this.state.consumeJump();
      if (jumpNumber > 0) {
        body.setVelocityY(
          jumpNumber === 1 ? this.config.jumpVelocity : this.config.doubleJumpVelocity
        );
        this.jumpHeld = input.jumpDown;
      }
    }
    if (this.jumpHeld && !input.jumpDown && body.velocity.y < 0) {
      body.setVelocityY(body.velocity.y * this.config.jumpCutMultiplier);
      this.jumpHeld = false;
    }
    this.keepWithinBounds();
    this.sanitizePhysics();
    const grounded = Boolean(body.blocked.down || body.touching.down);
    updatePlayerAnimation(
      this.scene,
      this.sprite,
      this.config.textureKeys,
      grounded,
      grounded && Math.abs(body.velocity.x) > 20
    );
  }
  destroy() {
    if (this.disposed) return;
    this.disposed = true;
    this.scene.input?.off("pointerdown", this.handlePointer, this);
    this.scene.input?.off("pointerup", this.handlePointer, this);
    this.scene.input?.off("pointermove", this.handlePointer, this);
    this.sprite.destroy();
  }
  bindKeyboard(keyboard) {
    if (!keyboard) return;
    try {
      this.cursors = keyboard.createCursorKeys?.() ?? null;
      this.keyMap = keyboard.addKeys?.("A,D,W,SPACE") ?? {};
    } catch {
      this.cursors = null;
      this.keyMap = {};
    }
  }
  bindTouch() {
    const input = this.scene.input;
    if (!input?.on) return;
    try {
      input.addPointer?.(1);
      input.on("pointerdown", this.handlePointer, this);
      input.on("pointerup", this.handlePointer, this);
      input.on("pointermove", this.handlePointer, this);
    } catch {
    }
  }
  readInput() {
    const cursor = this.cursors ?? {};
    const keys = this.keyMap ?? {};
    const up = cursor.up;
    const jumpDown = Boolean(up?.isDown || keys.W?.isDown || keys.SPACE?.isDown || this.touch.jump);
    const explicitPressed = Boolean(
      up && Phaser.Input?.Keyboard?.JustDown && Phaser.Input.Keyboard.JustDown(up) || keys.W && Phaser.Input?.Keyboard?.JustDown && Phaser.Input.Keyboard.JustDown(keys.W) || keys.SPACE && Phaser.Input?.Keyboard?.JustDown && Phaser.Input.Keyboard.JustDown(keys.SPACE) || this.touch.jumpEdge
    );
    this.touch.jumpEdge = false;
    const jumpPressed = this.state.consumeJumpEdge(jumpDown, explicitPressed);
    return {
      left: Boolean(cursor.left?.isDown || keys.A?.isDown || this.touch.left),
      right: Boolean(cursor.right?.isDown || keys.D?.isDown || this.touch.right),
      jumpDown,
      jumpPressed
    };
  }
  keepWithinBounds() {
    const body = this.body;
    const explicit = this.config.bounds;
    const world = this.scene.physics?.world?.bounds;
    const left = explicit?.left ?? (world && Number.isFinite(world.left) ? world.left : void 0);
    const right = explicit?.right ?? (world && Number.isFinite(world.right) ? world.right : void 0);
    if (left !== void 0 && Number.isFinite(left) && this.sprite.x < left) {
      this.sprite.x = left;
      body.setVelocityX(Math.max(0, body.velocity.x));
      body.setAccelerationX(Math.max(0, body.acceleration.x));
    }
    if (right !== void 0 && Number.isFinite(right) && this.sprite.x > right) {
      this.sprite.x = right;
      body.setVelocityX(Math.min(0, body.velocity.x));
      body.setAccelerationX(Math.min(0, body.acceleration.x));
    }
  }
  sanitizePhysics() {
    const body = this.body;
    const maxSpeed = this.config.runSpeed;
    if (!Number.isFinite(body.velocity.x)) body.setVelocityX(0);
    if (!Number.isFinite(body.velocity.y)) body.setVelocityY(0);
    if (!Number.isFinite(body.acceleration.x)) body.setAccelerationX(0);
    if (!Number.isFinite(body.acceleration.y)) body.setAccelerationY(0);
    body.setVelocityX(Phaser.Math.Clamp(body.velocity.x, -maxSpeed, maxSpeed));
  }
  textureExists(key) {
    try {
      return Boolean(this.scene.textures?.exists(key));
    } catch {
      return false;
    }
  }
};

// conductor/skill_seeds/phaser__platformer__medium/units/screen_flow/systems/flow/EndScreens.ts
import Phaser2 from "phaser";

// conductor/skill_seeds/phaser__platformer__medium/units/screen_flow/systems/flow/ScreenFlow.ts
var SCENE_KEYS = Object.freeze({
  PRELOADER: "preloader",
  MENU: "main_menu",
  GAME: "game",
  GAME_OVER: "game_over",
  VICTORY: "victory"
});
var REGISTERED_SCENES = new Set(Object.values(SCENE_KEYS));
var ScreenFlow = class {
  constructor(scene, options = {}) {
    __publicField(this, "scene");
    __publicField(this, "fallbackKey");
    __publicField(this, "transitionDelayMs");
    __publicField(this, "transitioning", false);
    __publicField(this, "transitionTimer");
    this.scene = scene;
    this.fallbackKey = options.fallbackKey ?? SCENE_KEYS.MENU;
    this.transitionDelayMs = Math.max(0, options.transitionDelayMs ?? 0);
  }
  get isTransitioning() {
    return this.transitioning;
  }
  canTransitionTo(key) {
    if (typeof key !== "string" || !REGISTERED_SCENES.has(key)) return false;
    try {
      return this.scene.scene.manager.keys[key] !== void 0;
    } catch {
      return false;
    }
  }
  transitionTo(key, data) {
    if (this.transitioning || !this.canTransitionTo(key)) return false;
    this.transitioning = true;
    const execute = () => {
      this.transitionTimer = void 0;
      try {
        if (!this.canTransitionTo(key)) {
          this.recoverToMenu();
          return;
        }
        this.scene.scene.start(key, data);
      } catch {
        this.recoverToMenu();
      }
    };
    if (this.transitionDelayMs > 0) {
      this.transitionTimer = this.scene.time.delayedCall(this.transitionDelayMs, execute);
    } else {
      execute();
    }
    return true;
  }
  recoverToMenu() {
    this.transitionTimer?.remove(false);
    this.transitionTimer = void 0;
    this.transitioning = false;
    if (!this.canTransitionTo(this.fallbackKey)) return false;
    this.transitioning = true;
    try {
      this.scene.scene.start(this.fallbackKey);
      return true;
    } catch {
      this.transitioning = false;
      return false;
    }
  }
  reset() {
    this.transitionTimer?.remove(false);
    this.transitionTimer = void 0;
    this.transitioning = false;
  }
};

// conductor/skill_seeds/phaser__platformer__medium/units/screen_flow/systems/flow/EndScreens.ts
var GameOverScene = class extends Phaser2.Scene {
  constructor() {
    super(SCENE_KEYS.GAME_OVER);
    __publicField(this, "flow");
    __publicField(this, "acceptingInput", false);
    __publicField(this, "prompt");
  }
  preload() {
  }
  create() {
    this.acceptingInput = true;
    this.flow = new ScreenFlow(this);
    const width = this.scale.width;
    const height = this.scale.height;
    this.add.rectangle(width / 2, height / 2, width, height, 3679781).setDepth(-2);
    const result = this.registry.get("lastResult");
    const score = typeof result?.score === "number" && Number.isFinite(result.score) ? Math.max(0, Math.floor(result.score)) : 0;
    this.add.text(width / 2, height * 0.34, "GAME OVER", {
      fontFamily: "Arial, sans-serif",
      fontSize: "48px",
      color: "#ffb0a8",
      stroke: "#291917",
      strokeThickness: 5,
      align: "center"
    }).setOrigin(0.5);
    this.add.text(width / 2, height * 0.49, `CRYSTALS: ${score}`, {
      fontFamily: "Arial, sans-serif",
      fontSize: "22px",
      color: "#ffffff",
      align: "center"
    }).setOrigin(0.5);
    this.prompt = this.add.text(width / 2, height * 0.68, "SPACE: TRY AGAIN   |   M: MENU", {
      fontFamily: "Arial, sans-serif",
      fontSize: "18px",
      color: "#ffe47a",
      align: "center"
    }).setOrigin(0.5);
    this.input.keyboard?.once("keydown-SPACE", this.restart, this);
    this.input.keyboard?.once("keydown-ENTER", this.restart, this);
    this.input.keyboard?.once("keydown-M", this.returnToMenu, this);
    this.input.once("pointerdown", this.restart, this);
    this.events.once(Phaser2.Scenes.Events.SHUTDOWN, () => this.flow.reset());
  }
  update(time, _delta) {
    if (this.acceptingInput && this.prompt) this.prompt.setAlpha(0.72 + Math.sin(time / 350) * 0.28);
  }
  restart() {
    if (!this.acceptingInput) return;
    this.acceptingInput = false;
    if (!this.flow.transitionTo(SCENE_KEYS.GAME)) this.flow.recoverToMenu();
  }
  returnToMenu() {
    if (!this.acceptingInput) return;
    this.acceptingInput = false;
    if (!this.flow.transitionTo(SCENE_KEYS.MENU)) this.flow.recoverToMenu();
  }
};

// conductor/skill_seeds/phaser__platformer__medium/units/screen_flow/systems/flow/LevelCompleteScene.ts
import Phaser3 from "phaser";
var LevelCompleteScene = class extends Phaser3.Scene {
  constructor() {
    super(SCENE_KEYS.VICTORY);
    __publicField(this, "flow");
    __publicField(this, "advancing", false);
    __publicField(this, "nextStage", SCENE_KEYS.GAME);
    __publicField(this, "status");
  }
  preload() {
  }
  init(data = {}) {
    this.nextStage = data.nextStage === SCENE_KEYS.GAME ? SCENE_KEYS.GAME : SCENE_KEYS.GAME;
  }
  create() {
    this.advancing = false;
    this.flow = new ScreenFlow(this);
    const width = this.scale.width;
    const height = this.scale.height;
    this.add.rectangle(width / 2, height / 2, width, height, 1653553).setDepth(-2);
    this.add.text(width / 2, height * 0.35, "CAVERNS CLEARED", {
      fontFamily: "Arial, sans-serif",
      fontSize: "42px",
      color: "#b9f2d0",
      stroke: "#10251f",
      strokeThickness: 5,
      align: "center"
    }).setOrigin(0.5);
    this.status = this.add.text(width / 2, height * 0.62, "PRESS ENTER TO RETURN TO THE CAVERNS", {
      fontFamily: "Arial, sans-serif",
      fontSize: "18px",
      color: "#ffe47a",
      align: "center"
    }).setOrigin(0.5);
    this.input.keyboard?.once("keydown-ENTER", this.continueGame, this);
    this.input.keyboard?.once("keydown-SPACE", this.continueGame, this);
    this.input.once("pointerdown", this.continueGame, this);
    this.events.once(Phaser3.Scenes.Events.SHUTDOWN, () => this.flow.reset());
  }
  update(time, _delta) {
    if (!this.advancing && this.status) this.status.setAlpha(0.75 + Math.sin(time / 350) * 0.25);
  }
  continueGame() {
    if (this.advancing) return;
    this.advancing = true;
    if (!this.flow.transitionTo(this.nextStage)) {
      this.status?.setText("RETURNING TO MENU");
      this.flow.recoverToMenu();
    }
  }
};

// conductor/skill_seeds/phaser__platformer__medium/units/screen_flow/systems/flow/MenuScene.ts
import Phaser4 from "phaser";
var MenuScene = class extends Phaser4.Scene {
  constructor() {
    super(SCENE_KEYS.MENU);
    __publicField(this, "flow");
    __publicField(this, "selected", false);
    __publicField(this, "prompt");
    __publicField(this, "selectionCount", 0);
  }
  preload() {
  }
  create() {
    this.selected = false;
    this.selectionCount = 0;
    this.flow = new ScreenFlow(this);
    const width = this.scale.width;
    const height = this.scale.height;
    this.add.rectangle(width / 2, height / 2, width, height, 1391669).setDepth(-2);
    this.add.text(width / 2, height * 0.3, "CRYSTAL CAVERNS", {
      fontFamily: "Arial, sans-serif",
      fontSize: "48px",
      color: "#b9f2d0",
      stroke: "#10251f",
      strokeThickness: 5,
      align: "center"
    }).setOrigin(0.5);
    this.add.text(width / 2, height * 0.48, "Three stages. One way out.", {
      fontFamily: "Arial, sans-serif",
      fontSize: "22px",
      color: "#ffffff",
      align: "center"
    }).setOrigin(0.5);
    this.prompt = this.add.text(width / 2, height * 0.68, "PRESS SPACE OR TAP TO BEGIN", {
      fontFamily: "Arial, sans-serif",
      fontSize: "20px",
      color: "#ffe47a",
      align: "center"
    }).setOrigin(0.5);
    this.input.keyboard?.on("keydown-SPACE", this.startGame, this);
    this.input.keyboard?.on("keydown-ENTER", this.startGame, this);
    this.input.once("pointerdown", this.startGame, this);
    this.events.once(Phaser4.Scenes.Events.SHUTDOWN, this.onShutdown, this);
  }
  update(_time, _delta) {
    if (!this.selected && this.prompt) {
      this.prompt.setAlpha(0.72 + Math.sin(_time / 350) * 0.28);
    }
  }
  startGame() {
    if (this.selected) return;
    this.selected = true;
    this.selectionCount += 1;
    const sound = this.sound;
    if (this.cache.audio.exists("sfx_select")) sound.play("sfx_select");
    if (!this.flow.transitionTo(SCENE_KEYS.GAME)) {
      this.selected = false;
      this.flow.recoverToMenu();
    }
  }
  onShutdown() {
    this.input.keyboard?.off("keydown-SPACE", this.startGame, this);
    this.input.keyboard?.off("keydown-ENTER", this.startGame, this);
    this.flow?.reset();
  }
  get menuState() {
    return { selected: this.selected, selectionCount: this.selectionCount };
  }
};

// conductor/skill_seeds/phaser__platformer__medium/units/integration_pass/integration_pass/systems.ts
function createSystems(scene) {
  const sys = {};
  try {
    sys.pickupFactory = new PickupFactory(scene);
  } catch (e) {
    console.error("[systems] PickupFactory failed", e);
  }
  try {
    sys.enemyFactory = new EnemyFactory(scene);
  } catch (e) {
    console.error("[systems] EnemyFactory failed", e);
  }
  try {
    sys.screenFlow = new ScreenFlow(scene);
  } catch (e) {
    console.error("[systems] ScreenFlow failed", e);
  }
  return sys;
}
var SIBLING_SCENES = {};

// conductor/skill_seeds/phaser__platformer__medium/units/integration_pass/integration_pass/glue.ts
var ORDER = ["surface", "cave", "fortress"];
var TILE = 64;
var CARRY_KEY = "cc_carry";
var START_LIVES = 5;
var STOMP_POINTS = 100;
var CRYSTAL_POINTS = 50;
var THEMES = {
  surface: { sky: 9425919, tint: 16777215, bgTint: 14086143, title: "LEVEL 1 - GRASSY SURFACE" },
  cave: { sky: 1775152, tint: 11117272, bgTint: 4866672, title: "LEVEL 2 - UNDERGROUND CAVE" },
  fortress: { sky: 2755850, tint: 16752762, bgTint: 9056288, title: "LEVEL 3 - LAVA FORTRESS" }
};
var run = null;
function sfx(scene, key, volume = 0.5) {
  if (scene.cache.audio.exists(key)) scene.sound.play(key, { volume });
}
function banner(scene, text, color = "#ffe47a", ms = 1800) {
  const t = scene.add.text(scene.scale.width / 2, scene.scale.height * 0.4, text, {
    fontFamily: "Arial, sans-serif",
    fontSize: "34px",
    color,
    stroke: "#10102a",
    strokeThickness: 6
  }).setOrigin(0.5).setScrollFactor(0).setDepth(200);
  scene.tweens.add({ targets: t, alpha: 0, delay: ms, duration: 500, onComplete: () => t.destroy() });
}
function addPoints(r, points) {
  const s = r.progress.snapshot();
  r.progress.restore({ ...s, score: s.score + points });
}
function spawnPickups(scene, r) {
  const def = r.level.definition;
  const blocked = /* @__PURE__ */ new Set([...def.spikes.map((s) => s.col), def.checkpoint.col, def.playerStart.col]);
  const points = [];
  for (const span of def.ground) {
    for (let col = span.from + 2; col < span.to - 1 && col < def.goal.col - 1; col += 4) {
      if (!blocked.has(col)) points.push({ x: (col + 0.5) * TILE, y: (def.groundRow - 1.5) * TILE, kind: "crystal" });
    }
  }
  for (const p of def.platforms) {
    if (p.path) continue;
    for (let i = 0; i < p.length; i += 1) {
      points.push({ x: (p.col + i + 0.5) * TILE, y: (p.row - 0.9) * TILE, kind: "crystal" });
    }
  }
  const movers = def.platforms.filter((p) => p.path).sort((a, b) => a.row - b.row);
  if (movers.length) {
    const m = movers[0];
    const col = (m.path[0].col + m.path[m.path.length - 1].col) / 2 + m.length / 2;
    points.push({ x: col * TILE, y: (m.row - 1.4) * TILE, kind: "heart" });
  }
  points.forEach((pt, i) => {
    const pickupDef = {
      id: `${r.levelId}-${pt.kind}-${i}`,
      kind: pt.kind,
      x: pt.x,
      y: pt.y,
      textureKey: pt.kind === "heart" ? "hud_heart" : "coin",
      scoreValue: pt.kind === "heart" ? 0 : CRYSTAL_POINTS
    };
    const sprite = r.collectibles.createPickup(pickupDef);
    if (!sprite) return;
    sprite.setScale(pt.kind === "heart" ? 0.6 : 0.7);
    scene.tweens.add({ targets: sprite, y: pt.y - 8, duration: 700 + i % 5 * 60, yoyo: true, repeat: -1, ease: "Sine.inOut" });
    scene.physics.add.overlap(r.player, sprite, () => {
      if (!sprite.active || r.done) return;
      if (!r.collectibles.collectPickup(pickupDef)) return;
      sfx(scene, pt.kind === "heart" ? "sfx_select" : "sfx_coin");
      sprite.disableBody(true, false);
      scene.tweens.killTweensOf(sprite);
      scene.tweens.add({ targets: sprite, y: sprite.y - 40, alpha: 0, duration: 250, onComplete: () => sprite.destroy() });
      r.hud.refresh();
    });
  });
}
function spawnEnemies(ctx, r) {
  const scene = ctx.scene;
  const def = r.level.definition;
  const factory = ctx.sys.enemyFactory;
  const tier = ORDER.indexOf(r.levelId);
  def.ground.slice(1).forEach((span, i) => {
    if (i >= 2 + tier) return;
    let minX = (span.from + 1.5) * TILE;
    const maxX = (span.to - 1.5) * TILE;
    const cpX = (def.checkpoint.col + 0.5) * TILE;
    if (cpX >= minX - TILE && cpX <= maxX) minX = cpX + 2.5 * TILE;
    if (maxX - minX < TILE * 3) return;
    const e = factory.create({ x: (minX + maxX) / 2, y: (def.groundRow - 0.7) * TILE, texture: "enemy_walk_a", behavior: "walker", minX, maxX });
    e.kind = "walker";
    e.minX = minX;
    e.maxX = maxX;
    e.direction = -1;
    e.body.setGravityY(1500);
    scene.physics.add.collider(e, r.level.solids);
    r.enemies.push(e);
  });
  let flyers = 0;
  for (let i = def.ground.length - 1; i >= 1 && flyers < 1 + tier; i -= 1) {
    const gapX = (def.ground[i - 1].to + def.ground[i].from) / 2 * TILE;
    const y = (def.groundRow - 4.6) * TILE;
    const e = factory.create({ x: gapX, y, texture: "enemy_walk_a", behavior: "flyer", minY: y - 28, maxY: y + 28 });
    e.kind = "flyer";
    e.minY = y - 28;
    e.maxY = y + 28;
    e.body.setAllowGravity(false);
    e.setTint(16752098);
    r.enemies.push(e);
    flyers += 1;
  }
  for (const e of r.enemies) {
    r.combat.trackEnemy(e);
    scene.physics.add.overlap(r.player, e, () => {
      if (r.done || !e.active) return;
      if (r.combat.resolveEnemyContact(e, scene.time.now) === "stomp") {
        e.setTexture("enemy_flat");
        e.body.setVelocity(0, 0);
        scene.tweens.add({ targets: e, alpha: 0, duration: 400, delay: 250, onComplete: () => e.destroy() });
      }
    });
  }
}
function hurt(scene, r) {
  r.collectibles.loseLife(1);
  sfx(scene, "sfx_hurt");
  scene.cameras.main.shake(160, 8e-3);
  r.hud.refresh();
}
function levelDone(ctx, r) {
  if (r.done) return;
  const outcome = r.manager.triggerGoal();
  if (!outcome) return;
  r.done = true;
  const scene = ctx.scene;
  const body = r.player.body;
  sfx(scene, "sfx_select", 0.7);
  body.setVelocity(0, 0).setAcceleration(0, 0).setAllowGravity(false);
  ctx.state.score = r.progress.score;
  if (outcome.nextLevelId) {
    const s = r.progress.snapshot();
    scene.registry.set(CARRY_KEY, { level: outcome.nextLevelId, score: s.score, crystals: s.crystals, lives: s.lives });
    banner(scene, "LEVEL COMPLETE!", "#b9f2d0", 1200);
    scene.time.delayedCall(1700, () => scene.scene.restart());
  } else {
    banner(scene, "THE CAVERNS ARE CLEARED!", "#b9f2d0", 1200);
    scene.time.delayedCall(1700, () => ctx.gameOver({
      won: true,
      score: r.progress.score,
      message: `You Win! ${r.progress.crystals} crystal${r.progress.crystals === 1 ? "" : "s"}`
    }));
  }
}
async function setup(ctx) {
  const scene = ctx.scene;
  const carry = scene.registry.get(CARRY_KEY);
  scene.registry.remove(CARRY_KEY);
  const levelId = carry && ORDER.includes(carry.level) ? carry.level : "surface";
  const theme = THEMES[levelId];
  const manager = new LevelManager(new LevelFactory());
  const level = manager.load(scene, levelId);
  if (level.errorState) throw new Error(level.errorState.message);
  scene.physics.world.gravity.y = 0;
  scene.physics.world.setBounds(0, 0, level.worldWidth, level.worldHeight + 400);
  scene.cameras.main.setBounds(0, 0, level.worldWidth, level.worldHeight);
  scene.cameras.main.setBackgroundColor(theme.sky);
  const bg = scene.add.tileSprite(0, 0, ctx.width, ctx.height, "background").setOrigin(0, 0).setScrollFactor(0).setDepth(-10).setTint(theme.bgTint);
  const bgScale = ctx.height / scene.textures.get("background").getSourceImage().height;
  bg.setTileScale(bgScale, bgScale);
  if (levelId !== "surface") {
    for (const obj of scene.children.list) {
      if (obj.texture && /^(ground_|platform_)/.test(obj.texture.key)) obj.setTint(theme.tint);
    }
  }
  const progress = new ProgressState({
    level: levelId,
    maxLives: START_LIVES,
    lives: carry ? carry.lives : START_LIVES,
    score: carry ? carry.score : 0,
    crystals: carry ? carry.crystals : 0
  });
  ctx.state.score = progress.score;
  const controller = new PlayerController(scene, level.spawn.x, level.spawn.y - 8);
  const player = controller.sprite;
  player.setDepth(20).setCollideWorldBounds(false);
  const collectibles = new CollectibleSystem(scene, progress, {
    onGameOver: () => {
      if (!run || run.done) return;
      run.done = true;
      scene.registry.remove(CARRY_KEY);
      ctx.gameOver({ won: false, score: progress.score, message: "Game Over" });
    }
  });
  const hud = new HudOverlay(scene, progress, { width: ctx.width, maxLives: START_LIVES, depth: 150 });
  const combat = new CombatSystem(scene, player, {
    onStomp: () => {
      if (run) {
        addPoints(run, STOMP_POINTS);
        sfx(scene, "sfx_bump");
        run.hud.refresh();
      }
    },
    onPlayerHurt: () => {
      if (run) hurt(scene, run);
    }
  });
  for (const t of level.platforms.getChildren?.() ?? []) {
    const b = t.body;
    b.checkCollision.down = b.checkCollision.left = b.checkCollision.right = false;
  }
  const movingTiles = scene.children.list.filter((o) => o.body instanceof Phaser5.Physics.Arcade.Body && o.texture && /^platform_/.test(o.texture.key));
  for (const t of movingTiles) {
    const b = t.body;
    b.setImmovable(true).setAllowGravity(false);
    b.checkCollision.down = b.checkCollision.left = b.checkCollision.right = false;
  }
  const def = level.definition;
  const checkpointFlag = scene.add.image((def.checkpoint.col + 0.5) * TILE, (def.checkpoint.row + 0.5) * TILE, "flag_b").setDepth(6).setTint(7829367).setScale(0.8);
  const goalFlag = scene.add.image((def.goal.col + 0.5) * TILE, (def.goal.row + 0.5) * TILE, "flag_a").setDepth(6);
  scene.time.addEvent({ delay: 300, loop: true, callback: () => goalFlag.setTexture(goalFlag.texture.key === "flag_a" ? "flag_b" : "flag_a") });
  run = {
    levelId,
    manager,
    level,
    controller,
    player,
    progress,
    collectibles,
    combat,
    hud,
    enemies: [],
    movingTiles,
    bg,
    lastVy: 0,
    animClock: 0,
    done: false
  };
  const r = run;
  scene.physics.add.collider(player, level.solids);
  scene.physics.add.collider(player, level.platforms);
  if (movingTiles.length) scene.physics.add.collider(player, movingTiles);
  scene.physics.add.overlap(player, level.spikes, (_p, spike) => {
    if (!r.done) combat.applyDamage(1, spike, scene.time.now);
  });
  scene.physics.add.overlap(player, level.checkpointTrigger, () => {
    if (manager.activateCheckpoint(player)) {
      checkpointFlag.clearTint().setTexture("flag_a");
      sfx(scene, "sfx_select");
      banner(scene, "CHECKPOINT", "#9ff5ff", 900);
    }
  });
  scene.physics.add.overlap(player, level.goalTrigger, () => levelDone(ctx, r));
  spawnPickups(scene, r);
  spawnEnemies(ctx, r);
  scene.cameras.main.startFollow(player, true, 0.12, 0.12);
  scene.cameras.main.fadeIn(350);
  banner(scene, theme.title);
  hud.refresh();
  scene.events.once(Phaser5.Scenes.Events.SHUTDOWN, () => {
    if (run === r) run = null;
    hud.destroy();
    controller.destroy();
  });
}
function tick(ctx, time, delta) {
  const r = run;
  if (!r || r.done) return;
  const scene = ctx.scene;
  const body = r.player.body;
  const before = r.movingTiles.map((t) => t.x);
  r.manager.update(delta);
  r.movingTiles.forEach((t, i) => {
    const tb = t.body;
    tb.updateFromGameObject();
    const dx = t.x - before[i];
    if (dx && body.touching.down && Math.abs(body.bottom - tb.top) < 8 && body.right > tb.left && body.left < tb.right) {
      r.player.x += dx;
    }
  });
  r.controller.update(time, delta);
  if (r.lastVy > -200 && body.velocity.y < -450) sfx(scene, "sfx_jump", 0.35);
  r.lastVy = body.velocity.y;
  r.animClock += delta;
  const flip = r.animClock > 220;
  if (flip) r.animClock = 0;
  for (const e of r.enemies) {
    if (!e.active || !e.body?.enable) continue;
    if (e.kind === "walker") updateWalker(e, delta);
    else updateFlyer(e, time);
    if (flip) e.setTexture(e.texture.key === "enemy_walk_a" ? "enemy_walk_b" : "enemy_walk_a");
  }
  r.combat.update(time);
  if (r.player.y > r.level.worldHeight + 60) {
    hurt(scene, r);
    if (r.progress.isGameOver) return;
    const pos = r.manager.respawn(r.player) ?? r.level.spawn;
    body.reset(pos.x, pos.y - 8);
    scene.cameras.main.flash(200, 255, 255, 255);
  }
  r.bg.tilePositionX = scene.cameras.main.scrollX * 0.3 / r.bg.tileScaleX;
  ctx.state.score = r.progress.score;
  r.hud.refresh();
}
function applyKnobs(c) {
  const n = (v, lo, hi, d) => typeof v === "number" && isFinite(v) ? Math.min(hi, Math.max(lo, v)) : d;
  START_LIVES = Math.round(n(c.lives, 1, 9, START_LIVES));
  STOMP_POINTS = Math.round(n(c.stompPoints, 10, 500, STOMP_POINTS));
  CRYSTAL_POINTS = Math.round(n(c.crystalPoints, 10, 500, CRYSTAL_POINTS));
}

// conductor/skill_seeds/phaser__platformer__medium/units/player_controller/systems/player/hero.ts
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

// conductor/skill_seeds/phaser__platformer__medium/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
var PreloaderScene = class extends Phaser6.Scene {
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
    applyKnobs(this.cache.json.get("config") || {});
    applyHero(this, String((this.cache.json.get("config") || {}).hero || "kenney"));
    this.scene.start("main_menu");
  }
  update() {
  }
};

// conductor/skill_seeds/phaser__platformer__medium/units/integration_pass/integration_pass/scenes/MainMenuScene.ts
import Phaser7 from "phaser";
var MainMenuScene = class extends Phaser7.Scene {
  constructor() {
    super("main_menu");
  }
  preload() {
  }
  create() {
    const { width, height } = this.scale;
    this.cameras.main.setBackgroundColor("#8fd3ff");
    const bg = this.add.tileSprite(0, 0, width, height, "background").setOrigin(0, 0).setTint(14086143);
    const s = height / this.textures.get("background").getSourceImage().height;
    bg.setTileScale(s, s);
    this.tweens.add({ targets: bg, tilePositionX: 256, duration: 12e3, repeat: -1 });
    for (let x = 0; x < width + 64; x += 64) {
      this.add.image(x + 32, height - 32, "ground_top");
    }
    const hero = this.add.image(width * 0.22, height - 64 - 34, "player_idle").setScale(0.55);
    this.tweens.add({ targets: hero, y: hero.y - 18, duration: 520, yoyo: true, repeat: -1, ease: "Sine.out" });
    const enemy = this.add.image(width * 0.78, height - 64 - 22, "enemy_walk_a").setScale(0.8).setFlipX(true);
    this.time.addEvent({ delay: 220, loop: true, callback: () => enemy.setTexture(enemy.texture.key === "enemy_walk_a" ? "enemy_walk_b" : "enemy_walk_a") });
    [0.36, 0.5, 0.64].forEach((f, i) => {
      const c = this.add.image(width * f, height * 0.56, "coin").setScale(0.7);
      this.tweens.add({ targets: c, y: c.y - 10, duration: 700, delay: i * 150, yoyo: true, repeat: -1, ease: "Sine.inOut" });
    });
    this.add.text(width / 2, height * 0.24, (this.cache.json.get("config") || {}).title || "CRYSTAL CAVERNS", {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "56px",
      color: "#ffe47a",
      stroke: "#3b2a6b",
      strokeThickness: 10
    }).setOrigin(0.5);
    this.add.text(width / 2, height * 0.36, "Surface  -  Cave  -  Lava Fortress", {
      fontFamily: "Arial, sans-serif",
      fontSize: "20px",
      color: "#ffffff",
      stroke: "#3b2a6b",
      strokeThickness: 4
    }).setOrigin(0.5);
    const prompt = this.add.text(width / 2, height * 0.46, "PRESS SPACE OR CLICK TO PLAY", {
      fontFamily: "Arial, sans-serif",
      fontSize: "24px",
      color: "#ffffff",
      stroke: "#1d2b53",
      strokeThickness: 5
    }).setOrigin(0.5);
    this.tweens.add({ targets: prompt, alpha: 0.35, duration: 600, yoyo: true, repeat: -1 });
    this.add.text(width / 2, height - 14, "Arrows / WASD to move   -   Up / W / Space to jump (twice for a double jump)   -   Stomp enemies", {
      fontFamily: "Arial, sans-serif",
      fontSize: "14px",
      color: "#ffffff",
      stroke: "#1d2b53",
      strokeThickness: 3
    }).setOrigin(0.5, 1);
    let started = false;
    const go = () => {
      if (started) return;
      started = true;
      if (this.cache.audio.exists("sfx_select")) this.sound.play("sfx_select", { volume: 0.5 });
      this.registry.remove("cc_carry");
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

// conductor/skill_seeds/phaser__platformer__medium/units/integration_pass/integration_pass/scenes/GameScene.ts
import Phaser8 from "phaser";
var OVERLAYS = [];
var GameScene = class extends Phaser8.Scene {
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
      if (!s || s.sys.settings.status >= Phaser8.Scenes.RUNNING) return res();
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

// conductor/skill_seeds/phaser__platformer__medium/units/integration_pass/integration_pass/scenes/GameOverScene.ts
import Phaser9 from "phaser";
var GameOverScene2 = class extends Phaser9.Scene {
  constructor() {
    super("game_over");
  }
  preload() {
  }
  create(data = {}) {
    const { width, height } = this.scale;
    const won = Boolean(data.won);
    this.cameras.main.setBackgroundColor(won ? "#193b31" : "#2a0d0a");
    const bg = this.add.tileSprite(0, 0, width, height, "background").setOrigin(0, 0).setTint(won ? 6270602 : 9056288).setAlpha(0.6);
    const s = height / this.textures.get("background").getSourceImage().height;
    bg.setTileScale(s, s);
    const head = data.message || (won ? "You Win!" : "Game Over");
    this.add.text(width / 2, height * 0.3, head, {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "48px",
      color: won ? "#b9f2d0" : "#ffb3a0",
      stroke: "#10102a",
      strokeThickness: 8
    }).setOrigin(0.5);
    this.add.image(width / 2 - 70, height * 0.47, won ? "flag_a" : "player_hit").setScale(won ? 0.8 : 0.55);
    this.add.text(width / 2 + 10, height * 0.47, "SCORE " + (data.score ?? 0), {
      fontFamily: "Arial, sans-serif",
      fontSize: "30px",
      color: "#ffe47a",
      stroke: "#10102a",
      strokeThickness: 5
    }).setOrigin(0, 0.5);
    const prompt = this.add.text(width / 2, height * 0.68, "PRESS SPACE OR CLICK TO CONTINUE", {
      fontFamily: "Arial, sans-serif",
      fontSize: "20px",
      color: "#ffffff",
      stroke: "#10102a",
      strokeThickness: 4
    }).setOrigin(0.5);
    this.tweens.add({ targets: prompt, alpha: 0.35, duration: 600, yoyo: true, repeat: -1 });
    if (this.cache.audio.exists(won ? "sfx_select" : "sfx_hurt")) this.sound.play(won ? "sfx_select" : "sfx_hurt", { volume: 0.5 });
    this.time.delayedCall(600, () => {
      const go = () => this.scene.start("main_menu");
      this.input.keyboard?.once("keydown-SPACE", go);
      this.input.once("pointerdown", go);
    });
  }
  update() {
  }
};

// conductor/skill_seeds/phaser__platformer__medium/units/integration_pass/integration_pass/scenes/VictoryScene.ts
import Phaser10 from "phaser";
var VictoryScene = class extends Phaser10.Scene {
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

// conductor/skill_seeds/phaser__platformer__medium/units/integration_pass/integration_pass/main.ts
var config = {
  type: Phaser11.AUTO,
  parent: "game",
  width: 960,
  height: 540,
  backgroundColor: "#1d2b53",
  pixelArt: true,
  physics: { default: "arcade", arcade: { gravity: { x: 0, y: 0 }, debug: false } },
  scale: { mode: Phaser11.Scale.FIT, autoCenter: Phaser11.Scale.CENTER_BOTH },
  scene: [PreloaderScene, MainMenuScene, GameScene, GameOverScene2, VictoryScene]
};
var game = new Phaser11.Game(config);
window.game = game;
var main_default = game;
export {
  main_default as default
};
