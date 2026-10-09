var __defProp = Object.defineProperty;
var __defNormalProp = (obj, key, value) => key in obj ? __defProp(obj, key, { enumerable: true, configurable: true, writable: true, value }) : obj[key] = value;
var __publicField = (obj, key, value) => __defNormalProp(obj, typeof key !== "symbol" ? key + "" : key, value);

// conductor/skill_seeds/phaser__racing__small/units/integration_pass/integration_pass/main.ts
import Phaser9 from "phaser";

// conductor/skill_seeds/phaser__racing__small/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
import Phaser5 from "phaser";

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
import Phaser4 from "phaser";

// conductor/skill_seeds/phaser__racing__small/units/track_system/TrackArt.ts
import Phaser3 from "phaser";
function rng(seed) {
  let s = seed >>> 0;
  return () => {
    s = s + 1831565813 >>> 0;
    let t = s;
    t = Math.imul(t ^ t >>> 15, t | 1);
    t ^= t + Math.imul(t ^ t >>> 7, t | 61);
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}
function makeCanvas(scene, key, w, h) {
  if (scene.textures.exists(key)) scene.textures.remove(key);
  const tex = scene.textures.createCanvas(key, Math.max(1, Math.round(w)), Math.max(1, Math.round(h)));
  if (!tex) throw new Error("canvas texture failed: " + key);
  const ctx = tex.getContext();
  return { tex, ctx, canvas: tex.getCanvas() };
}
function smooth(tex) {
  try {
    tex.setFilter(Phaser3.Textures.FilterMode.LINEAR);
  } catch {
  }
}
function wrapped(size, x, y, fn) {
  for (const ox of [-size, 0, size]) for (const oy of [-size, 0, size]) fn(x + ox, y + oy);
}
function radial(ctx, x, y, r, inner, outer) {
  const g = ctx.createRadialGradient(x, y, 0, x, y, r);
  g.addColorStop(0, inner);
  g.addColorStop(1, outer);
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.arc(x, y, r, 0, Math.PI * 2);
  ctx.fill();
}
function genGrass(scene) {
  const S = 256, r = rng(11);
  const { ctx, tex } = makeCanvas(scene, "tr_grass_tile", S, S);
  ctx.fillStyle = "#4f9440";
  ctx.fillRect(0, 0, S, S);
  for (let i = 0; i < 46; i++) {
    const x = r() * S, y = r() * S, rad = 16 + r() * 44;
    const light = r() < 0.45;
    wrapped(S, x, y, (X, Y) => radial(ctx, X, Y, rad, light ? `rgba(160,210,100,${0.1 + r() * 0.08})` : `rgba(24,70,20,${0.12 + r() * 0.1})`, "rgba(0,0,0,0)"));
  }
  const blades = ["#3a7a2a", "#5aa03c", "#6fb44b", "#2c6322", "#86c862", "#4a8f34"];
  for (let i = 0; i < 1500; i++) {
    const x = r() * S, y = r() * S, len = 5 + r() * 10, lean = (r() - 0.5) * 7;
    ctx.strokeStyle = blades[i % blades.length];
    ctx.lineWidth = 1 + r() * 0.8;
    wrapped(S, x, y, (X, Y) => {
      ctx.beginPath();
      ctx.moveTo(X, Y);
      ctx.quadraticCurveTo(X + lean * 0.3, Y - len * 0.6, X + lean, Y - len);
      ctx.stroke();
    });
  }
  for (let i = 0; i < 260; i++) {
    const x = r() * S, y = r() * S;
    ctx.fillStyle = r() < 0.5 ? "rgba(20,50,15,0.5)" : "rgba(180,230,120,0.35)";
    wrapped(S, x, y, (X, Y) => ctx.fillRect(X, Y, 1.5, 1.5));
  }
  for (let i = 0; i < 38; i++) {
    const x = r() * S, y = r() * S;
    const c = ["#fff6c8", "#ffffff", "#ffd6e6", "#ffe066"][i % 4];
    wrapped(S, x, y, (X, Y) => {
      ctx.fillStyle = c;
      ctx.beginPath();
      ctx.arc(X, Y, 1.6, 0, Math.PI * 2);
      ctx.fill();
    });
  }
  tex.refresh();
  smooth(tex);
}
function genAsphalt(scene) {
  const S = 256, r = rng(23);
  const { ctx, tex } = makeCanvas(scene, "tr_asphalt_tile", S, S);
  ctx.fillStyle = "#4b4f58";
  ctx.fillRect(0, 0, S, S);
  for (let i = 0; i < 30; i++) {
    const x = r() * S, y = r() * S, rad = 20 + r() * 50;
    wrapped(S, x, y, (X, Y) => radial(ctx, X, Y, rad, r() < 0.5 ? "rgba(255,255,255,0.05)" : "rgba(0,0,0,0.10)", "rgba(0,0,0,0)"));
  }
  for (let i = 0; i < 3400; i++) {
    const x = r() * S, y = r() * S, a = 0.05 + r() * 0.16;
    ctx.fillStyle = r() < 0.55 ? `rgba(255,255,255,${a})` : `rgba(0,0,0,${a + 0.08})`;
    const sz = r() < 0.9 ? 1 : 2;
    wrapped(S, x, y, (X, Y) => ctx.fillRect(X, Y, sz, sz));
  }
  for (let i = 0; i < 40; i++) {
    const x = r() * S, y = r() * S, len = 6 + r() * 14;
    ctx.strokeStyle = `rgba(255,255,255,${0.04 + r() * 0.05})`;
    ctx.lineWidth = 1;
    wrapped(S, x, y, (X, Y) => {
      ctx.beginPath();
      ctx.moveTo(X, Y);
      ctx.lineTo(X + len, Y + (r() - 0.5));
      ctx.stroke();
    });
  }
  tex.refresh();
  smooth(tex);
}
function shadowEllipse(ctx, x, y, rx, ry, a = 0.33) {
  ctx.fillStyle = `rgba(0,0,0,${a})`;
  ctx.beginPath();
  ctx.ellipse(x, y, rx, ry, 0, 0, Math.PI * 2);
  ctx.fill();
}
function genTree(scene, key, pal, seed) {
  const S = 112, c = S / 2, r = rng(seed);
  const { ctx, tex } = makeCanvas(scene, key, S, S);
  shadowEllipse(ctx, c + 9, c + 11, 42, 34, 0.35);
  const blobs = [{ x: c, y: c, rad: 34 }];
  for (let i = 0; i < 7; i++) {
    const a = i / 7 * Math.PI * 2 + r() * 0.6;
    const d = 16 + r() * 10;
    blobs.push({ x: c + Math.cos(a) * d, y: c + Math.sin(a) * d, rad: 17 + r() * 8 });
  }
  for (const b of blobs) radial(ctx, b.x, b.y, b.rad + 2, pal[0], "rgba(0,0,0,0)");
  for (const b of blobs) {
    const g = ctx.createRadialGradient(b.x - b.rad * 0.35, b.y - b.rad * 0.4, b.rad * 0.1, b.x, b.y, b.rad);
    g.addColorStop(0, pal[2]);
    g.addColorStop(0.65, pal[1]);
    g.addColorStop(1, pal[0]);
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(b.x, b.y, b.rad, 0, Math.PI * 2);
    ctx.fill();
  }
  for (let i = 0; i < 9; i++) {
    const b = blobs[1 + i % 7];
    ctx.fillStyle = `rgba(230,255,190,${0.25 + r() * 0.2})`;
    ctx.beginPath();
    ctx.arc(b.x - b.rad * 0.35 + r() * 4, b.y - b.rad * 0.4 + r() * 4, 2.2 + r() * 2, 0, Math.PI * 2);
    ctx.fill();
  }
  tex.refresh();
}
function genBush(scene) {
  const S = 72, c = S / 2, r = rng(41);
  const { ctx, tex } = makeCanvas(scene, "tr_bush", S, S);
  shadowEllipse(ctx, c + 5, c + 6, 27, 22, 0.3);
  const pal = ["#2d6b26", "#4c9a3a", "#7cc257"];
  const blobs = [{ x: c, y: c, rad: 22 }, { x: c - 12, y: c + 4, rad: 14 }, { x: c + 11, y: c + 2, rad: 15 }, { x: c + 2, y: c - 10, rad: 13 }];
  for (const b of blobs) {
    const g = ctx.createRadialGradient(b.x - b.rad * 0.3, b.y - b.rad * 0.35, 1, b.x, b.y, b.rad);
    g.addColorStop(0, pal[2]);
    g.addColorStop(0.6, pal[1]);
    g.addColorStop(1, pal[0]);
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(b.x, b.y, b.rad, 0, Math.PI * 2);
    ctx.fill();
  }
  for (let i = 0; i < 6; i++) {
    ctx.fillStyle = `rgba(20,50,15,${0.35 + r() * 0.2})`;
    ctx.beginPath();
    ctx.arc(c - 18 + r() * 36, c - 14 + r() * 32, 1.5 + r() * 1.5, 0, Math.PI * 2);
    ctx.fill();
  }
  tex.refresh();
}
function genRock(scene) {
  const S = 72, c = S / 2, r = rng(53);
  const { ctx, tex } = makeCanvas(scene, "tr_rock", S, S);
  shadowEllipse(ctx, c + 5, c + 7, 26, 18, 0.38);
  const pts = [];
  for (let i = 0; i < 9; i++) {
    const a = i / 9 * Math.PI * 2;
    const rad = 18 + r() * 7;
    pts.push({ x: c + Math.cos(a) * rad, y: c + Math.sin(a) * rad * 0.8 });
  }
  ctx.beginPath();
  pts.forEach((p, i) => i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y));
  ctx.closePath();
  const g = ctx.createLinearGradient(c - 18, c - 16, c + 18, c + 16);
  g.addColorStop(0, "#b9bfc6");
  g.addColorStop(0.5, "#848b93");
  g.addColorStop(1, "#4e545c");
  ctx.fillStyle = g;
  ctx.fill();
  ctx.strokeStyle = "#3a3f45";
  ctx.lineWidth = 2;
  ctx.stroke();
  ctx.fillStyle = "rgba(255,255,255,0.35)";
  ctx.beginPath();
  ctx.ellipse(c - 5, c - 6, 6, 3, -0.5, 0, Math.PI * 2);
  ctx.fill();
  tex.refresh();
}
function drawTyre(ctx, x, y, rad) {
  shadowEllipse(ctx, x + 3, y + 4, rad, rad, 0.35);
  ctx.fillStyle = "#17181b";
  ctx.beginPath();
  ctx.arc(x, y, rad, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = "#2f3237";
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.arc(x, y, rad * 0.78, 0, Math.PI * 2);
  ctx.stroke();
  ctx.fillStyle = "#5b5f66";
  ctx.beginPath();
  ctx.arc(x, y, rad * 0.42, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "#2a2d31";
  ctx.beginPath();
  ctx.arc(x, y, rad * 0.2, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = "rgba(255,255,255,0.12)";
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.arc(x, y, rad * 0.95, Math.PI * 1.1, Math.PI * 1.6);
  ctx.stroke();
}
function genTyreStack(scene) {
  const { ctx, tex } = makeCanvas(scene, "tr_tyres", 84, 64);
  drawTyre(ctx, 26, 26, 17);
  drawTyre(ctx, 58, 30, 17);
  drawTyre(ctx, 40, 46, 17);
  tex.refresh();
}
function genTyreWall(scene) {
  const { ctx, tex } = makeCanvas(scene, "tr_wall", 210, 62);
  for (let i = 0; i < 5; i++) {
    drawTyre(ctx, 24 + i * 40, 31 + (i % 2 ? 2 : -1), 22);
  }
  tex.refresh();
}
function genSmoke(scene) {
  const { ctx, tex } = makeCanvas(scene, "tr_smoke", 64, 64);
  radial(ctx, 32, 32, 31, "rgba(255,255,255,0.9)", "rgba(255,255,255,0)");
  tex.refresh();
  smooth(tex);
}
function genSkid(scene) {
  const { ctx, tex } = makeCanvas(scene, "tr_skid", 30, 14);
  ctx.fillStyle = "rgba(10,10,12,0.8)";
  ctx.beginPath();
  ctx.ellipse(15, 7, 13, 4.6, 0, 0, Math.PI * 2);
  ctx.fill();
  tex.refresh();
}
function genBoostPad(scene) {
  const S = 64, c = S / 2;
  const { ctx, tex } = makeCanvas(scene, "tr_boost", S, S);
  ctx.shadowColor = "#7cfc00";
  ctx.shadowBlur = 14;
  ctx.fillStyle = "rgba(20,60,20,0.85)";
  ctx.beginPath();
  ctx.moveTo(8, 16);
  ctx.arcTo(8, 8, 16, 8, 8);
  ctx.lineTo(S - 16, 8);
  ctx.arcTo(S - 8, 8, S - 8, 16, 8);
  ctx.lineTo(S - 8, S - 16);
  ctx.arcTo(S - 8, S - 8, S - 16, S - 8, 8);
  ctx.lineTo(16, S - 8);
  ctx.arcTo(8, S - 8, 8, S - 16, 8);
  ctx.closePath();
  ctx.fill();
  ctx.shadowBlur = 0;
  ctx.lineWidth = 6;
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  for (const off of [6, -6]) {
    ctx.strokeStyle = off > 0 ? "#c8ff5a" : "#7cfc00";
    ctx.beginPath();
    ctx.moveTo(c - 13, c + 4 + off);
    ctx.lineTo(c, c - 9 + off);
    ctx.lineTo(c + 13, c + 4 + off);
    ctx.stroke();
  }
  tex.refresh();
  smooth(tex);
}
function genDot(scene) {
  const { ctx, tex } = makeCanvas(scene, "tr_dot", 16, 16);
  ctx.fillStyle = "#ffffff";
  ctx.beginPath();
  ctx.arc(8, 8, 7, 0, Math.PI * 2);
  ctx.fill();
  tex.refresh();
}
function genFinish(scene) {
  const S = 128;
  const { ctx, tex } = makeCanvas(scene, "tr_finish", S, S);
  const sq = 16;
  for (let row = 0; row < S / sq; row++) {
    for (let col = 0; col < 2; col++) {
      ctx.fillStyle = (row + col) % 2 ? "#f2f2f2" : "#15161a";
      ctx.fillRect(48 + col * sq, row * sq, sq, sq);
    }
  }
  ctx.fillStyle = "rgba(255,220,60,0.9)";
  ctx.fillRect(46, 0, 2, S);
  ctx.fillRect(80, 0, 2, S);
  tex.refresh();
}
function genGantry(scene) {
  const W = 40, H = 150;
  const { ctx, tex } = makeCanvas(scene, "tr_gantry", W, H);
  shadowEllipse(ctx, W / 2 + 4, H / 2 + 5, 14, 70, 0.32);
  const g = ctx.createLinearGradient(12, 0, 28, 0);
  g.addColorStop(0, "#3d4450");
  g.addColorStop(0.5, "#6d7784");
  g.addColorStop(1, "#2f3640");
  ctx.fillStyle = g;
  ctx.fillRect(12, 4, 16, H - 8);
  ctx.strokeStyle = "#1b1f26";
  ctx.lineWidth = 2;
  ctx.strokeRect(12, 4, 16, H - 8);
  for (let y = 4; y < H - 4; y += 12) {
    ctx.fillStyle = y / 12 % 2 ? "rgba(255,205,40,0.9)" : "rgba(20,20,20,0.9)";
    ctx.fillRect(12, y, 16, 6);
  }
  for (const y of [14, H - 14]) {
    ctx.fillStyle = y < H / 2 ? "#ff3b30" : "#7cfc00";
    ctx.beginPath();
    ctx.arc(20, y, 3.2, 0, Math.PI * 2);
    ctx.fill();
  }
  tex.refresh();
}
function ensureArt(scene) {
  if (scene.textures.exists("tr_boost")) return;
  genGrass(scene);
  genAsphalt(scene);
  genTree(scene, "tr_tree_0", ["#1f5a22", "#3f8a35", "#7cc35a"], 61);
  genTree(scene, "tr_tree_1", ["#2a5f1c", "#5b9a2c", "#9bd45a"], 67);
  genTree(scene, "tr_tree_2", ["#25502e", "#3c7450", "#6aa878"], 71);
  genBush(scene);
  genRock(scene);
  genTyreStack(scene);
  genTyreWall(scene);
  genSmoke(scene);
  genSkid(scene);
  genBoostPad(scene);
  genDot(scene);
  genFinish(scene);
  genGantry(scene);
}
function findStand(spec) {
  const grass = (x, y) => x >= 0 && y >= 0 && x < spec.cols && y < spec.rows && !spec.roadAt(x, y);
  for (let ty = 0; ty < spec.rows - 1; ty++) {
    for (let tx = 0; tx + 2 < spec.cols; tx++) {
      if (grass(tx, ty) && grass(tx + 1, ty) && grass(tx + 2, ty) && spec.roadAt(tx, ty + 1) && spec.roadAt(tx + 1, ty + 1) && spec.roadAt(tx + 2, ty + 1)) {
        return { tx, ty };
      }
    }
  }
  return null;
}
function drawStand(ctx, tile, tx, ty) {
  const x = tx * tile + 10, y = ty * tile + 14, w = tile * 3 - 20, h = tile - 26;
  shadowEllipse(ctx, x + w / 2 + 6, y + h / 2 + 8, w / 2, h / 2 + 2, 0.3);
  const rows = 5;
  for (let i = 0; i < rows; i++) {
    const ry = y + i * h / rows;
    ctx.fillStyle = i % 2 ? "#7a828c" : "#919aa5";
    ctx.fillRect(x, ry, w, h / rows);
    for (let sx = x + 4; sx < x + w - 4; sx += 9) {
      const pal = ["#d64545", "#2f6fd6", "#f2c230", "#ffffff", "#3b9d5a", "#e07b2a"];
      ctx.fillStyle = pal[(sx * 7 + i * 3) % pal.length];
      ctx.globalAlpha = 0.85;
      ctx.fillRect(sx, ry + 3, 5, h / rows - 6);
      ctx.globalAlpha = 1;
    }
  }
  ctx.fillStyle = "#2b3139";
  ctx.fillRect(x - 3, y - 6, w + 6, 10);
  ctx.fillStyle = "#c63d3d";
  ctx.fillRect(x - 3, y - 6, w + 6, 3);
  ctx.strokeStyle = "#1d2228";
  ctx.lineWidth = 2;
  ctx.strokeRect(x, y, w, h);
}
function paintWorld(scene, spec) {
  const W = spec.cols * spec.tile, H = spec.rows * spec.tile, T = spec.tile;
  const r = rng(spec.seed);
  const { ctx, tex } = makeCanvas(scene, spec.key, W, H);
  const grassTex = scene.textures.get("tr_grass_tile").getSourceImage();
  const asphTex = scene.textures.get("tr_asphalt_tile").getSourceImage();
  ctx.fillStyle = ctx.createPattern(grassTex, "repeat") || "#4f9440";
  ctx.fillRect(0, 0, W, H);
  for (let ty = 0; ty < spec.rows; ty++) {
    for (let tx = 0; tx < spec.cols; tx++) {
      if (spec.roadAt(tx, ty)) continue;
      const cx = tx * T + T / 2 + (r() - 0.5) * 40, cy = ty * T + T / 2 + (r() - 0.5) * 40;
      radial(ctx, cx, cy, T * (0.55 + r() * 0.35), r() < 0.5 ? `rgba(20,60,15,${0.05 + r() * 0.06})` : `rgba(200,240,140,${0.04 + r() * 0.05})`, "rgba(0,0,0,0)");
    }
  }
  const loop = spec.loop;
  const path = (width, style, dash = []) => {
    if (loop.length < 2) return;
    ctx.save();
    ctx.beginPath();
    ctx.moveTo(loop[0].x, loop[0].y);
    for (let i = 1; i < loop.length; i++) ctx.lineTo(loop[i].x, loop[i].y);
    ctx.lineWidth = width;
    ctx.lineJoin = "round";
    ctx.lineCap = dash.length ? "butt" : "round";
    ctx.strokeStyle = style;
    ctx.setLineDash(dash);
    ctx.stroke();
    ctx.restore();
  };
  path(T + 26, "rgba(0,0,0,0.22)");
  path(T + 18, "#f4f4f4");
  path(T + 18, "#d8262e", [12, 12]);
  path(T, ctx.createPattern(asphTex, "repeat") || "#4b4f58");
  path(T - 14, "#ffffff");
  path(T - 22, ctx.createPattern(asphTex, "repeat") || "#4b4f58");
  path(3, "rgba(255,255,255,0.85)", [34, 26]);
  const onLoop = /* @__PURE__ */ new Set();
  for (const p of loop) onLoop.add(`${Math.floor(p.x / T)},${Math.floor(p.y / T)}`);
  for (let ty = 0; ty < spec.rows; ty++) {
    for (let tx = 0; tx < spec.cols; tx++) {
      if (!spec.roadAt(tx, ty) || onLoop.has(`${tx},${ty}`)) continue;
      ctx.fillStyle = ctx.createPattern(asphTex, "repeat") || "#4b4f58";
      ctx.fillRect(tx * T, ty * T, T, T);
    }
  }
  for (let i = 1; i < loop.length - 2; i++) {
    const a = loop[i - 1], b = loop[i], c = loop[i + 1];
    const d1x = b.x - a.x, d1y = b.y - a.y, d2x = c.x - b.x, d2y = c.y - b.y;
    const l1 = Math.hypot(d1x, d1y) || 1, l2 = Math.hypot(d2x, d2y) || 1;
    const turn = (d1x * d2x + d1y * d2y) / (l1 * l2);
    if (turn > 0.85 || r() > 0.7) continue;
    const ux = d2x / l2, uy = d2y / l2;
    for (const side of [-1, 1]) {
      const px = -uy * side * 22, py = ux * side * 22;
      ctx.strokeStyle = `rgba(10,10,12,${0.16 + r() * 0.1})`;
      ctx.lineWidth = 4 + r() * 2;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(b.x + px - ux * 26, b.y + py - uy * 26);
      ctx.lineTo(b.x + px + ux * 4, b.y + py + uy * 4);
      ctx.stroke();
    }
  }
  const stand = findStand(spec);
  if (stand) drawStand(ctx, T, stand.tx, stand.ty);
  tex.refresh();
  smooth(tex);
  return tex;
}
function standTiles(spec) {
  const out = /* @__PURE__ */ new Set();
  const s = findStand(spec);
  if (s) for (let i = 0; i < 3; i++) out.add(`${s.tx + i},${s.ty}`);
  return out;
}
function paintMinimap(scene, key, world, W, H, w, h) {
  const { ctx, tex } = makeCanvas(scene, key, w, h);
  const src = world.getSourceImage();
  ctx.fillStyle = "#2c5a22";
  ctx.fillRect(0, 0, w, h);
  ctx.imageSmoothingEnabled = true;
  ctx.drawImage(src, 0, 0, W, H, 0, 0, w, h);
  tex.refresh();
  return tex;
}
function placeProps(scene, spec, blocked, depth) {
  const r = rng(spec.seed ^ 2654435769);
  const out = [];
  const T = spec.tile;
  const grass = (x, y) => x >= 0 && y >= 0 && x < spec.cols && y < spec.rows && !spec.roadAt(x, y);
  const roadNear = (x, y, n) => {
    for (let dy = -n; dy <= n; dy++) for (let dx = -n; dx <= n; dx++) {
      if (dx === 0 && dy === 0) continue;
      if (spec.roadAt(x + dx, y + dy)) return true;
    }
    return false;
  };
  for (let ty = 0; ty < spec.rows; ty++) {
    for (let tx = 0; tx < spec.cols; tx++) {
      if (!grass(tx, ty) || blocked.has(`${tx},${ty}`)) continue;
      const edge = spec.roadAt(tx - 1, ty) || spec.roadAt(tx + 1, ty) || spec.roadAt(tx, ty - 1) || spec.roadAt(tx, ty + 1);
      if (edge) continue;
      const jx = (r() - 0.5) * T * 0.5, jy = (r() - 0.5) * T * 0.5;
      const x = tx * T + T / 2 + jx, y = ty * T + T / 2 + jy;
      const nearDiag = roadNear(tx, ty, 1);
      const far = roadNear(tx, ty, 2);
      let key = null, scale = 1;
      const roll = r();
      if (nearDiag) {
        if (roll < 0.16) {
          key = "tr_bush";
          scale = 0.85;
        } else if (roll < 0.22) {
          key = "tr_rock";
          scale = 0.8;
        }
      } else if (far && roll < 0.34) {
        key = ["tr_tree_0", "tr_tree_1", "tr_tree_2"][Math.floor(r() * 3)];
        scale = 0.62 + r() * 0.18;
      } else if (roll < 0.2) {
        key = "tr_bush";
        scale = 0.9 + r() * 0.3;
      } else if (roll < 0.23) {
        key = "tr_rock";
        scale = 0.8 + r() * 0.4;
      }
      if (!key) continue;
      const img = scene.add.image(x, y, key).setScale(scale).setDepth(depth);
      img.setRotation(r() * Math.PI * 2 * (key.startsWith("tr_tree") ? 0.1 : 1));
      out.push(img);
    }
  }
  for (let ty = 0; ty < spec.rows; ty++) {
    for (let tx = 0; tx < spec.cols; tx++) {
      if (!grass(tx, ty) || blocked.has(`${tx},${ty}`) || !roadNear(tx, ty, 1)) continue;
      if (r() > 0.05) continue;
      const img = scene.add.image(tx * T + T / 2, ty * T + T / 2 + 22, "tr_tyres").setDepth(depth + 0.5).setScale(0.9);
      out.push(img);
    }
  }
  return out;
}

// conductor/skill_seeds/phaser__racing__small/units/track_system/TrackSystem.ts
var TS = 128;
var FINISH_TEX = "tr_finish";
var GANTRY_TEX = "tr_gantry";
var BOOST_TEX = "tr_boost";
var WALL_TEX = "tr_wall";
var MINIMAP_MAX_W = 112;
var MINIMAP_MAX_H = 96;
var ROAD_CHARS = /* @__PURE__ */ new Set(["-", "|", "S", "a", "b", "c", "d"]);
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
    __publicField(this, "worldKey");
    __publicField(this, "boostPads", []);
    __publicField(this, "skidLayer");
    __publicField(this, "skidStamp");
    __publicField(this, "gantry");
    /** Static minimap picture of the whole circuit; scale = world pixels to minimap pixels. */
    __publicField(this, "minimapKey");
    __publicField(this, "minimapScale");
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
    ensureArt(scene);
    const spec = this.worldSpec();
    this.worldKey = "tr_world_" + idx;
    const worldTex = paintWorld(scene, { ...spec, key: this.worldKey });
    this.background = scene.add.image(0, 0, this.worldKey).setOrigin(0).setDepth(-10);
    const mmFit = Math.min(MINIMAP_MAX_W / this.mapPixelWidth, MINIMAP_MAX_H / this.mapPixelHeight);
    this.minimapScale = mmFit;
    this.minimapKey = "tr_minimap_" + idx;
    paintMinimap(
      scene,
      this.minimapKey,
      worldTex,
      this.mapPixelWidth,
      this.mapPixelHeight,
      Math.round(this.mapPixelWidth * mmFit * 2),
      Math.round(this.mapPixelHeight * mmFit * 2)
    );
    this.skidLayer = scene.add.renderTexture(0, 0, this.mapPixelWidth, this.mapPixelHeight).setOrigin(0).setDepth(-7);
    this.skidStamp = scene.make.image({ key: "tr_skid", add: false });
    this.barriers = scene.physics.add.staticGroup();
    this.cones = scene.physics.add.staticGroup();
    this.generateBarriers();
    this.generateTrees();
    this.generateCones();
    const finishX = sTile ? sTile.x * TS + TS / 2 : 0;
    const finishY = sTile ? sTile.y * TS + TS / 2 : 0;
    this.finishLine = scene.add.image(finishX, finishY, FINISH_TEX).setDepth(15).setScale(TS / 128);
    const sVertical = sTile ? !isRoad(charAt(this.trackMap, sTile.x - 1, sTile.y)) && !isRoad(charAt(this.trackMap, sTile.x + 1, sTile.y)) && (isRoad(charAt(this.trackMap, sTile.x, sTile.y - 1)) || isRoad(charAt(this.trackMap, sTile.x, sTile.y + 1))) : false;
    this.gantry = scene.add.image(finishX, finishY, GANTRY_TEX).setDepth(16).setRotation(sVertical ? Math.PI / 2 : 0);
    this.generateCheckpoints();
    scene.events.once(Phaser4.Scenes.Events.SHUTDOWN, () => this.destroy(), this);
    scene.events.once(Phaser4.Scenes.Events.DESTROY, () => this.destroy(), this);
  }
  /** Road test used by the painter and the decoration placer (out of bounds = grass). */
  worldSpec() {
    return {
      key: this.worldKey || "",
      cols: this.mapWidth,
      rows: this.mapHeight,
      tile: TS,
      roadAt: (tx, ty) => tx >= 0 && ty >= 0 && tx < this.mapWidth && ty < this.mapHeight && isRoad(this.roadChars[ty][tx]),
      loop: this.centerLine,
      seed: this.mapWidth * 131 + this.mapHeight * 17 + (this.trackMap[0] ? this.trackMap[0].length : 0)
    };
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
          const b = this.barriers.create(bx, by, WALL_TEX);
          b.setDepth(4);
          b.setScale(0.4);
          if ((left || right) && !(above || below)) b.setRotation(Math.PI / 2);
          const body = b.body;
          if (body) body.setSize(50, 20, true);
        }
      }
    }
  }
  generateTrees() {
    const blocked = standTiles(this.worldSpec());
    for (const img of placeProps(this.scene, this.worldSpec(), blocked, 3)) this.trees.push(img);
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
      const next = this.centerLine[i + 1] || this.centerLine[0];
      const heading = next ? Math.atan2(next.y - pt.y, next.x - pt.x) + Math.PI / 2 : 0;
      const img = this.scene.add.image(wp.x, wp.y, BOOST_TEX).setDepth(12).setScale(0.62).setRotation(heading).setAlpha(0.7);
      this.checkpointSprites.push(img);
      this.boostPads.push(img);
      this.scene.tweens.add({ targets: img, alpha: { from: 0.45, to: 1 }, duration: 650, yoyo: true, repeat: -1, delay: i / 4 * 70 });
    }
  }
  /** Visual only: stamps a tyre mark under the car. */
  stampSkid(x, y, rotation) {
    try {
      this.skidStamp.setPosition(x, y).setRotation(rotation).setAlpha(0.75);
      this.skidLayer.draw(this.skidStamp);
    } catch {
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
    this.checkpointSprites.forEach((s) => s.destroy());
    this.finishLine.destroy();
    this.gantry.destroy();
    this.boostPads.forEach((p) => p.destroy());
    this.trees.forEach((t) => t.destroy());
    this.background.destroy();
    this.skidLayer.destroy();
    this.skidStamp.destroy();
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

// conductor/skill_seeds/phaser__racing__small/units/integration_pass/integration_pass/fx.ts
var CarFx = class {
  constructor(scene) {
    __publicField(this, "scene");
    __publicField(this, "shadows", []);
    __publicField(this, "puffs", []);
    __publicField(this, "pool", []);
    this.scene = scene;
  }
  /** Soft contact shadow: the car silhouette, tinted black, offset to the south-east. */
  addShadow(car, key) {
    const shadow = this.scene.add.image(car.x + 6, car.y + 9, key).setTint(0).setAlpha(0.3).setScale(car.scaleX, car.scaleY).setRotation(car.rotation).setDepth(4);
    this.shadows.push({ car, shadow });
  }
  /** Puff of smoke or dust. Colour is a tint on the soft radial texture. */
  emit(x, y, tint, size, alpha, lifeMs) {
    let img = this.pool.pop();
    if (!img) {
      img = this.scene.add.image(x, y, "tr_smoke");
    } else {
      img.setActive(true).setVisible(true).setPosition(x, y);
    }
    img.setTint(tint).setDepth(7).setAlpha(alpha).setScale(size * 0.4).setRotation(Math.random() * 6.28);
    if (this.puffs.length >= 80) {
      const old = this.puffs.shift();
      if (old) this.recycle(old.img);
    }
    this.puffs.push({
      img,
      life: 0,
      max: lifeMs,
      vx: (Math.random() - 0.5) * 26,
      vy: (Math.random() - 0.5) * 26,
      s0: size * 0.4,
      s1: size * 1.5,
      a0: alpha
    });
  }
  update(dt) {
    for (const s of this.shadows) {
      if (!s.car.active) continue;
      s.shadow.setPosition(s.car.x + 6, s.car.y + 9).setRotation(s.car.rotation);
    }
    for (let i = this.puffs.length - 1; i >= 0; i--) {
      const p = this.puffs[i];
      p.life += dt;
      const k = Math.min(1, p.life / p.max);
      const sec = dt / 1e3;
      p.img.x += p.vx * sec;
      p.img.y += p.vy * sec;
      p.img.setScale(p.s0 + (p.s1 - p.s0) * k);
      p.img.setAlpha(p.a0 * (1 - k));
      if (k >= 1) {
        this.puffs.splice(i, 1);
        this.recycle(p.img);
      }
    }
  }
  recycle(img) {
    img.setActive(false).setVisible(false);
    this.pool.push(img);
  }
  destroy() {
    for (const s of this.shadows) s.shadow.destroy();
    this.shadows.length = 0;
    for (const p of this.puffs) p.img.destroy();
    this.puffs.length = 0;
    for (const img of this.pool) img.destroy();
    this.pool.length = 0;
  }
};
function hudPanel(scene, x, y, w, h, depth = 29) {
  const g = scene.add.graphics().setDepth(depth).setScrollFactor(0);
  g.fillStyle(528668, 0.72);
  g.fillRoundedRect(x, y, w, h, 10);
  g.lineStyle(2, 16766282, 0.55);
  g.strokeRoundedRect(x + 1, y + 1, w - 2, h - 2, 10);
  g.lineStyle(1, 16777215, 0.12);
  g.strokeRoundedRect(x + 4, y + 4, w - 8, h - 8, 8);
  return g;
}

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
  const fx = new CarFx(scene);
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
  // the track is painted into one texture, so tests ask the track itself whether a point is road
  scene.roadAt = (x, y) => track.getTileAt(x, y) >= 1;
  fx.addShadow(actualCar, "player_car");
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
    fx.addShadow(ai.car, tex);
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
  const hudFont = { fontFamily: "Arial Black, Arial, sans-serif", color: "#ffffff", stroke: "#05080d", strokeThickness: 5 };
  hudPanel(scene, 10, 10, 178, 46);
  const hudLap = scene.add.text(22, 18, "LAP 1/" + LAPS, { ...hudFont, fontSize: "22px" }).setDepth(30).setScrollFactor(0);
  hudPanel(scene, width / 2 - 72, 10, 144, 34);
  const hudTimer = scene.add.text(width / 2, 27, "0:00", {
    fontFamily: "Arial, sans-serif",
    fontSize: "20px",
    color: "#eef4ff",
    stroke: "#05080d",
    strokeThickness: 4
  }).setOrigin(0.5).setDepth(30).setScrollFactor(0);
  hudPanel(scene, width - 188, 10, 178, 62);
  const hudPosition = scene.add.text(width - 22, 16, "1st", { ...hudFont, fontSize: "34px" }).setDepth(30).setOrigin(1, 0).setScrollFactor(0);
  const hudBestLap = scene.add.text(width - 22, 54, "BEST " + formatTime(readBest()), {
    fontFamily: "Arial, sans-serif",
    fontSize: "14px",
    color: "#9fd8ff",
    stroke: "#05080d",
    strokeThickness: 3
  }).setDepth(30).setOrigin(1, 0).setScrollFactor(0);
  const mmX = 8, mmY = height - 112, mmW = 128, mmH = 104;
  hudPanel(scene, mmX, mmY, mmW, mmH);
  const ms = track.minimapScale;
  const minimapBg = scene.add.image(mmX + (mmW - track.mapPixelWidth * ms) / 2, mmY + (mmH - track.mapPixelHeight * ms) / 2, track.minimapKey).setOrigin(0).setScale(0.5).setDepth(30).setScrollFactor(0);
  const minimap = scene.add.graphics().setDepth(31).setScrollFactor(0);
  const run = {
    scene,
    trackIndex: ctx.state.trackIndex,
    track,
    player: pc,
    actualCar,
    aiDrivers,
    aiCars,
    skidMarks: null,
    fx,
    smokeTimer: 0,
    skidTimer: 0,
    camera: scene.cameras.main,
    hudLap,
    hudPosition,
    hudTimer,
    hudBestLap,
    minimap,
    minimapBg,
    minimapScale: ms,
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
  run.hudPosition.setColor(["#ffd54a", "#e3eaf3", "#e8a878", "#ffffff"][pos - 1] || "#ffffff");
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
  effectsTick(run, delta);
  minimapDraw(ctx);
}
function effectsTick(run, delta) {
  const car = run.actualCar;
  run.fx.update(delta);
  if (!car.active) return;
  const a = car.rotation - Math.PI / 2;
  const fx = Math.cos(a), fy = Math.sin(a);
  const px = -fy, py = fx;
  const speed = run.player.getSpeed();
  if (speed < 60) return;
  const drifting = run.player.isDrifting;
  const offRoad = run.track.getTileAt(car.x, car.y) < 1;
  run.smokeTimer -= delta;
  run.skidTimer -= delta;
  if (drifting && run.smokeTimer <= 0) {
    run.smokeTimer = 70;
    run.fx.emit(car.x - fx * 24 + px * 12, car.y - fy * 24 + py * 12, 16053492, 0.9, 0.45, 520);
    run.fx.emit(car.x - fx * 24 - px * 12, car.y - fy * 24 - py * 12, 16053492, 0.9, 0.45, 520);
  }
  if (drifting && run.skidTimer <= 0) {
    run.skidTimer = 60;
    run.track.stampSkid(car.x - fx * 24 + px * 12, car.y - fy * 24 + py * 12, car.rotation);
    run.track.stampSkid(car.x - fx * 24 - px * 12, car.y - fy * 24 - py * 12, car.rotation);
  }
  if (offRoad && run.smokeTimer <= 0) {
    run.smokeTimer = 55;
    run.fx.emit(car.x - fx * 26, car.y - fy * 26, 14271119, 1.1, 0.5, 700);
  }
}
function minimapDraw(ctx) {
  const run = runs.get(ctx);
  if (!run || !run.minimap || !run.minimapBg) return;
  const ms = run.minimapScale;
  const g = run.minimap;
  const ox = run.minimapBg.x, oy = run.minimapBg.y;
  g.clear();
  for (const ai of run.aiDrivers) {
    if (!ai.car.active) continue;
    g.fillStyle(329741, 0.8).fillCircle(ox + ai.car.x * ms, oy + ai.car.y * ms, 3.6);
    g.fillStyle(16777215, 1).fillCircle(ox + ai.car.x * ms, oy + ai.car.y * ms, 2.4);
  }
  if (run.actualCar.active) {
    const px = ox + run.actualCar.x * ms, py = oy + run.actualCar.y * ms;
    g.fillStyle(329741, 0.9).fillCircle(px, py, 4.6);
    g.fillStyle(16766282, 1).fillCircle(px, py, 3.4);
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
var PreloaderScene = class extends Phaser5.Scene {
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
import Phaser6 from "phaser";
var MainMenuScene = class extends Phaser6.Scene {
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
import Phaser7 from "phaser";
var OVERLAYS = [];
var GameScene = class extends Phaser7.Scene {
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
      if (!s || s.sys.settings.status >= Phaser7.Scenes.RUNNING) return res();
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
import Phaser8 from "phaser";
var GameOverScene = class extends Phaser8.Scene {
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
  type: Phaser9.AUTO,
  parent: "game",
  width: 960,
  height: 540,
  backgroundColor: "#1d2b53",
  pixelArt: true,
  physics: { default: "arcade", arcade: { gravity: { x: 0, y: 0 }, debug: false } },
  scale: { mode: Phaser9.Scale.FIT, autoCenter: Phaser9.Scale.CENTER_BOTH },
  scene: [PreloaderScene, MainMenuScene, GameScene, GameOverScene]
};
var game = new Phaser9.Game(config);
window.game = game;
var main_default = game;
export {
  main_default as default
};
