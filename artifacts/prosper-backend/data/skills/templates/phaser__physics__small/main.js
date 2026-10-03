var __defProp = Object.defineProperty;
var __defNormalProp = (obj, key, value) => key in obj ? __defProp(obj, key, { enumerable: true, configurable: true, writable: true, value }) : obj[key] = value;
var __publicField = (obj, key, value) => __defNormalProp(obj, typeof key !== "symbol" ? key + "" : key, value);

// conductor/skill_seeds/phaser__physics__small/units/integration_pass/integration_pass/main.ts
import Phaser8 from "phaser";

// conductor/skill_seeds/phaser__physics__small/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
import Phaser4 from "phaser";

// conductor/skill_seeds/phaser__physics__small/units/integration_pass/integration_pass/glue.ts
import Phaser3 from "phaser";

// conductor/skill_seeds/phaser__physics__small/units/hud_ui_system/HudUiSystem.ts
var HudUiSystem = class {
  constructor(scene, options) {
    __publicField(this, "scene");
    __publicField(this, "width");
    __publicField(this, "height");
    __publicField(this, "scoreText");
    __publicField(this, "shotsText");
    __publicField(this, "levelText");
    __publicField(this, "stars", []);
    __publicField(this, "score", 0);
    __publicField(this, "shotsLeft", 0);
    __publicField(this, "level", 0);
    __publicField(this, "starCount", 0);
    __publicField(this, "destroyed", false);
    this.scene = scene;
    this.width = options.width;
    this.height = options.height;
    const style = {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "22px",
      color: "#ffffff",
      stroke: "#0b0820",
      strokeThickness: 5
    };
    this.scoreText = scene.add.text(16, 12, "SCORE 0", style).setDepth(30);
    this.shotsText = scene.add.text(16, 40, "SHOTS 0", style).setDepth(30);
    this.levelText = scene.add.text(this.width - 16, 12, "LEVEL 1", style).setOrigin(1, 0).setDepth(30);
    for (let i = 0; i < 3; i++) {
      const star = scene.add.image(this.width / 2 - 30 + i * 30, 12, "star_empty").setScale(0.9).setDepth(30);
      this.stars.push(star);
    }
  }
  setScore(score) {
    if (this.destroyed) return;
    this.score = score;
    this.scoreText.setText("SCORE " + score);
  }
  setShots(left) {
    if (this.destroyed) return;
    this.shotsLeft = left;
    this.shotsText.setText("SHOTS " + left);
  }
  setLevel(level, total) {
    if (this.destroyed) return;
    this.level = level;
    this.levelText.setText("LEVEL " + level + "/" + total);
  }
  setStars(count) {
    if (this.destroyed) return;
    this.starCount = count;
    this.stars.forEach((star, i) => {
      star.setTexture(i < count ? "star_filled" : "star_empty");
    });
  }
  flashScore(pts) {
    if (this.destroyed) return;
    const { width, height } = this.scene.scale;
    const t = this.scene.add.text(width / 2, height * 0.3, "+" + pts, {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "36px",
      color: "#ffe47a",
      stroke: "#0b0820",
      strokeThickness: 8
    }).setOrigin(0.5).setDepth(40);
    this.scene.tweens.add({
      targets: t,
      y: t.y - 60,
      alpha: 0,
      duration: 600,
      ease: "Quad.out",
      onComplete: () => t.destroy()
    });
  }
  destroy() {
    if (this.destroyed) return;
    this.destroyed = true;
    this.scoreText.destroy();
    this.shotsText.destroy();
    this.levelText.destroy();
    this.stars.forEach((s) => s.destroy());
  }
};

// conductor/skill_seeds/phaser__physics__small/units/launcher_system/LauncherSystem.ts
import Phaser from "phaser";
var LauncherSystem = class {
  constructor(scene, options) {
    __publicField(this, "scene");
    __publicField(this, "slingX");
    __publicField(this, "slingY");
    __publicField(this, "projectileKey");
    __publicField(this, "onLaunch");
    __publicField(this, "sling");
    __publicField(this, "projectile", null);
    __publicField(this, "slingshotElastic", null);
    __publicField(this, "trajectoryDots", []);
    __publicField(this, "dragging", false);
    __publicField(this, "maxPower", 30);
    __publicField(this, "minPower", 1);
    __publicField(this, "power", 0);
    __publicField(this, "angle", 0);
    __publicField(this, "restPos", { x: 0, y: 0 });
    this.scene = scene;
    this.slingX = options.slingX;
    this.slingY = options.slingY;
    this.projectileKey = options.projectileKey;
    this.onLaunch = options.onLaunch ?? void 0;
    this.createSling();
  }
  createSling() {
    this.sling = this.scene.add.image(this.slingX, this.slingY, "slingshot").setDepth(5);
    this.sling.setScale(1);
    this.spawnProjectile();
  }
  spawnProjectile() {
    this.projectile = this.scene.matter.add.image(this.slingX + 18, this.slingY - 2, this.projectileKey);
    if (!this.projectile || !this.projectile.body) {
      return;
    }
    const body = this.projectile.body;
    body.restitution = 0.4;
    body.friction = 5e-3;
    body.frictionAir = 1e-3;
    body.label = "projectile";
    this.projectile.setScale(0.68);
    this.projectile.setDepth(10);
    this.projectile.setFixedRotation(false);
    Phaser.Physics.Matter.Matter.Body.setInertia(body, Infinity);
    this.restPos = { x: this.slingX + 18, y: this.slingY - 2 };
    this.projectile.setData("isProjectile", true);
    this.projectile.setData("launched", false);
    if (this.scene.input) {
      this.scene.input.on("pointerdown", this.onPointerDown, this);
      this.scene.input.on("pointermove", this.onPointerMove, this);
      this.scene.input.on("pointerup", this.onPointerUp, this);
    }
  }
  onPointerDown(p) {
    if (!this.projectile || this.dragging || !this.canDrag()) {
      return;
    }
    const cam = this.scene.cameras.main;
    const x = p.x + cam.scrollX;
    const y = p.y + cam.scrollY;
    const dx = this.projectile.x - x;
    const dy = this.projectile.y - y;
    const dist = Math.hypot(dx, dy);
    if (dist > 8 && dist < 220) {
      this.dragging = true;
      this.projectile.body.isSleeping = false;
      this.power = Phaser.Math.Clamp(dist * 0.06, 0, this.maxPower);
      this.angle = Phaser.Math.RadToDeg(Math.atan2(dy, dx));
      this.showTrajectory();
      this.updateElastic();
      if (this.scene.cache.audio.exists("sfx_launch")) {
        this.scene.sound.play("sfx_launch", { volume: 0.25 });
      }
    }
  }
  onPointerMove(p) {
    if (!this.dragging || !this.projectile) {
      return;
    }
    const cam = this.scene.cameras.main;
    const x = p.x + cam.scrollX;
    const y = p.y + cam.scrollY;
    const dx = this.slingX - x;
    const dy = this.slingY - y;
    this.power = Phaser.Math.Clamp(Math.hypot(dx, dy) * 0.06, 0, this.maxPower);
    this.angle = Phaser.Math.RadToDeg(Math.atan2(dy, dx));
    this.updateElastic();
    this.updateTrajectory();
  }
  onPointerUp() {
    if (!this.dragging || !this.projectile) {
      return;
    }
    this.dragging = false;
    const clamped = Phaser.Math.Clamp(this.power, this.minPower, this.maxPower);
    const radAngle = Phaser.Math.DegToRad(this.angle);
    const vx = Math.cos(radAngle) * clamped * 8;
    const vy = Math.sin(radAngle) * clamped * 8;
    const body = this.projectile.body;
    if (body) {
      body.isSleeping = false;
    }
    this.projectile.setVelocity(vx, vy);
    this.projectile.setAngularVelocity((Math.random() - 0.5) * 0.015);
    this.projectile.setData("launched", true);
    if (this.slingshotElastic) {
      this.slingshotElastic.destroy();
      this.slingshotElastic = null;
    }
    this.clearTrajectory();
    if (this.scene.cache.audio.exists("sfx_release")) {
      this.scene.sound.play("sfx_release", { volume: 0.3 });
    }
    this.onLaunch?.();
  }
  updateElastic() {
    if (!this.slingshotElastic) {
      this.slingshotElastic = this.scene.add.image(this.slingX, this.slingY, "wood_plank_med").setDepth(6).setTint(9127187);
    }
    const cam = this.scene.cameras.main;
    const sx = this.slingX - cam.scrollX;
    const sy = this.slingY - cam.scrollY;
    const px = this.projectile.x - cam.scrollX;
    const py = this.projectile.y - cam.scrollY;
    const dx = px - sx;
    const dy = py - sy;
    const dist = Math.hypot(dx, dy);
    const angle = Math.atan2(dy, dx);
    this.slingshotElastic.setRotation(angle);
    this.slingshotElastic.setDisplaySize(dist, 12);
    this.slingshotElastic.setOrigin(0, 0.5);
    this.slingshotElastic.setPosition(sx, sy);
    this.slingshotElastic.setAlpha(0.5);
  }
  showTrajectory() {
    if (this.trajectoryDots.length === 0) {
      this.trajectoryDots = Array.from(
        { length: 14 },
        () => this.scene.add.image(0, 0, "trajectory_dot").setScale(0.28).setDepth(6).setAlpha(0.45)
      );
    } else {
      this.trajectoryDots.forEach((d) => d.setVisible(true));
    }
  }
  updateTrajectory() {
    const clamped = Phaser.Math.Clamp(this.power, this.minPower, this.maxPower);
    const radAngle = Phaser.Math.DegToRad(this.angle);
    const vx = Math.cos(radAngle) * clamped * 1.6;
    const vy = Math.sin(radAngle) * clamped * 1.6;
    const cam = this.scene.cameras.main;
    let x = this.slingX - cam.scrollX;
    let y = this.slingY - cam.scrollY;
    for (let i = 0; i < this.trajectoryDots.length; i++) {
      const dot = this.trajectoryDots[i];
      const t = (i + 1) * 0.12;
      const tx = x + vx * t;
      const ty = y + vy * t + 0.5 * 100 * t * t;
      dot.setPosition(tx, ty);
    }
  }
  clearTrajectory() {
    this.trajectoryDots.forEach((d) => d.destroy());
    this.trajectoryDots = [];
  }
  canDrag() {
    if (!this.projectile || this.dragging) {
      return false;
    }
    const dx = this.projectile.x - this.restPos.x;
    const dy = this.projectile.y - this.restPos.y;
    return Math.hypot(dx, dy) < 30;
  }
  isReady() {
    return this.canDrag();
  }
  getProjectile() {
    return this.projectile;
  }
  isProjectileNearRest() {
    if (!this.projectile) {
      return true;
    }
    const launched = this.projectile.getData("launched");
    if (!launched) {
      return true;
    }
    const dx = this.projectile.x - this.restPos.x;
    const dy = this.projectile.y - this.restPos.y;
    return Math.hypot(dx, dy) < 30 && (this.projectile.body?.speed || 0) < 0.5;
  }
  isProjectileStopped() {
    if (!this.projectile || !this.projectile.body) {
      return false;
    }
    if (!this.projectile.getData("launched")) {
      return false;
    }
    return this.projectile.body.isSleeping || (this.projectile.body.speed || 0) < 0.3;
  }
  resetProjectile() {
    if (this.projectile) {
      const body = this.projectile.body;
      if (body) {
        body.isSleeping = false;
      }
      this.projectile.setVelocity(0, 0);
      this.projectile.setAngularVelocity(0);
      this.projectile.setPosition(this.restPos.x, this.restPos.y);
      this.projectile.setData("launched", false);
    } else {
      this.spawnProjectile();
    }
  }
  launchProjectile(vx, vy) {
    if (this.projectile) {
      const body = this.projectile.body;
      if (body) {
        body.isSleeping = false;
      }
      this.projectile.setVelocity(vx, vy);
      this.projectile.setAngularVelocity((Math.random() - 0.5) * 0.02);
      this.projectile.setData("launched", true);
      if (this.slingshotElastic) {
        this.slingshotElastic.destroy();
        this.slingshotElastic = null;
      }
      this.clearTrajectory();
      if (this.scene.cache.audio.exists("sfx_release")) {
        this.scene.sound.play("sfx_release", { volume: 0.3 });
      }
    }
  }
  update(_time, _delta) {
    if (this.projectile && this.projectile.body && !this.dragging) {
      if (!this.projectile.getData("launched")) {
        const body = this.projectile.body;
        body.force.x = 0;
        body.force.y = 0;
        body.torque = 0;
        body.velocity.x = 0;
        body.velocity.y = 0;
        body.isSleeping = false;
        this.projectile.setPosition(this.restPos.x, this.restPos.y);
      }
    }
  }
  destroy() {
    if (this.slingshotElastic) {
      this.slingshotElastic.destroy();
    }
    this.clearTrajectory();
    if (this.projectile) {
      this.projectile.destroy();
      this.projectile = null;
    }
    this.scene.input?.off("pointerdown", this.onPointerDown, this);
    this.scene.input?.off("pointermove", this.onPointerMove, this);
    this.scene.input?.off("pointerup", this.onPointerUp, this);
  }
};

// conductor/skill_seeds/phaser__physics__small/units/structure_system/StructureSystem.ts
import Phaser2 from "phaser";
var BLOCK_THRESHOLD = { wood: 2, stone: 3, glass: 1 };
var GROUND_Y = 540 - 120;
var PIECE_SCALES = {
  square: 0.8,
  plank: 0.5,
  plank_large: 0.5,
  post: 0.4
};
var PIECE_BODY = {
  square: { w: 56, h: 56 },
  plank: { w: 110, h: 28 },
  plank_large: { w: 110, h: 28 },
  post: { w: 28, h: 110 }
};
var ENEMY_SCALE = 0.8;
var StructureSystem = class {
  constructor(scene) {
    __publicField(this, "scene");
    __publicField(this, "levels", []);
    __publicField(this, "blocks", /* @__PURE__ */ new Map());
    __publicField(this, "enemies", []);
    __publicField(this, "_levelIndex", 0);
    __publicField(this, "disposed", false);
    this.scene = scene;
  }
  setLevels(levels) {
    this.levels = levels;
  }
  get levelIndex() {
    return this._levelIndex;
  }
  set levelIndex(v) {
    this._levelIndex = v;
  }
  get totalLevels() {
    return this.levels.length;
  }
  buildLevel() {
    if (this.disposed) return;
    const level = this.levels[this._levelIndex];
    if (!level) return;
    this.buildBlocks(level.blocks);
    this.buildEnemies(level.enemies);
  }
  pieceTexture(piece, material, damaged) {
    const suffix = damaged ? "_damaged" : "";
    if (piece === "plank_large") {
      const key = `${material}_plank_large${suffix}`;
      if (this.scene.textures.exists(key)) return key;
    }
    if (piece === "plank") {
      const key = `${material}_plank_med${suffix}`;
      if (this.scene.textures.exists(key)) return key;
    }
    const base = `${material}_${piece}`;
    const key2 = damaged ? `${base}_damaged` : base;
    if (this.scene.textures.exists(key2)) return key2;
    return base;
  }
  buildBlocks(blocks) {
    if (this.disposed || !this.scene.matter) return;
    for (const b of blocks) {
      const texture = this.pieceTexture(b.piece, b.material, false);
      const dims = PIECE_BODY[b.piece];
      const scale = PIECE_SCALES[b.piece];
      const img = this.scene.matter.add.image(b.x, b.y, texture);
      if (!img || !img.body) continue;
      img.body.restitution = 0.2;
      img.body.friction = 0.01;
      img.body.frictionAir = 1e-3;
      img.body.label = "block";
      img.setScale(scale);
      img.setDepth(8);
      if (b.angle) {
        img.setAngle(b.angle);
      }
      const state = {
        gameObject: img,
        material: b.material,
        piece: b.piece,
        damage: 0,
        threshold: BLOCK_THRESHOLD[b.material]
      };
      this.blocks.set(img, state);
      img.setData("blockState", state);
    }
  }
  buildEnemies(enemies) {
    if (this.disposed || !this.scene.matter) return;
    for (const e of enemies) {
      const variant = e.variant || "green";
      const textureKey = `enemy_${variant}`;
      const img = this.scene.matter.add.image(e.x, e.y, textureKey);
      if (!img || !img.body) continue;
      img.body.restitution = 0.3;
      img.body.friction = 0.01;
      img.body.frictionAir = 0.03;
      img.body.label = "enemy";
      img.setScale(ENEMY_SCALE);
      img.setDepth(9);
      Phaser2.Physics.Matter.Matter.Body.setInertia(img.body, Infinity);
      img.setData("isEnemy", true);
      this.enemies.push(img);
    }
  }
  damageBlock(gameObject, impulse) {
    if (this.disposed) return false;
    const state = this.blocks.get(gameObject);
    if (!state) return false;
    const impact = Math.abs(impulse);
    if (impact > 0.5) {
      state.damage += 1;
    }
    if (impact > 1.5) {
      state.damage += 1;
    }
    if (state.damage >= state.threshold) {
      const damagedKey = this.pieceTexture(state.piece, state.material, true);
      if (gameObject.texture.key !== damagedKey && this.scene.textures.exists(damagedKey)) {
        gameObject.setTexture(damagedKey);
      }
      state.damage += 1;
      if (state.damage >= state.threshold + 2) {
        this.destroyBlock(gameObject, state);
        return true;
      }
      return false;
    }
    return false;
  }
  destroyBlock(gameObject, state) {
    if (this.disposed || !this.blocks.has(gameObject)) return;
    const st = state || this.blocks.get(gameObject);
    this.blocks.delete(gameObject);
    const { x, y } = gameObject;
    this.spawnDebris(st ? st.material : "wood", x, y);
    this.scene.tweens.add({
      targets: gameObject,
      alpha: 0,
      scale: "+=0.3",
      duration: 250,
      onComplete: () => gameObject.destroy()
    });
    if (this.scene.cache.audio.exists("sfx_break")) {
      this.scene.sound.play("sfx_break", { volume: 0.25 });
    }
  }
  spawnDebris(material, x, y) {
    const key = material === "wood" ? "debris_wood" : material === "stone" ? "debris_stone" : "debris_wood";
    for (let i = 0; i < 3; i++) {
      const d = this.scene.add.image(x, y, key).setDepth(7).setScale(0.5);
      this.scene.tweens.add({
        targets: d,
        x: x + (Math.random() - 0.5) * 80,
        y: y + Math.random() * 60,
        alpha: 0,
        duration: 500,
        onComplete: () => d.destroy()
      });
    }
  }
  killEnemy(gameObject) {
    if (this.disposed) return;
    const idx = this.enemies.indexOf(gameObject);
    if (idx >= 0) {
      this.enemies.splice(idx, 1);
    }
    const { x, y } = gameObject;
    const fx = this.scene.add.image(x, y, "explosion").setDepth(15).setScale(0.6);
    this.scene.tweens.add({
      targets: fx,
      scale: 1,
      alpha: 0,
      duration: 400,
      ease: "Quad.out",
      onComplete: () => fx.destroy()
    });
    if (this.scene.cache.audio.exists("sfx_die")) {
      this.scene.sound.play("sfx_die", { volume: 0.2 });
    }
  }
  getEnemies() {
    return this.enemies.filter((e) => e && e.body && e.active);
  }
  getBlocks() {
    return [...this.blocks.keys()].filter((b) => b && b.body && b.active);
  }
  nextLevel() {
    this._levelIndex += 1;
    this.clearLevel();
    this.buildLevel();
  }
  restartLevel() {
    this.clearLevel();
    this.buildLevel();
  }
  clearLevel() {
    if (this.disposed) return;
    for (const img of this.blocks.keys()) {
      img.destroy();
    }
    this.blocks.clear();
    for (const e of this.enemies) {
      e.destroy();
    }
    this.enemies = [];
  }
  update(_time, _delta) {
    for (const e of this.enemies) {
      if (e && e.body) {
        const b = e.body;
        if (!b.sleeping) {
          if (b.position.y > GROUND_Y + 80) {
            this.killEnemy(e);
          }
        }
      }
    }
  }
  destroy() {
    if (this.disposed) return;
    this.disposed = true;
    this.clearLevel();
  }
};

// conductor/skill_seeds/phaser__physics__small/units/integration_pass/integration_pass/systems.ts
function createSystems(scene) {
  const sys = {};
  try {
    sys.structureSystem = new StructureSystem(scene);
  } catch (e) {
    console.error("[systems] StructureSystem failed", e);
  }
  return sys;
}
var SIBLING_SCENES = {};

// conductor/skill_seeds/phaser__physics__small/units/integration_pass/integration_pass/glue.ts
var SHOTS_PER_LEVEL = [3, 4, 5, 5, 6];
var TOTAL_LEVELS = 5;
var IMPACT_THRESHOLD = 3.5;
var GROUND_Y2 = 510;
var SLING_X = 180;
var SLING_Y = 430;
var LEVELS = [
  // Level 1: Wood only - simple 2-storey tower with horizontal beams
  {
    blocks: [
      { x: 480, y: 505, piece: "square", material: "wood" },
      { x: 560, y: 505, piece: "square", material: "wood" },
      { x: 640, y: 505, piece: "square", material: "wood" },
      { x: 480, y: 445, piece: "post", material: "wood" },
      { x: 640, y: 445, piece: "post", material: "wood" },
      { x: 560, y: 392, piece: "plank", material: "wood" },
      { x: 480, y: 385, piece: "post", material: "wood" },
      { x: 640, y: 385, piece: "post", material: "wood" },
      { x: 560, y: 332, piece: "plank", material: "wood" },
      { x: 560, y: 279, piece: "square", material: "wood" }
    ],
    enemies: [
      { x: 560, y: 295, type: "alien", variant: "beige" }
    ]
  },
  // Level 2: Stone (heavier) towers + wood roofs
  {
    blocks: [
      { x: 420, y: 505, piece: "square", material: "stone" },
      { x: 500, y: 505, piece: "square", material: "stone" },
      { x: 580, y: 505, piece: "square", material: "stone" },
      { x: 660, y: 505, piece: "square", material: "stone" },
      { x: 500, y: 445, piece: "post", material: "stone" },
      { x: 660, y: 445, piece: "post", material: "stone" },
      { x: 580, y: 392, piece: "plank", material: "wood" },
      { x: 500, y: 385, piece: "post", material: "stone" },
      { x: 660, y: 385, piece: "post", material: "stone" },
      { x: 580, y: 332, piece: "plank", material: "wood" },
      { x: 500, y: 279, piece: "square", material: "stone" },
      { x: 660, y: 279, piece: "square", material: "stone" },
      { x: 500, y: 226, piece: "post", material: "stone" },
      { x: 660, y: 226, piece: "post", material: "stone" },
      { x: 580, y: 173, piece: "plank", material: "wood" },
      { x: 580, y: 120, piece: "square", material: "stone" }
    ],
    enemies: [
      { x: 500, y: 300, type: "alien", variant: "green" },
      { x: 660, y: 300, type: "alien", variant: "pink" }
    ]
  },
  // Level 3: Glass (fragile) + wood + stone mix
  {
    blocks: [
      { x: 450, y: 505, piece: "square", material: "stone" },
      { x: 530, y: 505, piece: "square", material: "stone" },
      { x: 610, y: 505, piece: "square", material: "stone" },
      { x: 690, y: 505, piece: "square", material: "stone" },
      { x: 530, y: 445, piece: "post", material: "stone" },
      { x: 690, y: 445, piece: "post", material: "glass" },
      { x: 610, y: 392, piece: "plank", material: "wood" },
      { x: 530, y: 385, piece: "post", material: "glass" },
      { x: 690, y: 385, piece: "post", material: "stone" },
      { x: 610, y: 332, piece: "plank", material: "glass" },
      { x: 530, y: 279, piece: "square", material: "glass" },
      { x: 690, y: 279, piece: "square", material: "glass" },
      { x: 530, y: 226, piece: "post", material: "glass" },
      { x: 690, y: 226, piece: "post", material: "stone" },
      { x: 610, y: 173, piece: "plank", material: "glass" },
      { x: 530, y: 120, piece: "square", material: "glass" },
      { x: 690, y: 120, piece: "square", material: "glass" },
      { x: 610, y: 67, piece: "post", material: "glass" },
      { x: 610, y: 14, piece: "plank", material: "glass" }
    ],
    enemies: [
      { x: 530, y: 300, type: "alien", variant: "green" },
      { x: 690, y: 300, type: "alien", variant: "pink" },
      { x: 610, y: 240, type: "alien", variant: "beige" }
    ]
  },
  // Level 4: Two stone towers with glass bridges
  {
    blocks: [
      { x: 380, y: 505, piece: "square", material: "stone" },
      { x: 460, y: 505, piece: "square", material: "stone" },
      { x: 540, y: 505, piece: "square", material: "stone" },
      { x: 620, y: 505, piece: "square", material: "stone" },
      { x: 700, y: 505, piece: "square", material: "stone" },
      { x: 780, y: 505, piece: "square", material: "stone" },
      { x: 380, y: 445, piece: "post", material: "stone" },
      { x: 540, y: 445, piece: "post", material: "stone" },
      { x: 700, y: 445, piece: "post", material: "stone" },
      { x: 780, y: 445, piece: "post", material: "stone" },
      { x: 460, y: 392, piece: "plank", material: "wood" },
      { x: 620, y: 392, piece: "plank", material: "wood" },
      { x: 380, y: 385, piece: "post", material: "stone" },
      { x: 540, y: 385, piece: "post", material: "stone" },
      { x: 700, y: 385, piece: "post", material: "stone" },
      { x: 780, y: 385, piece: "post", material: "stone" },
      { x: 460, y: 332, piece: "plank", material: "wood" },
      { x: 620, y: 332, piece: "plank", material: "wood" },
      { x: 460, y: 279, piece: "square", material: "stone" },
      { x: 620, y: 279, piece: "square", material: "stone" },
      { x: 460, y: 226, piece: "post", material: "stone" },
      { x: 620, y: 226, piece: "post", material: "stone" },
      { x: 540, y: 173, piece: "plank", material: "wood" },
      { x: 540, y: 120, piece: "square", material: "stone" }
    ],
    enemies: [
      { x: 380, y: 300, type: "alien", variant: "green" },
      { x: 700, y: 300, type: "alien", variant: "pink" },
      { x: 540, y: 240, type: "alien", variant: "beige" },
      { x: 540, y: 80, type: "alien", variant: "blue" }
    ]
  },
  // Level 5: Three towers, complex structure with glass bridges
  {
    blocks: [
      { x: 380, y: 505, piece: "square", material: "stone" },
      { x: 460, y: 505, piece: "square", material: "stone" },
      { x: 540, y: 505, piece: "square", material: "stone" },
      { x: 620, y: 505, piece: "square", material: "stone" },
      { x: 700, y: 505, piece: "square", material: "stone" },
      { x: 780, y: 505, piece: "square", material: "stone" },
      { x: 860, y: 505, piece: "square", material: "stone" },
      { x: 940, y: 505, piece: "square", material: "stone" },
      { x: 460, y: 445, piece: "post", material: "stone" },
      { x: 620, y: 445, piece: "post", material: "wood" },
      { x: 780, y: 445, piece: "post", material: "stone" },
      { x: 940, y: 445, piece: "post", material: "stone" },
      { x: 540, y: 392, piece: "plank", material: "glass" },
      { x: 700, y: 392, piece: "plank", material: "glass" },
      { x: 860, y: 392, piece: "plank", material: "wood" },
      { x: 460, y: 385, piece: "post", material: "stone" },
      { x: 620, y: 385, piece: "post", material: "wood" },
      { x: 780, y: 385, piece: "post", material: "stone" },
      { x: 940, y: 385, piece: "post", material: "stone" },
      { x: 540, y: 332, piece: "plank", material: "wood" },
      { x: 700, y: 332, piece: "plank", material: "wood" },
      { x: 860, y: 332, piece: "plank", material: "wood" },
      { x: 540, y: 279, piece: "square", material: "glass" },
      { x: 700, y: 279, piece: "square", material: "glass" },
      { x: 860, y: 279, piece: "square", material: "glass" },
      { x: 540, y: 226, piece: "post", material: "glass" },
      { x: 700, y: 226, piece: "post", material: "glass" },
      { x: 860, y: 226, piece: "post", material: "stone" },
      { x: 620, y: 173, piece: "plank", material: "glass" },
      { x: 540, y: 120, piece: "square", material: "glass" },
      { x: 700, y: 120, piece: "square", material: "glass" },
      { x: 860, y: 120, piece: "square", material: "glass" },
      { x: 620, y: 67, piece: "post", material: "glass" },
      { x: 620, y: 14, piece: "plank", material: "glass" }
    ],
    enemies: [
      { x: 460, y: 300, type: "alien", variant: "green" },
      { x: 700, y: 300, type: "alien", variant: "pink" },
      { x: 940, y: 300, type: "alien", variant: "beige" },
      { x: 620, y: 240, type: "alien", variant: "blue" },
      { x: 620, y: 80, type: "alien", variant: "green" }
    ]
  }
];
var runs = /* @__PURE__ */ new WeakMap();
function sfx(scene, key, volume = 0.35) {
  if (scene.cache.audio.exists(key)) {
    scene.sound.play(key, { volume });
  }
}
function boom(scene, x, y, scale = 0.8) {
  const fx = scene.add.image(x, y, "explosion").setDepth(20).setScale(scale * 0.35).setAngle(Phaser3.Math.Between(0, 359));
  scene.tweens.add({ targets: fx, scale, alpha: 0, duration: 400, ease: "Quad.out", onComplete: () => fx.destroy() });
}
function flashBg(scene, color = 16777215) {
  const cam = scene.cameras.main;
  const { width, height } = scene.scale;
  const f = scene.add.image(width / 2, height / 2, "explosion").setDepth(50).setDisplaySize(width, height).setOrigin(0.5).setAlpha(0.35);
  f.setTint(color);
  scene.tweens.add({ targets: f, alpha: 0, duration: 250, onComplete: () => f.destroy() });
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
  scene.tweens.add({ targets: t, alpha: 1, duration: 250, delay: 100 });
  scene.time.delayedCall(1150, () => {
    scene.tweens.add({ targets: t, alpha: 0, duration: 400, onComplete: () => t.destroy() });
  });
}
function readBest() {
  try {
    return Number(localStorage.getItem("crate_toppler_best")) || 0;
  } catch {
    return 0;
  }
}
function saveBest(score) {
  try {
    if (score > readBest()) localStorage.setItem("crate_toppler_best", String(score));
  } catch {
  }
}
async function setup(ctx) {
  const { scene } = ctx;
  ctx.state.score = 0;
  scene.cameras.main.setBackgroundColor("#0b0820");
  scene.add.tileSprite(0, 0, ctx.width, ctx.height, "background").setOrigin(0, 0).setDepth(-10);
  const structure = ctx.sys.structureSystem;
  const launcher = new LauncherSystem(scene, { slingX: SLING_X, slingY: SLING_Y, projectileKey: "projectile" });
  const hud = new HudUiSystem(scene, { width: ctx.width, height: ctx.height });
  structure.setLevels(LEVELS);
  structure.levelIndex = 0;
  const ground = scene.matter.add.image(ctx.width / 2, GROUND_Y2 + 30, "ground");
  if (ground && ground.body) {
    Phaser3.Physics.Matter.Matter.Body.setStatic(ground.body, true);
    ground.body.label = "ground";
  }
  ground.setScale(ctx.width / 70, 0.6);
  ground.setDepth(6);
  const matterWorld = scene.matter.world;
  matterWorld.on("collisionstart", (event) => {
    for (const pair of event.pairs) {
      const { bodyA, bodyB } = pair;
      const goA = bodyA.gameObject;
      const goB = bodyB.gameObject;
      if (!goA || !goB) {
        continue;
      }
      const isProjA = bodyA.label === "projectile" || goA.getData("isProjectile");
      const isProjB = bodyB.label === "projectile" || goB.getData("isProjectile");
      if (!isProjA && !isProjB) {
        continue;
      }
      let projBody = null;
      let otherBody = null;
      let otherGO;
      if (isProjA && !isProjB) {
        projBody = bodyA;
        otherBody = bodyB;
        otherGO = goB;
      } else if (isProjB && !isProjA) {
        projBody = bodyB;
        otherBody = bodyA;
        otherGO = goA;
      } else {
        continue;
      }
      if (!otherGO || !otherGO.active) {
        continue;
      }
      const relVelX = projBody.velocity.x - otherBody.velocity.x;
      const relVelY = projBody.velocity.y - otherBody.velocity.y;
      const impulse = Math.hypot(relVelX, relVelY);
      if (otherGO.getData("isEnemy")) {
        if (impulse > IMPACT_THRESHOLD) {
          sfx(scene, "sfx_hit", 0.25);
        }
        if (impulse > IMPACT_THRESHOLD + 2) {
          structure.killEnemy(otherGO);
          ctx.state.score = (ctx.state.score || 0) + 200;
          hud.setScore(ctx.state.score);
          boom(scene, otherGO.x, otherGO.y, 0.8);
          sfx(scene, "sfx_die", 0.2);
        }
        continue;
      }
      const bs = otherGO.getData("blockState");
      if (bs && impulse > IMPACT_THRESHOLD) {
        structure.damageBlock(otherGO, impulse);
        if (impulse > IMPACT_THRESHOLD + 3) {
          scene.cameras.main.shake(120, 4e-3);
        }
        flashBg(scene, 16777215);
      }
    }
  });
  const run = {
    scene,
    structure,
    launcher,
    hud,
    level: 0,
    shotsLeft: SHOTS_PER_LEVEL[0],
    score: 0,
    stars: 0,
    launched: false,
    over: false,
    levelStarting: false
  };
  runs.set(ctx, run);
  launcher.onLaunch = () => {
    run.shotsLeft -= 1;
    run.launched = true;
    hud.setShots(run.shotsLeft);
  };
  scene.input.keyboard?.once("keydown-R", () => {
    if (!run.over) {
      restartLevel(ctx);
    }
  });
  startLevel(ctx);
}
function startLevel(ctx) {
  const run = runs.get(ctx);
  if (!run) return;
  const { scene, structure, launcher, hud } = run;
  structure.levelIndex = run.level;
  structure.clearLevel();
  structure.buildLevel();
  launcher.resetProjectile();
  run.shotsLeft = SHOTS_PER_LEVEL[run.level] || 3;
  run.launched = false;
  run.over = false;
  run.levelStarting = true;
  hud.setLevel(run.level + 1, TOTAL_LEVELS);
  hud.setShots(run.shotsLeft);
  hud.setScore(ctx.state.score || 0);
  banner(scene, "LEVEL " + (run.level + 1) + (run.level === 0 ? "  \u2014  DRAG TO LAUNCH" : ""));
  sfx(scene, "sfx_select", 0.3);
  scene.time.delayedCall(1200, () => {
    run.levelStarting = false;
  });
}
function restartLevel(ctx) {
  startLevel(ctx);
}
function tick(ctx, time, delta) {
  const run = runs.get(ctx);
  if (!run || run.over) return;
  const { scene, structure, launcher, hud } = run;
  launcher.update(time, delta);
  structure.update(time, delta);
  if (run.levelStarting) return;
  if (run.launched && launcher.isProjectileStopped()) {
    const enemies = structure.getEnemies();
    if (enemies.length === 0) {
      run.over = true;
      run.stars = Math.min(3, Math.max(1, Math.ceil(run.shotsLeft / SHOTS_PER_LEVEL[run.level] * 3)));
      ctx.state.score = (ctx.state.score || 0) + run.level * 200 + run.shotsLeft * 100;
      hud.setScore(ctx.state.score);
      hud.setStars(run.stars);
      if (run.level >= TOTAL_LEVELS - 1) {
        saveBest(ctx.state.score || 0);
        sfx(scene, "sfx_win", 0.5);
        banner(scene, "VICTORY!", "#7dffb0");
        const stars = run.stars;
        scene.time.delayedCall(1500, () => {
          ctx.gameOver({ score: ctx.state.score || 0, won: true, message: "Crate Toppler!", stars });
        });
      } else {
        sfx(scene, "sfx_powerup", 0.3);
        banner(scene, "LEVEL CLEAR!", "#7dffb0");
        scene.time.delayedCall(1500, () => {
          run.level += 1;
          startLevel(ctx);
        });
      }
      return;
    }
    if (run.shotsLeft <= 0) {
      run.over = true;
      saveBest(ctx.state.score || 0);
      sfx(scene, "sfx_lose", 0.4);
      banner(scene, "OUT OF SHOTS!", "#ff8a8a");
      scene.time.delayedCall(1e3, () => {
        ctx.gameOver({ score: ctx.state.score || 0, won: false, message: "Out of shots!" });
      });
    }
  }
  structure.update(time, delta);
}
function teardown(ctx) {
  const run = runs.get(ctx);
  if (run) {
    run.over = true;
    run.launcher?.destroy();
    run.hud?.destroy();
  }
  runs.delete(ctx);
}
function applyKnobs(c) {
  const n = (v, lo, hi, d) => typeof v === "number" && isFinite(v) ? Math.min(hi, Math.max(lo, v)) : d;
  TOTAL_LEVELS = Math.round(n(c.levels, 1, 5, TOTAL_LEVELS));
  IMPACT_THRESHOLD = n(c.impactThreshold, 1, 10, IMPACT_THRESHOLD);
}

// conductor/skill_seeds/phaser__physics__small/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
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
    this.load.image("projectile", "asset_manifest/assets/downloaded/projectile/blue_alien.png");
    this.load.image("enemy_alien", "asset_manifest/assets/downloaded/enemy_alien/alien.png");
    this.load.image("slingshot", "asset_manifest/assets/downloaded/slingshot/sling.png");
    this.load.image("ground", "asset_manifest/assets/downloaded/ground/ground.png");
    this.load.image("background", "asset_manifest/assets/downloaded/background/bg.png");
    this.load.image("star_filled", "asset_manifest/assets/downloaded/star_filled/star.png");
    this.load.image("star_empty", "asset_manifest/assets/downloaded/star_empty/star_empty.png");
    this.load.image("explosion", "asset_manifest/assets/downloaded/explosion/explosion.png");
    this.load.image("trajectory_dot", "asset_manifest/assets/downloaded/trajectory_dot/dot.png");
    this.load.image("debris_wood", "asset_manifest/assets/downloaded/debris_wood/debris.png");
    this.load.image("debris_stone", "asset_manifest/assets/downloaded/debris_stone/debris.png");
    this.load.image("wood_small", "asset_manifest/assets/downloaded/wood_small/wood.png");
    this.load.image("wood_med", "asset_manifest/assets/downloaded/wood_med/wood.png");
    this.load.image("wood_large", "asset_manifest/assets/downloaded/wood_large/wood.png");
    this.load.image("wood_small_damaged", "asset_manifest/assets/downloaded/wood_small_damaged/wood_damaged.png");
    this.load.image("wood_med_damaged", "asset_manifest/assets/downloaded/wood_med_damaged/wood_damaged.png");
    this.load.image("wood_large_damaged", "asset_manifest/assets/downloaded/wood_large_damaged/wood_damaged.png");
    this.load.image("stone_small", "asset_manifest/assets/downloaded/stone_small/stone.png");
    this.load.image("stone_med", "asset_manifest/assets/downloaded/stone_med/stone.png");
    this.load.image("stone_large", "asset_manifest/assets/downloaded/stone_large/stone.png");
    this.load.image("stone_small_damaged", "asset_manifest/assets/downloaded/stone_small_damaged/stone_damaged.png");
    this.load.image("stone_med_damaged", "asset_manifest/assets/downloaded/stone_med_damaged/stone_damaged.png");
    this.load.image("stone_large_damaged", "asset_manifest/assets/downloaded/stone_large_damaged/stone_damaged.png");
    this.load.image("glass_small", "asset_manifest/assets/downloaded/glass_small/glass.png");
    this.load.image("glass_med", "asset_manifest/assets/downloaded/glass_med/glass.png");
    this.load.image("glass_large", "asset_manifest/assets/downloaded/glass_large/glass.png");
    this.load.image("glass_small_damaged", "asset_manifest/assets/downloaded/glass_small_damaged/glass_damaged.png");
    this.load.image("glass_med_damaged", "asset_manifest/assets/downloaded/glass_med_damaged/glass_damaged.png");
    this.load.image("glass_large_damaged", "asset_manifest/assets/downloaded/glass_large_damaged/glass_damaged.png");
    this.load.image("wood_square", "asset_manifest/assets/downloaded/element_wood/square.png");
    this.load.image("wood_square_damaged", "asset_manifest/assets/downloaded/element_wood/square_damaged.png");
    this.load.image("wood_plank_med", "asset_manifest/assets/downloaded/element_wood/plank_med.png");
    this.load.image("wood_plank_large", "asset_manifest/assets/downloaded/element_wood/plank_large.png");
    this.load.image("wood_post", "asset_manifest/assets/downloaded/element_wood/post.png");
    this.load.image("wood_plank_med_damaged", "asset_manifest/assets/downloaded/element_wood/plank_med_damaged.png");
    this.load.image("wood_plank_large_damaged", "asset_manifest/assets/downloaded/element_wood/plank_large_damaged.png");
    this.load.image("stone_square", "asset_manifest/assets/downloaded/element_stone/square.png");
    this.load.image("stone_square_damaged", "asset_manifest/assets/downloaded/element_stone/square_damaged.png");
    this.load.image("stone_plank_med", "asset_manifest/assets/downloaded/element_stone/plank_med.png");
    this.load.image("stone_plank_large", "asset_manifest/assets/downloaded/element_stone/plank_large.png");
    this.load.image("stone_post", "asset_manifest/assets/downloaded/element_stone/post.png");
    this.load.image("stone_plank_med_damaged", "asset_manifest/assets/downloaded/element_stone/plank_med_damaged.png");
    this.load.image("stone_plank_large_damaged", "asset_manifest/assets/downloaded/element_stone/plank_large_damaged.png");
    this.load.image("glass_square", "asset_manifest/assets/downloaded/element_glass/square.png");
    this.load.image("glass_square_damaged", "asset_manifest/assets/downloaded/element_glass/square_damaged.png");
    this.load.image("glass_plank_med", "asset_manifest/assets/downloaded/element_glass/plank_med.png");
    this.load.image("glass_plank_large", "asset_manifest/assets/downloaded/element_glass/plank_large.png");
    this.load.image("glass_post", "asset_manifest/assets/downloaded/element_glass/post.png");
    this.load.image("enemy_green", "asset_manifest/assets/downloaded/element_wood/enemy_green.png");
    this.load.image("enemy_pink", "asset_manifest/assets/downloaded/element_wood/enemy_pink.png");
    this.load.image("enemy_beige", "asset_manifest/assets/downloaded/element_wood/enemy_beige.png");
    this.load.image("enemy_blue", "asset_manifest/assets/downloaded/element_wood/enemy_blue.png");
    this.load.audio("sfx_launch", "asset_manifest/assets/downloaded/sfx_launch/launch.ogg");
    this.load.audio("sfx_release", "asset_manifest/assets/downloaded/sfx_release/release.ogg");
    this.load.audio("sfx_break", "asset_manifest/assets/downloaded/sfx_break/break.ogg");
    this.load.audio("sfx_hit", "asset_manifest/assets/downloaded/sfx_hit/hit.ogg");
    this.load.audio("sfx_die", "asset_manifest/assets/downloaded/sfx_die/die.ogg");
    this.load.audio("sfx_win", "asset_manifest/assets/downloaded/sfx_win/win.ogg");
    this.load.audio("sfx_lose", "asset_manifest/assets/downloaded/sfx_lose/lose.ogg");
    this.load.audio("sfx_select", "asset_manifest/assets/downloaded/sfx_select/select.ogg");
    this.load.audio("sfx_powerup", "asset_manifest/assets/downloaded/sfx_powerup/powerup.ogg");
    this.load.audio("sfx_music", "asset_manifest/assets/downloaded/sfx_music/music.ogg");
  }
  create() {
    applyKnobs(this.cache.json.get("config") || {});
    this.scene.start("main_menu");
  }
  update() {
  }
};

// conductor/skill_seeds/phaser__physics__small/units/integration_pass/integration_pass/scenes/MainMenuScene.ts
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
    const bg = this.add.tileSprite(0, 0, width, height, "background").setOrigin(0, 0);
    this.tweens.add({ targets: bg, tilePositionY: -512, duration: 14e3, repeat: -1 });
    const sling = this.add.image(width / 2, height * 0.6, "slingshot").setScale(1);
    const proj = this.add.image(width / 2 + 12, height * 0.6 - 8, "projectile").setScale(0.68);
    const trajectory = this.add.tileSprite(width / 2, height * 0.45, 8, 200, "trajectory_dot").setOrigin(0.5, 0).setAlpha(0.4);
    this.tweens.add({ targets: [sling, proj], y: "-=12", duration: 900, yoyo: true, repeat: -1, ease: "Sine.inOut" });
    this.tweens.add({ targets: trajectory, height: 260, duration: 1200, yoyo: true, repeat: -1, ease: "Sine.inOut" });
    this.add.text(width / 2, height * 0.22, (this.cache.json.get("config") || {}).title || "CRATE TOPPLER", {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "60px",
      color: "#7fd8ff",
      stroke: "#0b0820",
      strokeThickness: 10
    }).setOrigin(0.5);
    this.add.text(width / 2, height * 0.34, "Drag the ball back from the slingshot and release to topple the structures", {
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
    this.add.text(width / 2, height - 12, "Mouse: drag from ball   -   R: restart level   -   5 levels, 3 stars each", {
      fontFamily: "Arial, sans-serif",
      fontSize: "14px",
      color: "#c9d6e8",
      stroke: "#0b0820",
      strokeThickness: 3
    }).setOrigin(0.5, 1);
    this.add.text(width / 2, height * 0.82, "BEST " + this.readBest(), {
      fontFamily: "Arial, sans-serif",
      fontSize: "16px",
      color: "#c9d6e8",
      stroke: "#0b0820",
      strokeThickness: 3
    }).setOrigin(0.5);
    let started = false;
    const go = () => {
      if (started) return;
      started = true;
      if (this.cache.audio.exists("sfx_select")) {
        this.sound.play("sfx_select", { volume: 0.5 });
      }
      this.cameras.main.fadeOut(250);
      this.cameras.main.once("camerafadeoutcomplete", () => this.scene.start("game"));
    };
    this.input.keyboard?.once("keydown-SPACE", go);
    this.input.keyboard?.once("keydown-ENTER", go);
    this.input.once("pointerdown", go);
  }
  readBest() {
    try {
      return Number(localStorage.getItem("crate_toppler_best")) || 0;
    } catch {
      return 0;
    }
  }
  update() {
  }
};

// conductor/skill_seeds/phaser__physics__small/units/integration_pass/integration_pass/scenes/GameScene.ts
import Phaser6 from "phaser";
var OVERLAYS = [];
var GameScene = class extends Phaser6.Scene {
  constructor() {
    super({ key: "game", physics: { matter: {} } });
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
      if (!s || s.sys.settings.status >= Phaser6.Scenes.RUNNING) {
        return res();
      }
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
    teardown(this.ctx);
    for (const s of Object.values(this.ctx?.sys || {})) {
      try {
        s && typeof s.destroy === "function" && s.destroy();
      } catch (e) {
      }
    }
  }
};

// conductor/skill_seeds/phaser__physics__small/units/integration_pass/integration_pass/scenes/GameOverScene.ts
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
    this.add.tileSprite(0, 0, width, height, "background").setOrigin(0, 0).setAlpha(0.7);
    const head = data.message || (won ? "Level Clear!" : "Game Over");
    this.add.text(width / 2, height * 0.28, head, {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "52px",
      color: won ? "#7dffb0" : "#ff8a8a",
      stroke: "#0b0820",
      strokeThickness: 9
    }).setOrigin(0.5);
    const stars = data.stars ?? (won ? 1 : 0);
    const starY = height * 0.42;
    const starScale = 1;
    for (let i = 0; i < 3; i++) {
      const key = i < stars ? "star_filled" : "star_empty";
      this.add.image(width / 2 - 60 + i * 50, starY, key).setScale(starScale);
    }
    this.add.text(width / 2 - 55, height * 0.5, "SCORE " + (data.score ?? 0), {
      fontFamily: "Arial, sans-serif",
      fontSize: "30px",
      color: "#ffe47a",
      stroke: "#0b0820",
      strokeThickness: 5
    }).setOrigin(0, 0.5);
    let best = 0;
    try {
      best = Number(localStorage.getItem("crate_toppler_best")) || 0;
    } catch {
    }
    const bestScore = Math.max(best, data.score ?? 0);
    try {
      if ((data.score ?? 0) > best) localStorage.setItem("crate_toppler_best", String(data.score ?? 0));
    } catch {
    }
    this.add.text(width / 2, height * 0.58, "BEST " + bestScore, {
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

// conductor/skill_seeds/phaser__physics__small/units/integration_pass/integration_pass/main.ts
var config = {
  type: Phaser8.AUTO,
  parent: "game",
  width: 960,
  height: 540,
  backgroundColor: "#1d2b53",
  pixelArt: true,
  physics: { default: "arcade", arcade: { gravity: { x: 0, y: 0 }, debug: false }, matter: { gravity: { x: 0, y: 1 }, enableSleeping: true, debug: false } },
  scale: { mode: Phaser8.Scale.FIT, autoCenter: Phaser8.Scale.CENTER_BOTH },
  scene: [PreloaderScene, MainMenuScene, GameScene, GameOverScene]
};
var game = new Phaser8.Game(config);
window.game = game;
var main_default = game;
export {
  main_default as default
};
