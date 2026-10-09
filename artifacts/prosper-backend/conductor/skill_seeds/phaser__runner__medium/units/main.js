var __defProp = Object.defineProperty;
var __defNormalProp = (obj, key, value) => key in obj ? __defProp(obj, key, { enumerable: true, configurable: true, writable: true, value }) : obj[key] = value;
var __publicField = (obj, key, value) => __defNormalProp(obj, typeof key !== "symbol" ? key + "" : key, value);

// conductor/skill_seeds/phaser__runner__medium/units/integration_pass/integration_pass/main.ts
import Phaser7 from "phaser";

// conductor/skill_seeds/phaser__runner__medium/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
import Phaser2 from "phaser";

// conductor/skill_seeds/phaser__runner__medium/units/ui_system/Ui.ts
import Phaser from "phaser";
var W = 960;
var H = 540;
var DEFAULT_CFG = { title: "DASH RUNNER", difficulty: "normal", lives: 3, course: 1200, shields: true, accent: "#ffb347", accent2: "#5ad1ff" };
var cfgOf = (scene) => ({ ...DEFAULT_CFG, ...scene.cache.json.get("config") || {} });
function sfx(scene, key, volume = 0.6, rate = 1) {
  try {
    if (scene.cache.audio.exists(key)) scene.sound.play(key, { volume, rate: rate * (0.96 + Math.random() * 0.08) });
  } catch {
  }
}
var FONT = { fontFamily: "monospace", color: "#ffffff" };
var label = (scene, x, y, text, size = 16, color = "#ffffff") => scene.add.text(x, y, text, { ...FONT, fontSize: size + "px", color, stroke: "#000", strokeThickness: 3 }).setOrigin(0.5);
function makeButtonTexture(scene, key = "btn", w = 180, h = 46, fill = 2764618, line = 16764762) {
  if (scene.textures.exists(key)) return;
  const g = scene.add.graphics();
  g.fillStyle(fill, 1).fillRoundedRect(0, 0, w, h, 8).lineStyle(2, line, 1).strokeRoundedRect(1, 1, w - 2, h - 2, 8);
  g.generateTexture(key, w, h);
  g.destroy();
}
function button(scene, x, y, text, onClick, key = "btn") {
  const img = scene.add.image(x, y, key).setInteractive({ useHandCursor: true });
  const t = label(scene, x, y, text, 15);
  let on = true;
  img.on("pointerover", () => {
    if (on) img.setTint(12308735);
  }).on("pointerout", () => img.clearTint()).on("pointerdown", () => {
    if (on) onClick();
  });
  return { img, text: t, set(e, s) {
    on = e;
    img.setAlpha(e ? 1 : 0.4);
    t.setAlpha(e ? 1 : 0.5);
    if (s !== void 0) t.setText(s);
  }, destroy() {
    img.destroy();
    t.destroy();
  } };
}
function floatText(scene, x, y, text, color = "#ffffff", size = 24) {
  const t = label(scene, x, y, text, size, color).setDepth(50);
  scene.tweens.add({ targets: t, y: y - 46, alpha: 0, duration: 900, ease: "Cubic.easeOut", onComplete: () => t.destroy() });
}
var best = {
  get(key) {
    try {
      return Number(localStorage.getItem("prosper.best." + key)) || 0;
    } catch {
      return 0;
    }
  },
  set(key, v) {
    try {
      localStorage.setItem("prosper.best." + key, String(v));
    } catch {
    }
  }
};

// conductor/skill_seeds/phaser__runner__medium/units/ui_system/Hero.ts
function drawHero(g, hero, x, y, w, h) {
  const w0 = window;
  w0.__prosperKeepColours = true;
  try {
    drawBody(g, hero, x, y, w, h);
  } finally {
    w0.__prosperKeepColours = false;
  }
}
function drawBody(g, hero, x, y, w, h) {
  const r = Math.min(w, h) * 0.35, eye = (ex, ey, s = 3.2) => {
    g.fillStyle(1710638, 1).fillCircle(ex, ey, s);
    g.fillStyle(16777215, 1).fillCircle(ex + 1, ey - 1, s * 0.38);
  };
  const feet = (c) => {
    g.fillStyle(c, 1).fillRoundedRect(x + 2, y + h - 12, 12, 12, 5).fillRoundedRect(x + w - 12, y + h - 12, 12, 12, 5);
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
      g.fillStyle(1710638, 1).fillRoundedRect(x + w * 0.45, y + h * 0.1, w * 0.48, h * 0.12, 3);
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
      g.fillStyle(1710638, 1).fillCircle(x + w, y + h * 0.4, 2.5);
      break;
    case "knight":
      feet(3949136);
      g.fillStyle(11737908, 1).fillRoundedRect(x - 3, y + h * 0.3, 8, h * 0.5, 3);
      g.fillStyle(11121604, 1).fillRoundedRect(x + 2, y + h * 0.32, w - 4, h * 0.56, 6);
      g.fillStyle(13620962, 1).fillRoundedRect(x + 2, y + 2, w - 4, h * 0.32, 9);
      g.fillStyle(1710638, 1).fillRect(x + w * 0.5, y + h * 0.15, w * 0.46, 4);
      g.fillStyle(14241628, 1).fillTriangle(x + w * 0.3, y + 3, x + w * 0.5, y - 9, x + w * 0.6, y + 3);
      g.fillStyle(16765286, 1).fillRect(x + w * 0.2, y + h * 0.55, w * 0.6, 4);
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
      g.fillStyle(1710638, 1).fillRect(x + w * 0.65, y + h * 0.27, 1.5, 6).fillRect(x + w * 0.87, y + h * 0.27, 1.5, 6);
      break;
    default:
      g.fillStyle(16757575, 1).fillRoundedRect(x, y, w, h - 6, 12);
      g.fillStyle(16767392, 1).fillRoundedRect(x + 4, y + 4, w - 8, 18, 8);
      eye(x + w - 9, y + 14);
      g.fillStyle(3811950, 1).fillRoundedRect(x + 2, y + h - 20, 12, 14, 5).fillRoundedRect(x + w - 12, y + h - 20, 12, 14, 5);
  }
}

// conductor/skill_seeds/phaser__runner__medium/units/runner_system/Runner.ts
var W2 = 960;
var H2 = 540;
var GROUND = 430;
var PX = 200;
var PW = 34;
var PH = 58;
var SLIDE_H = 28;
var M = 50;
var GRAV = 2400;
var JUMP = 840;
var JUMP2 = 720;
var Runner = class {
  constructor(o = {}) {
    __publicField(this, "cam", 0);
    __publicField(this, "py", GROUND);
    __publicField(this, "vy", 0);
    __publicField(this, "sliding", false);
    __publicField(this, "held", false);
    __publicField(this, "jumps", 0);
    __publicField(this, "coyote", 0);
    __publicField(this, "buffered", 0);
    __publicField(this, "obstacles", []);
    __publicField(this, "coins", []);
    __publicField(this, "shieldsOn", []);
    __publicField(this, "lives");
    __publicField(this, "shield", false);
    __publicField(this, "invuln", 0);
    __publicField(this, "coinCount", 0);
    __publicField(this, "best", 0);
    __publicField(this, "time", 0);
    __publicField(this, "over", false);
    __publicField(this, "won", false);
    __publicField(this, "events", []);
    __publicField(this, "mult");
    __publicField(this, "course");
    __publicField(this, "hasShields");
    __publicField(this, "totalLives");
    __publicField(this, "genX", PX + 1e3);
    __publicField(this, "r");
    __publicField(this, "sinceShield", 0);
    this.r = (o.seed ?? 1) >>> 0 || 1;
    this.mult = o.speed ?? 1;
    this.course = o.course ?? 1200;
    this.hasShields = o.shields ?? true;
    this.totalLives = this.lives = Math.max(1, o.lives ?? 3);
    this.generate();
  }
  rnd() {
    this.r = Math.imul(this.r, 1664525) + 1013904223 >>> 0;
    return this.r / 4294967296;
  }
  get meters() {
    return Math.floor(this.cam / M);
  }
  get score() {
    return this.meters * 2 + this.coinCount * 10;
  }
  get speed() {
    return (380 + Math.min(260, this.meters * 0.25)) * this.mult;
  }
  get ph() {
    return this.sliding ? SLIDE_H : PH;
  }
  get airborne() {
    return this.py < GROUND - 0.5 || !this.supported();
  }
  get cx() {
    return this.cam + PX;
  }
  pitUnder() {
    const c = this.cx;
    return this.obstacles.find((o) => o.kind === "pit" && c > o.x + 10 && c < o.x + o.w - 10);
  }
  supported() {
    return !this.pitUnder();
  }
  jump() {
    this.buffered = 0.12;
  }
  jumpHeld(b) {
    this.held = b;
  }
  slide(b) {
    this.sliding = b && !this.airborne;
  }
  doJump() {
    if (this.over || this.won) return false;
    if (!this.airborne || this.coyote > 0) {
      this.vy = -JUMP;
      this.jumps = 1;
      this.coyote = 0;
      this.sliding = false;
      this.events.push(["jump", 1]);
      return true;
    }
    if (this.jumps < 2) {
      this.vy = -JUMP2;
      this.jumps = 2;
      this.events.push(["jump", 2]);
      return true;
    }
    return false;
  }
  /** Lay out obstacles up to a screen and a half ahead. Spacing is in time (so it stays fair as the speed ramps). */
  generate() {
    while (this.genX < this.cam + W2 * 1.6 + PX) {
      const p = Math.min(1, this.cam / (this.course * M)), sp = (380 + Math.min(260, p * this.course * 0.25)) * this.mult, x = this.genX;
      const pool = ["block"];
      if (p > 0.05) pool.push("spikes");
      if (p > 0.12) pool.push("bar");
      if (p > 0.2) pool.push("pit");
      if (p > 0.35) pool.push("block", "bar");
      const kind = pool[Math.floor(this.rnd() * pool.length)];
      let w = 40, h = 50;
      if (kind === "spikes") {
        w = 90 + Math.floor(this.rnd() * 3) * 30;
        h = 28;
      } else if (kind === "bar") {
        w = 110 + Math.floor(this.rnd() * 3) * 40;
        h = 0;
      } else if (kind === "pit") {
        w = Math.min(230, sp * 0.42) * (0.65 + this.rnd() * 0.35);
        h = 0;
      } else {
        w = 40 + Math.floor(this.rnd() * 2) * 18;
        h = 44 + Math.floor(this.rnd() * 3) * 10;
      }
      this.obstacles.push({ kind, x, w, h, hit: false });
      const gap = sp * (0.85 + this.rnd() * 0.5 - Math.min(0.2, p * 0.3)) + 150;
      this.coinsFor(kind, x, w, gap);
      this.genX = x + w + gap;
    }
    this.obstacles = this.obstacles.filter((o) => o.x + o.w > this.cam - 200);
    this.coins = this.coins.filter((c) => c.x > this.cam - 200);
    this.shieldsOn = this.shieldsOn.filter((c) => c.x > this.cam - 200);
  }
  coinsFor(kind, x, w, gap) {
    const arc = kind === "block" || kind === "spikes" || kind === "pit";
    if (arc) {
      const n = Math.max(3, Math.round((w + 100) / 34));
      for (let i = 0; i < n; i++) {
        const t = i / (n - 1);
        this.coins.push({ x: x - 50 + t * (w + 100), y: GROUND - 60 - Math.sin(t * Math.PI) * 90, got: false });
      }
    } else {
      for (let i = 0; i < 4; i++) this.coins.push({ x: x + w + 60 + i * 36, y: GROUND - 24, got: false });
    }
    this.sinceShield++;
    if (this.hasShields && this.sinceShield >= 9 && this.rnd() < 0.5) {
      this.sinceShield = 0;
      this.shieldsOn.push({ x: x + w + gap * 0.5, y: GROUND - 70, got: false });
    }
  }
  step(dt) {
    if (this.over || this.won) return;
    const n = Math.max(1, Math.ceil(dt / (1 / 120))), h = dt / n;
    for (let i = 0; i < n && !this.over && !this.won; i++) this.sub(h);
  }
  sub(dt) {
    this.time += dt;
    this.invuln = Math.max(0, this.invuln - dt);
    this.coyote = Math.max(0, this.coyote - dt);
    this.buffered = Math.max(0, this.buffered - dt);
    const wasAir = this.airborne;
    this.cam += this.speed * dt;
    if (this.buffered > 0 && this.doJump()) this.buffered = 0;
    if (this.vy < -330 && !this.held) this.vy = -330;
    if (this.airborne || this.vy < 0) {
      this.vy += GRAV * dt * (this.vy < 0 && this.held ? 0.78 : 1);
      this.py += this.vy * dt;
      if (this.py >= GROUND && this.supported() && this.vy >= 0) {
        this.py = GROUND;
        this.vy = 0;
        this.jumps = 0;
        this.events.push(["land"]);
      }
    }
    if (!wasAir && this.airborne && this.vy >= 0) this.coyote = 0.1;
    if (this.airborne) this.sliding = false;
    if (this.py > H2 + 60) return this.fall();
    this.collide();
    if (this.cam / M >= this.course) {
      this.won = true;
      this.events.push(["finish"]);
    }
    this.generate();
  }
  box() {
    const c = this.cx;
    return { l: c - PW / 2 + 3, r: c + PW / 2 - 3, t: this.py - this.ph + 4, b: this.py };
  }
  collide() {
    const b = this.box();
    for (const c of this.coins) if (!c.got && Math.abs(c.x - this.cx) < 28 && c.y > b.t - 14 && c.y < b.b + 14) {
      c.got = true;
      this.coinCount++;
      this.events.push(["coin"]);
    }
    for (const s of this.shieldsOn) if (!s.got && Math.abs(s.x - this.cx) < 30 && s.y > b.t - 18 && s.y < b.b + 18) {
      s.got = true;
      this.shield = true;
      this.events.push(["shield"]);
    }
    for (const o of this.obstacles) {
      if (o.hit || o.kind === "pit" || b.r < o.x || b.l > o.x + o.w) continue;
      const top = o.kind === "bar" ? GROUND - 84 : GROUND - o.h, bottom = o.kind === "bar" ? GROUND - 42 : GROUND;
      if (b.b > top && b.t < bottom) this.hurt(o);
    }
  }
  hurt(o) {
    o.hit = true;
    if (this.invuln > 0) return;
    if (this.shield) {
      this.shield = false;
      this.invuln = 0.9;
      this.events.push(["shieldbreak"]);
      return;
    }
    this.lives--;
    this.invuln = 1.6;
    this.events.push(["hit", this.lives]);
    if (this.lives <= 0) {
      this.over = true;
      this.events.push(["over"]);
    }
  }
  fall() {
    const pit = this.pitUnder();
    this.lives--;
    this.events.push(["fall", this.lives]);
    if (this.lives <= 0) {
      this.over = true;
      this.events.push(["over"]);
      return;
    }
    if (pit) {
      this.cam = pit.x + pit.w - PX + 40;
      pit.hit = true;
    }
    this.py = GROUND;
    this.vy = 0;
    this.jumps = 0;
    this.invuln = 1.6;
    this.sliding = false;
  }
  /** The next thing ahead of the runner's front edge (for a bot or a hint): {o, dx}. */
  nextAhead() {
    const front = this.cx + PW / 2;
    let best2 = null;
    for (const o of this.obstacles) if (o.x + o.w > front - PW && !o.hit && (!best2 || o.x < best2.x)) best2 = o;
    return best2 ? { o: best2, dx: best2.x - front } : null;
  }
};

// conductor/skill_seeds/phaser__runner__medium/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
var SOUNDS = ["click_001", "confirmation_001", "error_004", "impactGeneric_light_000", "impactPlate_light_000", "impactSoft_heavy_000", "powerUp3", "phaserUp1", "lowDown", "jingles_HIT03", "jingles_HIT00"];
var PreloaderScene = class extends Phaser2.Scene {
  constructor() {
    super("Preloader");
  }
  preload() {
    const t = label(this, W / 2, H / 2, "loading\u2026", 18);
    this.load.on("progress", (f) => t.setText("loading " + Math.round(f * 100) + "%"));
    this.load.json("config", "asset_manifest/config.json");
    for (const s of SOUNDS) this.load.audio(s, "asset_manifest/assets/" + s + ".ogg");
    this.load.on("loaderror", () => {
    });
  }
  create() {
    const g = this.add.graphics();
    const make = (key, w, h, draw) => {
      if (this.textures.exists(key)) return;
      g.clear();
      draw();
      g.generateTexture(key, w, h);
    };
    make("sky", 8, H, () => {
      for (let i = 0; i < 27; i++) {
        const t = i / 26;
        g.fillStyle(Phaser2.Display.Color.GetColor(Math.round(40 + 190 * t), Math.round(70 + 110 * t), Math.round(150 + 40 * t)), 1).fillRect(0, i * 20, 8, 21);
      }
    });
    const hills = (key, color, base, amp, period) => make(key, 960, H, () => {
      g.fillStyle(color, 1);
      g.beginPath();
      g.moveTo(0, H);
      for (let x = 0; x <= 960; x += 12) g.lineTo(x, base + Math.sin(x / 960 * Math.PI * 2 * period) * amp + Math.sin(x / 960 * Math.PI * 2 * period * 2) * amp * 0.35);
      g.lineTo(960, H);
      g.closePath();
      g.fillPath();
    });
    hills("hills_far", 4874140, 300, 40, 2);
    hills("hills_near", 3097720, 360, 30, 3);
    make("ground", 64, H - GROUND, () => {
      g.fillStyle(4140842, 1).fillRect(0, 0, 64, H - GROUND);
      g.fillStyle(7061337, 1).fillRect(0, 0, 64, 12);
      g.fillStyle(9427059, 1).fillRect(0, 0, 64, 4);
      g.fillStyle(2760475, 1).fillRect(8, 30, 14, 6).fillRect(40, 55, 14, 6);
    });
    make("block", 80, 70, () => {
      g.fillStyle(9071178, 1).fillRoundedRect(0, 0, 80, 70, 6);
      g.lineStyle(3, 4863268, 1).strokeRoundedRect(1.5, 1.5, 77, 67, 6);
      g.lineStyle(2, 4863268, 0.6).lineBetween(0, 35, 80, 35).lineBetween(40, 0, 40, 35).lineBetween(20, 35, 20, 70).lineBetween(60, 35, 60, 70);
    });
    make("spike", 30, 28, () => {
      g.fillStyle(14673653, 1).fillTriangle(0, 28, 15, 0, 30, 28);
      g.fillStyle(9412808, 1).fillTriangle(15, 0, 30, 28, 15, 28);
    });
    make("bar", 40, 42, () => {
      g.fillStyle(14241628, 1).fillRoundedRect(0, 0, 40, 42, 6);
      g.fillStyle(16777215, 0.8);
      for (let i = -1; i < 4; i++) g.fillTriangle(i * 14, 42, i * 14 + 14, 0, i * 14 + 28, 0);
      g.lineStyle(3, 7216935, 1).strokeRoundedRect(1.5, 1.5, 37, 39, 6);
    });
    make("runner", PW + 14, PH + 8, () => {
      g.fillStyle(0, 0).fillRect(0, 0, 1, 1);
      drawHero(g, String((this.cache.json.get("config") || {}).hero || "blob"), 7, 4, PW, PH);
    });
    make("coin", 24, 24, () => {
      g.fillStyle(16765286, 1).fillCircle(12, 12, 11);
      g.lineStyle(2, 12092939, 1).strokeCircle(12, 12, 10);
      g.fillStyle(16773811, 1).fillCircle(9, 9, 3);
    });
    make("shield", 34, 34, () => {
      g.fillStyle(5951999, 0.25).fillCircle(17, 17, 16);
      g.lineStyle(3, 5951999, 1).strokeCircle(17, 17, 15);
      g.fillStyle(15268095, 1).fillTriangle(9, 11, 25, 11, 17, 26);
    });
    make("aura", 80, 80, () => {
      g.lineStyle(4, 5951999, 0.9).strokeCircle(40, 40, 36);
      g.fillStyle(5951999, 0.18).fillCircle(40, 40, 36);
    });
    make("spark", 6, 6, () => {
      g.fillStyle(16777215, 1).fillRect(0, 0, 6, 6);
    });
    g.destroy();
    makeButtonTexture(this, "btn", 150, 38, 1844544, 16757575);
    makeButtonTexture(this, "btn_big", 260, 56, 1844544, 16757575);
    this.scene.start("MainMenu");
  }
};

// conductor/skill_seeds/phaser__runner__medium/units/integration_pass/integration_pass/scenes/MainMenuScene.ts
import Phaser3 from "phaser";
var MainMenuScene = class extends Phaser3.Scene {
  constructor() {
    super("MainMenu");
  }
  create() {
    const cfg = cfgOf(this);
    this.add.image(0, 0, "sky").setOrigin(0).setDisplaySize(W, H);
    const far = this.add.tileSprite(0, 0, W, H, "hills_far").setOrigin(0), near = this.add.tileSprite(0, 0, W, H, "hills_near").setOrigin(0);
    this.add.tileSprite(0, 430, W, H - 430, "ground").setOrigin(0);
    const r = this.add.image(220, 430, "runner").setOrigin(0.5, 1);
    this.tweens.add({ targets: r, y: { from: 430, to: 330 }, duration: 520, yoyo: true, repeat: -1, ease: "Sine.easeOut", repeatDelay: 700 });
    this.add.image(560, 430, "block").setOrigin(0.5, 1).setScale(0.6, 0.7);
    this.add.image(760, 430, "spike").setOrigin(0.5, 1).setScale(2, 1);
    this.events.on("update", () => {
      far.tilePositionX += 0.4;
      near.tilePositionX += 0.9;
    });
    label(this, W / 2, 130, cfg.title, 60, cfg.accent).setStroke("#000", 8);
    label(this, W / 2, 190, `Run ${cfg.course} m to the finish. Jump, double jump and slide.`, 17, "#ffffff");
    button(this, W / 2, 300, "RUN", () => {
      sfx(this, "confirmation_001");
      this.scene.start("Game");
    }, "btn_big");
    label(this, W / 2, 500, "SPACE / UP / tap to jump (twice for a double jump) \xB7 DOWN / S to slide", 14, "#ffffff");
    const b = best.get("runner");
    if (b) label(this, W / 2, 24, "BEST " + b, 16, cfg.accent);
    this.input.keyboard?.once("keydown-ENTER", () => this.scene.start("Game"));
    this.input.keyboard?.once("keydown-SPACE", () => this.scene.start("Game"));
  }
};

// conductor/skill_seeds/phaser__runner__medium/units/integration_pass/integration_pass/scenes/GameScene.ts
import Phaser5 from "phaser";

// conductor/skill_seeds/phaser__runner__medium/units/integration_pass/integration_pass/addons/host.ts
import Phaser4 from "phaser";
var AddonHost = class {
  constructor(scene, ctx) {
    __publicField(this, "scene");
    __publicField(this, "ctx");
    __publicField(this, "caps", {});
    __publicField(this, "bus", new Phaser4.Events.EventEmitter());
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
    __publicField(this, "entries");
    this.entries = list.map(([mod, opts]) => ({ mod, opts, report: { id: mod.id, installed: false, missing: [] } }));
    const w = window;
    w.__prosperAddons = {
      ids: this.entries.map((e) => e.mod.id),
      reports: () => this.reports(),
      selfTest: (id) => this.selfTest(id),
      host
    };
  }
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

// conductor/skill_seeds/phaser__runner__medium/units/integration_pass/integration_pass/addons/accessibility/index.ts
var KEY = "prosper.a11y";
var read = () => {
  let saved = {};
  try {
    saved = JSON.parse(localStorage.getItem(KEY) || "{}");
  } catch {
  }
  const sys = typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches;
  return { reducedMotion: saved.reducedMotion ?? sys, highContrast: !!saved.highContrast, muted: !!saved.muted };
};
var addon = {
  id: "accessibility",
  needs: ["scene"],
  install(host) {
    const scene = host.scene, cam = scene.cameras.main;
    const orig = { shake: cam.shake, flash: cam.flash };
    const prefs = read();
    window.__prosperA11y = prefs;
    const canvas = scene.game.canvas;
    const apply = () => {
      cam.shake = prefs.reducedMotion ? () => cam : orig.shake;
      cam.flash = prefs.reducedMotion ? () => cam : orig.flash;
      canvas.style.filter = prefs.highContrast ? "contrast(1.3) saturate(1.15)" : "";
      scene.sound.mute = prefs.muted;
      try {
        localStorage.setItem(KEY, JSON.stringify(prefs));
      } catch {
      }
    };
    const wrap = document.createElement("div");
    wrap.setAttribute("data-addon", "accessibility");
    wrap.style.cssText = "position:fixed;right:8px;bottom:8px;z-index:20;font:12px monospace;color:#fff;text-align:right";
    const menu = document.createElement("div");
    menu.style.cssText = "display:none;background:rgba(0,0,0,.8);padding:8px 10px;border-radius:8px;margin-bottom:6px;text-align:left";
    const btn = document.createElement("button");
    btn.type = "button";
    btn.textContent = "A11Y";
    btn.setAttribute("aria-label", "Accessibility options");
    btn.style.cssText = "min-width:48px;min-height:44px;background:rgba(0,0,0,.65);color:#fff;border:1px solid #888;border-radius:8px;font:12px monospace;cursor:pointer";
    btn.onclick = () => {
      menu.style.display = menu.style.display === "none" ? "block" : "none";
    };
    const rows = [["reducedMotion", "Reduced motion"], ["highContrast", "High contrast"], ["muted", "Mute sound"]];
    const boxes = {};
    for (const [k, label2] of rows) {
      const l = document.createElement("label");
      l.style.cssText = "display:flex;gap:8px;align-items:center;min-height:36px;cursor:pointer";
      const c = document.createElement("input");
      c.type = "checkbox";
      c.checked = prefs[k];
      c.onchange = () => {
        prefs[k] = c.checked;
        apply();
      };
      boxes[k] = c;
      l.append(c, label2);
      menu.appendChild(l);
    }
    wrap.append(menu, btn);
    document.body.appendChild(wrap);
    apply();
    return {
      report: () => ({ ...prefs }),
      async selfTest() {
        const before = { ...prefs };
        prefs.reducedMotion = true;
        apply();
        const shook = cam.shake(10, 0.1) === cam && cam.shake !== orig.shake;
        prefs.highContrast = true;
        apply();
        const hc = canvas.style.filter.includes("contrast");
        Object.assign(prefs, before);
        apply();
        const restored = !canvas.style.filter.includes("contrast") || before.highContrast;
        const ok = shook && hc && restored;
        return { ok, detail: ok ? "reduced motion silences shake, high contrast filters the canvas, both revert" : `shake=${shook} contrast=${hc} restored=${restored}` };
      },
      destroy() {
        cam.shake = orig.shake;
        cam.flash = orig.flash;
        canvas.style.filter = "";
        wrap.remove();
      }
    };
  }
};

// conductor/skill_seeds/phaser__runner__medium/units/integration_pass/integration_pass/addons/achievements/index.ts
var load = (k) => {
  try {
    return JSON.parse(localStorage.getItem(k) || "[]");
  } catch {
    return [];
  }
};
var save = (k, v) => {
  try {
    localStorage.setItem(k, JSON.stringify(v));
  } catch {
  }
};
var addon2 = {
  id: "achievements",
  needs: ["scene", "getScore", "title"],
  install(host, opts) {
    const marks = Array.isArray(opts.milestones) && opts.milestones.length ? opts.milestones : [500, 2e3, 5e3];
    const base = "prosper.ach." + String(host.cap("title")).toLowerCase().replace(/\W+/g, "_");
    const names = { first_run: "First run", win: "Winner", five_runs: "Persistent: five runs" };
    marks.forEach((m) => {
      names["score_" + m] = `Score ${m}`;
    });
    const getScore = host.cap("getScore");
    const toast = document.createElement("div");
    toast.setAttribute("data-addon", "achievements");
    toast.style.cssText = "position:fixed;left:50%;bottom:14px;transform:translateX(-50%);z-index:20;pointer-events:none;font:13px monospace;color:#111;background:#ffd166;padding:6px 14px;border-radius:16px;display:none";
    document.body.appendChild(toast);
    let key = base, hide = 0;
    const got = () => load(key);
    const grant = (id) => {
      const list = got();
      if (list.includes(id) || !names[id]) return false;
      list.push(id);
      save(key, list);
      toast.textContent = "ACHIEVEMENT: " + names[id];
      toast.style.display = "block";
      clearTimeout(hide);
      hide = window.setTimeout(() => {
        toast.style.display = "none";
      }, 2500);
      return true;
    };
    const runsKey = base + ".runs";
    const bump = () => {
      let n = 0;
      try {
        n = (+localStorage.getItem(runsKey) || 0) + 1;
        localStorage.setItem(runsKey, String(n));
      } catch {
      }
      return n;
    };
    const onStart = () => {
      grant("first_run");
      if (bump() >= 5) grant("five_runs");
    };
    const onWon = () => {
      grant("win");
    };
    host.on("start", onStart);
    host.on("won", onWon);
    let acc = 0;
    return {
      update(_t, delta) {
        acc += delta;
        if (acc < 250) return;
        acc = 0;
        const s = getScore();
        for (const m of marks) if (s >= m) grant("score_" + m);
      },
      report: () => ({ unlocked: got(), total: Object.keys(names).length }),
      async selfTest() {
        key = base + ".selftest";
        try {
          localStorage.removeItem(key);
        } catch {
        }
        const a = grant("first_run"), b = grant("first_run"), c = grant("nope");
        const ok = a && !b && !c && got().length === 1;
        try {
          localStorage.removeItem(key);
        } catch {
        }
        key = base;
        toast.style.display = "none";
        return { ok, detail: ok ? "unlocked once, ignored repeat and unknown id" : `first=${a} repeat=${b} unknown=${c}` };
      },
      destroy() {
        host.off("start", onStart);
        host.off("won", onWon);
        clearTimeout(hide);
        toast.remove();
      }
    };
  }
};

// conductor/skill_seeds/phaser__runner__medium/units/integration_pass/integration_pass/addons/daily_challenge/index.ts
function dailySeed(now = /* @__PURE__ */ new Date()) {
  const date = now.toISOString().slice(0, 10);
  let h = 2166136261;
  for (let i = 0; i < date.length; i++) {
    h ^= date.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return { date, seed: h >>> 0 & 2147483647 };
}
if (typeof window !== "undefined") window.__prosperDaily = dailySeed();
var addon3 = {
  id: "daily_challenge",
  needs: ["scene", "getScore", "title"],
  install(host, opts) {
    const day = dailySeed(), bannerMs = Number(opts.bannerMs) || 3e3;
    const key = "prosper.daily." + String(host.cap("title")).toLowerCase().replace(/\W+/g, "_") + "." + day.date;
    const best2 = () => {
      try {
        return +(localStorage.getItem(key) || 0);
      } catch {
        return 0;
      }
    };
    const banner = document.createElement("div");
    banner.setAttribute("data-addon", "daily_challenge");
    banner.style.cssText = "position:fixed;left:50%;top:10px;transform:translateX(-50%);z-index:20;pointer-events:none;font:13px monospace;color:#fff;background:rgba(20,40,90,.85);padding:6px 14px;border-radius:16px;display:none";
    document.body.appendChild(banner);
    let hide = 0, lastBest = best2();
    const onStart = () => {
      banner.textContent = `DAILY CHALLENGE ${day.date}` + (best2() ? `  best today: ${best2()}` : "");
      banner.style.display = "block";
      clearTimeout(hide);
      hide = window.setTimeout(() => {
        banner.style.display = "none";
      }, bannerMs);
    };
    const end = (score) => {
      const s = Math.round(score ?? host.cap("getScore")());
      if (s > best2()) {
        try {
          localStorage.setItem(key, String(s));
        } catch {
        }
      }
      lastBest = best2();
    };
    host.on("start", onStart);
    host.on("won", end);
    host.on("lost", end);
    return {
      report: () => ({ date: day.date, seed: day.seed, bestToday: lastBest }),
      async selfTest() {
        const a = dailySeed(/* @__PURE__ */ new Date("2026-01-01T03:00:00Z")), b = dailySeed(/* @__PURE__ */ new Date("2026-01-01T23:00:00Z")), c = dailySeed(/* @__PURE__ */ new Date("2026-01-02T03:00:00Z"));
        const ok = a.seed === b.seed && a.seed !== c.seed && a.date === "2026-01-01" && window.__prosperDaily.seed === day.seed;
        return { ok, detail: ok ? "same seed within a day, new seed the next day" : JSON.stringify({ a, b, c }) };
      },
      destroy() {
        host.off("start", onStart);
        host.off("won", end);
        host.off("lost", end);
        clearTimeout(hide);
        banner.remove();
      }
    };
  }
};

// conductor/skill_seeds/phaser__runner__medium/units/integration_pass/integration_pass/addons/leaderboard/index.ts
var store = (k) => {
  try {
    return JSON.parse(localStorage.getItem(k) || "[]");
  } catch {
    return [];
  }
};
var save2 = (k, v) => {
  try {
    localStorage.setItem(k, JSON.stringify(v));
  } catch {
  }
};
var addon4 = {
  id: "leaderboard",
  needs: ["scene", "getScore", "title"],
  install(host, opts) {
    const keep = Number(opts.keep) || 10, show = Number(opts.show) || 5;
    const key = "prosper.lb." + String(host.cap("title")).toLowerCase().replace(/\W+/g, "_");
    const panel = document.createElement("div");
    panel.setAttribute("data-addon", "leaderboard");
    panel.style.cssText = "position:fixed;left:8px;top:8px;z-index:20;pointer-events:none;font:12px/1.4 monospace;color:#fff;background:rgba(0,0,0,.6);padding:6px 10px;border-radius:6px;display:none";
    document.body.appendChild(panel);
    let runs = 0, rank = 0;
    const record = (k, score) => {
      const list = store(k);
      const entry = { score: Math.round(score), at: Date.now() };
      list.push(entry);
      list.sort((a, b) => b.score - a.score || a.at - b.at);
      const cut = list.slice(0, keep);
      save2(k, cut);
      return cut.indexOf(entry) + 1;
    };
    const render = () => {
      const list = store(key).slice(0, show);
      panel.innerHTML = "<b>TOP SCORES</b><br>" + (list.map((e, i) => `${i + 1}. ${e.score}${i + 1 === rank ? " &lt; you" : ""}`).join("<br>") || "none yet");
      panel.style.display = "block";
    };
    const end = (score) => {
      runs++;
      rank = record(key, score ?? host.cap("getScore")());
      render();
    };
    const onStart = () => {
      panel.style.display = "none";
      rank = 0;
    };
    host.on("start", onStart);
    host.on("won", end);
    host.on("lost", end);
    return {
      report: () => ({ runs, rank, best: (store(key)[0] || {}).score ?? 0, entries: store(key).length }),
      async selfTest() {
        const k = key + ".selftest";
        try {
          localStorage.removeItem(k);
        } catch {
        }
        record(k, 10);
        record(k, 30);
        const r = record(k, 20);
        const list = store(k);
        try {
          localStorage.removeItem(k);
        } catch {
        }
        const ok = r === 2 && list.map((e) => e.score).join() === "30,20,10";
        return { ok, detail: ok ? "ranked 30,20,10; 20 placed 2nd" : "wrong order " + JSON.stringify(list) };
      },
      destroy() {
        host.off("start", onStart);
        host.off("won", end);
        host.off("lost", end);
        panel.remove();
      }
    };
  }
};

// conductor/skill_seeds/phaser__runner__medium/units/integration_pass/integration_pass/addons/index.ts
var ADDONS = [
  [addon, {}],
  [addon2, { "milestones": [500, 2e3, 5e3] }],
  [addon3, { "bannerMs": 3e3 }],
  [addon4, { "keep": 10, "show": 5 }]
];

// conductor/skill_seeds/phaser__runner__medium/units/integration_pass/integration_pass/addons_glue.ts
var runSeed = () => {
  const d = window.__prosperDaily;
  return d && typeof d.seed === "number" ? d.seed : Date.now() & 65535;
};
function startAddons(scene, title, getScore) {
  const host = new AddonHost(scene, { state: { score: 0 }, width: scene.scale.width, height: scene.scale.height });
  host.provide({ scene, getScore, title });
  const runner = new AddonRunner(host, ADDONS);
  runner.installAll();
  host.emit("start");
  scene.events.once("shutdown", () => runner.destroy());
  return { update: (t, d) => runner.update(t, d), end: (won, score) => host.emit(won ? "won" : "lost", score) };
}

// conductor/skill_seeds/phaser__runner__medium/units/integration_pass/integration_pass/scenes/GameScene.ts
var SPEED = { easy: 0.85, normal: 1, hard: 1.2 };
var GameScene = class extends Phaser5.Scene {
  constructor() {
    super("Game");
    __publicField(this, "g");
    __publicField(this, "runner");
    __publicField(this, "aura");
    __publicField(this, "ground");
    __publicField(this, "sky");
    __publicField(this, "far");
    __publicField(this, "near");
    __publicField(this, "obj", /* @__PURE__ */ new Map());
    __publicField(this, "hud");
    __publicField(this, "progress");
    __publicField(this, "dust");
    __publicField(this, "keys");
    __publicField(this, "ended", false);
    __publicField(this, "ad");
  }
  create() {
    const cfg = cfgOf(this), d = ["easy", "normal", "hard"].includes(cfg.difficulty) ? cfg.difficulty : "normal";
    this.g = new Runner({ lives: Math.max(1, cfg.lives + (d === "easy" ? 2 : d === "hard" ? -1 : 0)), speed: SPEED[d], course: Math.max(200, cfg.course), shields: !!cfg.shields, seed: runSeed() });
    this.obj.clear();
    this.ended = false;
    this.ad = startAddons(this, cfg.title, () => this.g.score);
    this.sky = this.add.image(0, 0, "sky").setOrigin(0).setDisplaySize(W, H);
    this.far = this.add.tileSprite(0, 0, W, H, "hills_far").setOrigin(0);
    this.near = this.add.tileSprite(0, 0, W, H, "hills_near").setOrigin(0);
    this.ground = this.add.graphics().setDepth(3);
    this.aura = this.add.image(PX, GROUND - 30, "aura").setDepth(5).setVisible(false);
    this.runner = this.add.image(PX, GROUND, "runner").setOrigin(0.5, 1).setDepth(6);
    this.dust = this.add.particles(0, 0, "spark", { speed: { min: 20, max: 90 }, lifespan: 380, scale: { start: 1, end: 0 }, alpha: { start: 0.7, end: 0 }, gravityY: -20, emitting: false, tint: 14207400 }).setDepth(4);
    this.hud = this.add.text(16, 10, "", { ...FONT, fontSize: "16px", color: cfg.accent, stroke: "#000", strokeThickness: 3 }).setDepth(20);
    this.progress = this.add.graphics().setDepth(20);
    this.keys = this.input.keyboard.addKeys({ up: "UP", w: "W", space: "SPACE", down: "DOWN", s: "S" });
    const jump = () => {
      this.g.jump();
    }, tap = (p) => {
      if (p.y > H * 0.72) this.g.slide(true);
      else {
        jump();
        this.g.jumpHeld(true);
      }
    };
    this.input.on("pointerdown", tap);
    this.input.on("pointerup", () => {
      this.g.jumpHeld(false);
      this.g.slide(false);
    });
    this.input.keyboard?.on("keydown-SPACE", jump);
    this.input.keyboard?.on("keydown-UP", jump);
    this.input.keyboard?.on("keydown-W", jump);
    this.cameras.main.fadeIn(250);
    window.__runner = this.g;
  }
  update(_t, delta) {
    if (this.ended) return;
    this.ad.update(_t, delta);
    const g = this.g, k = this.keys, dt = Math.min(delta, 50) / 1e3;
    const held = k.up.isDown || k.w.isDown || k.space.isDown || this.input.activePointer.isDown && this.input.activePointer.y <= H * 0.72;
    g.jumpHeld(held);
    g.slide(k.down.isDown || k.s.isDown || this.input.activePointer.isDown && this.input.activePointer.y > H * 0.72);
    g.step(dt);
    for (const e of g.events.splice(0)) this.handle(e);
    this.render();
    if (g.over || g.won) {
      this.ended = true;
      this.ad.end(g.won, g.score);
      this.time.delayedCall(g.won ? 800 : 1e3, () => this.scene.start("GameOver", { won: g.won, score: g.score, meters: Math.min(g.meters, g.course), coins: g.coinCount, course: g.course }));
    }
  }
  handle(e) {
    const [kind, arg] = e;
    if (kind === "jump") {
      sfx(this, arg === 2 ? "phaserUp1" : "impactSoft_heavy_000", 0.35, arg === 2 ? 1.3 : 1.2);
      this.dust.emitParticleAt(PX, GROUND, 6);
    } else if (kind === "land") {
      sfx(this, "impactSoft_heavy_000", 0.25, 0.9);
      this.dust.emitParticleAt(PX, GROUND, 5);
    } else if (kind === "coin") sfx(this, "click_001", 0.3, 1.6 + Math.min(1, this.g.coinCount % 8 * 0.08));
    else if (kind === "shield") {
      sfx(this, "powerUp3", 0.5);
      floatText(this, PX, GROUND - 100, "SHIELD", "#5ad1ff", 20);
    } else if (kind === "shieldbreak") {
      sfx(this, "impactPlate_light_000", 0.6);
      floatText(this, PX, GROUND - 100, "BLOCKED!", "#5ad1ff", 20);
      this.cameras.main.shake(120, 6e-3);
    } else if (kind === "hit" || kind === "fall") {
      sfx(this, "lowDown", 0.7);
      this.cameras.main.shake(220, 0.012);
      this.cameras.main.flash(120, 255, 80, 80, false);
    } else if (kind === "finish") {
      sfx(this, "jingles_HIT03", 0.6);
      label(this, W / 2, H / 2, "FINISH!", 56, "#ffd166").setDepth(30);
    }
  }
  place(o, make, sx) {
    let a = this.obj.get(o);
    if (!a) {
      a = make();
      this.obj.set(o, a);
    }
    for (const x of a) x.setX(sx + (x.__dx || 0));
    return a;
  }
  render() {
    const g = this.g, cam = g.cam;
    this.far.tilePositionX = cam * 0.12;
    this.near.tilePositionX = cam * 0.3;
    const gr = this.ground;
    gr.clear();
    const pits = g.obstacles.filter((o) => o.kind === "pit").sort((a, b) => a.x - b.x);
    let x0 = 0;
    const draw = (a, b) => {
      if (b > a) {
        gr.fillStyle(4140842, 1).fillRect(a, GROUND, b - a, H - GROUND);
        gr.fillStyle(7061337, 1).fillRect(a, GROUND, b - a, 12);
        gr.fillStyle(9427059, 1).fillRect(a, GROUND, b - a, 4);
      }
    };
    for (const p of pits) {
      const sx = p.x - cam;
      draw(x0, Math.min(W, sx));
      x0 = Math.max(x0, sx + p.w);
    }
    draw(x0, W);
    const live = /* @__PURE__ */ new Set();
    for (const o of g.obstacles) {
      const sx = o.x - cam;
      if (sx > W + 100 || sx + o.w < -100 || o.kind === "pit") continue;
      live.add(o);
      this.place(o, () => this.makeObstacle(o), sx);
    }
    for (const c of g.coins) {
      const sx = c.x - cam;
      if (sx > W + 40 || sx < -40) continue;
      if (c.got) {
        const a = this.obj.get(c);
        if (a) {
          a.forEach((i) => i.destroy());
          this.obj.delete(c);
        }
        continue;
      }
      live.add(c);
      this.place(c, () => {
        const i = this.add.image(0, c.y, "coin").setDepth(4);
        return [i];
      }, sx);
    }
    for (const c of g.shieldsOn) {
      const sx = c.x - cam;
      if (sx > W + 40 || sx < -40) continue;
      if (c.got) {
        const a = this.obj.get(c);
        if (a) {
          a.forEach((i) => i.destroy());
          this.obj.delete(c);
        }
        continue;
      }
      live.add(c);
      this.place(c, () => {
        const i = this.add.image(0, c.y, "shield").setDepth(4);
        this.tweens.add({ targets: i, y: c.y - 8, yoyo: true, repeat: -1, duration: 600 });
        return [i];
      }, sx);
    }
    for (const [k, a] of this.obj) if (!live.has(k)) {
      a.forEach((i) => i.destroy());
      this.obj.delete(k);
    }
    const r = this.runner, sl = g.sliding;
    r.setY(g.py).setScale(sl ? 1.25 : 1, sl ? SLIDE_H / PH : 1);
    r.setRotation(g.airborne ? Phaser5.Math.Clamp(g.vy / 2400, -0.25, 0.3) : Math.sin(g.time * 22) * 0.05);
    r.setAlpha(g.invuln > 0 ? Math.floor(g.time * 16) % 2 ? 0.35 : 1 : 1);
    this.aura.setVisible(g.shield).setPosition(PX, g.py - g.ph / 2).setScale(g.ph / 58 + 0.3);
    this.hud.setText(`SCORE ${g.score}    ${Math.min(g.meters, g.course)}/${g.course} m    LIVES ${"\u2665".repeat(Math.max(0, g.lives))}`);
    const pg = this.progress;
    pg.clear();
    pg.fillStyle(0, 0.5).fillRoundedRect(W - 260, 14, 244, 10, 5);
    pg.fillStyle(16765286, 1).fillRoundedRect(W - 260, 14, 244 * Math.min(1, cam / (g.course * M)), 10, 5);
  }
  makeObstacle(o) {
    if (o.kind === "block") return [this.add.image(0, GROUND, "block").setOrigin(0, 1).setDisplaySize(o.w, o.h).setDepth(4)];
    if (o.kind === "spikes") {
      const out2 = [];
      for (let i = 0; i < Math.round(o.w / 30); i++) {
        const s = this.add.image(i * 30, GROUND, "spike").setOrigin(0, 1).setDepth(4);
        s.__dx = i * 30;
        out2.push(s);
      }
      return out2;
    }
    const out = [];
    const n = Math.round(o.w / 40);
    for (let i = 0; i < n; i++) {
      const s = this.add.image(i * 40, GROUND - 84, "bar").setOrigin(0, 0).setDepth(4);
      s.__dx = i * 40;
      out.push(s);
    }
    return out;
  }
};

// conductor/skill_seeds/phaser__runner__medium/units/integration_pass/integration_pass/scenes/GameOverScene.ts
import Phaser6 from "phaser";
var GameOverScene = class extends Phaser6.Scene {
  constructor() {
    super("GameOver");
  }
  create(data) {
    const cfg = cfgOf(this);
    this.add.rectangle(0, 0, W, H, 1054510).setOrigin(0);
    sfx(this, data.won ? "jingles_HIT03" : "jingles_HIT00");
    label(this, W / 2, 120, data.won ? "FINISH!" : "TRIPPED UP", 54, data.won ? cfg.accent : "#ff7b7b").setStroke("#000", 8);
    label(this, W / 2, 190, `${data.meters} / ${data.course} m   \xB7   ${data.coins} coins`, 20, "#cfd8f0");
    label(this, W / 2, 255, "SCORE " + data.score, 34);
    const prev = best.get("runner");
    if (data.score > prev) {
      best.set("runner", data.score);
      label(this, W / 2, 308, "NEW BEST!", 20, cfg.accent);
    } else label(this, W / 2, 308, "BEST " + prev, 16, "#9fb0d8");
    button(this, W / 2 - 150, 410, "RUN AGAIN", () => this.scene.start("Game"), "btn_big");
    button(this, W / 2 + 150, 410, "MENU", () => this.scene.start("MainMenu"), "btn_big");
    this.input.keyboard?.once("keydown-ENTER", () => this.scene.start("Game"));
  }
};

// conductor/skill_seeds/phaser__runner__medium/units/integration_pass/integration_pass/main.ts
var config = {
  type: Phaser7.AUTO,
  parent: "game",
  width: 960,
  height: 540,
  backgroundColor: "#0c1020",
  scale: { mode: Phaser7.Scale.FIT, autoCenter: Phaser7.Scale.CENTER_BOTH },
  scene: [PreloaderScene, MainMenuScene, GameScene, GameOverScene]
};
var game = new Phaser7.Game(config);
window.game = game;
var main_default = game;
export {
  main_default as default
};
