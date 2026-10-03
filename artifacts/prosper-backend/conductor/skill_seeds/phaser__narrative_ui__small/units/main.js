var __defProp = Object.defineProperty;
var __defNormalProp = (obj, key, value) => key in obj ? __defProp(obj, key, { enumerable: true, configurable: true, writable: true, value }) : obj[key] = value;
var __publicField = (obj, key, value) => __defNormalProp(obj, typeof key !== "symbol" ? key + "" : key, value);

// conductor/skill_seeds/phaser__narrative_ui__small/units/integration_pass/integration_pass/main.ts
import Phaser6 from "phaser";

// conductor/skill_seeds/phaser__narrative_ui__small/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
import Phaser2 from "phaser";

// conductor/skill_seeds/phaser__narrative_ui__small/units/ui_system/Ui.ts
import Phaser from "phaser";
var W = 960;
var H = 540;
var DEFAULT_CFG = { title: "LIGHTHOUSE NIGHT", difficulty: "normal", textSpeed: 60, accent: "#f2c46d", accent2: "#7fb5ff" };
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

// conductor/skill_seeds/phaser__narrative_ui__small/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
var TILES = [84, 97, 99, 108, 109, 110, 111, 112, 120, 121, 122];
var PORTRAITS = ["mara", "hale", "singer", "stranger"];
var SOUNDS = ["click_001", "confirmation_001", "error_004", "handleCoins", "powerUp1", "jingles_NES00", "jingles_NES05"];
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
    for (const n of PORTRAITS) this.load.image("p_" + n, A + "portraits/portrait_" + n + ".png");
    for (const s of SOUNDS) this.load.audio(s, A + s + ".ogg");
    this.load.on("loaderror", () => {
    });
  }
  create() {
    makeButtonTexture(this, "btn", 150, 38, 1844544, 15909997);
    makeButtonTexture(this, "btn_big", 260, 56, 1844544, 15909997);
    makeButtonTexture(this, "choice", 760, 44, 1844544, 4872842);
    this.scene.start("MainMenu");
  }
};

// conductor/skill_seeds/phaser__narrative_ui__small/units/integration_pass/integration_pass/scenes/MainMenuScene.ts
import Phaser3 from "phaser";
var SAVE_KEY = "prosper.lighthouse.save";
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
    this.add.rectangle(0, 0, W, H, 659488).setOrigin(0);
    const lx = W - 150, ly = 250;
    const beam = this.add.graphics();
    beam.fillStyle(15909997, 0.16).fillTriangle(lx, ly, 40, ly - 70, 40, ly + 90);
    this.tweens.add({ targets: beam, alpha: { from: 0.35, to: 1 }, duration: 1600, yoyo: true, repeat: -1, ease: "Sine.easeInOut" });
    this.add.rectangle(lx, ly + 14, 44, 270, 14275780).setOrigin(0.5, 0);
    this.add.rectangle(lx, ly + 14, 62, 12, 3813167);
    this.add.rectangle(lx, ly, 52, 28, 15909997);
    this.add.rectangle(W / 2, 530, W, 24, 1844275).setOrigin(0.5, 0.5);
    label(this, W / 2 - 100, 80, cfg.title, 52, cfg.accent).setStroke("#000", 8);
    label(this, W / 2 - 100, 128, "A keeper is missing. The light is dark. You have one night.", 16, "#cfd8f0");
    const resume = hasSave();
    button(this, 230, 380, resume ? "CONTINUE" : "BEGIN", () => this.go(true), "btn_big");
    if (resume) button(this, 230, 450, "NEW CASE", () => {
      try {
        localStorage.removeItem(SAVE_KEY);
      } catch {
      }
      this.go(false);
    }, "btn_big");
    label(this, 270, 510, "click or press 1-4 to choose \xB7 space skips the typing", 13, "#9fb0d8");
    const b = best.get("lighthouse");
    if (b) label(this, W / 2, 24, "BEST SCORE " + b, 15, cfg.accent);
    this.input.keyboard?.on("keydown-ENTER", () => this.go(true));
  }
  go(load) {
    if (this.started) return;
    this.started = true;
    sfx(this, "confirmation_001");
    this.scene.start("Story", { load });
  }
};

// conductor/skill_seeds/phaser__narrative_ui__small/units/integration_pass/integration_pass/scenes/StoryScene.ts
import Phaser4 from "phaser";

// conductor/skill_seeds/phaser__narrative_ui__small/units/story_system/Story.ts
var STATS = ["trust", "nerve", "clues"];
var N = (n) => n;
var NODES = Object.fromEntries([
  N({ id: "start", bg: "dusk", text: "The ferry leaves you on the rocks below Gull Point lighthouse. The light is dark, and the keeper, Old Hale, has not answered a single telegram this week.", choices: [
    { text: "Knock on the lighthouse door", to: "door" },
    { text: "Walk around the tower first", to: "outside" },
    { text: "Wait for the tide and the dawn", to: "wait" }
  ] }),
  N({ id: "outside", bg: "dusk", text: "Boot prints run from the door to the cliff path. The great lens is cracked, and from the outside, not the inside. Someone wanted the light out, and you are angry on Hale's behalf.", fx: { clues: 1, nerve: 1 }, choices: [
    { text: "Follow the prints to the cliff", to: "cliff" },
    { text: "Go back and knock", to: "door" }
  ] }),
  N({ id: "wait", bg: "night", text: "Somewhere above you something sings, thin and cold. Your lantern gutters.", fx: { nerve: -1 }, choices: [
    { text: "Climb toward the singing", to: "ghost", req: { nerve: 3 } },
    { text: "That is enough. Knock on the door", to: "door" }
  ] }),
  N({ id: "door", bg: "dusk", speaker: "Mara", tile: 99, portrait: "mara", text: `"You are the inspector. I am Mara, the keeper's niece. Come in before the fog does." She does not quite look at you.`, choices: [
    { text: "Ask where Hale is", to: "mara", fx: { trust: 1 } },
    { text: "Demand to search the house", to: "search", fx: { trust: -1, nerve: 1 } },
    { text: "Ask about the singing", to: "ghost" }
  ] }),
  N({ id: "mara", bg: "night", speaker: "Mara", tile: 99, portrait: "mara", text: '"He left at midnight with a trunk and a lantern. He said he would be back for the morning shift. He was not."', choices: [
    { text: "Ask about the trunk", to: "trunk", fx: { clues: 1 } },
    { text: "Ask about the singing", to: "ghost" },
    { text: "Thank her and ask for a bed", to: "night" }
  ] }),
  N({ id: "trunk", bg: "night", speaker: "Mara", tile: 99, portrait: "mara", text: '"It was heavy. It clanked." Her hands shake. "Hale never carried anything he could not lift, and he could not lift that."', choices: [
    { text: "Press her: she is hiding something", to: "confront" },
    { text: "Let it go for now", to: "night", fx: { trust: 1 } }
  ] }),
  N({ id: "confront", bg: "night", speaker: "Mara", tile: 99, portrait: "mara", text: 'She breaks. "They paid him to flash the light at the wrong times. Smugglers. When he wanted out, they took him. I have kept the key to the cellar ever since."', fx: { clues: 1 }, choices: [
    { text: "Believe her and take the key", to: "cellar", fx: { trust: 2 } },
    { text: "Arrest her for aiding smugglers", to: "end_cold", fx: { trust: -3 } }
  ] }),
  N({ id: "search", bg: "night", text: "A cellar hatch, chained shut. The chain is new.", choices: [
    { text: "Pick the lock", to: "cellar", req: { nerve: 3 }, fx: { nerve: -1 } },
    { text: "Ask Mara for the key", to: "cellar", req: { trust: 3 } },
    { text: "Give up for tonight", to: "night" }
  ] }),
  N({ id: "ghost", bg: "night", speaker: "The Singer", tile: 121, portrait: "singer", text: '"I sang to ships for forty years," the pale keeper says. "Hale is not dead. They are keeping him where the sea is loud. Bring the lamp back and I will rest."', fx: { clues: 1, nerve: -1 }, choices: [
    { text: "Promise to bring the lamp back", to: "night", fx: { trust: 1 } },
    { text: "Tell it that ghosts are not evidence", to: "night", fx: { nerve: 1 } }
  ] }),
  N({ id: "cliff", bg: "cliff", text: "A signal fire pit, a boat landing, and a coil of rope still wet. Someone was here an hour ago. The wind at the edge makes you feel very awake.", fx: { clues: 1, nerve: 1 }, choices: [
    { text: "Hide and watch the landing", to: "stranger" },
    { text: "Go back to the lighthouse", to: "door" }
  ] }),
  N({ id: "stranger", bg: "cliff", speaker: "The Stranger", tile: 111, portrait: "stranger", text: "A man in a long coat lights the pit and flashes the sea three times. A boat answers. He does not know you are there.", choices: [
    { text: "Arrest him on the spot", to: "end_bold", req: { nerve: 4 } },
    { text: "Bluff: you are the new buyer", to: "cellar", req: { clues: 3 }, fx: { nerve: 1 } },
    { text: "Slip away and tell no one", to: "night" }
  ] }),
  N({ id: "cellar", bg: "cellar", speaker: "Hale", tile: 97, portrait: "hale", text: 'In the cellar, tied to a barrel but alive, is Old Hale. "The ledger," he says. "They keep a ledger. Take it, or take me. You cannot carry both up the stairs."', fx: { clues: 1 }, choices: [
    { text: "Carry out Hale", to: "dawn", fx: { trust: 2 } },
    { text: "Carry out the ledger", to: "ledger" }
  ] }),
  N({ id: "ledger", bg: "cellar", text: "Names, dates, boat numbers: every run for three years, in a clerk's neat hand. One name appears on every page.", fx: { clues: 2 }, choices: [
    { text: "Go back down for Hale as well", to: "dawn", fx: { nerve: -1, trust: 1 } }
  ] }),
  N({ id: "night", bg: "night", text: "You lie awake while the wind tries the shutters. Whatever happened here is still a night away from being a story you can tell.", choices: [
    { text: "Light the lamp and call the coast guard", to: "dawn", req: { clues: 2 } },
    { text: "Sleep and decide in the morning", to: "dawn" }
  ] }),
  N({ id: "dawn", bg: "dawn", text: "Dawn over Gull Point. The sea is flat and gold, and the report in your bag is still blank.", choices: [
    { text: "Name the smuggling ring and clear Mara", to: "end_truth", req: { clues: 5, trust: 3 } },
    { text: "Name the ring: the case is solved", to: "end_solved", req: { clues: 4 } },
    { text: "Blame the niece and close the file", to: "end_wrong" },
    { text: "Report the keeper missing, case open", to: "end_open" }
  ] }),
  N({ id: "end_truth", bg: "dawn", text: "Hale is home, Mara is cleared, the ring is in irons and the Singer is quiet. Your report is the only one anyone at head office ever calls perfect.", ending: { title: "THE LIGHT RETURNS", verdict: "Everyone who could be saved was saved.", bonus: 60, tier: "gold" } }),
  N({ id: "end_solved", bg: "dawn", text: "The ring is broken and the case closed. But no one at Gull Point will look you in the eye, and the lighthouse stays dark a long time.", ending: { title: "CASE CLOSED", verdict: "Right answer, cold victory.", bonus: 35, tier: "silver" } }),
  N({ id: "end_bold", bg: "cliff", text: "You arrest him at the fire and the boat sheers away into the dark. He talks. By noon the cellar is open, but you never learn what the ledger held.", ending: { title: "ARRESTED AT THE FIRE", verdict: "Brave, quick, and half the story.", bonus: 30, tier: "silver" } }),
  N({ id: "end_cold", bg: "night", text: "You walk Mara to the ferry in irons. Hale is found three days later by a fisherman, and he never forgives anyone, least of all you.", ending: { title: "BY THE BOOK", verdict: "The book was wrong this time.", bonus: 5, tier: "bad" } }),
  N({ id: "end_wrong", bg: "dawn", text: "The niece is tried and the real culprits sail on. The lamp stays dark and the Singer sings for another forty years.", ending: { title: "WRONG LIGHT", verdict: "An innocent paid for the guilty.", bonus: 0, tier: "bad" } }),
  N({ id: "end_open", bg: "dawn", text: "You file the case as open. It stays open. Gull Point flashes at the wrong times for another year, until someone better prepared comes along.", ending: { title: "OPEN FILE", verdict: "Nothing proven, no one hurt, nothing solved.", bonus: 12, tier: "bronze" } })
].map((n) => [n.id, n]));
var SHIFT = { easy: -1, normal: 0, hard: 1 };
var clamp = (v) => Math.max(0, Math.min(10, v));
var Story = class {
  constructor(o = {}) {
    __publicField(this, "stats");
    __publicField(this, "nodeId", "start");
    __publicField(this, "visited", /* @__PURE__ */ new Set(["start"]));
    __publicField(this, "path", ["start"]);
    __publicField(this, "difficulty");
    this.difficulty = o.difficulty ?? "normal";
    this.stats = { trust: o.trust ?? 2, nerve: o.nerve ?? 3, clues: 0 };
    this.apply(NODES.start.fx);
  }
  get node() {
    return NODES[this.nodeId];
  }
  get ended() {
    return !!this.node.ending;
  }
  apply(fx) {
    if (fx) {
      for (const s of STATS) if (fx[s]) this.stats[s] = clamp(this.stats[s] + fx[s]);
    }
  }
  /** The needed value of a stat for a requirement at this difficulty (easy asks one less, hard one more). */
  need(req, s) {
    return Math.max(0, (req[s] ?? 0) + (req[s] ? SHIFT[this.difficulty] : 0));
  }
  available(c) {
    return !c.req || STATS.every((s) => this.stats[s] >= this.need(c.req, s));
  }
  choices() {
    return (this.node.choices ?? []).map((c, i) => ({ i, c, ok: this.available(c) }));
  }
  choose(i) {
    const c = this.node.choices?.[i];
    if (!c || !this.available(c)) return false;
    this.apply(c.fx);
    this.nodeId = c.to;
    if (!this.visited.has(c.to)) {
      this.visited.add(c.to);
      this.apply(this.node.fx);
    }
    this.path.push(c.to);
    return true;
  }
  score() {
    const e = this.node.ending;
    return e ? this.stats.clues * 10 + this.stats.trust * 5 + this.stats.nerve * 3 + e.bonus : 0;
  }
  save() {
    return { stats: this.stats, node: this.nodeId, visited: [...this.visited], path: this.path, difficulty: this.difficulty };
  }
  load(s) {
    this.stats = { ...s.stats };
    this.nodeId = s.node;
    this.visited = new Set(s.visited);
    this.path = [...s.path];
    this.difficulty = s.difficulty;
  }
};

// conductor/skill_seeds/phaser__narrative_ui__small/units/integration_pass/integration_pass/scenes/StoryScene.ts
var BG = { dusk: [3877450, 14715482], night: [659488, 1845842], cellar: [1182986, 3811870], dawn: [4878245, 16043914], cliff: [1712694, 5005190] };
var STAT_COLOR = { trust: "#7fe0a2", nerve: "#ff9d7a", clues: "#7fb5ff" };
var StoryScene = class extends Phaser4.Scene {
  constructor() {
    super("Story");
    __publicField(this, "story");
    __publicField(this, "layer");
    __publicField(this, "body");
    __publicField(this, "full", "");
    __publicField(this, "typed", 0);
    __publicField(this, "typing", false);
    __publicField(this, "statText", {});
    __publicField(this, "choiceObjs", []);
    __publicField(this, "busy", false);
  }
  create(data) {
    const cfg = cfgOf(this);
    this.story = new Story({ difficulty: ["easy", "normal", "hard"].includes(cfg.difficulty) ? cfg.difficulty : "normal" });
    if (data?.load) {
      try {
        const raw = localStorage.getItem(SAVE_KEY);
        if (raw) this.story.load(JSON.parse(raw));
      } catch {
      }
    }
    this.layer = this.add.container(0, 0);
    this.statText = {};
    STATS.forEach((s, i) => {
      this.statText[s] = this.add.text(18 + i * 150, 14, "", { ...FONT, fontSize: "15px", color: STAT_COLOR[s], stroke: "#000", strokeThickness: 3 }).setDepth(20);
    });
    this.add.rectangle(W / 2, 296, W - 40, 100, 725540, 0.92).setStrokeStyle(2, hex(cfg.accent), 0.9).setDepth(10);
    this.body = this.add.text(48, 256, "", { ...FONT, fontSize: "16px", wordWrap: { width: W - 120 }, lineSpacing: 4 }).setDepth(11);
    this.input.on("pointerdown", () => this.skip());
    this.input.keyboard?.on("keydown-SPACE", () => this.skip());
    [1, 2, 3, 4, 5].forEach((n) => this.input.keyboard?.on("keydown-" + ["ONE", "TWO", "THREE", "FOUR", "FIVE"][n - 1], () => this.pick(n - 1)));
    this.show();
    window.__story = this.story;
  }
  skip() {
    if (this.typing) {
      this.typed = this.full.length;
      this.body.setText(this.full);
      this.typing = false;
      this.showChoices();
    }
  }
  show() {
    const n = this.story.node, cfg = cfgOf(this);
    this.layer.removeAll(true);
    const [top, bot] = BG[n.bg] ?? BG.night;
    const g = this.add.graphics();
    g.fillGradientStyle(top, top, bot, bot, 1);
    g.fillRect(0, 0, W, 240);
    this.layer.add(g);
    if (n.bg === "night" || n.bg === "cellar") for (let i = 0; i < 40; i++) this.layer.add(this.add.rectangle(i * 197 % W, i * 71 % 180, 2, 2, 16777215, 0.4 + i % 4 * 0.12));
    if (n.bg !== "cellar") this.layer.add(this.add.rectangle(W - 190, 240, 40, 150, 14275780).setOrigin(0.5, 1));
    if (n.bg !== "cellar") this.layer.add(this.add.rectangle(W - 190, 90, 52, 22, 15909997).setAlpha(n.bg === "dawn" ? 0.3 : 1));
    this.layer.add(this.add.rectangle(W / 2, 240, W, 40, n.bg === "cellar" ? 2759956 : 1844275).setOrigin(0.5, 0));
    if (n.tile) {
      const key = n.portrait && this.textures.exists("p_" + n.portrait) ? "p_" + n.portrait : "t" + n.tile;
      const p = this.add.image(190, key[0] === "p" ? 212 : 150, key);
      if (key[0] === "p") p.setOrigin(0.5, 1).setScale(174 / p.height);
      else p.setScale(8);
      this.layer.add(p);
      p.setAlpha(0);
      this.tweens.add({ targets: p, alpha: 1, duration: 300 });
      this.layer.add(label(this, 190, 226, n.speaker ?? "", 16, cfg.accent).setDepth(5));
    }
    if (n.ending) {
      const t = this.add.text(W / 2, 70, n.ending.title, { ...FONT, fontSize: "40px", color: cfg.accent, stroke: "#000", strokeThickness: 6 }).setOrigin(0.5);
      this.layer.add(t);
    }
    this.refreshStats();
    this.full = n.text;
    this.typed = 0;
    this.body.setText("");
    this.clearChoices();
    const speed = Number(cfg.textSpeed) || 0;
    if (speed <= 0) {
      this.body.setText(this.full);
      this.typing = false;
      this.showChoices();
      return;
    }
    this.typing = true;
    this.time.removeAllEvents();
    this.time.addEvent({ delay: Math.max(8, 1e3 / speed), repeat: this.full.length, callback: () => {
      if (!this.typing) return;
      this.typed++;
      this.body.setText(this.full.slice(0, this.typed));
      if (this.typed >= this.full.length) {
        this.typing = false;
        this.showChoices();
      }
    } });
  }
  refreshStats() {
    for (const s of STATS) this.statText[s].setText(s.toUpperCase() + " " + this.story.stats[s]);
  }
  clearChoices() {
    this.choiceObjs.forEach((o) => o.destroy());
    this.choiceObjs = [];
  }
  showChoices() {
    this.clearChoices();
    if (this.story.ended) {
      const b = this.add.image(W / 2, 420, "btn_big").setInteractive({ useHandCursor: true }).setDepth(12), t = label(this, W / 2, 420, "SEE YOUR RESULT", 15).setDepth(13);
      b.on("pointerdown", () => this.finish());
      this.choiceObjs.push(b, t);
      this.input.keyboard?.once("keydown-ENTER", () => this.finish());
      return;
    }
    const list = this.story.choices();
    list.forEach(({ i, c, ok }, k) => {
      const y = 372 + k * 44;
      const img = this.add.image(W / 2, y, "choice").setDepth(12).setAlpha(ok ? 1 : 0.35).setScale(1.1, 0.9);
      const need = c.req ? STATS.filter((s) => c.req[s]).map((s) => s.toUpperCase() + " " + this.story.need(c.req, s)).join(", ") : "";
      const t = this.add.text(W / 2, y, `${i + 1}. ${c.text}${ok || !need ? "" : "  [needs " + need + "]"}`, { ...FONT, fontSize: "14px", color: ok ? "#ffffff" : "#8a93ad" }).setOrigin(0.5).setDepth(13);
      if (ok) {
        img.setInteractive({ useHandCursor: true }).on("pointerover", () => img.setTint(12308735)).on("pointerout", () => img.clearTint()).on("pointerdown", (_p, _x, _y, e) => {
          e?.stopPropagation?.();
          this.pick(i);
        });
      }
      this.choiceObjs.push(img, t);
    });
  }
  pick(i) {
    if (this.busy || this.typing || this.story.ended) return;
    const before = { ...this.story.stats };
    if (!this.story.choose(i)) {
      sfx(this, "error_004");
      return;
    }
    sfx(this, "click_001");
    this.busy = true;
    for (const s of STATS) {
      const d = this.story.stats[s] - before[s];
      if (d) floatText(this, 60 + STATS.indexOf(s) * 150, 52, (d > 0 ? "+" : "") + d, STAT_COLOR[s], 20);
    }
    try {
      localStorage.setItem(SAVE_KEY, JSON.stringify(this.story.save()));
    } catch {
    }
    this.time.delayedCall(220, () => {
      this.busy = false;
      this.show();
    });
  }
  finish() {
    const e = this.story.node.ending;
    sfx(this, "confirmation_001");
    this.scene.start("GameOver", { title: e.title, verdict: e.verdict, text: this.story.node.text, tier: e.tier, score: this.story.score(), stats: { ...this.story.stats }, steps: this.story.path.length });
  }
};

// conductor/skill_seeds/phaser__narrative_ui__small/units/integration_pass/integration_pass/scenes/GameOverScene.ts
import Phaser5 from "phaser";
var TIER_COLOR = { gold: "#ffd23f", silver: "#cfd8f0", bronze: "#d99a5b", bad: "#ff7b7b" };
var GameOverScene = class extends Phaser5.Scene {
  constructor() {
    super("GameOver");
  }
  create(data) {
    const cfg = cfgOf(this);
    this.add.rectangle(0, 0, W, H, 659488).setOrigin(0);
    sfx(this, data.tier === "bad" ? "error_004" : "jingles_NES05");
    label(this, W / 2, 80, data.title, 44, TIER_COLOR[data.tier]).setStroke("#000", 7);
    label(this, W / 2, 130, data.verdict, 18, "#cfd8f0");
    this.add.text(W / 2, 200, data.text, { fontFamily: "monospace", fontSize: "15px", color: "#e8eefc", wordWrap: { width: 700 }, align: "center" }).setOrigin(0.5, 0);
    label(this, W / 2, 330, `TRUST ${data.stats.trust}   NERVE ${data.stats.nerve}   CLUES ${data.stats.clues}   \xB7   ${data.steps} scenes`, 15, cfg.accent2);
    label(this, W / 2, 370, "SCORE " + data.score, 30);
    const prev = best.get("lighthouse");
    if (data.score > prev) {
      best.set("lighthouse", data.score);
      label(this, W / 2, 408, "NEW BEST!", 18, cfg.accent);
    } else label(this, W / 2, 408, "BEST " + prev, 15, "#9fb0d8");
    try {
      localStorage.removeItem(SAVE_KEY);
    } catch {
    }
    button(this, W / 2 - 150, 470, "TRY AGAIN", () => this.scene.start("Story", { load: false }), "btn_big");
    button(this, W / 2 + 150, 470, "MENU", () => this.scene.start("MainMenu"), "btn_big");
  }
};

// conductor/skill_seeds/phaser__narrative_ui__small/units/integration_pass/integration_pass/main.ts
var config = {
  type: Phaser6.AUTO,
  parent: "game",
  width: 960,
  height: 540,
  backgroundColor: "#101626",
  pixelArt: true,
  scale: { mode: Phaser6.Scale.FIT, autoCenter: Phaser6.Scale.CENTER_BOTH },
  scene: [PreloaderScene, MainMenuScene, StoryScene, GameOverScene]
};
var game = new Phaser6.Game(config);
window.game = game;
var main_default = game;
export {
  main_default as default
};
