var __defProp = Object.defineProperty;
var __defNormalProp = (obj, key, value) => key in obj ? __defProp(obj, key, { enumerable: true, configurable: true, writable: true, value }) : obj[key] = value;
var __publicField = (obj, key, value) => __defNormalProp(obj, typeof key !== "symbol" ? key + "" : key, value);

// conductor/skill_seeds/phaser__rpg_battle__small/units/integration_pass/integration_pass/main.ts
import Phaser6 from "phaser";

// conductor/skill_seeds/phaser__rpg_battle__small/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
import Phaser2 from "phaser";

// conductor/skill_seeds/phaser__rpg_battle__small/units/ui_system/Ui.ts
import Phaser from "phaser";
var W = 960;
var H = 540;
var DEFAULT_CFG = { title: "DUNGEON PARTY", difficulty: "normal", encounters: 8, potions: 4, accent: "#ffcf5a", accent2: "#ff6b6b" };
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

// conductor/skill_seeds/phaser__rpg_battle__small/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
var TILES = [0, 12, 13, 84, 89, 97, 99, 103, 108, 109, 110, 111, 112, 115, 120, 121, 122];
var SOUNDS = ["impactPunch_medium_000", "impactMetal_heavy_000", "impactSoft_heavy_000", "knifeSlice", "handleCoins", "powerUp1", "zap1", "click_001", "confirmation_001", "error_004", "jingles_NES00", "jingles_NES05"];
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
    makeButtonTexture(this);
    makeButtonTexture(this, "btn_big", 260, 56);
    this.scene.start("MainMenu");
  }
};

// conductor/skill_seeds/phaser__rpg_battle__small/units/integration_pass/integration_pass/scenes/MainMenuScene.ts
import Phaser3 from "phaser";

// conductor/skill_seeds/phaser__rpg_battle__small/units/rpg_system/Data.ts
var SKILLS = {
  slash: { id: "slash", name: "Slash", mp: 0, target: "enemy", power: 1, stat: "atk", info: "Plain sword strike" },
  cleave: { id: "cleave", name: "Cleave", mp: 8, target: "allEnemies", power: 0.75, stat: "atk", info: "Hits every enemy" },
  guard: { id: "guard", name: "Guard", mp: 0, target: "self", power: 0, stat: "atk", effect: "guard", info: "Halve damage until next turn, recover MP" },
  fire: { id: "fire", name: "Fire", mp: 10, target: "enemy", power: 1.7, stat: "mag", effect: "burn", info: "Strong, sets the target ablaze" },
  blizzard: { id: "blizzard", name: "Blizzard", mp: 18, target: "allEnemies", power: 1.05, stat: "mag", info: "Frost on every enemy" },
  heal: { id: "heal", name: "Heal", mp: 8, target: "ally", power: 2, stat: "mag", effect: "heal", info: "Restore an ally" },
  smite: { id: "smite", name: "Smite", mp: 6, target: "enemy", power: 1.4, stat: "mag", info: "Holy damage, ignores half defence" },
  bash: { id: "bash", name: "Bash", mp: 0, target: "enemy", power: 1, stat: "atk", info: "" },
  fireball: { id: "fireball", name: "Fireball", mp: 0, target: "allEnemies", power: 0.8, stat: "mag", info: "" },
  howl: { id: "howl", name: "Howl", mp: 0, target: "self", power: 0, stat: "atk", effect: "guard", info: "" },
  slam: { id: "slam", name: "Slam", mp: 0, target: "enemy", power: 2.2, stat: "atk", info: "" },
  inferno: { id: "inferno", name: "Inferno", mp: 0, target: "allEnemies", power: 1.3, stat: "mag", effect: "burn", info: "" },
  drain: { id: "drain", name: "Drain", mp: 0, target: "enemy", power: 1.1, stat: "mag", effect: "drain", info: "" }
};
var HEROES = [
  { id: "knight", name: "Knight", tile: 97, base: { hp: 130, mp: 24, atk: 17, mag: 4, def: 9, spd: 5 }, skills: ["slash", "cleave"], grow: { hp: 16, mp: 3, atk: 3, mag: 1, def: 2, spd: 0 } },
  { id: "mage", name: "Mage", tile: 84, base: { hp: 78, mp: 52, atk: 7, mag: 21, def: 4, spd: 8 }, skills: ["fire", "blizzard"], grow: { hp: 9, mp: 7, atk: 1, mag: 4, def: 1, spd: 1 } },
  { id: "cleric", name: "Cleric", tile: 99, base: { hp: 96, mp: 46, atk: 9, mag: 16, def: 6, spd: 6 }, skills: ["heal", "smite"], grow: { hp: 11, mp: 6, atk: 1, mag: 3, def: 1, spd: 0 } }
];
var ENEMIES = {
  slime: { id: "slime", name: "Slime", tile: 108, base: { hp: 38, mp: 0, atk: 11, mag: 0, def: 2, spd: 3 }, xp: 10, skills: ["bash"] },
  bat: { id: "bat", name: "Cave Bat", tile: 120, base: { hp: 30, mp: 0, atk: 12, mag: 0, def: 2, spd: 11 }, xp: 11, skills: ["bash"] },
  spider: { id: "spider", name: "Spider", tile: 122, base: { hp: 58, mp: 0, atk: 16, mag: 0, def: 4, spd: 7 }, xp: 18, skills: ["bash", "drain"] },
  goblin: { id: "goblin", name: "Goblin", tile: 112, base: { hp: 70, mp: 0, atk: 19, mag: 0, def: 6, spd: 6 }, xp: 22, skills: ["bash", "slam"] },
  ghost: { id: "ghost", name: "Ghost", tile: 121, base: { hp: 66, mp: 0, atk: 0, mag: 18, def: 4, spd: 7 }, xp: 26, skills: ["drain", "bash"], resistPhys: 0.5 },
  ogre: { id: "ogre", name: "Ogre", tile: 109, base: { hp: 190, mp: 0, atk: 24, mag: 0, def: 9, spd: 3 }, xp: 44, skills: ["bash", "slam"], scale: 1.25 },
  warlock: { id: "warlock", name: "Warlock", tile: 111, base: { hp: 110, mp: 0, atk: 0, mag: 22, def: 5, spd: 8 }, xp: 40, skills: ["fireball", "drain"] },
  demon: { id: "demon", name: "Crimson Demon", tile: 110, base: { hp: 385, mp: 0, atk: 26, mag: 19, def: 10, spd: 7 }, xp: 120, skills: ["bash", "inferno", "slam"], boss: true, scale: 1.5 }
};
var ENCOUNTERS = [
  ["slime", "slime"],
  ["bat", "bat", "slime"],
  ["spider", "spider"],
  ["goblin", "goblin", "bat"],
  ["ghost", "ghost"],
  ["ogre", "slime", "slime"],
  ["warlock", "goblin", "goblin"],
  ["demon", "bat", "bat"]
];
var BLESSINGS = [
  { id: "might", name: "Might", info: "+3 attack and magic for the party" },
  { id: "vigor", name: "Vigor", info: "+20 max HP for the party, healed" },
  { id: "potions", name: "Supplies", info: "+2 potions" },
  { id: "haste", name: "Haste", info: "+2 speed for the party" },
  { id: "focus", name: "Focus", info: "+12 max MP and refill MP" },
  { id: "plate", name: "Plate", info: "+3 defence for the party" }
];
var XP_FOR = (level) => 18 + level * 22;
var DIFFICULTY = { easy: { hp: 0.8, atk: 0.8 }, normal: { hp: 1, atk: 1 }, hard: { hp: 1.2, atk: 1.12 } };

// conductor/skill_seeds/phaser__rpg_battle__small/units/integration_pass/integration_pass/scenes/MainMenuScene.ts
var MainMenuScene = class extends Phaser3.Scene {
  constructor() {
    super("MainMenu");
    __publicField(this, "started", false);
  }
  create() {
    const cfg = cfgOf(this);
    this.add.tileSprite(0, 0, W, H, "t0").setOrigin(0).setTileScale(4).setAlpha(0.5);
    this.add.rectangle(0, 0, W, H, 0, 0.45).setOrigin(0);
    label(this, W / 2, 120, cfg.title, 56, cfg.accent).setStroke("#000", 8);
    label(this, W / 2, 180, "Three heroes. Eight fights. One demon.", 18, "#cfd6ff");
    HEROES.forEach((h, i) => {
      const s = this.add.image(W / 2 - 150 + i * 150, 290, "t" + h.tile).setScale(6);
      this.tweens.add({ targets: s, y: 280, duration: 700 + i * 120, yoyo: true, repeat: -1, ease: "Sine.easeInOut" });
    });
    button(this, W / 2, 400, "PLAY", () => this.play(), "btn_big");
    label(this, W / 2, 450, "click a command, then click an enemy \xB7 keys 1-4 \xB7 Enter to start", 14, "#9aa3d6");
    const b = best.get("rpg");
    if (b) label(this, W / 2, 485, "BEST SCORE " + b, 16, cfg.accent);
    this.input.keyboard?.on("keydown-ENTER", () => this.play());
    this.input.keyboard?.on("keydown-SPACE", () => this.play());
  }
  play() {
    if (this.started) return;
    this.started = true;
    sfx(this, "confirmation_001");
    this.scene.start("Battle");
  }
};

// conductor/skill_seeds/phaser__rpg_battle__small/units/integration_pass/integration_pass/scenes/BattleScene.ts
import Phaser4 from "phaser";

// conductor/skill_seeds/phaser__rpg_battle__small/units/rpg_system/Battle.ts
var mulberry = (seed) => () => {
  seed |= 0;
  seed = seed + 1831565813 | 0;
  let t = Math.imul(seed ^ seed >>> 15, 1 | seed);
  t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
  return ((t ^ t >>> 14) >>> 0) / 4294967296;
};
var uid = 1;
var clampi = (v) => Math.max(0, Math.round(v));
function makeHero(d, level = 1) {
  const u = { uid: uid++, id: d.id, name: d.name, side: "party", tile: d.tile, level: 1, xp: 0, max: { ...d.base }, hp: d.base.hp, mp: d.base.mp, guard: false, burn: 0, skills: [...d.skills], resistPhys: 0, boss: false, scale: 1, actions: 0, def_: d };
  while (u.level < level) levelUp(u, d);
  return u;
}
function makeEnemy(d, diff, depth) {
  const k = 1 + depth * 0.07, max = { hp: clampi(d.base.hp * diff.hp * k), mp: 0, atk: clampi(d.base.atk * diff.atk * k), mag: clampi(d.base.mag * diff.atk * k), def: d.base.def, spd: d.base.spd };
  const u = { uid: uid++, id: d.id, name: d.name, side: "enemy", tile: d.tile, level: 1, xp: d.xp, max, hp: max.hp, mp: 0, guard: false, burn: 0, skills: [...d.skills], resistPhys: d.resistPhys || 0, boss: !!d.boss, scale: d.scale || 1, actions: 0, def_: d };
  return u;
}
function levelUp(u, d) {
  u.level++;
  for (const k of Object.keys(d.grow)) u.max[k] += d.grow[k];
  u.hp = Math.min(u.max.hp, u.hp + d.grow.hp);
  u.mp = Math.min(u.max.mp, u.mp + d.grow.mp);
}
var Battle = class {
  constructor(run, enemyIds, rng) {
    this.run = run;
    this.rng = rng;
    __publicField(this, "party");
    __publicField(this, "enemies");
    __publicField(this, "potions");
    __publicField(this, "round", 0);
    __publicField(this, "queue", []);
    __publicField(this, "current", null);
    __publicField(this, "events", []);
    __publicField(this, "over", null);
    __publicField(this, "xpGained", 0);
    this.party = run.party;
    this.potions = run.potions;
    const diff = DIFFICULTY[run.difficulty] || DIFFICULTY.normal, shortRun = run.total / ENCOUNTERS.length;
    this.enemies = enemyIds.map((id) => {
      const soft = ENEMIES[id].boss && shortRun < 1 ? 0.6 + 0.4 * shortRun : 1;
      return makeEnemy(ENEMIES[id], { hp: diff.hp * soft, atk: diff.atk * soft }, run.encounter);
    });
    for (const p of this.party) {
      p.guard = false;
      p.burn = 0;
    }
    for (const e of this.enemies) this.pickIntent(e);
    this.nextRound();
  }
  get all() {
    return [...this.party, ...this.enemies];
  }
  alive(side) {
    return (side === "party" ? this.party : this.enemies).filter((u) => u.hp > 0);
  }
  nextRound() {
    this.round++;
    this.queue = this.all.filter((u) => u.hp > 0).sort((a, b) => b.max.spd - a.max.spd + (this.rng() - 0.5) * 0.4);
  }
  // advance to the next living actor; burn ticks as its turn starts. Returns it, or null when the battle ended.
  next() {
    for (; ; ) {
      if (this.checkOver()) return null;
      if (!this.queue.length) this.nextRound();
      const u = this.queue.shift();
      if (u.hp <= 0) continue;
      u.guard = false;
      if (u.burn > 0) {
        u.burn--;
        const d = 5 + this.round;
        this.damageRaw(u, d);
        this.events.push({ type: "burn", dst: u, amount: d });
        if (u.hp <= 0) continue;
      }
      this.current = u;
      return u;
    }
  }
  checkOver() {
    if (!this.alive("enemy").length) {
      this.over = "win";
      return true;
    }
    if (!this.alive("party").length) {
      this.over = "lose";
      return true;
    }
    return false;
  }
  damageRaw(u, d) {
    u.hp = Math.max(0, u.hp - d);
    if (u.hp <= 0) {
      u.burn = 0;
      this.events.push({ type: "down", dst: u });
    }
  }
  strike(src, dst, skillId, scale = 1) {
    const s = SKILLS[skillId], atk = src.max[s.stat] * s.power * scale;
    let dmg = s.stat === "atk" ? atk * 1.15 - dst.max.def * 0.6 : atk - dst.max.def * (skillId === "smite" ? 0.15 : 0.3);
    if (s.stat === "atk" && dst.resistPhys) dmg *= 1 - dst.resistPhys;
    dmg *= 0.9 + this.rng() * 0.2;
    const crit = this.rng() < 0.08;
    if (crit) dmg *= 1.5;
    if (dst.guard) dmg *= 0.5;
    dmg = Math.max(1, Math.round(dmg));
    this.damageRaw(dst, dmg);
    this.events.push({ type: "hit", src, dst, amount: dmg, crit, skill: skillId });
    if (s.effect === "burn" && dst.hp > 0) dst.burn = 3;
    if (s.effect === "drain") {
      const h = Math.round(dmg * 0.5);
      src.hp = Math.min(src.max.hp, src.hp + h);
      this.events.push({ type: "heal", src, dst: src, amount: h });
    }
  }
  // Hero command. `target` is needed for single-target skills; allies for heal. Returns false when the command cannot be used.
  heroAct(skill, target) {
    const u = this.current;
    if (!u || u.side !== "party" || this.over) return false;
    if (skill === "item") {
      if (this.potions <= 0 || !target || target.hp <= 0 || target.side !== "party") return false;
      this.potions--;
      this.run.potions = this.potions;
      const h = Math.min(target.max.hp - target.hp, 55);
      target.hp += h;
      this.events.push({ type: "item", src: u, dst: target, amount: h });
      return this.end();
    }
    const s = SKILLS[skill];
    if (!u.skills.includes(skill) && skill !== "guard") return false;
    if (u.mp < s.mp) return false;
    if (s.target === "enemy" && (!target || target.hp <= 0 || target.side !== "enemy")) return false;
    if (s.target === "ally" && (!target || target.hp <= 0 || target.side !== "party")) return false;
    u.mp -= s.mp;
    if (s.effect === "guard") {
      u.guard = true;
      u.mp = Math.min(u.max.mp, u.mp + Math.round(u.max.mp * 0.12) + 2);
      this.events.push({ type: "guard", src: u });
    } else if (s.effect === "heal") {
      const h = Math.min(target.max.hp - target.hp, Math.round(u.max.mag * s.power + 8));
      target.hp += h;
      this.events.push({ type: "heal", src: u, dst: target, amount: h });
    } else if (s.target === "allEnemies") for (const e of this.alive("enemy")) this.strike(u, e, skill);
    else this.strike(u, target, skill);
    return this.end();
  }
  // the usual 'attack' = the hero's first skill
  attackSkill(u) {
    return u.skills[0];
  }
  pickIntent(e) {
    const sk = e.skills;
    if (e.boss) e.intent = sk[e.actions % sk.length];
    else e.intent = sk[Math.floor(this.rng() * sk.length)];
  }
  enemyAct() {
    const e = this.current;
    if (!e || e.side !== "enemy" || this.over) return false;
    const skill = e.intent || e.skills[0], s = SKILLS[skill], living = this.alive("party");
    e.actions++;
    if (s.effect === "guard") {
      e.guard = true;
      this.events.push({ type: "guard", src: e });
    } else if (s.target === "allEnemies") for (const p of living) this.strike(e, p, skill);
    else {
      const t = this.rng() < 0.55 ? living.slice().sort((a, b) => a.hp / a.max.hp - b.hp / b.max.hp)[0] : living[Math.floor(this.rng() * living.length)];
      this.strike(e, t, skill);
    }
    this.pickIntent(e);
    return this.end();
  }
  end() {
    this.current = null;
    this.checkOver();
    return true;
  }
  // victory: split xp, level up. Returns the level-up events.
  award() {
    const out = [];
    const total = this.enemies.reduce((n, e) => n + e.xp, 0);
    this.xpGained = total;
    for (const p of this.party) {
      if (p.hp <= 0) continue;
      p.xp += total;
      while (p.xp >= XP_FOR(p.level)) {
        p.xp -= XP_FOR(p.level);
        levelUp(p, p.def_);
        out.push({ type: "levelup", dst: p, level: p.level });
      }
    }
    return out;
  }
};
var Run = class {
  constructor(opts = {}) {
    __publicField(this, "party");
    __publicField(this, "potions");
    __publicField(this, "encounter", 0);
    __publicField(this, "difficulty");
    __publicField(this, "total");
    __publicField(this, "blessings", []);
    this.party = HEROES.map((h) => makeHero(h));
    this.difficulty = opts.difficulty || "normal";
    this.potions = opts.potions ?? 4;
    this.total = Math.max(1, Math.min(ENCOUNTERS.length, opts.encounters ?? ENCOUNTERS.length));
  }
  get finished() {
    return this.encounter >= this.total;
  }
  // the last configured encounter is always the boss fight
  enemyIds() {
    return this.encounter === this.total - 1 && this.total < ENCOUNTERS.length ? ENCOUNTERS[ENCOUNTERS.length - 1] : ENCOUNTERS[this.encounter];
  }
  start(rng) {
    return new Battle(this, this.enemyIds(), rng);
  }
  rest() {
    for (const p of this.party) {
      if (p.hp <= 0) p.hp = Math.round(p.max.hp * 0.4);
      else p.hp = Math.min(p.max.hp, p.hp + Math.round(p.max.hp * 0.35));
      p.mp = Math.min(p.max.mp, p.mp + Math.round(p.max.mp * 0.5));
      p.guard = false;
      p.burn = 0;
    }
  }
  bless(id) {
    this.blessings.push(id);
    for (const p of this.party) {
      if (id === "might") {
        p.max.atk += 3;
        p.max.mag += 3;
      } else if (id === "vigor") {
        p.max.hp += 20;
        p.hp += 20;
      } else if (id === "haste") p.max.spd += 2;
      else if (id === "focus") {
        p.max.mp += 12;
        p.mp = p.max.mp;
      } else if (id === "plate") p.max.def += 3;
    }
    if (id === "potions") this.potions += 2;
  }
  offers(rng) {
    const pool = BLESSINGS.map((b) => b.id);
    const out = [];
    while (out.length < 3) out.push(pool.splice(Math.floor(rng() * pool.length), 1)[0]);
    return out;
  }
};

// conductor/skill_seeds/phaser__rpg_battle__small/units/integration_pass/integration_pass/scenes/BattleScene.ts
var BattleScene = class extends Phaser4.Scene {
  constructor() {
    super("Battle");
    __publicField(this, "run");
    __publicField(this, "battle");
    __publicField(this, "rng");
    __publicField(this, "sprites", /* @__PURE__ */ new Map());
    __publicField(this, "extras", []);
    __publicField(this, "buttons", []);
    __publicField(this, "msg");
    __publicField(this, "who");
    __publicField(this, "arrow");
    __publicField(this, "hint");
    __publicField(this, "potionTxt");
    __publicField(this, "mode", "wait");
    __publicField(this, "autoGuard", -1);
    __publicField(this, "pending", null);
    __publicField(this, "actor", null);
    __publicField(this, "score", 0);
    __publicField(this, "live", true);
  }
  create() {
    const cfg = cfgOf(this);
    this.live = true;
    this.sprites.clear();
    this.extras = [];
    this.buttons = [];
    this.mode = "wait";
    this.score = 0;
    this.add.tileSprite(0, 0, W, H, "t0").setOrigin(0).setTileScale(4);
    this.add.rectangle(0, 0, W, 400, 0, 0.35).setOrigin(0);
    this.add.rectangle(0, 400, W, 140, 789786, 0.96).setOrigin(0).setDepth(5);
    this.add.rectangle(0, 400, W, 3, hex(cfg.accent)).setOrigin(0).setDepth(6);
    this.msg = label(this, W / 2, 26, "", 18).setDepth(20);
    this.who = label(this, 110, 430, "", 16, cfg.accent).setDepth(10);
    this.hint = label(this, W / 2, 522, "", 13, "#9aa3d6").setDepth(10);
    this.potionTxt = label(this, 850, 430, "", 14, "#ff8a8a").setDepth(10);
    this.arrow = label(this, 0, 0, "\u25B6", 24, cfg.accent).setDepth(15).setVisible(false);
    this.tweens.add({ targets: this.arrow, scaleX: 0.7, duration: 350, yoyo: true, repeat: -1 });
    this.run = new Run({ difficulty: cfg.difficulty, encounters: cfg.encounters, potions: cfg.potions });
    this.rng = mulberry(Date.now() & 16777215 | 1);
    const xs = [130, 295, 460, 625, 790];
    for (let i = 0; i < 5; i++) this.buttons.push(button(this, xs[i], 482, "", () => this.command(i)));
    this.buttons.forEach((b) => {
      b.img.setDepth(10).setDisplaySize(156, 44);
      b.text.setDepth(11);
    });
    this.input.keyboard?.on("keydown", (e) => {
      const k = "12345".indexOf(e.key);
      if (k >= 0) this.command(k);
      if (e.key === "e" || e.key === "E") this.command(4);
      if (e.key === "Escape" && this.mode === "target") this.cancel();
    });
    this.input.on("pointerdown", (p) => {
      if (this.mode === "target" && p.y < 400) this.pickAt(p.x, p.y);
    });
    this.events.once("shutdown", () => {
      this.live = false;
    });
    this.startBattle();
  }
  wait(ms) {
    return new Promise((r) => this.time.delayedCall(ms, () => r()));
  }
  say(t) {
    this.msg.setText(t);
  }
  // ── set-up ─────────────────────────────────────────────────────────────────
  startBattle() {
    for (const s of this.sprites.values()) {
      s.img.destroy();
      s.hp.destroy();
      s.mp?.destroy();
      s.txt.destroy();
      s.intent?.destroy();
    }
    this.sprites.clear();
    this.extras.forEach((o) => o.destroy());
    this.extras = [];
    this.battle = this.run.start(this.rng);
    const b = this.battle;
    b.party.forEach((u, i) => this.addSprite(u, 175 + i % 2 * 40, 100 + i * 100));
    const n = b.enemies.length, ys = n === 1 ? [210] : n === 2 ? [155, 275] : [112, 212, 312];
    b.enemies.forEach((u, i) => this.addSprite(u, 740 - i % 2 * 50, ys[i] || 200 + i * 60));
    this.say(this.run.encounter === this.run.total - 1 ? "The Crimson Demon blocks the way!" : `Fight ${this.run.encounter + 1} of ${this.run.total}`);
    sfx(this, "handleCoins", 0.3);
    this.time.delayedCall(700, () => this.advance());
  }
  addSprite(u, x, y) {
    const px = (u.side === "party" ? 4 : 5) * u.scale, hh = 8 * px, img = this.add.image(x, y, "t" + u.tile).setScale(px).setDepth(3).setInteractive({ useHandCursor: true });
    if (u.side === "enemy") img.setFlipX(true);
    const bw = 96, hp = bar(this, x - bw / 2, y + hh + 4, bw, 9, u.side === "party" ? 5036388 : 15158332), txt = label(this, x, y + hh + 20, "", 12).setDepth(4);
    hp.objs.forEach((o) => o.setDepth(4));
    let mp;
    if (u.side === "party") {
      mp = bar(this, x - bw / 2, y + hh + 32, bw, 6, 4886754);
      mp.objs.forEach((o) => o.setDepth(4));
    }
    const intent = u.side === "enemy" ? label(this, x, y - hh - 10, "", 12, "#ffb36b").setDepth(4) : void 0;
    const s = { u, img, home: { x, y }, hp, mp, txt, intent };
    this.sprites.set(u.uid, s);
    img.on("pointerdown", () => {
      if (this.mode === "target") this.target(u);
    });
    this.refresh(s);
  }
  refresh(s) {
    const u = s.u;
    s.hp.set(u.hp / u.max.hp);
    s.mp?.set(u.mp / Math.max(1, u.max.mp));
    s.txt.setText(`${u.name} ${u.side === "party" ? "L" + u.level + " " : ""}${u.hp}/${u.max.hp}${u.side === "party" ? "  MP " + u.mp : ""}${u.burn > 0 ? " \u{1F525}" : ""}${u.guard ? " \u{1F6E1}" : ""}`);
    if (s.intent) s.intent.setText(u.hp > 0 && u.intent ? "\xBB " + SKILLS[u.intent].name : "");
  }
  refreshAll() {
    for (const s of this.sprites.values()) this.refresh(s);
    this.potionTxt.setText(`POTIONS ${this.battle.potions}`);
  }
  // ── turn flow ──────────────────────────────────────────────────────────────
  async advance() {
    if (!this.live) return;
    const b = this.battle;
    this.mode = "wait";
    this.setButtons(null);
    const u = b.next();
    await this.play(b.events.splice(0));
    if (!this.live) return;
    if (!u) return this.finish();
    this.actor = u;
    this.arrow.setVisible(false);
    if (u.side === "enemy") {
      const sk = SKILLS[u.intent || u.skills[0]];
      this.say(`${u.name} uses ${sk.name}!`);
      this.pointAt(u);
      await this.wait(550);
      b.enemyAct();
      await this.play(b.events.splice(0));
      if (b.over) return this.finish();
      return this.advance();
    }
    if (this.autoGuard === b.round) {
      this.say(`${u.name} guards`);
      b.heroAct("guard");
      await this.play(b.events.splice(0));
      if (!this.live) return;
      return b.over ? this.finish() : this.advance();
    }
    this.say(`${u.name} \u2014 choose a command`);
    this.who.setText(u.name.toUpperCase());
    this.pointAt(u);
    this.mode = "command";
    this.setButtons(u);
    this.hint.setText("keys 1-5 or click a command");
  }
  pointAt(u) {
    const s = this.sprites.get(u.uid), w = 8 * (u.side === "party" ? 4 : 5) * u.scale;
    this.arrow.setText(u.side === "party" ? "\u25B6" : "\u25C0").setPosition(s.home.x + (u.side === "party" ? -w - 14 : w + 14), s.home.y).setVisible(true);
  }
  setButtons(u) {
    const b = this.battle;
    if (!u) {
      this.buttons.forEach((x) => {
        x.text.setText("");
        x.set(false);
        x.img.setVisible(false);
        x.text.setVisible(false);
      });
      this.who.setText("");
      this.hint.setText("");
      return;
    }
    this.buttons.forEach((x) => {
      x.img.setVisible(true);
      x.text.setVisible(true);
    });
    const [a, c] = u.skills.map((k) => SKILLS[k]);
    this.buttons[0].set(u.mp >= a.mp, `1 ${a.name}${a.mp ? " " + a.mp : ""}`);
    this.buttons[1].set(u.mp >= c.mp, `2 ${c.name}${c.mp ? " " + c.mp : ""}`);
    this.buttons[2].set(true, "3 Guard");
    this.buttons[3].set(b.potions > 0, `4 Potion x${b.potions}`);
    this.buttons[4].set(true, "End Round");
  }
  command(i) {
    if (this.mode === "target") this.cancel();
    if (this.mode !== "command" || !this.actor) return;
    const u = this.actor, b = this.battle;
    if (!this.buttons[i].img.visible || this.buttons[i].img.alpha < 1) {
      sfx(this, "error_004", 0.4);
      return;
    }
    sfx(this, "click_001", 0.5);
    if (i === 4) {
      this.autoGuard = b.round;
      return this.act("guard");
    }
    const skill = i === 0 ? u.skills[0] : i === 1 ? u.skills[1] : i === 2 ? "guard" : "item";
    const kind = skill === "item" ? "ally" : SKILLS[skill].target;
    if (kind === "enemy") {
      const live = b.alive("enemy");
      if (live.length === 1) return this.act(skill, live[0]);
    }
    if (kind === "enemy" || kind === "ally") {
      this.pending = skill;
      this.mode = "target";
      this.hint.setText(kind === "enemy" ? "pick a target (click an enemy, Esc cancels)" : "pick an ally (click a hero, Esc cancels)");
      this.say(kind === "enemy" ? "Choose a target" : "Choose an ally");
      return;
    }
    this.act(skill);
  }
  cancel() {
    this.mode = "command";
    this.pending = null;
    this.hint.setText("keys 1-5 or click a command");
    this.say(`${this.actor?.name} \u2014 choose a command`);
  }
  pickAt(x, y) {
    const side = this.pending === "item" || this.pending && SKILLS[this.pending].target === "ally" ? "party" : "enemy";
    let best2 = null, bd = 1e9;
    for (const s of this.sprites.values()) if (s.u.side === side && s.u.hp > 0) {
      const d = Phaser4.Math.Distance.Between(x, y, s.home.x, s.home.y);
      if (d < bd) {
        bd = d;
        best2 = s.u;
      }
    }
    if (best2) this.target(best2);
  }
  target(u) {
    const side = this.pending === "item" || this.pending && SKILLS[this.pending].target === "ally" ? "party" : "enemy";
    if (u.side !== side || u.hp <= 0 || !this.pending) return;
    this.act(this.pending, u);
  }
  async act(skill, target) {
    const b = this.battle;
    this.mode = "wait";
    this.pending = null;
    if (!b.heroAct(skill, target)) {
      sfx(this, "error_004", 0.4);
      this.mode = "command";
      return;
    }
    this.arrow.setVisible(false);
    this.setButtons(null);
    await this.play(b.events.splice(0));
    if (!this.live) return;
    if (b.over) return this.finish();
    this.advance();
  }
  // ── animation of battle events ─────────────────────────────────────────────
  async play(events) {
    for (const e of events) {
      if (!this.live) return;
      if (e.type === "hit") {
        const a = this.sprites.get(e.src.uid), d = this.sprites.get(e.dst.uid), dir = e.src.side === "party" ? 1 : -1;
        const sk = SKILLS[e.skill];
        this.say(`${e.src.name} ${sk.name} \u2192 ${e.dst.name}`);
        if (sk.target !== "allEnemies" || e === events.find((x) => x.type === "hit")) this.tweens.add({ targets: a.img, x: a.home.x + 40 * dir, duration: 110, yoyo: true });
        sfx(this, e.crit ? "impactMetal_heavy_000" : sk.stat === "mag" ? "zap1" : e.src.side === "party" ? "knifeSlice" : "impactPunch_medium_000", 0.6);
        await this.wait(120);
        this.flash(d.img);
        sfx(this, "impactPunch_medium_000", 0.35);
        floatText(this, d.home.x, d.home.y - 40, (e.crit ? "!" : "") + e.amount, e.dst.side === "party" ? "#ff6b6b" : "#ffd23f", e.crit ? 32 : 24);
        this.tweens.add({ targets: d.img, x: d.home.x + 8 * dir, duration: 40, yoyo: true, repeat: 3, onComplete: () => d.img.setX(d.home.x) });
        if (e.amount >= e.dst.max.hp * 0.3) this.cameras.main.shake(150, 4e-3);
        this.refresh(d);
        await this.wait(360);
      } else if (e.type === "heal" || e.type === "item") {
        const d = this.sprites.get(e.dst.uid);
        sfx(this, "powerUp1", 0.5);
        if (e.type === "item") this.say(`${e.src.name} uses a potion`);
        floatText(this, d.home.x, d.home.y - 40, "+" + e.amount, "#6df28a");
        this.refresh(d);
        this.refreshAll();
        await this.wait(420);
      } else if (e.type === "burn") {
        const d = this.sprites.get(e.dst.uid);
        floatText(this, d.home.x, d.home.y - 40, "-" + e.amount, "#ff9a3c", 20);
        this.flash(d.img, 16751164);
        this.refresh(d);
        await this.wait(280);
      } else if (e.type === "guard") {
        const s = this.sprites.get(e.src.uid);
        floatText(this, s.home.x, s.home.y - 40, "GUARD", "#9fd0ff", 20);
        this.refresh(s);
        await this.wait(300);
      } else if (e.type === "down") {
        const d = this.sprites.get(e.dst.uid);
        sfx(this, "impactSoft_heavy_000", 0.5);
        this.refresh(d);
        this.tweens.add({ targets: [d.img], alpha: e.dst.side === "enemy" ? 0 : 0.25, angle: e.dst.side === "enemy" ? 0 : 90, duration: 450 });
        d.intent?.setText("");
        await this.wait(300);
      } else if (e.type === "levelup") {
        sfx(this, "confirmation_001", 0.6);
        const s = this.sprites.get(e.dst.uid);
        floatText(this, s.home.x, s.home.y - 60, "LEVEL UP!", "#ffcf5a", 22);
        this.refresh(s);
        await this.wait(500);
      }
    }
    this.refreshAll();
  }
  flash(img, tint = 16777215) {
    img.setTintFill(tint);
    this.time.delayedCall(90, () => img.clearTint());
  }
  // ── end of battle ──────────────────────────────────────────────────────────
  async finish() {
    const b = this.battle;
    this.setButtons(null);
    this.arrow.setVisible(false);
    this.mode = "wait";
    if (b.over === "lose") {
      this.say("The party has fallen\u2026");
      await this.wait(900);
      if (this.live) this.scene.start("GameOver", { won: false, score: this.scoreNow(), line: `fell in fight ${this.run.encounter + 1} of ${this.run.total}` });
      return;
    }
    this.say(`Victory! +${b.enemies.reduce((n, e) => n + e.xp, 0)} XP`);
    sfx(this, "jingles_NES05", 0.5);
    await this.wait(500);
    await this.play(b.award());
    await this.wait(500);
    this.run.encounter++;
    if (this.run.finished) {
      await this.wait(400);
      if (this.live) this.scene.start("GameOver", { won: true, score: this.scoreNow(), line: "the Crimson Demon is no more" });
      return;
    }
    this.run.rest();
    this.refreshAll();
    this.offer();
  }
  scoreNow() {
    const r = this.run;
    return r.encounter * 100 + r.party.filter((p) => p.hp > 0).length * 50 + Math.round(r.party.reduce((n, p) => n + p.hp, 0) / 10) + r.potions * 10 + (r.finished ? 500 : 0);
  }
  // after every fight: pick one of three blessings
  offer() {
    const ids = this.run.offers(this.rng), cfg = cfgOf(this), items = [];
    const shade = this.add.rectangle(0, 0, W, H, 0, 0.7).setOrigin(0).setDepth(30);
    items.push(shade);
    items.push(label(this, W / 2, 90, "REST AND CHOOSE A BLESSING", 26, cfg.accent).setDepth(31));
    items.push(label(this, W / 2, 130, "The party recovers a little between fights.", 15, "#cfd6ff").setDepth(31));
    ids.forEach((id, i) => {
      const bl = BLESSINGS.find((x2) => x2.id === id), x = W / 2 - 280 + i * 280, y = 290;
      const card = this.add.image(x, y, "btn_big").setScale(1, 3).setInteractive({ useHandCursor: true }).setDepth(31);
      items.push(card);
      items.push(label(this, x, y - 30, bl.name.toUpperCase(), 22).setDepth(32));
      items.push(this.add.text(x, y + 10, bl.info, { ...{ fontFamily: "monospace", color: "#cfd6ff" }, fontSize: "14px", wordWrap: { width: 220 }, align: "center" }).setOrigin(0.5).setDepth(32));
      items.push(label(this, x, y + 60, String(i + 1), 14, "#9aa3d6").setDepth(32));
      const pick = () => {
        items.forEach((o) => o.destroy());
        sfx(this, "confirmation_001");
        this.run.bless(id);
        this.refreshAll();
        this.startBattle();
      };
      card.on("pointerdown", pick);
      this.input.keyboard?.once("keydown-" + ["ONE", "TWO", "THREE"][i], () => {
        if (items[0].active) pick();
      });
    });
    this.extras.push(...items);
  }
};

// conductor/skill_seeds/phaser__rpg_battle__small/units/integration_pass/integration_pass/scenes/GameOverScene.ts
import Phaser5 from "phaser";
var GameOverScene = class extends Phaser5.Scene {
  constructor() {
    super("GameOver");
  }
  create(data) {
    const cfg = cfgOf(this), won = !!data.won;
    this.add.tileSprite(0, 0, W, H, "t0").setOrigin(0).setTileScale(4).setAlpha(0.4);
    this.add.rectangle(0, 0, W, H, 0, 0.6).setOrigin(0);
    sfx(this, won ? "jingles_NES05" : "jingles_NES00");
    label(this, W / 2, 140, won ? "VICTORY" : "DEFEAT", 64, won ? cfg.accent : cfg.accent2);
    label(this, W / 2, 215, data.line || "", 20, "#cfd6ff");
    label(this, W / 2, 260, "SCORE " + data.score, 28);
    const prev = best.get("rpg");
    if (data.score > prev) {
      best.set("rpg", data.score);
      label(this, W / 2, 300, "NEW BEST!", 20, cfg.accent);
    } else label(this, W / 2, 300, "BEST " + prev, 16, "#9aa3d6");
    button(this, W / 2 - 150, 400, "TRY AGAIN", () => this.scene.start("Battle"), "btn_big");
    button(this, W / 2 + 150, 400, "MENU", () => this.scene.start("MainMenu"), "btn_big");
    this.input.keyboard?.on("keydown-ENTER", () => this.scene.start("Battle"));
  }
};

// conductor/skill_seeds/phaser__rpg_battle__small/units/integration_pass/integration_pass/main.ts
var config = {
  type: Phaser6.AUTO,
  parent: "game",
  width: 960,
  height: 540,
  backgroundColor: "#10101c",
  pixelArt: true,
  scale: { mode: Phaser6.Scale.FIT, autoCenter: Phaser6.Scale.CENTER_BOTH },
  scene: [PreloaderScene, MainMenuScene, BattleScene, GameOverScene]
};
var game = new Phaser6.Game(config);
window.game = game;
var main_default = game;
export {
  main_default as default
};
