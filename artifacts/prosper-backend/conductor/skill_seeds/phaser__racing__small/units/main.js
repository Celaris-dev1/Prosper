var __defProp = Object.defineProperty;
var __defNormalProp = (obj, key, value) => key in obj ? __defProp(obj, key, { enumerable: true, configurable: true, writable: true, value }) : obj[key] = value;
var __publicField = (obj, key, value) => __defNormalProp(obj, typeof key !== "symbol" ? key + "" : key, value);

// conductor/skill_seeds/phaser__racing__small/units/integration_pass/integration_pass/main.ts
import Phaser8 from "phaser";

// conductor/skill_seeds/phaser__racing__small/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
import Phaser4 from "phaser";

// conductor/skill_seeds/phaser__racing__small/units/ai_driver/AiDriver.ts
import Phaser from "phaser";
var AiDriver = class {
  constructor(options) {
    __publicField(this, "scene");
    __publicField(this, "car");
    __publicField(this, "body");
    __publicField(this, "track");
    __publicField(this, "textureKey");
    __publicField(this, "maxSpeed");
    __publicField(this, "aggression");
    __publicField(this, "skill");
    __publicField(this, "waypoints");
    __publicField(this, "waypointIndex");
    __publicField(this, "destroyed", false);
    __publicField(this, "targetCar", null);
    __publicField(this, "rubberBandBoost", 0);
    __publicField(this, "raceActive", false);
    __publicField(this, "currentSpeed", 0);
    __publicField(this, "accel", 120);
    __publicField(this, "brakeAccel", 200);
    __publicField(this, "maxAngToTarget", 35 * Math.PI / 180);
    const { scene, track, texture = "car_red_1", maxSpeed = 200, aggression = 0.8, skill = 0.7, startPosition, waypointOffset = 0 } = options;
    this.scene = scene;
    this.track = track;
    this.textureKey = texture;
    this.maxSpeed = maxSpeed;
    this.aggression = aggression;
    this.skill = skill;
    if (!scene.textures.exists(texture)) {
      throw new Error(`Texture "${texture}" is not loaded.`);
    }
    const start = startPosition || track.getStartPosition();
    this.car = scene.physics.add.image(start.x, start.y, texture);
    this.car.setDepth(5);
    this.car.setOrigin(0.5, 0.5);
    this.car.setRotation(start.rotation);
    this.car.setScale(0.5);
    this.body = this.car.body;
    this.body.setCircle(Math.max(this.car.width, this.car.height) * 0.42, 0, 0);
    this.body.setCollideWorldBounds(false);
    this.body.setDrag(0.85);
    this.body.setVelocity(0, 0);
    const allWps = track.getWaypoints();
    this.waypoints = allWps;
    let bestIdx = 0;
    if (this.waypoints.length > 0) {
      let bestDist = Infinity;
      for (let i = 0; i < this.waypoints.length; i++) {
        const wp = this.waypoints[i];
        if (!wp) continue;
        const d = Math.hypot(wp.x - start.x, wp.y - start.y);
        if (d < bestDist) {
          bestDist = d;
          bestIdx = i;
        }
      }
      this.waypointIndex = (bestIdx + 1) % this.waypoints.length;
    } else {
      this.waypointIndex = 0;
    }
    if (this.waypoints.length < 2) {
      this.waypoints.push({ x: start.x, y: start.y });
      this.waypoints.push({ x: start.x + 100, y: start.y });
      this.waypointIndex = 1;
    }
    scene.events.once(Phaser.Scenes.Events.SHUTDOWN, this.destroy, this);
    scene.events.once(Phaser.Scenes.Events.DESTROY, this.destroy, this);
  }
  setPlayerTarget(target) {
    this.targetCar = target;
  }
  setRaceActive(active) {
    this.raceActive = active;
  }
  update(dt) {
    if (this.destroyed || !this.car.active) return;
    if (!this.raceActive) {
      this.body.setVelocity(0, 0);
      this.currentSpeed = 0;
      return;
    }
    if (this.waypoints.length < 2) return;
    const n = this.waypoints.length;
    const idx = this.waypointIndex % n;
    const target = this.waypoints[idx];
    const nextTarget = this.waypoints[(idx + 1) % n];
    const nextNext = this.waypoints[(idx + 2) % n];
    if (!target || !nextTarget) return;
    const dx = target.x - this.car.x;
    const dy = target.y - this.car.y;
    const dist = Math.hypot(dx, dy);
    let lx = target.x, ly = target.y;
    if (dist < 96 && nextTarget) {
      const t = Math.min(1, (96 - dist) / 96);
      lx = target.x + (nextTarget.x - target.x) * t;
      ly = target.y + (nextTarget.y - target.y) * t;
    }
    const desiredAngle = Math.atan2(ly - this.car.y, lx - this.car.x);
    const forwardAngle = this.car.rotation - Math.PI / 2;
    let angToTarget = Math.abs((desiredAngle - forwardAngle + Math.PI) % (Math.PI * 2) - Math.PI);
    let targetRotation = desiredAngle + Math.PI / 2;
    let rotDiff = (targetRotation - this.car.rotation + Math.PI * 3) % (Math.PI * 2) - Math.PI;
    this.car.rotation += rotDiff * 0.09 * (0.5 + this.skill);
    let targetSpeed = this.maxSpeed * (0.8 + this.skill * 0.3);
    const cornerFactor = 1 - Math.min(1, Math.max(0, angToTarget - this.maxAngToTarget) / (Math.PI / 2 - this.maxAngToTarget));
    targetSpeed *= cornerFactor;
    if (nextTarget && nextNext) {
      const a1 = Math.atan2(dy, dx);
      const a2 = Math.atan2(nextNext.y - nextTarget.y, nextNext.x - nextTarget.x);
      const turnDelta = Math.abs((a2 - a1 + Math.PI) % (Math.PI * 2) - Math.PI);
      if (turnDelta > this.maxAngToTarget) {
        const sharpness = Math.min(1, (turnDelta - this.maxAngToTarget) / (Math.PI / 2 - this.maxAngToTarget));
        targetSpeed *= 0.4 + 0.6 * (1 - sharpness);
      }
    }
    if (this.targetCar) {
      const pdx = this.targetCar.x - this.car.x;
      const pdy = this.targetCar.y - this.car.y;
      const pDist = Math.hypot(pdx, pdy);
      if (pDist > 300) {
        targetSpeed *= 1 + this.aggression * 0.15;
      }
    }
    const step = Math.min(dt / 16.67, 2);
    if (targetSpeed > this.currentSpeed) {
      this.currentSpeed = Math.min(targetSpeed, this.currentSpeed + this.accel * step);
    } else {
      this.currentSpeed = Math.max(targetSpeed, this.currentSpeed - this.brakeAccel * step);
    }
    this.currentSpeed = Phaser.Math.Linear(this.currentSpeed, targetSpeed, 0.04 * step);
    const vx = Math.cos(forwardAngle) * this.currentSpeed;
    const vy = Math.sin(forwardAngle) * this.currentSpeed;
    this.body.velocity.x = vx;
    this.body.velocity.y = vy;
    if (this.rubberBandBoost > 0) {
      this.body.velocity.x += Math.cos(forwardAngle) * this.rubberBandBoost;
      this.body.velocity.y += Math.sin(forwardAngle) * this.rubberBandBoost;
      this.rubberBandBoost *= 0.92;
    }
    if (dist < 48) {
      this.waypointIndex = (this.waypointIndex + 1) % n;
    }
  }
  boost(durationMs) {
    this.rubberBandBoost = this.maxSpeed * 0.6;
  }
  destroy() {
    if (this.destroyed) return;
    this.destroyed = true;
    this.car.destroy();
  }
};

// conductor/skill_seeds/phaser__racing__small/units/car_controller/CarController.ts
import Phaser2 from "phaser";
var CarController = class {
  constructor(options) {
    __publicField(this, "scene");
    __publicField(this, "sprite");
    __publicField(this, "body");
    __publicField(this, "isPlayer");
    __publicField(this, "maxSpeed");
    __publicField(this, "cursors");
    __publicField(this, "keys");
    __publicField(this, "textureKey");
    __publicField(this, "acceleration");
    __publicField(this, "braking");
    __publicField(this, "steering");
    __publicField(this, "grip");
    __publicField(this, "offRoadMultiplier");
    __publicField(this, "driftParticles", null);
    __publicField(this, "driftEmitters", []);
    __publicField(this, "driftActive", false);
    __publicField(this, "driftStartTime", 0);
    __publicField(this, "lapComplete", false);
    __publicField(this, "speedBoostUntil", 0);
    __publicField(this, "destroyed", false);
    const { scene, x, y, texture = "car_red_1", maxSpeed = 220, acceleration = 180, braking = 220, steering = 160, grip = 0.96, offRoadMultiplier = 0.55, isPlayer = false } = options;
    this.scene = scene;
    this.textureKey = texture;
    this.maxSpeed = maxSpeed;
    this.acceleration = acceleration;
    this.braking = braking;
    this.steering = steering;
    this.grip = grip;
    this.offRoadMultiplier = offRoadMultiplier;
    this.isPlayer = isPlayer;
    if (!scene.textures.exists(texture)) {
      throw new Error(`Texture "${texture}" is not loaded.`);
    }
    this.sprite = scene.physics.add.image(x, y, texture);
    this.sprite.setDepth(5);
    this.sprite.setOrigin(0.5, 0.5);
    this.body = this.sprite.body;
    this.body.setCircle(Math.max(this.sprite.width, this.sprite.height) * 0.42, 0, 0);
    this.body.setCollideWorldBounds(false);
    this.body.setDrag(1 - grip, 1 - grip);
    this.cursors = scene.input.keyboard.createCursorKeys();
    this.keys = scene.input.keyboard.addKeys("W,A,S,D,UP,DOWN,LEFT,RIGHT");
    if (scene.textures.exists("dust_particle")) {
      try {
        const mgr = scene.add.particles("dust_particle");
        if (mgr) {
          this.driftParticles = mgr;
          for (let i = 0; i < 2; i++) {
            const em = mgr.createEmitter({
              x: 0,
              y: 0,
              speed: { min: 20, max: 80 },
              angle: { min: 0, max: 360 },
              scale: { start: 0.5, end: 0 },
              alpha: { start: 0.6, end: 0 },
              lifespan: 200,
              blendMode: "ADD",
              on: false
            });
            this.driftEmitters.push(em);
          }
        }
      } catch (e) {
      }
    }
    scene.events.once(Phaser2.Scenes.Events.SHUTDOWN, this.destroy, this);
    scene.events.once(Phaser2.Scenes.Events.DESTROY, this.destroy, this);
  }
  update(dt) {
    if (this.destroyed || !this.sprite.active) return;
    const elapsed = Math.min(dt, 33);
    const input = this.isPlayer ? this.readInput() : { forward: false, reverse: false, left: false, right: false };
    const onRoad = this.getRoadFactor() >= 0.5;
    const speedMultiplier = onRoad ? 1 : this.offRoadMultiplier;
    const currentSpeed = new Phaser2.Math.Vector2(this.body.velocity.x, this.body.velocity.y).length();
    const maxVel = this.maxSpeed * speedMultiplier;
    const angle = this.sprite.rotation - Math.PI / 2;
    if (input.forward) {
      const ax = Math.cos(angle) * this.acceleration * (elapsed / 16.67) * speedMultiplier;
      const ay = Math.sin(angle) * this.acceleration * (elapsed / 16.67) * speedMultiplier;
      this.body.velocity.x = Phaser2.Math.Clamp(this.body.velocity.x + ax, -maxVel, maxVel);
      this.body.velocity.y = Phaser2.Math.Clamp(this.body.velocity.y + ay, -maxVel, maxVel);
    } else if (input.reverse) {
      const ax = Math.cos(angle) * (-this.acceleration * 0.6) * (elapsed / 16.67);
      const ay = Math.sin(angle) * (-this.acceleration * 0.6) * (elapsed / 16.67);
      this.body.velocity.x = Phaser2.Math.Linear(this.body.velocity.x, 0, Math.min(1, this.braking * elapsed / 1667));
      this.body.velocity.y = Phaser2.Math.Linear(this.body.velocity.y, 0, Math.min(1, this.braking * elapsed / 1667));
      this.body.velocity.x += ax;
      this.body.velocity.y += ay;
    } else {
      this.body.velocity.x = Phaser2.Math.Linear(this.body.velocity.x, 0, Math.min(1, this.braking * elapsed / 1667));
      this.body.velocity.y = Phaser2.Math.Linear(this.body.velocity.y, 0, Math.min(1, this.braking * elapsed / 1667));
    }
    this.body.setMaxVelocity(maxVel, maxVel);
    const steerInput = input.left ? -1 : input.right ? 1 : 0;
    if (steerInput !== 0 && currentSpeed > 40) {
      const steerFactor = this.steering * (currentSpeed / this.maxSpeed) * (elapsed / 16.67) * 0.03;
      this.sprite.rotation += steerInput * steerFactor;
      const drift = Math.abs(steerInput) * (currentSpeed / this.maxSpeed) * 0.6;
      this.setDrift(drift > 0.3);
    } else {
      this.body.angularVelocity = 0;
    }
    if (!input.forward && !input.reverse && currentSpeed < 10) {
      if (currentSpeed > 0.01) {
        this.sprite.rotation = new Phaser2.Math.Vector2(this.body.velocity.x, this.body.velocity.y).angle() + Math.PI / 2;
      }
    }
    if (this.driftParticles && this.driftEmitters.length) {
      const emitting = this.driftActive && currentSpeed > 60;
      this.driftEmitters.forEach((em) => {
        em.setOn(emitting);
        if (emitting) {
          em.setPosition(this.sprite.x, this.sprite.y);
        }
      });
    }
    if (this.scene.time.now < this.speedBoostUntil) {
      this.sprite.setTint(16776960);
    } else {
      this.sprite.clearTint();
    }
  }
  readInput() {
    const w = this.cursors.up?.isDown || this.keys.W?.isDown || this.keys.UP?.isDown;
    const a = this.cursors.left?.isDown || this.keys.A.isDown || this.keys.LEFT.isDown;
    const s = this.cursors.down?.isDown || this.keys.S.isDown || this.keys.DOWN.isDown;
    const d = this.cursors.right?.isDown || this.keys.D.isDown || this.keys.RIGHT.isDown;
    return { forward: !!w, reverse: !!s, left: !!a, right: !!d };
  }
  getRoadFactor() {
    const cb = this._roadFactorCallback;
    return cb ? cb() : 1;
  }
  setDrift(active) {
    if (active && !this.driftActive) {
      this.driftActive = true;
      this.driftStartTime = this.scene.time.now;
    } else if (!active) {
      this.driftActive = false;
    }
  }
  boostSpeed(durationMs) {
    this.speedBoostUntil = this.scene.time.now + durationMs;
  }
  setRoadFactorCallback(cb) {
    this._roadFactorCallback = cb;
  }
  getSpeed() {
    return new Phaser2.Math.Vector2(this.body.velocity.x, this.body.velocity.y).length();
  }
  destroy() {
    if (this.destroyed) return;
    this.destroyed = true;
    this.driftEmitters.forEach((em) => em.stop());
    if (this.driftParticles) this.driftParticles.destroy();
    this.sprite.destroy();
  }
  get isDrifting() {
    return this.driftActive;
  }
  get driftStartTimeMs() {
    return this.driftStartTime;
  }
};

// conductor/skill_seeds/phaser__racing__small/units/track_system/TrackSystem.ts
import Phaser3 from "phaser";
var TS = 128;
var CORNER_TEX = "road_corner_tl";
var STRAIGHT_H_TEX = "road_straight_h";
var STRAIGHT_V_TEX = "road_straight_v";
var FINISH_H_TEX = "road_finish_h";
var GRASS_TEX = "grass_tile";
var GRASS_VAR_TEX = "grass_var";
var ROAD_CHARS = /* @__PURE__ */ new Set(["-", "|", "S", "a", "b", "c", "d"]);
function tileForChar(ch) {
  switch (ch) {
    case ".":
      return { tex: GRASS_TEX, rot: 0 };
    case "-":
      return { tex: STRAIGHT_H_TEX, rot: 0 };
    case "|":
      return { tex: STRAIGHT_V_TEX, rot: 0 };
    case "S":
      return { tex: FINISH_H_TEX, rot: 0 };
    case "a":
      return { tex: CORNER_TEX, rot: 0 };
    case "b":
      return { tex: CORNER_TEX, rot: 90 };
    case "c":
      return { tex: CORNER_TEX, rot: 180 };
    case "d":
      return { tex: CORNER_TEX, rot: 270 };
    default:
      return null;
  }
}
function isRoad(ch) {
  return ROAD_CHARS.has(ch);
}
var TRACK1_MAP = [
  "..................",
  ".a------S-----b...",
  ".|............|...",
  ".|............|...",
  ".|............|...",
  ".|............|...",
  ".d------------c...",
  ".................."
];
var TRACK2_MAP = [
  "....................",
  ".a-------b..........",
  ".|.......|..........",
  ".|.......d-------b..",
  ".|...............|..",
  ".|...............|..",
  ".d-----S---------c..",
  "...................."
];
var TRACK3_MAP = [
  ".....................",
  ".a-----b.....a-----b.",
  ".|.....|.....|.....|.",
  ".|.....d-----c.....|.",
  ".|.................|.",
  ".d--------S--------c.",
  "....................."
];
var ALL_TRACKS = [TRACK1_MAP, TRACK2_MAP, TRACK3_MAP];
var MAP_H = ALL_TRACKS[0].length;
var MAP_W = Math.max(...ALL_TRACKS.map((t) => Math.max(...t.map((r) => r.length))));
function getMapWidth(trackMap) {
  return Math.max(...trackMap.map((r) => r.length));
}
function getMapHeight(trackMap) {
  return trackMap.length;
}
function charAt(trackMap, x, y) {
  if (y < 0 || y >= trackMap.length) return ".";
  const row = trackMap[y];
  if (x < 0 || x >= row.length) return ".";
  return row[x];
}
function traceRoadLoop(trackMap) {
  const mw = getMapWidth(trackMap);
  const mh = getMapHeight(trackMap);
  let sx = -1, sy = -1;
  for (let y = 0; y < mh; y++) {
    for (let x = 0; x < mw; x++) {
      if (charAt(trackMap, x, y) === "S") {
        sx = x;
        sy = y;
      }
    }
  }
  if (sx < 0 || sy < 0) return [];
  let dx = 1, dy = 0;
  let cx = sx, cy = sy;
  const pts = [];
  const center = (x, y) => ({ x: x * TS + TS / 2, y: y * TS + TS / 2 });
  pts.push(center(cx, cy));
  const visited = /* @__PURE__ */ new Set();
  visited.add(`${cx},${cy}`);
  let safety = 1e3;
  while (safety-- > 0) {
    let nx = cx + dx, ny = cy + dy;
    if (isRoad(charAt(trackMap, nx, ny))) {
      cx = nx;
      cy = ny;
    } else {
      const rdx = -dy, rdy = dx;
      nx = cx + rdx;
      ny = cy + rdy;
      if (isRoad(charAt(trackMap, nx, ny))) {
        dx = rdx;
        dy = rdy;
        cx = nx;
        cy = ny;
      } else {
        const lx = dy, ly = -dx;
        nx = cx + lx;
        ny = cy + ly;
        if (isRoad(charAt(trackMap, nx, ny))) {
          dx = lx;
          dy = ly;
          cx = nx;
          cy = ny;
        } else {
          break;
        }
      }
    }
    const key = `${cx},${cy}`;
    if (visited.has(key)) {
      break;
    }
    visited.add(key);
    pts.push(center(cx, cy));
  }
  if (pts.length > 0) {
    pts.push(pts[0]);
  }
  return pts;
}
function findStartTile(trackMap) {
  const mw = getMapWidth(trackMap);
  const mh = getMapHeight(trackMap);
  for (let y = 0; y < mh; y++) {
    for (let x = 0; x < mw; x++) {
      if (charAt(trackMap, x, y) === "S") return { x, y };
    }
  }
  return null;
}
function getStartDirection(trackMap, sx, sy) {
  if (isRoad(charAt(trackMap, sx + 1, sy))) return { dx: 1, dy: 0 };
  if (isRoad(charAt(trackMap, sx - 1, sy))) return { dx: -1, dy: 0 };
  if (isRoad(charAt(trackMap, sx, sy + 1))) return { dx: 0, dy: 1 };
  return { dx: 0, dy: -1 };
}
function getPreStartTiles(trackMap, sx, sy) {
  const dir = getStartDirection(trackMap, sx, sy);
  const bx = sx - dir.dx;
  const by = sy - dir.dy;
  const bx2 = sx - 2 * dir.dx;
  const by2 = sy - 2 * dir.dy;
  const result = [];
  if (isRoad(charAt(trackMap, bx, by))) result.push({ x: bx, y: by });
  if (isRoad(charAt(trackMap, bx2, by2))) result.push({ x: bx2, y: by2 });
  return result;
}
function directionToRotation(dx, dy) {
  if (dx > 0) return Math.PI / 2;
  if (dy > 0) return Math.PI;
  if (dx < 0) return -Math.PI / 2;
  return 0;
}
var TrackSystem = class {
  constructor(scene, options = {}) {
    __publicField(this, "scene");
    __publicField(this, "mapWidth");
    __publicField(this, "mapHeight");
    __publicField(this, "tileSize", TS);
    __publicField(this, "mapPixelWidth");
    __publicField(this, "mapPixelHeight");
    __publicField(this, "checkpoints", []);
    __publicField(this, "checkpointLayers", []);
    __publicField(this, "centerLine");
    __publicField(this, "startPosition", { x: 0, y: 0, rotation: 0 });
    __publicField(this, "trackMap");
    __publicField(this, "background");
    __publicField(this, "roadTileSprites", []);
    __publicField(this, "roadChars");
    __publicField(this, "barriers");
    __publicField(this, "cones");
    __publicField(this, "trees", []);
    __publicField(this, "finishLine");
    __publicField(this, "checkpointSprites", []);
    __publicField(this, "startTiles");
    __publicField(this, "startRotation");
    __publicField(this, "lapsCompleted", 0);
    __publicField(this, "nextCheckpointIndex", 0);
    __publicField(this, "raceStarted", false);
    __publicField(this, "countdownText", null);
    __publicField(this, "destroyed", false);
    this.scene = scene;
    const trackIndex = options.trackIndex ?? 0;
    const idx = Math.max(0, Math.min(trackIndex, ALL_TRACKS.length - 1));
    this.trackMap = ALL_TRACKS[idx];
    this.mapWidth = getMapWidth(this.trackMap);
    this.mapHeight = getMapHeight(this.trackMap);
    this.mapPixelWidth = this.mapWidth * TS;
    this.mapPixelHeight = this.mapHeight * TS;
    this.roadChars = [];
    for (let y = 0; y < this.mapHeight; y++) {
      const row = [];
      for (let x = 0; x < this.mapWidth; x++) {
        row.push(charAt(this.trackMap, x, y));
      }
      this.roadChars.push(row);
    }
    scene.physics.world.setBounds(0, 0, this.mapPixelWidth, this.mapPixelHeight);
    this.background = scene.add.tileSprite(0, 0, this.mapPixelWidth, this.mapPixelHeight, GRASS_TEX).setOrigin(0).setDepth(-10);
    this.background.setTileScale(TS / 128, TS / 128);
    this.centerLine = traceRoadLoop(this.trackMap);
    const sTile = findStartTile(this.trackMap);
    if (sTile) {
      this.startTiles = getPreStartTiles(this.trackMap, sTile.x, sTile.y);
      const dir = getStartDirection(this.trackMap, sTile.x, sTile.y);
      this.startRotation = directionToRotation(dir.dx, dir.dy);
      this.startPosition = {
        x: this.startTiles[1] ? this.startTiles[1].x * TS + TS / 2 : sTile.x * TS + TS / 2,
        y: this.startTiles[1] ? this.startTiles[1].y * TS + TS / 2 : sTile.y * TS + TS / 2,
        rotation: this.startRotation
      };
    } else {
      this.startTiles = [];
      this.startRotation = Math.PI / 2;
    }
    this.renderRoadTiles();
    this.barriers = scene.physics.add.staticGroup();
    this.cones = scene.physics.add.staticGroup();
    this.generateBarriers();
    this.generateTrees();
    this.generateCones();
    const finishX = sTile ? sTile.x * TS + TS / 2 : 0;
    const finishY = sTile ? sTile.y * TS + TS / 2 : 0;
    this.finishLine = scene.add.image(finishX, finishY, FINISH_H_TEX).setDepth(15).setScale(TS / 128);
    this.generateCheckpoints();
    scene.events.once(Phaser3.Scenes.Events.SHUTDOWN, () => this.destroy(), this);
    scene.events.once(Phaser3.Scenes.Events.DESTROY, () => this.destroy(), this);
  }
  renderRoadTiles() {
    for (let y = 0; y < this.mapHeight; y++) {
      for (let x = 0; x < this.mapWidth; x++) {
        const ch = this.roadChars[y][x];
        if (isRoad(ch)) {
          const tx = x * TS + TS / 2;
          const ty = y * TS + TS / 2;
          const tileDef = tileForChar(ch) || tileForChar("-");
          if (!tileDef) continue;
          const img = this.scene.add.image(tx, ty, tileDef.tex).setDepth(-8);
          img.setScale(TS / 128);
          img.setRotation(tileDef.rot * Math.PI / 180);
          this.roadTileSprites.push(img);
        }
      }
    }
  }
  generateBarriers() {
    for (let y = 0; y < this.mapHeight; y++) {
      for (let x = 0; x < this.mapWidth; x++) {
        const ch = this.roadChars[y][x];
        if (isRoad(ch)) continue;
        const above = y > 0 && isRoad(charAt(this.trackMap, x, y - 1));
        const below = y < this.mapHeight - 1 && isRoad(charAt(this.trackMap, x, y + 1));
        const left = x > 0 && isRoad(charAt(this.trackMap, x - 1, y));
        const right = x < this.mapWidth - 1 && isRoad(charAt(this.trackMap, x + 1, y));
        if (above || below || left || right) {
          const bx = x * TS + TS / 2;
          const by = y * TS + TS / 2;
          const b = this.barriers.create(bx, by, "barrier");
          b.setDepth(4);
          b.setScale(0.4);
          const body = b.body;
          if (body) body.setSize(50, 20, true);
        }
      }
    }
  }
  generateTrees() {
    for (let y = 0; y < this.mapHeight; y++) {
      for (let x = 0; x < this.mapWidth; x++) {
        if (this.roadChars[y][x] === "." && Math.random() < 0.08) {
          const wx = x * TS + TS / 2;
          const wy = y * TS + TS / 2;
          const tex = Math.random() < 0.2 ? GRASS_VAR_TEX : GRASS_TEX;
          const t = this.scene.add.image(wx, wy, tex).setDepth(3).setScale(0.5);
          this.trees.push(t);
        }
      }
    }
  }
  generateCones() {
    for (let y = 0; y < this.mapHeight; y++) {
      for (let x = 0; x < this.mapWidth; x++) {
        if (this.roadChars[y][x] === "." && Math.random() < 0.04) {
          const wx = x * TS + TS / 2;
          const wy = y * TS + TS / 2;
          const c = this.cones.create(wx, wy, "cone");
          c.setDepth(4);
          c.setScale(0.8);
          const body = c.body;
          if (body) body.setCircle(18);
        }
      }
    }
  }
  generateCheckpoints() {
    for (let i = 0; i < this.centerLine.length; i += 4) {
      const pt = this.centerLine[i];
      if (!pt) continue;
      const wp = { x: pt.x, y: pt.y, radius: 120 };
      this.checkpoints.push(wp);
      const img = this.scene.add.image(wp.x, wp.y, "checkpoint").setDepth(12).setScale(0.3).setAlpha(0.4);
      this.checkpointSprites.push(img);
    }
  }
  startCountdown(onComplete) {
    const { width, height } = this.scene.scale;
    this.countdownText = this.scene.add.text(width / 2, height * 0.38, "3", {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "80px",
      color: "#ffe47a",
      stroke: "#000",
      strokeThickness: 8
    }).setOrigin(0.5).setDepth(60);
    this.countdownText.setAlpha(0.6);
    this.scene.tweens.add({
      targets: this.countdownText,
      alpha: 0,
      duration: 400,
      yoyo: true,
      repeat: 2,
      onComplete: () => {
        if (this.countdownText) this.countdownText.destroy();
        this.countdownText = null;
        this.raceStarted = true;
        this.lapsCompleted = 0;
        this.nextCheckpointIndex = 1;
        onComplete();
      }
    });
    this.scene.time.delayedCall(500, () => {
      if (this.countdownText) this.countdownText.setText("2");
    });
    this.scene.time.delayedCall(1e3, () => {
      if (this.countdownText) this.countdownText.setText("1");
    });
    this.scene.time.delayedCall(1500, () => {
      if (this.countdownText) this.countdownText.setText("GO");
    });
  }
  updateCheckpoint(car, onLapComplete2) {
    if (!this.checkpoints.length || !this.raceStarted) return;
    const cp = this.checkpoints[this.nextCheckpointIndex];
    if (!cp) return;
    const dx = car.x - cp.x, dy = car.y - cp.y;
    if (Math.hypot(dx, dy) < cp.radius) {
      this.nextCheckpointIndex++;
      if (this.nextCheckpointIndex >= this.checkpoints.length) {
        this.lapsCompleted++;
        this.nextCheckpointIndex = 1;
        this.finishLine.setAlpha(0.3);
        this.scene.tweens.add({ targets: this.finishLine, alpha: 1, duration: 300 });
        if (this.lapsCompleted >= 3) {
          this.raceStarted = false;
          onLapComplete2?.();
        }
      }
    }
  }
  getTileAt(worldX, worldY) {
    const tx = Math.floor(worldX / TS);
    const ty = Math.floor(worldY / TS);
    if (tx < 0 || tx >= this.mapWidth || ty < 0 || ty >= this.mapHeight) return 0;
    return isRoad(this.roadChars[ty][tx]) ? 1 : 0;
  }
  getWaypointCount() {
    return this.centerLine.length;
  }
  getWaypointAt(index) {
    return index >= 0 && index < this.centerLine.length ? this.centerLine[index] : null;
  }
  getWaypoints() {
    return this.centerLine.slice();
  }
  getStartPosition() {
    return this.startPosition;
  }
  getStartGridPositions(count) {
    const positions = [];
    if (this.startTiles.length === 0) return positions;
    const front = this.startTiles[0];
    const back = this.startTiles[1] || this.startTiles[0];
    const layout = [
      { tile: back, side: -1 },
      // back-left
      { tile: back, side: 1 },
      // back-right
      { tile: front, side: -1 },
      // front-left
      { tile: front, side: 1 }
      // front-right
    ];
    let fx = front.x - back.x, fy = front.y - back.y;
    if (fx === 0 && fy === 0) {
      fx = Math.round(Math.cos(this.startRotation));
      fy = Math.round(Math.sin(this.startRotation));
    }
    const len = Math.hypot(fx, fy) || 1;
    fx /= len;
    fy /= len;
    const sx = -fy, sy = fx;
    for (let i = 0; i < count && i < layout.length; i++) {
      const slot = layout[i];
      if (!slot.tile) continue;
      const tx = slot.tile.x * TS + TS / 2;
      const ty = slot.tile.y * TS + TS / 2;
      positions.push({
        x: tx + sx * slot.side * 26,
        y: ty + sy * slot.side * 26,
        rotation: this.startRotation
      });
    }
    return positions;
  }
  get lapCount() {
    return this.lapsCompleted;
  }
  get raceActive() {
    return this.raceStarted;
  }
  resetRace() {
    this.raceStarted = false;
    this.lapsCompleted = 0;
    this.nextCheckpointIndex = 1;
    this.finishLine.setAlpha(0);
  }
  destroy() {
    if (this.destroyed) return;
    this.destroyed = true;
    this.barriers.destroy();
    this.cones.destroy();
    this.trees.forEach((t) => t.destroy());
    this.checkpointSprites.forEach((s) => s.destroy());
    this.roadTileSprites.forEach((s) => s.destroy());
    this.finishLine.destroy();
  }
};

// conductor/skill_seeds/phaser__racing__small/units/integration_pass/integration_pass/systems.ts
function createSystems(scene) {
  const sys = {};
  try {
    sys.trackSystem = new TrackSystem(scene);
  } catch (e) {
    console.error("[systems] TrackSystem failed", e);
  }
  return sys;
}
var SIBLING_SCENES = {};

// conductor/skill_seeds/phaser__racing__small/units/integration_pass/integration_pass/glue.ts
var TRACKS = 3;
var LAPS = 3;
var PLAYER_SCALE = 0.5;
var AI_COUNT = 3;
var ENGINE_VOLUME = 0.25;
var CRASH_VOLUME = 0.35;
var PLAYER_MAX_SPEED = 280;
var runs = /* @__PURE__ */ new WeakMap();
function sfx(scene, key, volume = 0.3) {
  if (scene.cache.audio.exists(key)) scene.sound.play(key, { volume });
}
function formatTime(ms) {
  const total = Math.max(0, Math.floor(ms / 1e3));
  const m = Math.floor(total / 60);
  const s = total % 60;
  return m + ":" + String(s).padStart(2, "0");
}
function readBest() {
  try {
    return Number(localStorage.getItem("turbo_circuit_best")) || 0;
  } catch {
    return 0;
  }
}
function saveBest(score) {
  try {
    if (score > readBest()) localStorage.setItem("turbo_circuit_best", String(score));
  } catch {
  }
}
async function setup(ctx) {
  const { scene, width, height } = ctx;
  const track = ctx.sys.trackSystem;
  ctx.state.trackIndex = ctx.state.trackIndex ?? 0;
  ctx.state.lap = 1;
  ctx.state.position = 1;
  scene.cameras.main.setBounds(0, 0, track.mapPixelWidth, track.mapPixelHeight);
  scene.cameras.main.setZoom(1);
  const startPositions = track.getStartGridPositions(AI_COUNT + 1);
  const playerStartPos = track.getStartPosition();
  const startX = playerStartPos.x;
  const startY = playerStartPos.y;
  const startRotation = playerStartPos.rotation;
  const pc = new CarController({
    scene,
    x: startX,
    y: startY,
    texture: "player_car",
    maxSpeed: PLAYER_MAX_SPEED,
    acceleration: 450,
    braking: 260,
    steering: 300,
    grip: 0.96,
    offRoadMultiplier: 0.45,
    isPlayer: true
  });
  pc.sprite.setTexture("player_car").setScale(PLAYER_SCALE);
  pc.sprite.setDepth(6);
  pc.sprite.setRotation(startRotation);
  pc.sprite.setCollideWorldBounds(true);
  pc.sprite.body.setCircle(Math.max(pc.sprite.width, pc.sprite.height) * 0.42, 0, 0);
  const actualCar = pc.sprite;
  pc.setRoadFactorCallback(() => track.getTileAt(actualCar.x, actualCar.y));
  const aiDrivers = [];
  const aiCars = [];
  const aiTextures = ["ai_car", "ai_car2", "ai_car3"];
  const aiSpeeds = [238, 252, 266];
  for (let i = 0; i < AI_COUNT; i++) {
    const tex = aiTextures[i] || "ai_car";
    const pos = startPositions[i + 1];
    const ai = new AiDriver({
      scene,
      track,
      texture: tex,
      maxSpeed: aiSpeeds[i],
      aggression: 0.8 - i * 0.15,
      skill: 0.6 + i * 0.1,
      startPosition: { x: pos.x, y: pos.y, rotation: pos.rotation },
      waypointOffset: i * 15
    });
    ai.setPlayerTarget(actualCar);
    aiDrivers.push(ai);
    aiCars.push(ai.car);
  }
  track.startCountdown(() => {
    const r = runs.get(ctx);
    if (!r) return;
    r.raceStart = scene.time.now;
    r.countdownUntil = 0;
    r.lastCheckpointTime = scene.time.now;
    for (const ai of r.aiDrivers) {
      ai.setRaceActive(true);
    }
  });
  const crashCb = () => {
    sfx(scene, "sfx_crash", CRASH_VOLUME);
  };
  track.barriers.children.iterate((b) => {
    if (b && b.body) {
      const img = b;
      scene.physics.add.collider(actualCar, img, crashCb);
    }
  });
  track.cones.children.iterate((c) => {
    if (c && c.body) {
      const img = c;
      scene.physics.add.collider(actualCar, img, crashCb);
    }
  });
  for (const ai of aiDrivers) {
    scene.physics.add.collider(actualCar, ai.car, crashCb);
    track.barriers.children.iterate((b) => {
      if (b && b.body) scene.physics.add.collider(ai.car, b);
    });
  }
  const engineSound = scene.sound.add("sfx_engine", { loop: true, volume: ENGINE_VOLUME });
  engineSound.play();
  const { width: cw, height: ch } = scene.scale;
  const hudLap = scene.add.text(16, 12, "LAP 1/" + LAPS, {
    fontFamily: "Arial Black, Arial, sans-serif",
    fontSize: "22px",
    color: "#ffffff",
    stroke: "#000",
    strokeThickness: 4
  }).setDepth(30).setScrollFactor(0);
  const hudPosition = scene.add.text(width - 16, 12, "1st", {
    fontFamily: "Arial Black, Arial, sans-serif",
    fontSize: "22px",
    color: "#ffffff",
    stroke: "#000",
    strokeThickness: 4
  }).setDepth(30).setOrigin(1, 0).setScrollFactor(0);
  const hudTimer = scene.add.text(16, 42, "0:00", {
    fontFamily: "Arial, sans-serif",
    fontSize: "18px",
    color: "#c9d6e8",
    stroke: "#000",
    strokeThickness: 3
  }).setDepth(30).setScrollFactor(0);
  const hudBestLap = scene.add.text(width - 16, 42, "BEST " + formatTime(readBest()), {
    fontFamily: "Arial, sans-serif",
    fontSize: "18px",
    color: "#c9d6e8",
    stroke: "#000",
    strokeThickness: 3
  }).setDepth(30).setOrigin(1, 0).setScrollFactor(0);
  const minimap = scene.add.renderTexture(16, height - 112, 112, 96).setDepth(30).setScrollFactor(0);
  const minimapBg = scene.add.image(16, height - 112, "hud_minimap").setDepth(29).setOrigin(0).setScrollFactor(0).setScale(0.3).setAlpha(0.3);
  const run = {
    scene,
    trackIndex: ctx.state.trackIndex,
    track,
    player: pc,
    actualCar,
    aiDrivers,
    aiCars,
    skidMarks: null,
    camera: scene.cameras.main,
    hudLap,
    hudPosition,
    hudTimer,
    hudBestLap,
    minimap,
    minimapBg,
    minimapScale: 112 / track.mapPixelWidth,
    raceStart: 0,
    countdownUntil: 0,
    bestLap: readBest(),
    lastCheckpointTime: 0,
    raceOver: false,
    won: false,
    rank: 0,
    engineSound
  };
  runs.set(ctx, run);
  ctx.state.score = 0;
  refreshHud(ctx);
  scene.cameras.main.startFollow(actualCar, false, 0.1, 0.1);
}
function refreshHud(ctx) {
  const run = runs.get(ctx);
  if (!run) return;
  const lap = Math.min(run.track.lapCount + 1, LAPS);
  run.hudLap.setText("LAP " + lap + "/" + LAPS);
  const players = [{ car: run.actualCar, progress: getCarProgress(run.actualCar, run.track) }];
  for (const ai of run.aiDrivers) {
    players.push({ car: ai.car, progress: getCarProgress(ai.car, run.track) });
  }
  players.sort((a, b) => b.progress - a.progress);
  const pos = players.findIndex((p) => p.car === run.actualCar) + 1;
  run.rank = pos;
  const posText = ["1st", "2nd", "3rd", "4th"][pos - 1] || String(pos) + "th";
  run.hudPosition.setText(posText);
  if (run.raceStart > 0 && run.countdownUntil === 0 && !run.raceOver) {
    run.hudTimer.setText(formatTime(ctx.scene.time.now - run.raceStart));
  }
}
function getCarProgress(car, track) {
  const wpCount = track.checkpoints.length;
  if (wpCount < 2) return 0;
  let bestProgress = 0;
  for (let i = 0; i < wpCount; i++) {
    const wp = track.checkpoints[i];
    if (!wp) continue;
    const dx = car.x - wp.x, dy = car.y - wp.y;
    const dist = Math.hypot(dx, dy);
    if (dist < wp.radius * 1.5) {
      bestProgress = Math.max(bestProgress, i + 1 + (wpCount - i - 1) * (1 - Math.min(1, dist / wp.radius)));
      break;
    }
  }
  return bestProgress;
}
function banner(scene, text, color = "#7cfc00") {
  const { width, height } = scene.scale;
  const t = scene.add.text(width / 2, height * 0.38, text, {
    fontFamily: "Arial Black, Arial, sans-serif",
    fontSize: "44px",
    color,
    stroke: "#000",
    strokeThickness: 8
  }).setOrigin(0.5).setDepth(40).setAlpha(0);
  scene.tweens.add({ targets: t, alpha: { from: 0, to: 1 }, y: -20, duration: 250, yoyo: true, repeat: 2, hold: 300, onComplete: () => {
    if (t.destroy) t.destroy();
  } });
}
function tick(ctx, time, delta) {
  const run = runs.get(ctx);
  if (!run) return;
  const { scene } = ctx;
  if (run.raceOver) return;
  const raceLive = run.raceStart > 0;
  run.player.update(delta);
  if (raceLive) {
    for (const ai of run.aiDrivers) ai.update(delta);
  }
  run.track.updateCheckpoint(
    { x: run.actualCar.x, y: run.actualCar.y, rotation: run.actualCar.rotation },
    () => onLapComplete(ctx)
  );
  if (run.countdownUntil > 0 && time >= run.countdownUntil) {
    run.countdownUntil = 0;
    run.raceStart = time;
    if (run.track.raceActive) {
      run.lastCheckpointTime = time;
    }
  }
  refreshHud(ctx);
  if (run.track.raceActive && run.track.lapCount >= LAPS) {
    finishRace(ctx, run.rank <= 3 ? "win" : "lose");
  }
  const cam = run.camera;
  if (run.actualCar.active) {
    cam.centerOn(run.actualCar.x, run.actualCar.y);
  }
  minimapDraw(ctx);
}
function minimapDraw(ctx) {
  const run = runs.get(ctx);
  if (!run || !run.minimap) return;
  const ms = run.minimapScale;
  const rt = run.minimap;
  rt.clear();
  const ts = run.track.tileSize;
  for (let y = 0; y < run.track.mapHeight; y++) {
    for (let x = 0; x < run.track.mapWidth; x++) {
      const tile = run.track.getTileAt(x * ts, y * ts);
      if (tile >= 1) {
        rt.draw(x * ts * ms, y * ts * ms, "road_straight_v", void 0, 0, 0, ts * ms / 128 * 0.3);
      }
    }
  }
  const dotScale = 0.1;
  rt.draw(run.actualCar.x * ms, run.actualCar.y * ms, "player_car", void 0, 0, 0, dotScale);
  for (const ai of run.aiDrivers) {
    rt.draw(ai.car.x * ms, ai.car.y * ms, ai.textureKey || "ai_car", void 0, 0, 0, dotScale);
  }
}
function onLapComplete(ctx) {
  const run = runs.get(ctx);
  if (!run || run.raceOver) return;
  const lapTime = ctx.scene.time.now - run.lastCheckpointTime;
  if (lapTime > 1e3) {
    if (run.bestLap === 0 || lapTime < run.bestLap) {
      run.bestLap = lapTime;
      run.hudBestLap.setText("BEST " + formatTime(lapTime));
      saveBest(lapTime);
    }
    ctx.state.score = lapTime;
  }
  run.lastCheckpointTime = ctx.scene.time.now;
  banner(ctx.scene, "LAP " + (run.track.lapCount + 1) + "/" + LAPS);
}
function finishRace(ctx, result) {
  const run = runs.get(ctx);
  if (!run || run.raceOver) return;
  run.raceOver = true;
  run.won = result === "win";
  run.track.resetRace();
  if (run.engineSound) run.engineSound.stop();
  if (run.won && run.trackIndex + 1 < TRACKS) {
    banner(ctx.scene, "TRACK " + (run.trackIndex + 1) + " COMPLETE!", "#7cfc00");
    ctx.scene.time.delayedCall(1200, () => {
      ctx.scene.scene.start("game", { trackIndex: run.trackIndex + 1 });
    });
  } else {
    if (run.won) {
      banner(ctx.scene, "CHAMPION!", "#7cfc00");
    } else {
      banner(ctx.scene, "FINISHED " + rankText(run.rank), "#ffe47a");
    }
    ctx.scene.time.delayedCall(1200, () => {
      ctx.gameOver({ score: ctx.state.score, won: run.won, message: run.won ? "Champion!" : "Finished " + rankText(run.rank) });
    });
  }
}
function rankText(rank) {
  return ["1st", "2nd", "3rd", "4th"][rank - 1] || String(rank) + "th";
}
function applyKnobs(c) {
  const n = (v, lo, hi, d) => typeof v === "number" && isFinite(v) ? Math.min(hi, Math.max(lo, v)) : d;
  LAPS = Math.round(n(c.laps, 1, 9, LAPS));
  AI_COUNT = Math.round(n(c.aiCount, 0, 3, AI_COUNT));
  TRACKS = Math.round(n(c.tracks, 1, 3, TRACKS));
}

// conductor/skill_seeds/phaser__racing__small/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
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
    this.load.image("player_car", "asset_manifest/assets/downloaded/player_car/car_blue_1.png");
    this.load.image("ai_car", "asset_manifest/assets/downloaded/ai_car/car_red_1.png");
    this.load.image("ai_car2", "asset_manifest/assets/downloaded/ai_car2/car_yellow_1.png");
    this.load.image("ai_car3", "asset_manifest/assets/downloaded/ai_car3/car_black_1.png");
    this.load.image("background", "asset_manifest/assets/downloaded/background/land_grass11.png");
    this.load.image("road_straight_v", "asset_manifest/assets/downloaded/road_straight_v/road_asphalt01.png");
    this.load.image("road_straight_h", "asset_manifest/assets/downloaded/road_straight_h/road_asphalt02.png");
    this.load.image("road_corner_tl", "asset_manifest/assets/downloaded/road_corner_tl/road_asphalt05.png");
    this.load.image("road_finish_h", "asset_manifest/assets/downloaded/road_finish_h/road_asphalt43.png");
    this.load.image("grass_tile", "asset_manifest/assets/downloaded/grass_tile/land_grass11.png");
    this.load.image("grass_var", "asset_manifest/assets/downloaded/grass_tile/land_grass04.png");
    this.load.image("checkpoint", "asset_manifest/assets/downloaded/checkpoint/arrow_white.png");
    this.load.image("barrier", "asset_manifest/assets/downloaded/barrier/barrier_red_race.png");
    this.load.image("cone", "asset_manifest/assets/downloaded/cone/cone_straight.png");
    this.load.image("skid_particle", "asset_manifest/assets/downloaded/skid_particle/skidmark_long_1.png");
    this.load.image("dust_particle", "asset_manifest/assets/downloaded/dust_particle/tires_white.png");
    this.load.image("finish_flag", "asset_manifest/assets/downloaded/finish_flag/arrow_yellow.png");
    this.load.image("hud_position", "asset_manifest/assets/downloaded/hud_position/arrow_white.png");
    this.load.image("hud_lap", "asset_manifest/assets/downloaded/hud_lap/car_blue_small_1.png");
    this.load.image("hud_timer", "asset_manifest/assets/downloaded/hud_timer/arrow_white.png");
    this.load.image("hud_minimap", "asset_manifest/assets/downloaded/hud_minimap/arrow_white.png");
    this.load.image("hud_best_lap", "asset_manifest/assets/downloaded/hud_best_lap/arrow_white.png");
    this.load.audio("sfx_engine", "asset_manifest/assets/downloaded/sfx_engine/drop_001.ogg");
    this.load.audio("sfx_crash", "asset_manifest/assets/downloaded/sfx_crash/click_001.ogg");
    this.load.audio("sfx_horn", "asset_manifest/assets/downloaded/sfx_horn/click_002.ogg");
    this.load.audio("sfx_select", "asset_manifest/assets/downloaded/sfx_select/select_001.ogg");
  }
  create() {
    applyKnobs(this.cache.json.get("config") || {});
    this.scene.start("main_menu");
  }
  update() {
  }
};

// conductor/skill_seeds/phaser__racing__small/units/integration_pass/integration_pass/scenes/MainMenuScene.ts
import Phaser5 from "phaser";
var MainMenuScene = class extends Phaser5.Scene {
  constructor() {
    super("main_menu");
  }
  preload() {
  }
  create() {
    const { width, height } = this.scale;
    this.cameras.main.setBackgroundColor("#1d3a1d");
    const bg = this.add.tileSprite(0, 0, width, height, "background").setOrigin(0, 0);
    const player = this.add.image(width * 0.12, height * 0.78, "player_car").setScale(0.6);
    this.tweens.add({ targets: player, y: "-=10", duration: 900, yoyo: true, repeat: -1, ease: "Sine.inOut" });
    [["ai_car", "car_red_1", width * 0.88, height * 0.78], ["ai_car2", "car_yellow_1", width * 0.82, height * 0.68], ["ai_car3", "car_black_1", width * 0.88, height * 0.62]].forEach(([tex, key, fx, fy], i) => {
      const e = this.add.image(fx, fy, tex).setScale(0.5);
      this.tweens.add({ targets: e, x: "+=24", duration: 1400 + i * 200, yoyo: true, repeat: -1, ease: "Sine.inOut" });
    });
    this.add.text(width / 2, height * 0.22, (this.cache.json.get("config") || {}).title || "TURBO CIRCUIT", {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "60px",
      color: "#7cfc00",
      stroke: "#1d3a1d",
      strokeThickness: 10
    }).setOrigin(0.5);
    this.add.text(width / 2, height * 0.35, "Three tracks. Three laps. First to the finish wins.", {
      fontFamily: "Arial, sans-serif",
      fontSize: "18px",
      color: "#ffffff",
      stroke: "#1d3a1d",
      strokeThickness: 4
    }).setOrigin(0.5);
    const prompt = this.add.text(width / 2, height * 0.48, "PRESS SPACE OR CLICK TO START", {
      fontFamily: "Arial, sans-serif",
      fontSize: "24px",
      color: "#ffe47a",
      stroke: "#1d3a1d",
      strokeThickness: 5
    }).setOrigin(0.5);
    this.tweens.add({ targets: prompt, alpha: 0.35, duration: 600, yoyo: true, repeat: -1 });
    this.add.text(width / 2, height - 12, "Arrows / WASD to drive   -   Hold UP to accelerate   -   LEFT/RIGHT to steer", {
      fontFamily: "Arial, sans-serif",
      fontSize: "14px",
      color: "#c9d6e8",
      stroke: "#1d3a1d",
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

// conductor/skill_seeds/phaser__racing__small/units/integration_pass/integration_pass/scenes/GameScene.ts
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
  create(data) {
    this.ready = false;
    this.ended = false;
    this.trackIndex = data?.trackIndex ?? 0;
    this.laps = data?.laps ?? 0;
    const sys = createSystems(this, this.trackIndex);
    this.ctx = {
      scene: this,
      sys,
      state: { score: 0, trackIndex: data?.trackIndex ?? 0 },
      width: this.scale.width,
      height: this.scale.height,
      siblingScenes: SIBLING_SCENES,
      gameOver: (data2 = {}) => this.finish("game_over", data2),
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

// conductor/skill_seeds/phaser__racing__small/units/integration_pass/integration_pass/scenes/GameOverScene.ts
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
    this.cameras.main.setBackgroundColor("#1d3a1d");
    this.add.tileSprite(0, 0, width, height, "background").setOrigin(0, 0).setScale(0.5).setAlpha(0.7);
    const head = data.message || (won ? "CHAMPION!" : "YOU FINISHED");
    this.add.text(width / 2, height * 0.28, head, {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "52px",
      color: won ? "#7cfc00" : "#ffe47a",
      stroke: "#1d3a1d",
      strokeThickness: 9
    }).setOrigin(0.5);
    this.add.image(width / 2 - 80, height * 0.47, "finish_flag").setScale(0.6);
    this.add.text(width / 2 - 55, height * 0.47, "LAPS " + (data.score ?? 3), {
      fontFamily: "Arial, sans-serif",
      fontSize: "30px",
      color: "#ffe47a",
      stroke: "#1d3a1d",
      strokeThickness: 5
    }).setOrigin(0, 0.5);
    let best = 0;
    try {
      best = Number(localStorage.getItem("turbo_circuit_best")) || 0;
    } catch {
    }
    this.add.text(width / 2, height * 0.57, "BEST " + Math.max(best, data.score ?? 0), {
      fontFamily: "Arial, sans-serif",
      fontSize: "18px",
      color: "#c9d6e8",
      stroke: "#1d3a1d",
      strokeThickness: 3
    }).setOrigin(0.5);
    const prompt = this.add.text(width / 2, height * 0.72, won ? "PRESS SPACE OR CLICK TO CONTINUE" : "PRESS SPACE OR CLICK TO RETRY", {
      fontFamily: "Arial, sans-serif",
      fontSize: "20px",
      color: "#ffffff",
      stroke: "#1d3a1d",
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

// conductor/skill_seeds/phaser__racing__small/units/integration_pass/integration_pass/main.ts
var config = {
  type: Phaser8.AUTO,
  parent: "game",
  width: 960,
  height: 540,
  backgroundColor: "#1d2b53",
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
