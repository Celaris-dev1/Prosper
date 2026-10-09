var __defProp = Object.defineProperty;
var __defNormalProp = (obj, key, value) => key in obj ? __defProp(obj, key, { enumerable: true, configurable: true, writable: true, value }) : obj[key] = value;
var __publicField = (obj, key, value) => __defNormalProp(obj, typeof key !== "symbol" ? key + "" : key, value);

// phaser__breakout__medium/units/integration_pass/integration_pass/main.ts
import Phaser7 from "phaser";

// phaser__breakout__medium/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
import Phaser2 from "phaser";

// phaser__breakout__medium/units/ui_system/Ui.ts
import Phaser from "phaser";
var W = 960;
var H = 540;
var DEFAULT_CFG = { title: "BRICK BREAK", difficulty: "normal", lives: 3, paddleWidth: 110, levels: 5, powerups: true, accent: "#ffb347", accent2: "#5ad1ff" };
var cfgOf = (scene) => ({ ...DEFAULT_CFG, ...scene.cache.json.get("config") || {} });
var hex = (c) => parseInt(c.replace("#", ""), 16);
var shade = (c, k) => {
  const f = (v) => Math.round(k >= 0 ? v + (255 - v) * k : v * (1 + k));
  return f(c >> 16 & 255) << 16 | f(c >> 8 & 255) << 8 | f(c & 255);
};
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

// phaser__breakout__medium/units/breakout_system/Breakout.ts
var W2 = 960;
var H2 = 540;
var PADDLE_Y = 500;
var PADDLE_H = 14;
var BALL_R = 8;
var COLS = 12;
var BRICK_W = 72;
var BRICK_H = 26;
var GAP = 4;
var TOP = 70;
var LEFT = (W2 - COLS * (BRICK_W + GAP) + GAP) / 2;
var LEVELS = [
  ["............", "111111111111", "222222222222", "111111111111", "............"],
  [".1.1.1.1.1.1", "2.2.2.2.2.2.", ".3.3.3.3.3.3", "2.2.2.2.2.2.", ".1.1.1.1.1.1"],
  ["111111111111", "1..........1", "1.2222222P.1", "1..........1", "111111111111"],
  ["333333333333", "2P2P2P2P2P2P", "111111111111", "..1111111111", "....3333...."],
  ["P1P1P1P1P1P1", "222222222222", "3.3.3.3.3.3.", "222222222222", "1P1P1P1P1P1P"]
];
var POWER_KINDS = ["wide", "multi", "slow", "life"];
var rng = (seed) => {
  let s = seed >>> 0 || 1;
  return () => {
    s = Math.imul(s, 1664525) + 1013904223 >>> 0;
    return s / 4294967296;
  };
};
var Breakout = class {
  constructor(o = {}) {
    __publicField(this, "paddleX", W2 / 2);
    __publicField(this, "padV", 0);
    __publicField(this, "lastPaddleX", W2 / 2);
    __publicField(this, "basePaddleW");
    __publicField(this, "wideUntil", 0);
    __publicField(this, "slowUntil", 0);
    __publicField(this, "time", 0);
    __publicField(this, "balls", []);
    __publicField(this, "bricks", []);
    __publicField(this, "caps", []);
    __publicField(this, "lives");
    __publicField(this, "score", 0);
    __publicField(this, "combo", 1);
    __publicField(this, "level", 0);
    __publicField(this, "totalLevels");
    __publicField(this, "baseSpeed");
    __publicField(this, "powerups");
    __publicField(this, "over", false);
    __publicField(this, "won", false);
    __publicField(this, "events", []);
    __publicField(this, "rnd");
    this.lives = o.lives ?? 3;
    this.basePaddleW = o.paddleWidth ?? 110;
    this.totalLevels = Math.max(1, Math.min(LEVELS.length, o.levels ?? LEVELS.length));
    this.baseSpeed = 360 * (o.speed ?? 1);
    this.powerups = o.powerups ?? true;
    this.rnd = rng(o.seed ?? 1);
    this.buildLevel();
    this.serve();
  }
  get paddleW() {
    return this.time < this.wideUntil ? this.basePaddleW * 1.5 : this.basePaddleW;
  }
  get speed() {
    const s = this.baseSpeed * (1 + this.level * 0.07);
    return this.time < this.slowUntil ? s * 0.7 : s;
  }
  get remaining() {
    return this.bricks.filter((b) => b.alive).length;
  }
  buildLevel() {
    this.bricks = [];
    this.caps = [];
    LEVELS[this.level].forEach((row, r) => [...row.padEnd(COLS, ".")].slice(0, COLS).forEach((ch, c) => {
      if (ch === ".") return;
      const hp = ch === "P" ? 1 : +ch;
      this.bricks.push({ x: LEFT + c * (BRICK_W + GAP), y: TOP + r * (BRICK_H + GAP), hp, maxHp: hp, power: ch === "P", alive: true });
    }));
  }
  serve() {
    this.balls = [{ x: this.paddleX, y: PADDLE_Y - PADDLE_H / 2 - BALL_R - 1, vx: 0, vy: 0, stuck: true }];
    this.combo = 1;
  }
  /** Set the paddle centre (mouse, touch, or the bot). Stuck balls ride on it. */
  movePaddle(x) {
    const h = this.paddleW / 2;
    this.paddleX = Math.max(h, Math.min(W2 - h, x));
    for (const b of this.balls) if (b.stuck) b.x = this.paddleX;
  }
  /** Launch every stuck ball upward, a little off vertical so it does not just go straight up and down. */
  launch() {
    for (const b of this.balls) if (b.stuck) {
      b.stuck = false;
      const a = (this.rnd() - 0.5) * 0.6;
      b.vx = Math.sin(a) * this.speed;
      b.vy = -Math.cos(a) * this.speed;
    }
  }
  get waiting() {
    return this.balls.some((b) => b.stuck);
  }
  step(dt) {
    if (this.over || this.won) return;
    this.time += dt;
    this.padV = (this.paddleX - this.lastPaddleX) / dt;
    this.lastPaddleX = this.paddleX;
    const sub = Math.max(1, Math.ceil(this.speed * dt / (BALL_R * 0.5)));
    for (let i = 0; i < sub; i++) this.moveBalls(dt / sub);
    for (const c of this.caps) c.y += 160 * dt;
    for (const c of this.caps) if (c.y > PADDLE_Y - PADDLE_H / 2 && c.y < PADDLE_Y + PADDLE_H && Math.abs(c.x - this.paddleX) < this.paddleW / 2 + 12) {
      this.take(c);
      c.y = H2 + 100;
    }
    this.caps = this.caps.filter((c) => c.y < H2 + 20);
    this.balls = this.balls.filter((b) => b.stuck || b.y - BALL_R <= H2);
    if (!this.balls.length) {
      this.lives--;
      this.events.push(["lost"]);
      if (this.lives <= 0) {
        this.over = true;
        this.events.push(["over"]);
      } else {
        this.wideUntil = 0;
        this.serve();
      }
    }
    if (!this.over && this.remaining === 0) {
      this.events.push(["clear", this.level + 1]);
      this.score += 200 * (this.level + 1);
      if (this.level + 1 >= this.totalLevels) {
        this.won = true;
        this.events.push(["won"]);
      } else {
        this.level++;
        this.buildLevel();
        this.serve();
      }
    }
  }
  take(c) {
    this.events.push(["power", c.kind]);
    if (c.kind === "wide") this.wideUntil = this.time + 14;
    else if (c.kind === "slow") this.slowUntil = this.time + 10;
    else if (c.kind === "life") this.lives = Math.min(9, this.lives + 1);
    else if (c.kind === "multi") {
      const src = this.balls.find((b) => !b.stuck);
      if (src) for (const da of [-0.35, 0.35]) {
        const a = Math.atan2(src.vy, src.vx) + da, s = Math.hypot(src.vx, src.vy);
        this.balls.push({ x: src.x, y: src.y, vx: Math.cos(a) * s, vy: Math.sin(a) * s, stuck: false });
      }
    }
    this.score += 50;
  }
  moveBalls(dt) {
    for (const b of this.balls) {
      if (b.stuck) continue;
      b.x += b.vx * dt;
      b.y += b.vy * dt;
      if (b.x < BALL_R) {
        b.x = BALL_R;
        b.vx = Math.abs(b.vx);
        this.events.push(["wall"]);
      } else if (b.x > W2 - BALL_R) {
        b.x = W2 - BALL_R;
        b.vx = -Math.abs(b.vx);
        this.events.push(["wall"]);
      }
      if (b.y < BALL_R) {
        b.y = BALL_R;
        b.vy = Math.abs(b.vy);
        this.events.push(["wall"]);
      }
      const pw = this.paddleW / 2;
      if (b.vy > 0 && b.y + BALL_R >= PADDLE_Y - PADDLE_H / 2 && b.y - BALL_R <= PADDLE_Y + PADDLE_H / 2 && Math.abs(b.x - this.paddleX) <= pw + BALL_R) {
        const off = Math.max(-1, Math.min(1, (b.x - this.paddleX) / pw)), s = this.speed;
        const ang = Math.max(-1.1, Math.min(1.1, off * 1 + Math.max(-0.35, Math.min(0.35, this.padV / 2500)) + (this.rnd() - 0.5) * 0.2));
        b.vx = Math.sin(ang) * s;
        b.vy = -Math.cos(ang) * s;
        b.y = PADDLE_Y - PADDLE_H / 2 - BALL_R;
        this.combo = 1;
        this.events.push(["paddle"]);
      }
      for (const k of this.bricks) {
        if (!k.alive) continue;
        const nx = Math.max(k.x, Math.min(b.x, k.x + BRICK_W)), ny = Math.max(k.y, Math.min(b.y, k.y + BRICK_H)), dx = b.x - nx, dy = b.y - ny;
        if (dx * dx + dy * dy > BALL_R * BALL_R) continue;
        const overlapX = Math.min(b.x + BALL_R - k.x, k.x + BRICK_W - (b.x - BALL_R)), overlapY = Math.min(b.y + BALL_R - k.y, k.y + BRICK_H - (b.y - BALL_R));
        if (overlapX < overlapY) b.vx = (b.x < k.x + BRICK_W / 2 ? -1 : 1) * Math.abs(b.vx);
        else b.vy = (b.y < k.y + BRICK_H / 2 ? -1 : 1) * Math.abs(b.vy);
        this.hit(k);
        break;
      }
    }
  }
  hit(k) {
    k.hp--;
    this.score += 10 * this.combo;
    this.combo = Math.min(8, this.combo + 1);
    if (k.hp > 0) {
      this.events.push(["brick", k]);
      return;
    }
    k.alive = false;
    this.events.push(["break", k]);
    this.score += 20;
    if (this.powerups && (k.power || this.rnd() < 0.06)) this.caps.push({ x: k.x + BRICK_W / 2, y: k.y + BRICK_H / 2, kind: POWER_KINDS[Math.floor(this.rnd() * (this.rnd() < 0.15 ? 4 : 3))] });
  }
  save() {
    return JSON.stringify({ level: this.level, score: this.score, lives: this.lives });
  }
};

// phaser__breakout__medium/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
var SOUNDS = ["click_001", "confirmation_001", "error_004", "impactGeneric_light_000", "impactPlate_light_000", "impactSoft_heavy_000", "powerUp3", "phaserUp1", "lowDown", "jingles_HIT03", "jingles_HIT00"];
var BRICK_COLORS = [5951999, 8315009, 16765286, 16748451];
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
    make("bg_breakout", W, H, () => {
      const top = [7, 11, 31], bot = [29, 18, 66];
      for (let y = 0; y < H; y++) {
        const t = y / H, c = top.map((v, i) => Math.round(v + (bot[i] - v) * t));
        g.fillStyle(c[0] << 16 | c[1] << 8 | c[2], 1).fillRect(0, y, W, 1);
      }
      for (let i = 0; i < 14; i++) g.fillStyle(5951999, 0.012).fillCircle(W * 0.18, H * 0.16, 360 - i * 24);
      for (let i = 0; i < 14; i++) g.fillStyle(11758591, 0.014).fillCircle(W * 0.86, H * 0.92, 420 - i * 28);
      g.lineStyle(1, 8228863, 0.05);
      for (let x = 0; x <= W; x += 48) g.lineBetween(x, 0, x, H);
      for (let y = 0; y <= H; y += 48) g.lineBetween(0, y, W, y);
    });
    const stars = (key, n, maxR, alpha) => make(key, W, H, () => {
      let s = key.length * 9973 + n;
      const rnd = () => {
        s = Math.imul(s, 1664525) + 1013904223 >>> 0;
        return s / 4294967296;
      };
      for (let i = 0; i < n; i++) g.fillStyle(16777215, alpha * (0.4 + rnd() * 0.6)).fillCircle(rnd() * W, rnd() * H, 0.5 + rnd() * maxR);
    });
    stars("stars_far", 150, 0.9, 0.55);
    stars("stars_near", 40, 1.8, 0.9);
    BRICK_COLORS.forEach((c, i) => make("brick" + i, BRICK_W, BRICK_H, () => {
      const r = 5, dark = shade(c, -0.45), light = shade(c, 0.45);
      g.fillStyle(0, 0.45).fillRoundedRect(1, 3, BRICK_W - 2, BRICK_H - 2, r);
      g.fillStyle(dark, 1).fillRoundedRect(0, 0, BRICK_W, BRICK_H - 2, r);
      g.fillStyle(c, 1).fillRoundedRect(1, 1, BRICK_W - 2, BRICK_H - 5, r - 1);
      g.fillStyle(shade(c, -0.12), 0.8).fillRoundedRect(2, BRICK_H / 2, BRICK_W - 4, BRICK_H / 2 - 5, 3);
      g.fillStyle(light, 1).fillRoundedRect(3, 3, BRICK_W - 6, 5, 2);
      g.fillStyle(16777215, 0.7).fillRoundedRect(6, 4, BRICK_W * 0.42, 2, 1);
      g.lineStyle(1, 0, 0.35).strokeRoundedRect(0.5, 0.5, BRICK_W - 1, BRICK_H - 2, r);
      if (i === 3) {
        const cx = BRICK_W / 2, cy = (BRICK_H - 2) / 2;
        g.fillStyle(16777215, 0.95).fillPoints([{ x: cx, y: cy - 6 }, { x: cx + 6, y: cy }, { x: cx, y: cy + 6 }, { x: cx - 6, y: cy }], true);
        g.fillStyle(16726891, 0.9).fillPoints([{ x: cx, y: cy - 3 }, { x: cx + 3, y: cy }, { x: cx, y: cy + 3 }, { x: cx - 3, y: cy }], true);
      }
    }));
    make("crack", BRICK_W, BRICK_H, () => {
      g.lineStyle(1.5, 0, 0.55).beginPath().moveTo(22, 0).lineTo(29, 9).lineTo(24, 15).lineTo(34, BRICK_H).strokePath();
      g.lineStyle(1, 0, 0.45).beginPath().moveTo(50, 0).lineTo(45, 10).lineTo(55, 16).lineTo(51, BRICK_H).strokePath();
    });
    make("paddle", 200, PADDLE_H + 10, () => {
      const h = PADDLE_H + 10;
      g.fillStyle(16757575, 0.25).fillRoundedRect(-2, 0, 204, h, 10);
      g.fillStyle(15265532, 1).fillRoundedRect(0, 2, 200, PADDLE_H + 4, 8);
      g.fillStyle(10135240, 1).fillRoundedRect(0, 2 + (PADDLE_H + 4) * 0.55, 200, (PADDLE_H + 4) * 0.45, 7);
      g.fillStyle(16757575, 1).fillRoundedRect(0, 2, 18, PADDLE_H + 4, 8).fillRoundedRect(182, 2, 18, PADDLE_H + 4, 8);
      g.fillStyle(16777215, 0.85).fillRoundedRect(22, 4, 156, 3, 2);
    });
    make("ball", 40, 40, () => {
      for (let r = 19; r >= 10; r--) g.fillStyle(8380671, 0.035 + (19 - r) * 0.03).fillCircle(20, 20, r);
      g.fillStyle(11463167, 1).fillCircle(20, 20, BALL_R + 1);
      g.fillStyle(16777215, 1).fillCircle(20, 20, BALL_R - 1);
      g.fillStyle(16777215, 1).fillCircle(18, 17, 2.5);
    });
    make("glow", 64, 64, () => {
      for (let r = 31; r >= 1; r--) g.fillStyle(16777215, 0.05).fillCircle(32, 32, r);
    });
    make("shard", 8, 4, () => {
      g.fillStyle(16777215, 1).fillRoundedRect(0, 0, 8, 4, 1);
    });
    [["wide", 5951999], ["multi", 16748451], ["slow", 16765286], ["life", 8315009]].forEach(([k, c]) => make("cap_" + k, 34, 20, () => {
      g.fillStyle(shade(c, -0.4), 1).fillRoundedRect(0, 2, 34, 18, 9);
      g.fillStyle(c, 1).fillRoundedRect(1, 1, 32, 16, 8);
      g.fillStyle(16777215, 0.6).fillRoundedRect(4, 3, 26, 4, 2);
      g.lineStyle(1.5, 16777215, 0.9).strokeRoundedRect(1, 1, 32, 16, 8);
    }));
    g.destroy();
    makeButtonTexture(this, "btn", 150, 38, 1844544, 16757575);
    makeButtonTexture(this, "btn_big", 260, 56, 1844544, 16757575);
    this.scene.start("MainMenu");
  }
};

// phaser__breakout__medium/units/integration_pass/integration_pass/scenes/MainMenuScene.ts
import Phaser3 from "phaser";
var MainMenuScene = class extends Phaser3.Scene {
  constructor() {
    super("MainMenu");
  }
  create() {
    const cfg = cfgOf(this);
    this.add.image(0, 0, "bg_breakout").setOrigin(0);
    for (let r = 0; r < 4; r++) for (let c = 0; c < 12; c++) {
      const k = this.add.image(30 + c * 76 + 36, 40 + r * 30, "brick" + (r + c) % 3).setAlpha(0.35);
      this.tweens.add({ targets: k, y: k.y + 6, duration: 1400 + c * 60, yoyo: true, repeat: -1, ease: "Sine.easeInOut" });
    }
    const ball = this.add.image(W / 2, 330, "ball");
    this.tweens.add({ targets: ball, x: { from: 200, to: 760 }, y: { from: 250, to: 330 }, duration: 1500, yoyo: true, repeat: -1, ease: "Sine.easeInOut" });
    this.add.image(W / 2, 380, "paddle").setScale(0.6, 1);
    label(this, W / 2, 170, cfg.title, 60, cfg.accent).setStroke("#000", 8);
    label(this, W / 2, 225, "Aim with the paddle edges. Catch the capsules.", 17, "#cfd8f0");
    button(this, W / 2, 440, "PLAY", () => {
      sfx(this, "confirmation_001");
      this.scene.start("Game");
    }, "btn_big");
    label(this, W / 2, 505, "mouse / arrows / A D to move \xB7 click or SPACE to launch", 14, "#9fb0d8");
    const b = best.get("breakout");
    if (b) label(this, W / 2, 24, "BEST " + b, 16, cfg.accent);
    this.input.keyboard?.once("keydown-ENTER", () => this.scene.start("Game"));
    this.input.keyboard?.once("keydown-SPACE", () => this.scene.start("Game"));
  }
};

// phaser__breakout__medium/units/integration_pass/integration_pass/scenes/GameScene.ts
import Phaser5 from "phaser";

// phaser__breakout__medium/units/integration_pass/integration_pass/addons/host.ts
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

// phaser__breakout__medium/units/integration_pass/integration_pass/addons/accessibility/index.ts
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

// phaser__breakout__medium/units/integration_pass/integration_pass/addons/achievements/index.ts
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

// phaser__breakout__medium/units/integration_pass/integration_pass/addons/daily_challenge/index.ts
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

// phaser__breakout__medium/units/integration_pass/integration_pass/addons/leaderboard/index.ts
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

// phaser__breakout__medium/units/integration_pass/integration_pass/addons/index.ts
var ADDONS = [
  [addon, {}],
  [addon2, { "milestones": [500, 2e3, 5e3] }],
  [addon3, { "bannerMs": 3e3 }],
  [addon4, { "keep": 10, "show": 5 }]
];

// phaser__breakout__medium/units/integration_pass/integration_pass/addons_glue.ts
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

// phaser__breakout__medium/units/integration_pass/integration_pass/scenes/GameScene.ts
var SPEED = { easy: 0.85, normal: 1, hard: 1.2 };
var TRAIL = 9;
var GameScene = class extends Phaser5.Scene {
  constructor() {
    super("Game");
    __publicField(this, "g");
    __publicField(this, "brickImgs", /* @__PURE__ */ new Map());
    __publicField(this, "cracks", /* @__PURE__ */ new Map());
    __publicField(this, "ballImgs", []);
    __publicField(this, "capImgs", []);
    __publicField(this, "trails", []);
    __publicField(this, "trailG");
    __publicField(this, "paddle");
    __publicField(this, "paddleKey", "");
    __publicField(this, "stars", []);
    __publicField(this, "hud");
    __publicField(this, "sub");
    __publicField(this, "keys");
    __publicField(this, "bursts");
    __publicField(this, "level", -1);
    __publicField(this, "ended", false);
    __publicField(this, "ad");
  }
  create() {
    const cfg = cfgOf(this), d = ["easy", "normal", "hard"].includes(cfg.difficulty) ? cfg.difficulty : "normal";
    this.g = new Breakout({ lives: Math.max(1, cfg.lives + (d === "easy" ? 2 : d === "hard" ? -1 : 0)), paddleWidth: cfg.paddleWidth, levels: cfg.levels, speed: SPEED[d], powerups: !!cfg.powerups, seed: runSeed() });
    this.brickImgs.clear();
    this.cracks.clear();
    this.ballImgs = [];
    this.capImgs = [];
    this.trails = [];
    this.level = -1;
    this.ended = false;
    this.paddleKey = "";
    this.ad = startAddons(this, cfg.title, () => this.g.score);
    this.add.image(0, 0, "bg_breakout").setOrigin(0).setDepth(-10);
    this.stars = [
      this.add.tileSprite(0, 0, W, H, "stars_far").setOrigin(0).setDepth(-9),
      this.add.tileSprite(0, 0, W, H, "stars_near").setOrigin(0).setDepth(-8)
    ];
    const frame = this.add.graphics().setDepth(-6), accent2 = hex(cfg.accent2);
    frame.lineStyle(14, accent2, 0.08).strokeRoundedRect(4, 4, W - 8, H - 8, 16);
    frame.lineStyle(2, accent2, 0.55).strokeRoundedRect(7, 7, W - 14, H - 14, 12);
    frame.lineStyle(1, 16777215, 0.12).strokeRoundedRect(10, 10, W - 20, H - 20, 10);
    const bar = this.add.graphics().setDepth(19);
    bar.fillStyle(0, 0.4).fillRect(0, 0, W, 38);
    bar.fillStyle(hex(cfg.accent), 0.7).fillRect(0, 37, W, 2);
    this.trailG = this.add.graphics().setDepth(5.5);
    this.paddle = this.add.graphics().setDepth(5);
    this.hud = this.add.text(18, 9, "", { ...FONT, fontSize: "16px", color: cfg.accent, stroke: "#000", strokeThickness: 3 }).setDepth(20);
    this.sub = this.add.text(W / 2, H - 20, "", { ...FONT, fontSize: "15px", color: "#cfd8f0", stroke: "#000", strokeThickness: 3 }).setOrigin(0.5).setDepth(20);
    this.bursts = this.add.particles(0, 0, "shard", { speed: { min: 90, max: 280 }, angle: { min: 0, max: 360 }, rotate: { min: 0, max: 360 }, lifespan: 520, scale: { start: 1.1, end: 0 }, gravityY: 520, emitting: false }).setDepth(8);
    this.keys = this.input.keyboard.addKeys({ left: "LEFT", right: "RIGHT", a: "A", d: "D", space: "SPACE" });
    this.input.on("pointermove", (p) => this.g.movePaddle(p.x));
    this.input.on("pointerdown", (p) => {
      this.g.movePaddle(p.x);
      this.g.launch();
    });
    this.input.keyboard?.on("keydown-SPACE", () => this.g.launch());
    this.syncLevel();
    this.cameras.main.fadeIn(250);
    window.__breakout = this.g;
  }
  syncLevel() {
    if (this.level === this.g.level) return;
    this.level = this.g.level;
    for (const img of this.brickImgs.values()) img.destroy();
    this.brickImgs.clear();
    for (const img of this.cracks.values()) img.destroy();
    this.cracks.clear();
    for (const b of this.g.bricks) this.brickImgs.set(b, this.add.image(b.x + BRICK_W / 2, b.y + BRICK_H / 2, "brick" + (b.power ? 3 : b.maxHp - 1)).setDepth(2));
    this.cameras.main.flash(150, 255, 255, 255, false);
  }
  update(_t, delta) {
    if (this.ended) return;
    this.ad.update(_t, delta);
    const dt = Math.min(delta, 50) / 1e3, k = this.keys, g = this.g;
    this.stars[0].tilePositionY += 4 * dt;
    this.stars[1].tilePositionY += 11 * dt;
    if (k.left.isDown || k.a.isDown) g.movePaddle(g.paddleX - 620 * dt);
    if (k.right.isDown || k.d.isDown) g.movePaddle(g.paddleX + 620 * dt);
    g.step(dt);
    for (const e of g.events.splice(0)) this.handle(e);
    this.render();
    if (g.over || g.won) {
      this.ended = true;
      this.ad.end(g.won, g.score);
      this.time.delayedCall(g.won ? 700 : 900, () => this.scene.start("GameOver", { won: g.won, score: g.score, level: g.level + 1 }));
    }
  }
  handle(e) {
    const [kind, arg] = e;
    if (kind === "paddle") {
      sfx(this, "impactGeneric_light_000", 0.5, 1);
      this.bursts.setParticleTint(16777215);
      this.bursts.emitParticleAt(this.g.paddleX, PADDLE_Y - PADDLE_H, 5);
    } else if (kind === "wall") sfx(this, "click_001", 0.25, 1.4);
    else if (kind === "brick") {
      sfx(this, "impactPlate_light_000", 0.45, 1 + this.g.combo * 0.04);
      const img = this.brickImgs.get(arg);
      if (img) {
        img.setTintFill(16777215);
        this.time.delayedCall(70, () => {
          if (img.active) img.clearTint();
        });
        this.tweens.add({ targets: img, scaleY: { from: 1.12, to: 1 }, duration: 110, ease: "Back.out" });
      }
      let crack = this.cracks.get(arg);
      if (!crack) {
        crack = this.add.image(arg.x + BRICK_W / 2, arg.y + BRICK_H / 2, "crack").setDepth(3);
        this.cracks.set(arg, crack);
      }
    } else if (kind === "break") {
      sfx(this, "impactPlate_light_000", 0.55, 0.9 + this.g.combo * 0.05);
      const cx = arg.x + BRICK_W / 2, cy = arg.y + BRICK_H / 2, colour = BRICK_COLORS[arg.power ? 3 : arg.maxHp - 1];
      const img = this.brickImgs.get(arg);
      if (img) {
        img.destroy();
        this.brickImgs.delete(arg);
      }
      this.cracks.get(arg)?.destroy();
      this.cracks.delete(arg);
      this.bursts.setParticleTint(colour);
      this.bursts.emitParticleAt(cx, cy, 14);
      const pop = this.add.image(cx, cy, "glow").setTint(colour).setDepth(7).setScale(1.1).setAlpha(0.9);
      this.tweens.add({ targets: pop, scale: 2.6, alpha: 0, duration: 280, ease: "Quad.out", onComplete: () => pop.destroy() });
      this.cameras.main.shake(90, 35e-4);
      floatText(this, cx, arg.y, "+" + 10 * this.g.combo, "#ffffff", 16);
    } else if (kind === "lost") {
      sfx(this, "lowDown", 0.7);
      this.cameras.main.shake(260, 0.012);
    } else if (kind === "power") {
      sfx(this, "powerUp3", 0.6);
      floatText(this, this.g.paddleX, PADDLE_Y - 30, String(arg).toUpperCase(), "#ffd166", 20);
    } else if (kind === "clear") {
      sfx(this, "jingles_HIT03", 0.6);
      this.syncLevel();
      label(this, W / 2, H / 2, "LEVEL " + arg + " CLEARED", 40, cfgOf(this).accent).setDepth(30);
    }
  }
  drawPaddle(g) {
    const wide = g.paddleW > g.basePaddleW, key = g.paddleW.toFixed(1) + (wide ? "w" : "");
    this.paddle.setPosition(g.paddleX, PADDLE_Y);
    if (key === this.paddleKey) return;
    this.paddleKey = key;
    const w = g.paddleW, x = -w / 2, y = -PADDLE_H / 2, h = PADDLE_H, col = wide ? 8382975 : 16757575;
    const p = this.paddle.clear();
    p.fillStyle(col, 0.22).fillRoundedRect(x - 8, y - 6, w + 16, h + 12, 12);
    p.fillStyle(0, 0.4).fillRoundedRect(x + 2, y + 4, w, h, 7);
    p.fillStyle(shade(col, -0.35), 1).fillRoundedRect(x, y, w, h, 7);
    p.fillStyle(15265532, 1).fillRoundedRect(x + 1, y, w - 2, h - 3, 6);
    p.fillStyle(12108768, 1).fillRoundedRect(x + 1, y + h * 0.5, w - 2, h * 0.5 - 2, 5);
    p.fillStyle(16777215, 0.9).fillRoundedRect(x + 8, y + 2, w - 16, 2.5, 1.5);
    p.fillStyle(col, 1).fillCircle(x + 7, y + h / 2 - 1, h / 2 - 1).fillCircle(x + w - 7, y + h / 2 - 1, h / 2 - 1);
    p.fillStyle(16777215, 0.7).fillCircle(x + 6, y + h / 2 - 3, 1.6).fillCircle(x + w - 8, y + h / 2 - 3, 1.6);
  }
  render() {
    const g = this.g;
    this.syncLevel();
    this.drawPaddle(g);
    while (this.ballImgs.length < g.balls.length) this.ballImgs.push(this.add.image(0, 0, "ball").setDepth(6));
    while (this.ballImgs.length > g.balls.length) this.ballImgs.pop().destroy();
    this.trails.length = g.balls.length;
    this.trailG.clear();
    g.balls.forEach((b, i) => {
      this.ballImgs[i].setPosition(b.x, b.y).setTint(g.time < g.slowUntil ? 16765286 : 16777215);
      const tr = this.trails[i] = this.trails[i] || [];
      if (b.stuck) {
        tr.length = 0;
        return;
      }
      tr.unshift({ x: b.x, y: b.y });
      if (tr.length > TRAIL) tr.length = TRAIL;
      const tint = g.time < g.slowUntil ? 16765286 : 10217471;
      tr.forEach((p, j) => {
        const f = 1 - j / TRAIL;
        this.trailG.fillStyle(tint, 0.32 * f).fillCircle(p.x, p.y, BALL_R * (0.35 + 0.65 * f));
      });
    });
    while (this.capImgs.length < g.caps.length) this.capImgs.push(this.add.image(0, 0, "cap_wide").setDepth(4));
    while (this.capImgs.length > g.caps.length) this.capImgs.pop().destroy();
    g.caps.forEach((c, i) => this.capImgs[i].setTexture("cap_" + c.kind).setPosition(c.x, c.y));
    this.hud.setText(`SCORE ${g.score}    LEVEL ${g.level + 1}/${g.totalLevels}    LIVES ${"\u2665".repeat(Math.max(0, g.lives))}    COMBO x${g.combo}`);
    this.sub.setText(g.waiting ? "CLICK OR PRESS SPACE TO LAUNCH" : "");
  }
};

// phaser__breakout__medium/units/integration_pass/integration_pass/scenes/GameOverScene.ts
import Phaser6 from "phaser";
var GameOverScene = class extends Phaser6.Scene {
  constructor() {
    super("GameOver");
  }
  create(data) {
    const cfg = cfgOf(this);
    this.add.image(0, 0, "bg_breakout").setOrigin(0);
    sfx(this, data.won ? "jingles_HIT03" : "jingles_HIT00");
    label(this, W / 2, 130, data.won ? "ALL BRICKS BROKEN" : "GAME OVER", 50, data.won ? cfg.accent : "#ff7b7b").setStroke("#000", 8);
    label(this, W / 2, 200, data.won ? "every level cleared" : `you reached level ${data.level}`, 18, "#cfd8f0");
    label(this, W / 2, 260, "SCORE " + data.score, 32);
    const prev = best.get("breakout");
    if (data.score > prev) {
      best.set("breakout", data.score);
      label(this, W / 2, 310, "NEW BEST!", 20, cfg.accent);
    } else label(this, W / 2, 310, "BEST " + prev, 16, "#9fb0d8");
    button(this, W / 2 - 150, 410, "PLAY AGAIN", () => this.scene.start("Game"), "btn_big");
    button(this, W / 2 + 150, 410, "MENU", () => this.scene.start("MainMenu"), "btn_big");
    this.input.keyboard?.once("keydown-ENTER", () => this.scene.start("Game"));
  }
};

// phaser__breakout__medium/units/integration_pass/integration_pass/main.ts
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
