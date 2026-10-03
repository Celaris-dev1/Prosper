var __defProp = Object.defineProperty;
var __defNormalProp = (obj, key, value) => key in obj ? __defProp(obj, key, { enumerable: true, configurable: true, writable: true, value }) : obj[key] = value;
var __publicField = (obj, key, value) => __defNormalProp(obj, typeof key !== "symbol" ? key + "" : key, value);

// conductor/skill_seeds/phaser__survivors__medium/units/integration_pass/integration_pass/main.ts
import Phaser7 from "phaser";

// conductor/skill_seeds/phaser__survivors__medium/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
import Phaser2 from "phaser";

// conductor/skill_seeds/phaser__survivors__medium/units/ui_system/Ui.ts
import Phaser from "phaser";
var W = 960;
var H = 540;
var DEFAULT_CFG = { title: "LAST LIGHT", difficulty: "normal", minutes: 4, hp: 100, accent: "#ffd166", accent2: "#8ee3ff" };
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

// conductor/skill_seeds/phaser__survivors__medium/units/survivors_system/Survivors.ts
var W2 = 960;
var H2 = 540;
var PR = 12;
var UPGRADES = [
  { id: "damage", name: "Heavier rounds", text: "+30% damage" },
  { id: "rate", name: "Rapid fire", text: "+20% fire rate" },
  { id: "multi", name: "Extra barrel", text: "+1 projectile (max 5)" },
  { id: "speed", name: "Light boots", text: "+12% move speed" },
  { id: "vigor", name: "Vigor", text: "+30 max health and heal 30" },
  { id: "magnet", name: "Magnet", text: "+60% pickup range" },
  { id: "pierce", name: "Piercing", text: "shots go through +1 enemy" },
  { id: "regen", name: "Regeneration", text: "+0.8 health per second" }
];
var KINDS = {
  grunt: { hp: 14, speed: 62, dmg: 7, r: 12, xp: 1 },
  fast: { hp: 9, speed: 118, dmg: 5, r: 9, xp: 2 },
  tank: { hp: 55, speed: 42, dmg: 13, r: 19, xp: 5 }
};
var Survivors = class {
  constructor(o = {}) {
    __publicField(this, "t", 0);
    __publicField(this, "px", W2 / 2);
    __publicField(this, "py", H2 / 2);
    __publicField(this, "ix", 0);
    __publicField(this, "iy", 0);
    __publicField(this, "hp");
    __publicField(this, "maxHp");
    __publicField(this, "level", 1);
    __publicField(this, "xp", 0);
    __publicField(this, "kills", 0);
    __publicField(this, "invuln", 0);
    __publicField(this, "enemies", []);
    __publicField(this, "shots", []);
    __publicField(this, "gems", []);
    __publicField(this, "pending", null);
    __publicField(this, "over", false);
    __publicField(this, "won", false);
    __publicField(this, "events", []);
    __publicField(this, "dmg", 10);
    __publicField(this, "cd", 0.5);
    __publicField(this, "shots_n", 1);
    __publicField(this, "pierce", 0);
    __publicField(this, "spd", 215);
    __publicField(this, "magnet", 70);
    __publicField(this, "regen", 0);
    __publicField(this, "taken", []);
    __publicField(this, "mult");
    __publicField(this, "duration");
    __publicField(this, "r");
    __publicField(this, "cool", 0);
    __publicField(this, "spawn", 1.2);
    __publicField(this, "nextId", 1);
    __publicField(this, "hurtT", 0);
    this.r = (o.seed ?? 1) >>> 0 || 1;
    this.mult = o.speed ?? 1;
    this.duration = (o.minutes ?? 4) * 60;
    this.hp = this.maxHp = o.hp ?? 100;
  }
  rnd() {
    this.r = Math.imul(this.r, 1664525) + 1013904223 >>> 0;
    return this.r / 4294967296;
  }
  get xpNext() {
    return Math.round(4 + this.level * 2.6);
  }
  get remaining() {
    return Math.max(0, this.duration - this.t);
  }
  get dps() {
    return this.dmg * this.shots_n / this.cd;
  }
  move(dx, dy) {
    const l = Math.hypot(dx, dy);
    this.ix = l > 1 ? dx / l : dx;
    this.iy = l > 1 ? dy / l : dy;
  }
  get paused() {
    return !!this.pending;
  }
  pick(i) {
    const u = this.pending?.[i];
    if (!u) return false;
    switch (u.id) {
      case "damage":
        this.dmg *= 1.3;
        break;
      case "rate":
        this.cd *= 0.83;
        break;
      case "multi":
        this.shots_n = Math.min(5, this.shots_n + 1);
        break;
      case "speed":
        this.spd *= 1.12;
        break;
      case "vigor":
        this.maxHp += 30;
        this.hp = Math.min(this.maxHp, this.hp + 30);
        break;
      case "magnet":
        this.magnet *= 1.6;
        break;
      case "pierce":
        this.pierce++;
        break;
      case "regen":
        this.regen += 0.8;
        break;
    }
    this.taken.push(u.id);
    this.pending = null;
    this.events.push(["picked", u.id]);
    return true;
  }
  /** Three different upgrades, never offering a maxed multi-shot. */
  offer() {
    const pool = UPGRADES.filter((u) => !(u.id === "multi" && this.shots_n >= 5)), out = [];
    while (out.length < 3 && pool.length) out.push(pool.splice(Math.floor(this.rnd() * pool.length), 1)[0]);
    return out;
  }
  step(dt) {
    if (this.over || this.won || this.pending) return;
    const n = Math.max(1, Math.ceil(dt / (1 / 90))), h = dt / n;
    for (let i = 0; i < n && !this.over && !this.won && !this.pending; i++) this.sub(h);
  }
  sub(dt) {
    this.t += dt;
    this.invuln = Math.max(0, this.invuln - dt);
    this.hurtT = Math.max(0, this.hurtT - dt);
    this.px = Math.max(PR, Math.min(W2 - PR, this.px + this.ix * this.spd * dt));
    this.py = Math.max(PR, Math.min(H2 - PR, this.py + this.iy * this.spd * dt));
    if (this.regen) this.hp = Math.min(this.maxHp, this.hp + this.regen * dt);
    this.spawning(dt);
    this.moveEnemies(dt);
    this.shooting(dt);
    this.hitting();
    this.collecting(dt);
    this.contact();
    if (this.hp <= 0) {
      this.over = true;
      this.events.push(["over"]);
    } else if (this.t >= this.duration) {
      this.won = true;
      this.events.push(["win"]);
    }
  }
  spawning(dt) {
    this.spawn -= dt;
    if (this.spawn > 0) return;
    const t = this.t, per = 1 + Math.floor(t / 65), kinds = ["grunt"];
    if (t > 25) kinds.push("fast", "grunt");
    if (t > 90) kinds.push("tank");
    this.spawn = Math.max(0.16, 0.95 - t * 32e-4);
    for (let i = 0; i < per && this.enemies.length < 260; i++) {
      const kind = kinds[Math.floor(this.rnd() * kinds.length)], k = KINDS[kind], side = Math.floor(this.rnd() * 4), u = this.rnd();
      const x = side === 0 ? -20 : side === 1 ? W2 + 20 : u * W2, y = side === 2 ? -20 : side === 3 ? H2 + 20 : u * H2;
      const hp = k.hp * (1 + t / 110) * this.mult;
      this.enemies.push({ id: this.nextId++, kind, x, y, hp, maxHp: hp, speed: k.speed * (0.92 + this.rnd() * 0.16) * (0.85 + this.mult * 0.15), dmg: k.dmg * this.mult, r: k.r, xp: k.xp, flash: 0 });
    }
  }
  moveEnemies(dt) {
    for (const e of this.enemies) {
      const dx = this.px - e.x, dy = this.py - e.y, d = Math.hypot(dx, dy) || 1;
      e.x += dx / d * e.speed * dt;
      e.y += dy / d * e.speed * dt;
      e.flash = Math.max(0, e.flash - dt);
    }
    const es = this.enemies;
    for (let i = 0; i < es.length; i++) for (let j = i + 1; j < es.length; j++) {
      const a = es[i], b = es[j], dx = b.x - a.x, dy = b.y - a.y, m = a.r + b.r - 4;
      if (Math.abs(dx) > m || Math.abs(dy) > m) continue;
      const d = Math.hypot(dx, dy);
      if (d >= m || d === 0) continue;
      const push = (m - d) * 6 * dt / d;
      a.x -= dx * push;
      a.y -= dy * push;
      b.x += dx * push;
      b.y += dy * push;
    }
  }
  nearest(max = 460) {
    let best2 = null, bd = max * max;
    for (const e of this.enemies) {
      const d = (e.x - this.px) ** 2 + (e.y - this.py) ** 2;
      if (d < bd) {
        bd = d;
        best2 = e;
      }
    }
    return best2;
  }
  shooting(dt) {
    this.cool -= dt;
    if (this.cool > 0) return;
    const t = this.nearest();
    if (!t) return;
    this.cool = this.cd;
    const base = Math.atan2(t.y - this.py, t.x - this.px), n = this.shots_n, spread = 0.16;
    for (let i = 0; i < n; i++) {
      const a = base + (i - (n - 1) / 2) * spread;
      this.shots.push({ x: this.px, y: this.py, vx: Math.cos(a) * 560, vy: Math.sin(a) * 560, dmg: this.dmg, pierce: this.pierce, life: 0.9, hit: /* @__PURE__ */ new Set() });
    }
    this.events.push(["shoot"]);
  }
  hitting() {
    for (const s of this.shots) {
      const px0 = s.x, py0 = s.y;
      s.x += s.vx / 90;
      s.y += s.vy / 90;
      s.life -= 1 / 90;
      for (const e of this.enemies) {
        if (e.hp <= 0 || s.hit.has(e.id)) continue;
        const sx = s.x - px0, sy = s.y - py0, l2 = sx * sx + sy * sy || 1, t = Math.max(0, Math.min(1, ((e.x - px0) * sx + (e.y - py0) * sy) / l2)), cx = px0 + sx * t - e.x, cy = py0 + sy * t - e.y;
        if (cx * cx + cy * cy > (e.r + 4) ** 2) continue;
        s.hit.add(e.id);
        e.hp -= s.dmg;
        e.flash = 0.08;
        this.events.push(["hit", e]);
        if (e.hp <= 0) this.kill(e);
        if (s.pierce-- <= 0) {
          s.life = 0;
          break;
        }
      }
    }
    this.shots = this.shots.filter((s) => s.life > 0 && s.x > -40 && s.x < W2 + 40 && s.y > -40 && s.y < H2 + 40);
    this.enemies = this.enemies.filter((e) => e.hp > 0);
  }
  kill(e) {
    this.kills++;
    this.gems.push({ x: e.x, y: e.y, xp: e.xp });
    this.events.push(["kill", e]);
  }
  collecting(dt) {
    for (const g of this.gems) {
      const dx = this.px - g.x, dy = this.py - g.y, d = Math.hypot(dx, dy);
      if (d < this.magnet) {
        const v = 320 * dt;
        g.x += dx / (d || 1) * v;
        g.y += dy / (d || 1) * v;
      }
      if (d < PR + 6) {
        this.xp += g.xp;
        g.xp = 0;
      }
    }
    if (this.gems.some((g) => g.xp === 0)) {
      this.gems = this.gems.filter((g) => g.xp > 0);
      this.events.push(["gem"]);
    }
    while (this.xp >= this.xpNext && !this.pending) {
      this.xp -= this.xpNext;
      this.level++;
      this.pending = this.offer();
      this.events.push(["level", this.level]);
    }
  }
  contact() {
    if (this.invuln > 0) return;
    for (const e of this.enemies) if ((e.x - this.px) ** 2 + (e.y - this.py) ** 2 < (e.r + PR - 3) ** 2) {
      this.hp -= e.dmg;
      this.invuln = 0.45;
      this.hurtT = 0.2;
      this.events.push(["hurt", e.dmg]);
      break;
    }
  }
  get hurting() {
    return this.hurtT > 0;
  }
};

// conductor/skill_seeds/phaser__survivors__medium/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
var SOUNDS = ["click_001", "confirmation_001", "error_004", "impactGeneric_light_000", "impactPlate_light_000", "impactSoft_heavy_000", "powerUp3", "phaserUp1", "lowDown", "jingles_HIT03", "jingles_HIT00"];
var ENEMY_COLORS = { grunt: 14704730, fast: 15902298, tank: 9329361 };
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
    make("floor", 64, 64, () => {
      g.fillStyle(1317419, 1).fillRect(0, 0, 64, 64);
      g.fillStyle(1778488, 1).fillRect(0, 0, 32, 32).fillRect(32, 32, 32, 32);
      g.lineStyle(1, 2568784, 1).strokeRect(0.5, 0.5, 63, 63);
    });
    make("hero", 40, 40, () => {
      g.fillStyle(0, 0.25).fillEllipse(20, 30, 28, 10);
      g.fillStyle(16765286, 1).fillCircle(20, 18, PR + 2);
      g.fillStyle(16773312, 1).fillCircle(16, 14, 4);
      g.fillStyle(2763328, 1).fillRect(20, 15, 18, 6);
    });
    ["grunt", "fast", "tank"].forEach((k) => {
      const r = k === "tank" ? 19 : k === "fast" ? 9 : 12, c = ENEMY_COLORS[k];
      make("e_" + k, r * 2 + 6, r * 2 + 6, () => {
        g.fillStyle(0, 0.25).fillEllipse(r + 3, r * 2 + 1, r * 1.6, 6);
        g.fillStyle(c, 1).fillCircle(r + 3, r + 3, r);
        g.fillStyle(16777215, 0.25).fillCircle(r, r, r * 0.45);
        g.fillStyle(1708064, 1).fillCircle(r + 3 - r * 0.35, r + 1, r * 0.17).fillCircle(r + 3 + r * 0.35, r + 1, r * 0.17);
      });
      make("f_" + k, r * 2 + 6, r * 2 + 6, () => {
        g.fillStyle(16777215, 1).fillCircle(r + 3, r + 3, r);
      });
    });
    make("shot", 14, 6, () => {
      g.fillStyle(16774064, 1).fillRoundedRect(0, 0, 14, 6, 3);
      g.fillStyle(16777215, 1).fillRoundedRect(5, 1, 8, 4, 2);
    });
    make("gem", 14, 14, () => {
      g.fillStyle(7070719, 1).fillTriangle(7, 0, 14, 7, 7, 14).fillTriangle(7, 0, 0, 7, 7, 14);
      g.fillStyle(16777215, 0.7).fillTriangle(7, 1, 11, 6, 7, 7);
    });
    make("spark", 6, 6, () => {
      g.fillStyle(16777215, 1).fillRect(0, 0, 6, 6);
    });
    g.destroy();
    makeButtonTexture(this, "btn", 150, 38, 1844544, 16765286);
    makeButtonTexture(this, "btn_big", 260, 56, 1844544, 16765286);
    makeButtonTexture(this, "card", 250, 170, 1844544, 16765286);
    this.scene.start("MainMenu");
  }
};

// conductor/skill_seeds/phaser__survivors__medium/units/integration_pass/integration_pass/scenes/MainMenuScene.ts
import Phaser3 from "phaser";
var MainMenuScene = class extends Phaser3.Scene {
  constructor() {
    super("MainMenu");
  }
  create() {
    const cfg = cfgOf(this);
    this.add.tileSprite(0, 0, W, H, "floor").setOrigin(0);
    const hero = this.add.image(W / 2, 360, "hero");
    for (let i = 0; i < 22; i++) {
      const k = ["grunt", "fast", "tank"][i % 3], a = i / 22 * Math.PI * 2, e = this.add.image(W / 2 + Math.cos(a) * 340, 360 + Math.sin(a) * 200, "e_" + k).setAlpha(0.85);
      this.tweens.add({ targets: e, x: W / 2 + Math.cos(a) * 90, y: 360 + Math.sin(a) * 60, duration: 2400 + i * 70, repeat: -1, ease: "Sine.easeIn", repeatDelay: 300 });
    }
    hero.setDepth(5);
    label(this, W / 2, 110, cfg.title, 64, cfg.accent).setStroke("#000", 8);
    label(this, W / 2, 168, `Survive ${cfg.minutes} minute${cfg.minutes === 1 ? "" : "s"}. You shoot on your own: just move.`, 17, "#cfd8f0");
    button(this, W / 2, 470, "START", () => {
      sfx(this, "confirmation_001");
      this.scene.start("Game");
    }, "btn_big");
    label(this, W / 2, 515, "WASD / arrows or hold the mouse to move \xB7 pick upgrades with 1 2 3 or a click", 13, "#9fb0d8");
    const b = best.get("survivors");
    if (b) label(this, W / 2, 24, "BEST " + b, 16, cfg.accent);
    this.input.keyboard?.once("keydown-ENTER", () => this.scene.start("Game"));
    this.input.keyboard?.once("keydown-SPACE", () => this.scene.start("Game"));
  }
};

// conductor/skill_seeds/phaser__survivors__medium/units/integration_pass/integration_pass/scenes/GameScene.ts
import Phaser5 from "phaser";

// conductor/skill_seeds/phaser__survivors__medium/units/integration_pass/integration_pass/addons/host.ts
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

// conductor/skill_seeds/phaser__survivors__medium/units/integration_pass/integration_pass/addons/accessibility/index.ts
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

// conductor/skill_seeds/phaser__survivors__medium/units/integration_pass/integration_pass/addons/achievements/index.ts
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

// conductor/skill_seeds/phaser__survivors__medium/units/integration_pass/integration_pass/addons/daily_challenge/index.ts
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

// conductor/skill_seeds/phaser__survivors__medium/units/integration_pass/integration_pass/addons/leaderboard/index.ts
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

// conductor/skill_seeds/phaser__survivors__medium/units/integration_pass/integration_pass/addons/index.ts
var ADDONS = [
  [addon, {}],
  [addon2, { "milestones": [500, 2e3, 5e3] }],
  [addon3, { "bannerMs": 3e3 }],
  [addon4, { "keep": 10, "show": 5 }]
];

// conductor/skill_seeds/phaser__survivors__medium/units/integration_pass/integration_pass/addons_glue.ts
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

// conductor/skill_seeds/phaser__survivors__medium/units/integration_pass/integration_pass/scenes/GameScene.ts
var SPEED = { easy: 0.8, normal: 1, hard: 1.25 };
var GameScene = class extends Phaser5.Scene {
  constructor() {
    super("Game");
    __publicField(this, "g");
    __publicField(this, "hero");
    __publicField(this, "eImg", /* @__PURE__ */ new Map());
    __publicField(this, "sImg", []);
    __publicField(this, "gImg", []);
    __publicField(this, "hud");
    __publicField(this, "bars");
    __publicField(this, "bursts");
    __publicField(this, "menu", []);
    __publicField(this, "keys");
    __publicField(this, "ended", false);
    __publicField(this, "ad");
    __publicField(this, "shotSfx", 0);
  }
  create() {
    const cfg = cfgOf(this), d = ["easy", "normal", "hard"].includes(cfg.difficulty) ? cfg.difficulty : "normal";
    this.g = new Survivors({ speed: SPEED[d], minutes: Math.max(0.5, cfg.minutes), hp: Math.max(20, cfg.hp), seed: runSeed() });
    this.eImg.clear();
    this.sImg = [];
    this.gImg = [];
    this.menu = [];
    this.ended = false;
    this.ad = startAddons(this, cfg.title, () => Math.round(this.g.kills * 10 + this.g.level * 50 + this.g.t * 5));
    this.add.tileSprite(0, 0, W, H, "floor").setOrigin(0);
    this.hero = this.add.image(this.g.px, this.g.py, "hero").setDepth(10);
    this.bursts = this.add.particles(0, 0, "spark", { speed: { min: 40, max: 160 }, lifespan: 350, scale: { start: 1, end: 0 }, emitting: false }).setDepth(8);
    this.bars = this.add.graphics().setDepth(30);
    this.hud = this.add.text(16, 10, "", { ...FONT, fontSize: "15px", color: cfg.accent, stroke: "#000", strokeThickness: 3 }).setDepth(31);
    this.keys = this.input.keyboard.addKeys({ left: "LEFT", right: "RIGHT", up: "UP", down: "DOWN", a: "A", d: "D", w: "W", s: "S", one: "ONE", two: "TWO", three: "THREE" });
    this.cameras.main.fadeIn(250);
    window.__survivors = this.g;
  }
  update(_t, delta) {
    if (this.ended) return;
    this.ad.update(_t, delta);
    const g = this.g, k = this.keys, dt = Math.min(delta, 50) / 1e3;
    if (g.pending) {
      if (!this.menu.length) this.openMenu(g.pending);
      [k.one, k.two, k.three].forEach((key, i) => {
        if (Phaser5.Input.Keyboard.JustDown(key)) this.choose(i);
      });
      this.render();
      return;
    }
    let dx = (k.right.isDown || k.d.isDown ? 1 : 0) - (k.left.isDown || k.a.isDown ? 1 : 0), dy = (k.down.isDown || k.s.isDown ? 1 : 0) - (k.up.isDown || k.w.isDown ? 1 : 0);
    const p = this.input.activePointer;
    if (!dx && !dy && p.isDown) {
      const vx = p.x - g.px, vy = p.y - g.py, l = Math.hypot(vx, vy);
      if (l > 14) {
        dx = vx / l;
        dy = vy / l;
      }
    }
    g.move(dx, dy);
    g.step(dt);
    for (const e of g.events.splice(0)) this.handle(e);
    this.render();
    if (g.over || g.won) {
      this.ended = true;
      const score = Math.round(g.kills * 10 + g.level * 50 + (g.won ? 2e3 : g.t * 5));
      this.ad.end(g.won, score);
      this.time.delayedCall(g.won ? 800 : 900, () => this.scene.start("GameOver", { won: g.won, score, seconds: g.t, kills: g.kills, level: g.level }));
    }
  }
  handle(e) {
    const [kind, arg] = e;
    if (kind === "shoot") {
      if (this.time.now - this.shotSfx > 120) {
        sfx(this, "impactGeneric_light_000", 0.12, 1.5);
        this.shotSfx = this.time.now;
      }
    } else if (kind === "kill") {
      const en = arg;
      this.bursts.setParticleTint(16777215);
      this.bursts.emitParticleAt(en.x, en.y, en.kind === "tank" ? 12 : 5);
      if (en.kind === "tank") sfx(this, "impactPlate_light_000", 0.4, 0.8);
    } else if (kind === "hurt") {
      sfx(this, "lowDown", 0.5);
      this.cameras.main.shake(120, 8e-3);
    } else if (kind === "gem") sfx(this, "click_001", 0.18, 1.8);
    else if (kind === "level") {
      sfx(this, "powerUp3", 0.6);
    }
  }
  openMenu(opts) {
    const cfg = cfgOf(this), cx = [W / 2 - 280, W / 2, W / 2 + 280];
    this.menu.push(this.add.rectangle(0, 0, W, H, 0, 0.65).setOrigin(0).setDepth(40), label(this, W / 2, 110, `LEVEL ${this.g.level}`, 40, cfg.accent).setDepth(41), label(this, W / 2, 160, "choose an upgrade", 16, "#cfd8f0").setDepth(41));
    opts.forEach((u, i) => {
      const card = this.add.image(cx[i], 310, "card").setDepth(41).setInteractive({ useHandCursor: true });
      card.on("pointerover", () => card.setTint(12308735)).on("pointerout", () => card.clearTint()).on("pointerdown", () => this.choose(i));
      this.menu.push(
        card,
        label(this, cx[i], 250, `${i + 1}`, 30, cfg.accent).setDepth(42),
        label(this, cx[i], 305, u.name, 19).setDepth(42),
        this.add.text(cx[i], 350, u.text, { ...FONT, fontSize: "14px", color: "#cfd8f0", align: "center", wordWrap: { width: 210 } }).setOrigin(0.5).setDepth(42)
      );
    });
  }
  choose(i) {
    if (!this.g.pick(i)) return;
    sfx(this, "confirmation_001", 0.5);
    this.menu.forEach((o) => o.destroy());
    this.menu = [];
    this.g.events.length = 0;
  }
  render() {
    const g = this.g;
    this.hero.setPosition(g.px, g.py).setAlpha(g.invuln > 0 ? Math.floor(g.t * 18) % 2 ? 0.4 : 1 : 1);
    const t = g.enemies.length ? this.nearestAngle() : null;
    if (t !== null) this.hero.setRotation(t);
    for (const e of g.enemies) {
      let im = this.eImg.get(e);
      if (!im) {
        im = this.add.image(e.x, e.y, "e_" + e.kind).setDepth(5);
        this.eImg.set(e, im);
      }
      im.setPosition(e.x, e.y).setTexture(e.flash > 0 ? "f_" + e.kind : "e_" + e.kind);
    }
    if (this.eImg.size > g.enemies.length) {
      const live = new Set(g.enemies);
      for (const [e, im] of this.eImg) if (!live.has(e)) {
        im.destroy();
        this.eImg.delete(e);
      }
    }
    while (this.sImg.length < g.shots.length) this.sImg.push(this.add.image(0, 0, "shot").setDepth(7));
    while (this.sImg.length > g.shots.length) this.sImg.pop().destroy();
    g.shots.forEach((s, i) => this.sImg[i].setPosition(s.x, s.y).setRotation(Math.atan2(s.vy, s.vx)));
    while (this.gImg.length < g.gems.length) this.gImg.push(this.add.image(0, 0, "gem").setDepth(4));
    while (this.gImg.length > g.gems.length) this.gImg.pop().destroy();
    g.gems.forEach((m, i) => this.gImg[i].setPosition(m.x, m.y));
    const secs = Math.ceil(g.remaining), bs = this.bars;
    bs.clear();
    bs.fillStyle(0, 0.6).fillRect(0, 0, W, 6).fillRect(16, H - 22, 240, 12);
    bs.fillStyle(7070719, 1).fillRect(0, 0, W * Math.min(1, g.xp / g.xpNext), 6);
    bs.fillStyle(g.hp < g.maxHp * 0.3 ? 16734810 : 8315009, 1).fillRect(17, H - 21, 238 * Math.max(0, g.hp) / g.maxHp, 10);
    this.hud.setText(`LV ${g.level}    ${Math.floor(secs / 60)}:${String(secs % 60).padStart(2, "0")}    KILLS ${g.kills}`).setY(14);
  }
  nearestAngle() {
    const g = this.g;
    let b = null, bd = 1e12;
    for (const e of g.enemies) {
      const d = (e.x - g.px) ** 2 + (e.y - g.py) ** 2;
      if (d < bd) {
        bd = d;
        b = e;
      }
    }
    return b ? Math.atan2(b.y - g.py, b.x - g.px) : null;
  }
};

// conductor/skill_seeds/phaser__survivors__medium/units/integration_pass/integration_pass/scenes/GameOverScene.ts
import Phaser6 from "phaser";
var GameOverScene = class extends Phaser6.Scene {
  constructor() {
    super("GameOver");
  }
  create(data) {
    const cfg = cfgOf(this);
    this.add.rectangle(0, 0, W, H, 1054510).setOrigin(0);
    sfx(this, data.won ? "jingles_HIT03" : "jingles_HIT00");
    label(this, W / 2, 120, data.won ? "YOU SURVIVED" : "OVERRUN", 54, data.won ? cfg.accent : "#ff7b7b").setStroke("#000", 8);
    const m = Math.floor(data.seconds / 60), s = Math.floor(data.seconds % 60);
    label(this, W / 2, 190, `${m}:${String(s).padStart(2, "0")}   \xB7   level ${data.level}   \xB7   ${data.kills} kills`, 20, "#cfd8f0");
    label(this, W / 2, 255, "SCORE " + data.score, 34);
    const prev = best.get("survivors");
    if (data.score > prev) {
      best.set("survivors", data.score);
      label(this, W / 2, 308, "NEW BEST!", 20, cfg.accent);
    } else label(this, W / 2, 308, "BEST " + prev, 16, "#9fb0d8");
    button(this, W / 2 - 150, 410, "TRY AGAIN", () => this.scene.start("Game"), "btn_big");
    button(this, W / 2 + 150, 410, "MENU", () => this.scene.start("MainMenu"), "btn_big");
    this.input.keyboard?.once("keydown-ENTER", () => this.scene.start("Game"));
  }
};

// conductor/skill_seeds/phaser__survivors__medium/units/integration_pass/integration_pass/main.ts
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
