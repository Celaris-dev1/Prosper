var __defProp = Object.defineProperty;
var __defNormalProp = (obj, key, value) => key in obj ? __defProp(obj, key, { enumerable: true, configurable: true, writable: true, value }) : obj[key] = value;
var __publicField = (obj, key, value) => __defNormalProp(obj, typeof key !== "symbol" ? key + "" : key, value);

// conductor/skill_seeds/phaser__management__small/units/integration_pass/integration_pass/main.ts
import Phaser6 from "phaser";

// conductor/skill_seeds/phaser__management__small/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
import Phaser2 from "phaser";

// conductor/skill_seeds/phaser__management__small/units/ui_system/Ui.ts
import Phaser from "phaser";
var W = 960;
var H = 540;
var DEFAULT_CFG = { title: "TINY TYCOON", goal: 5e6, difficulty: "normal", clickPower: 1, accent: "#ffd23f", accent2: "#7ad66b" };
var cfgOf = (scene) => ({ ...DEFAULT_CFG, ...scene.cache.json.get("config") || {} });
var hex = (c) => parseInt(c.replace("#", ""), 16);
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
function bar(scene, x, y, w, h, color) {
  const back = scene.add.rectangle(x, y, w, h, 0, 0.7).setOrigin(0, 0.5), fill = scene.add.rectangle(x, y, w, h - 2, color).setOrigin(0, 0.5);
  return { back, fill, set(f) {
    fill.width = Math.max(0, w * Phaser.Math.Clamp(f, 0, 1));
  }, destroy() {
    back.destroy();
    fill.destroy();
  }, objs: [back, fill] };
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

// conductor/skill_seeds/phaser__management__small/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
var TILES = [0, 1, 2, 3, 4, 5, 15, 16, 27, 28, 29, 12, 13, 14, 24, 25, 26, 36, 37, 38, 43, 44, 45, 46, 80, 81, 82, 83, 93, 94, 52, 53, 54, 64, 65, 66, 48, 49, 50, 60, 61, 62, 72, 73, 74, 75, 84, 85, 86, 87, 76, 77, 78, 79, 88, 89, 90, 91, 115, 116, 117, 106, 107];
var SOUNDS = ["handleCoins", "handleCoins2", "handleSmallLeather", "click_001", "confirmation_001", "confirmation_002", "error_004", "maximize_003", "powerUp3", "jingles_NES05"];
var PreloaderScene = class extends Phaser2.Scene {
  constructor() {
    super("Preloader");
  }
  preload() {
    const t = label(this, W / 2, H / 2, "loading\u2026", 18);
    this.load.on("progress", (f) => t.setText("loading " + Math.round(f * 100) + "%"));
    this.load.json("config", "asset_manifest/config.json");
    const A = "asset_manifest/assets/";
    for (const i of TILES) this.load.image("t" + i, A + "tile_" + String(i).padStart(4, "0") + ".png");
    for (const s of SOUNDS) this.load.audio(s, A + s + ".ogg");
    this.load.on("loaderror", () => {
    });
  }
  create() {
    makeButtonTexture(this, "btn", 150, 38, 2832942, 16765503);
    makeButtonTexture(this, "btn_big", 260, 56, 2832942, 16765503);
    makeButtonTexture(this, "row", 450, 44, 1911585, 4877136);
    this.scene.start("MainMenu");
  }
};

// conductor/skill_seeds/phaser__management__small/units/integration_pass/integration_pass/scenes/MainMenuScene.ts
import Phaser3 from "phaser";
var SAVE_KEY = "prosper.tycoon.save";
var hasSave = () => {
  try {
    return !!localStorage.getItem(SAVE_KEY);
  } catch {
    return false;
  }
};
var MainMenuScene = class extends Phaser3.Scene {
  constructor() {
    super("MainMenu");
    __publicField(this, "started", false);
  }
  create() {
    const cfg = cfgOf(this);
    for (let y = 0; y < H; y += 48) for (let x = 0; x < W; x += 48) this.add.image(x, y, "t" + [0, 0, 0, 1, 2][(x / 48 * 7 + y / 48 * 3) % 5]).setOrigin(0).setScale(3).setAlpha(0.6);
    this.add.rectangle(0, 0, W, H, 0, 0.35).setOrigin(0);
    label(this, W / 2, 110, cfg.title, 58, cfg.accent).setStroke("#000", 8);
    label(this, W / 2, 170, "Work the town. Build it up. Wear the crown.", 18, "#e8f5df");
    [3, 16, 5].forEach((t, i) => {
      const s = this.add.image(W / 2 - 150 + i * 150, 260, "t" + t).setScale(6);
      this.tweens.add({ targets: s, y: 250, duration: 800 + i * 150, yoyo: true, repeat: -1, ease: "Sine.easeInOut" });
    });
    const resume = hasSave();
    button(this, W / 2, 370, resume ? "CONTINUE" : "PLAY", () => this.go(true), "btn_big");
    if (resume) button(this, W / 2, 440, "NEW GAME", () => {
      try {
        localStorage.removeItem(SAVE_KEY);
      } catch {
      }
      this.go(false);
    }, "btn_big");
    label(this, W / 2, 500, "click the town to work \xB7 keys 1-7 buy \xB7 Enter to start", 14, "#cfe5c8");
    const b = best.get("tycoon");
    if (b) label(this, W / 2, 25, "BEST SCORE " + b, 16, cfg.accent);
    this.input.keyboard?.on("keydown-ENTER", () => this.go(true));
  }
  go(load) {
    if (this.started) return;
    this.started = true;
    sfx(this, "confirmation_001");
    this.scene.start("Town", { load });
  }
};

// conductor/skill_seeds/phaser__management__small/units/integration_pass/integration_pass/scenes/TownScene.ts
import Phaser4 from "phaser";

// conductor/skill_seeds/phaser__management__small/units/econ_system/Economy.ts
var BUILDINGS = [
  { id: "bakery", name: "Bakery", base: 15, income: 0.4, blurb: "Warm bread, steady coins" },
  { id: "farm", name: "Farm", base: 110, income: 2.4, blurb: "Wheat, eggs and honey" },
  { id: "mill", name: "Mill", base: 650, income: 14, blurb: "Grinds the harvest" },
  { id: "tavern", name: "Tavern", base: 3800, income: 80, blurb: "Travellers pay well" },
  { id: "smithy", name: "Smithy", base: 22e3, income: 450, blurb: "Tools for the whole valley" },
  { id: "market", name: "Market", base: 13e4, income: 2700, blurb: "Traders from far away" },
  { id: "castle", name: "Castle", base: 9e5, income: 16e3, blurb: "A crown for the valley" }
];
var UPGRADES = [
  { id: "c1", name: "Sturdy Boots", cost: 60, target: "click", click: 1, need: 0, blurb: "+1 coin per click" },
  { id: "c2", name: "Good Tools", cost: 900, target: "click", click: 8, need: 0, blurb: "+8 coins per click" },
  { id: "c3", name: "Master Crafts", cost: 25e3, target: "click", click: 60, need: 0, blurb: "+60 coins per click" },
  ...BUILDINGS.flatMap((b, i) => [
    { id: b.id + "1", name: `Better ${b.name}`, cost: Math.round(b.base * 12), target: b.id, mult: 2, need: 5, blurb: `${b.name} income x2` },
    { id: b.id + "2", name: `Grand ${b.name}`, cost: Math.round(b.base * 90), target: b.id, mult: 2, need: 15, blurb: `${b.name} income x2` },
    { id: b.id + "3", name: `Legendary ${b.name}`, cost: Math.round(b.base * 700), target: b.id, mult: 3, need: 30, blurb: `${b.name} income x3` }
  ])
];
var Economy = class {
  constructor(o = {}) {
    __publicField(this, "coins", 0);
    __publicField(this, "total", 0);
    __publicField(this, "owned", {});
    __publicField(this, "upgrades", /* @__PURE__ */ new Set());
    __publicField(this, "expansions", 0);
    __publicField(this, "clicks", 0);
    __publicField(this, "time", 0);
    __publicField(this, "goal");
    __publicField(this, "growth");
    __publicField(this, "baseClick");
    this.goal = o.goal ?? 5e6;
    this.growth = o.growth ?? 1.15;
    this.baseClick = o.click ?? 1;
    for (const b of BUILDINGS) this.owned[b.id] = 0;
  }
  get bonus() {
    return 1 + 0.25 * this.expansions;
  }
  // permanent bonus from expansions
  cost(id, n = 1) {
    const b = BUILDINGS.find((x) => x.id === id);
    const have = this.owned[id];
    let c = 0;
    for (let i = 0; i < n; i++) c += b.base * Math.pow(this.growth, have + i);
    return Math.ceil(c);
  }
  mult(id) {
    let m = 1;
    for (const u of this.upgrades) {
      const d = UPGRADES.find((x) => x.id === u);
      if (d.target === id && d.mult) m *= d.mult;
    }
    return m;
  }
  rate(id) {
    const b = BUILDINGS.find((x) => x.id === id);
    return b.income * this.mult(id) * this.bonus;
  }
  get income() {
    return BUILDINGS.reduce((s, b) => s + this.owned[b.id] * this.rate(b.id), 0);
  }
  get clickValue() {
    let v = this.baseClick;
    for (const u of this.upgrades) {
      const d = UPGRADES.find((x) => x.id === u);
      if (d.click) v += d.click;
    }
    return Math.round(v * this.bonus + this.income * 0.01);
  }
  canBuy(id) {
    return this.coins >= this.cost(id);
  }
  buy(id) {
    const c = this.cost(id);
    if (this.coins < c) return false;
    this.coins -= c;
    this.owned[id]++;
    return true;
  }
  available() {
    return UPGRADES.filter((u) => !this.upgrades.has(u.id) && (u.target === "click" || this.owned[u.target] >= u.need));
  }
  canUpgrade(id) {
    const u = UPGRADES.find((x) => x.id === id);
    return !this.upgrades.has(id) && this.coins >= u.cost && (u.target === "click" || this.owned[u.target] >= u.need);
  }
  upgrade(id) {
    if (!this.canUpgrade(id)) return false;
    this.coins -= UPGRADES.find((x) => x.id === id).cost;
    this.upgrades.add(id);
    return true;
  }
  earn(n) {
    this.coins += n;
    this.total += n;
  }
  tick(dt) {
    this.time += dt;
    this.earn(this.income * dt);
  }
  click() {
    const v = this.clickValue;
    this.earn(v);
    this.clicks++;
    return v;
  }
  golden() {
    const v = Math.max(50, Math.round(this.income * 40));
    this.earn(v);
    return v;
  }
  get won() {
    return this.total >= this.goal;
  }
  // expansion: reset the town, keep a permanent bonus. Worth it once the town has earned a lot.
  get expansionReady() {
    return this.total >= 25e3 * Math.pow(6, this.expansions);
  }
  expand() {
    if (!this.expansionReady) return false;
    this.expansions++;
    const keep = this.expansions;
    const t = this.total;
    Object.assign(this, { coins: 0, upgrades: /* @__PURE__ */ new Set(), clicks: 0 });
    for (const b of BUILDINGS) this.owned[b.id] = 0;
    this.expansions = keep;
    this.total = t;
    return true;
  }
  save() {
    return { coins: this.coins, total: this.total, owned: { ...this.owned }, upgrades: [...this.upgrades], expansions: this.expansions, clicks: this.clicks, time: this.time };
  }
  load(s) {
    if (!s) return;
    this.coins = s.coins || 0;
    this.total = s.total || 0;
    this.owned = { ...this.owned, ...s.owned || {} };
    this.upgrades = new Set(s.upgrades || []);
    this.expansions = s.expansions || 0;
    this.clicks = s.clicks || 0;
    this.time = s.time || 0;
  }
};
var fmt = (n) => {
  if (n < 1e3) return n < 10 && n % 1 ? n.toFixed(1) : String(Math.floor(n));
  const u = ["K", "M", "B", "T"];
  let i = -1;
  while (n >= 1e3 && i < u.length - 1) {
    n /= 1e3;
    i++;
  }
  return (n < 10 ? n.toFixed(2) : n < 100 ? n.toFixed(1) : Math.floor(n)) + u[i];
};

// conductor/skill_seeds/phaser__management__small/units/integration_pass/integration_pass/scenes/TownScene.ts
var GROWTH = { easy: 1.12, normal: 1.15, hard: 1.19 };
var TS = 48;
var ART = {
  bakery: { roof: [64, 65, 66], wall: [84, 85, 87] },
  farm: { roof: [52, 53, 54], wall: [72, 74, 75] },
  mill: { roof: [60, 61, 62], wall: [84, 86, 75] },
  tavern: { roof: [64, 65, 66], wall: [88, 89, 91] },
  smithy: { roof: [48, 49, 50], wall: [76, 90, 79] },
  market: { roof: [52, 53, 54], wall: [88, 90, 91] },
  castle: { roof: [48, 49, 50], wall: [76, 78, 79] }
};
var SLOT = (i) => ({ x: (i % 2 === 0 ? 1 : 6) * TS, y: (Math.floor(i / 2) * 3 + 0.4) * TS });
var TownScene = class extends Phaser4.Scene {
  constructor() {
    super("Town");
    __publicField(this, "eco");
    __publicField(this, "houses", /* @__PURE__ */ new Map());
    __publicField(this, "rows", []);
    __publicField(this, "upBtns", []);
    __publicField(this, "coinsT");
    __publicField(this, "incomeT");
    __publicField(this, "goalBar");
    __publicField(this, "goalT");
    __publicField(this, "expandBtn");
    __publicField(this, "hint");
    __publicField(this, "gold", null);
    __publicField(this, "goldTimer", 25);
    __publicField(this, "saveTimer", 4);
    __publicField(this, "sureT", 0);
    __publicField(this, "ended", false);
    __publicField(this, "shown", {});
    __publicField(this, "lastClick", 0);
  }
  create(data) {
    const cfg = cfgOf(this);
    this.ended = false;
    this.houses.clear();
    this.rows = [];
    this.upBtns = [];
    this.gold = null;
    this.goldTimer = 25;
    this.sureT = 0;
    this.shown = {};
    this.eco = new Economy({ goal: cfg.goal, growth: GROWTH[cfg.difficulty] || 1.15, click: cfg.clickPower });
    if (data && data.load) {
      try {
        this.eco.load(JSON.parse(localStorage.getItem(SAVE_KEY) || "null"));
      } catch {
      }
    }
    this.drawTown();
    this.drawPanel(cfg);
    this.input.on("pointerdown", (p) => {
      if (p.x < 480 && !this.ended) this.work(p.x, p.y);
    });
    this.input.keyboard?.on("keydown", (e) => {
      const k = "1234567".indexOf(e.key);
      if (k >= 0) this.buy(BUILDINGS[k].id);
      if (e.key === "u" || e.key === "U") this.buyUpgrade(0);
      if (e.key === " ") {
        this.work(240, 270);
        e.preventDefault();
      }
    });
    this.events.once("shutdown", () => this.save());
    this.refresh(true);
  }
  // ── the town on the left ──────────────────────────────────────────────────
  drawTown() {
    const grass = [0, 0, 0, 1, 0, 2, 0, 0], road = [25, 25, 14];
    for (let ty = 0; ty < 11; ty++) for (let tx = 0; tx < 10; tx++) {
      const road_ = tx === 4 || tx === 5, id = road_ ? "dirt" : grass[(tx * 7 + ty * 3 + 1) % grass.length];
      this.add.image(tx * TS, ty * TS, "t" + (road_ ? tx === 4 ? 24 : 26 : id)).setOrigin(0).setScale(3);
    }
    BUILDINGS.forEach((b, i) => {
      const slot = SLOT(i), art = ART[b.id], objs = [];
      art.roof.forEach((t, k) => objs.push(this.add.image(slot.x + k * TS, slot.y, "t" + t).setOrigin(0).setScale(3)));
      art.wall.forEach((t, k) => objs.push(this.add.image(slot.x + k * TS, slot.y + TS, "t" + t).setOrigin(0).setScale(3)));
      const deco = [this.add.image(slot.x - 6, slot.y + TS * 1.55, "t16").setOrigin(0.5, 1).setScale(3).setVisible(false), this.add.image(slot.x + TS * 3 + 6, slot.y + TS * 2, "t81").setOrigin(0.5, 1).setScale(3).setVisible(false)];
      const count = label(this, slot.x + TS * 1.5, slot.y + TS * 2.15, "", 13, "#fff").setDepth(5);
      this.houses.set(b.id, { objs, count, deco, slot });
    });
    this.add.image(5 * TS, 10 * TS + 4, "t83").setOrigin(0.5, 1).setScale(3);
  }
  poseHouse(id, owned, pop = false) {
    const h = this.houses.get(id);
    h.objs.forEach((o) => o.setAlpha(owned > 0 ? 1 : 0.18).setTint(owned > 0 ? 16777215 : 8952234));
    h.count.setText(owned > 0 ? `${BUILDINGS.find((b) => b.id === id).name} x${owned}` : "");
    h.deco[0].setVisible(owned >= 10);
    h.deco[1].setVisible(owned >= 25);
    if (pop) this.tweens.add({ targets: h.objs, scaleX: 3.3, scaleY: 3.3, duration: 90, yoyo: true });
  }
  // ── the shop on the right ─────────────────────────────────────────────────
  drawPanel(cfg) {
    this.add.rectangle(480, 0, 480, 540, 1451547).setOrigin(0);
    this.add.rectangle(480, 0, 3, 540, hex(cfg.accent)).setOrigin(0);
    this.coinsT = label(this, 720, 34, "0", 38, cfg.accent);
    this.incomeT = label(this, 720, 70, "", 16, "#bfe3b4");
    this.goalBar = bar(this, 500, 96, 440, 10, 8050283);
    this.goalT = label(this, 720, 112, "", 12, "#9fc79a");
    BUILDINGS.forEach((b, i) => {
      const y = 146 + i * 46, img = this.add.image(715, y, "row").setInteractive({ useHandCursor: true });
      img.on("pointerdown", () => this.buy(b.id));
      this.add.image(500, y, "t" + ART[b.id].roof[1]).setScale(2.4);
      this.add.image(500, y + 9, "t" + ART[b.id].wall[1]).setScale(1.2).setAlpha(0);
      const name = this.add.text(526, y - 14, "", { fontFamily: "monospace", fontSize: "15px", color: "#fff" }), rate = this.add.text(526, y + 3, "", { fontFamily: "monospace", fontSize: "11px", color: "#9fc79a" });
      const cost = this.add.text(930, y - 8, "", { fontFamily: "monospace", fontSize: "16px", color: "#ffd23f" }).setOrigin(1, 0);
      img.on("pointerover", () => img.setTint(13696976)).on("pointerout", () => img.clearTint());
      this.rows.push({ id: b.id, img, name, cost, rate });
    });
    for (let i = 0; i < 3; i++) {
      const bt = button(this, 560 + i * 155, 484, "", () => this.buyUpgrade(i));
      bt.img.setDisplaySize(150, 52);
      bt.text.setFontSize(11).setWordWrapWidth(138).setAlign("center");
      this.upBtns.push(bt);
    }
    this.expandBtn = button(this, 715, 522, "EXPAND TOWN", () => this.expand(), "btn");
    this.expandBtn.img.setDisplaySize(300, 26);
    this.expandBtn.text.setFontSize(12);
    this.hint = label(this, 715, 453, "upgrades (key U buys the first)", 11, "#9fc79a");
  }
  // ── actions ───────────────────────────────────────────────────────────────
  work(x, y) {
    const v = this.eco.click();
    floatText(this, x, y - 10, "+" + fmt(v), "#ffd23f", 20);
    const now = this.time.now;
    if (now - this.lastClick > 90) {
      sfx(this, "handleCoins", 0.25);
      this.lastClick = now;
    }
    const c = this.add.image(x, y, "t93").setScale(2.5).setDepth(20);
    this.tweens.add({ targets: c, y: y - 40, alpha: 0, duration: 450, onComplete: () => c.destroy() });
  }
  buy(id) {
    if (this.ended) return;
    if (!this.eco.buy(id)) {
      sfx(this, "error_004", 0.4);
      this.tweens.add({ targets: this.rows.find((r) => r.id === id).img, x: 718, duration: 40, yoyo: true, repeat: 2, onComplete: () => this.rows.find((r) => r.id === id).img.setX(715) });
      return;
    }
    sfx(this, "confirmation_002", 0.5);
    this.poseHouse(id, this.eco.owned[id], true);
    this.refresh(true);
  }
  buyUpgrade(i) {
    const u = this.eco.available().sort((a, b) => a.cost - b.cost)[i];
    if (!u) return;
    if (!this.eco.upgrade(u.id)) {
      sfx(this, "error_004", 0.4);
      return;
    }
    sfx(this, "maximize_003", 0.5);
    floatText(this, 715, 440, u.name + "!", "#7ad66b", 18);
    this.refresh(true);
  }
  expand() {
    if (!this.eco.expansionReady) {
      sfx(this, "error_004", 0.4);
      return;
    }
    if (this.sureT <= 0) {
      this.sureT = 3;
      this.expandBtn.set(true, "SURE? RESETS THE TOWN");
      return;
    }
    this.eco.expand();
    this.sureT = 0;
    sfx(this, "powerUp3", 0.6);
    floatText(this, 240, 270, `EXPANDED  x${this.eco.bonus.toFixed(2)}`, "#7ad66b", 26);
    for (const b of BUILDINGS) this.poseHouse(b.id, 0);
    this.refresh(true);
  }
  save() {
    try {
      localStorage.setItem(SAVE_KEY, JSON.stringify(this.eco.save()));
    } catch {
    }
  }
  update(_t, dtMs) {
    if (this.ended) return;
    const dt = Math.min(0.25, dtMs / 1e3);
    this.eco.tick(dt);
    this.goldTimer -= dt;
    if (this.goldTimer <= 0 && !this.gold) this.spawnGold();
    this.saveTimer -= dt;
    if (this.saveTimer <= 0) {
      this.saveTimer = 4;
      this.save();
    }
    if (this.sureT > 0) {
      this.sureT -= dt;
      if (this.sureT <= 0) this.refresh(true);
    }
    this.refresh(false);
    if (this.eco.won) {
      this.ended = true;
      this.save();
      const m = this.eco.time / 60;
      this.scene.start("GameOver", { score: Math.max(100, Math.round(6e4 / (m + 1))), minutes: +m.toFixed(1), total: fmt(this.eco.total), clicks: this.eco.clicks });
    }
  }
  spawnGold() {
    const x = 60 + Math.random() * 360, y = 60 + Math.random() * 420;
    const g = this.add.image(x, y, "t93").setScale(5).setDepth(30).setInteractive({ useHandCursor: true });
    this.gold = g;
    this.tweens.add({ targets: g, y: y - 14, duration: 500, yoyo: true, repeat: -1 });
    this.tweens.add({ targets: g, scale: 5.6, duration: 350, yoyo: true, repeat: -1 });
    const done = () => {
      if (this.gold === g) this.gold = null;
      g.destroy();
      this.goldTimer = 40 + Math.random() * 35;
    };
    g.on("pointerdown", () => {
      const v = this.eco.golden();
      sfx(this, "powerUp3", 0.6);
      floatText(this, x, y - 20, "GOLDEN +" + fmt(v), "#ffd23f", 24);
      done();
    });
    this.time.delayedCall(9e3, () => {
      if (this.gold === g) done();
    });
  }
  // ── redraw numbers (cheap: only when something changed) ───────────────────
  refresh(force) {
    const e = this.eco, key = (k, v) => {
      const r = Math.floor(v * 10);
      if (!force && this.shown[k] === r) return false;
      this.shown[k] = r;
      return true;
    };
    if (key("coins", e.coins)) this.coinsT.setText(fmt(e.coins));
    if (key("inc", e.income)) this.incomeT.setText(`+${fmt(e.income)}/s   click +${fmt(e.clickValue)}${e.expansions ? `   town x${e.bonus.toFixed(2)}` : ""}`);
    this.goalBar.set(e.total / e.goal);
    if (key("goal", e.total / 1e3)) this.goalT.setText(`GOAL ${fmt(e.total)} / ${fmt(e.goal)}`);
    for (const r of this.rows) {
      const b = BUILDINGS.find((x) => x.id === r.id), c = e.cost(r.id), ok = e.coins >= c;
      r.name.setText(`${BUILDINGS.indexOf(b) + 1} ${b.name}  x${e.owned[r.id]}`);
      r.rate.setText(`+${fmt(e.rate(r.id))}/s each \xB7 ${b.blurb}`);
      r.cost.setText(fmt(c)).setColor(ok ? "#ffd23f" : "#7a7a6a");
      r.img.setAlpha(ok ? 1 : 0.7);
    }
    const av = e.available().sort((a, b) => a.cost - b.cost);
    this.upBtns.forEach((bt, i) => {
      const u = av[i];
      if (!u) {
        bt.img.setVisible(false);
        bt.text.setVisible(false);
        return;
      }
      bt.img.setVisible(true);
      bt.text.setVisible(true);
      bt.set(e.coins >= u.cost, `${u.name}
${u.blurb} \xB7 ${fmt(u.cost)}`);
    });
    if (e.expansionReady) this.expandBtn.set(true, this.sureT > 0 ? "SURE? RESETS THE TOWN" : `EXPAND TOWN: +25% income forever`);
    else this.expandBtn.set(false, `Expansion at ${fmt(25e3 * Math.pow(6, e.expansions))} coins earned`);
    for (const b of BUILDINGS) if (force) this.poseHouse(b.id, e.owned[b.id]);
  }
};

// conductor/skill_seeds/phaser__management__small/units/integration_pass/integration_pass/scenes/GameOverScene.ts
import Phaser5 from "phaser";
var GameOverScene = class extends Phaser5.Scene {
  constructor() {
    super("GameOver");
  }
  create(data) {
    const cfg = cfgOf(this);
    this.add.rectangle(0, 0, W, H, 1451547).setOrigin(0);
    sfx(this, "jingles_NES05");
    label(this, W / 2, 120, "THE VALLEY IS YOURS", 48, cfg.accent);
    label(this, W / 2, 190, `${data.total} coins earned in ${data.minutes} min \xB7 ${data.clicks} clicks`, 18, "#e8f5df");
    label(this, W / 2, 245, "SCORE " + data.score, 30);
    const prev = best.get("tycoon");
    if (data.score > prev) {
      best.set("tycoon", data.score);
      label(this, W / 2, 290, "NEW BEST!", 20, cfg.accent);
    } else label(this, W / 2, 290, "BEST " + prev, 16, "#9fc79a");
    try {
      localStorage.removeItem(SAVE_KEY);
    } catch {
    }
    button(this, W / 2 - 150, 400, "PLAY AGAIN", () => this.scene.start("Town", { load: false }), "btn_big");
    button(this, W / 2 + 150, 400, "MENU", () => this.scene.start("MainMenu"), "btn_big");
  }
};

// conductor/skill_seeds/phaser__management__small/units/integration_pass/integration_pass/main.ts
var config = {
  type: Phaser6.AUTO,
  parent: "game",
  width: 960,
  height: 540,
  backgroundColor: "#25402b",
  pixelArt: true,
  scale: { mode: Phaser6.Scale.FIT, autoCenter: Phaser6.Scale.CENTER_BOTH },
  scene: [PreloaderScene, MainMenuScene, TownScene, GameOverScene]
};
var game = new Phaser6.Game(config);
window.game = game;
var main_default = game;
export {
  main_default as default
};
