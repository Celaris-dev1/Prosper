var __defProp = Object.defineProperty;
var __defNormalProp = (obj, key, value) => key in obj ? __defProp(obj, key, { enumerable: true, configurable: true, writable: true, value }) : obj[key] = value;
var __publicField = (obj, key, value) => __defNormalProp(obj, typeof key !== "symbol" ? key + "" : key, value);

// conductor/skill_seeds/phaser__twinstick__medium/units/integration_pass/integration_pass/main.ts
import Phaser7 from "phaser";

// conductor/skill_seeds/phaser__twinstick__medium/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
import Phaser2 from "phaser";

// conductor/skill_seeds/phaser__twinstick__medium/units/ui_system/Ui.ts
import Phaser from "phaser";
var W = 960;
var H = 540;
var DEFAULT_CFG = { title: "NEON SIEGE", difficulty: "normal", waves: 6, hp: 100, accent: "#ff6bd6", accent2: "#6be3ff" };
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

// conductor/skill_seeds/phaser__twinstick__medium/units/ui_system/Art.ts
var rgba = (hex, a) => `rgba(${hex >> 16 & 255},${hex >> 8 & 255},${hex & 255},${a})`;
function rng(seed) {
  let s = seed >>> 0 || 1;
  return () => {
    s = s + 1831565813 >>> 0;
    let t = s;
    t = Math.imul(t ^ t >>> 15, t | 1);
    t ^= t + Math.imul(t ^ t >>> 7, t | 61);
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}
function canvasTex(scene, key, w, h, draw) {
  if (scene.textures.exists(key)) return;
  const tex = scene.textures.createCanvas(key, w, h);
  if (!tex) return;
  const c = tex.getContext();
  draw(c, w, h);
  tex.refresh();
}
function glow(c, x, y, r, hex, a = 1) {
  const g = c.createRadialGradient(x, y, 0, x, y, r);
  g.addColorStop(0, rgba(hex, a));
  g.addColorStop(1, rgba(hex, 0));
  c.fillStyle = g;
  c.fillRect(x - r, y - r, r * 2, r * 2);
}
function shadow(c, x, y, rx, ry, a = 0.35) {
  c.fillStyle = `rgba(0,0,0,${a})`;
  c.beginPath();
  c.ellipse(x, y, rx, ry, 0, 0, Math.PI * 2);
  c.fill();
}
function litFill(c, x, y, r, light, dark) {
  const g = c.createRadialGradient(x - r * 0.35, y - r * 0.4, r * 0.1, x, y, r * 1.1);
  g.addColorStop(0, rgba(light, 1));
  g.addColorStop(1, rgba(dark, 1));
  c.fillStyle = g;
}
function outline(c, color = "#120a10", w = 2.5) {
  c.strokeStyle = color;
  c.lineWidth = w;
  c.lineJoin = "round";
  c.stroke();
}
function silhouette(scene, src, dst) {
  if (scene.textures.exists(dst) || !scene.textures.exists(src)) return;
  const from = scene.textures.get(src).getSourceImage();
  canvasTex(scene, dst, from.width, from.height, (c, w, h) => {
    c.drawImage(from, 0, 0);
    c.globalCompositeOperation = "source-in";
    c.fillStyle = "#ffffff";
    c.fillRect(0, 0, w, h);
  });
}
function vignette(scene, key, w, h, edge = 0.78) {
  canvasTex(scene, key, w, h, (c, W3, H4) => {
    const cx = W3 / 2, cy = H4 / 2, inner = Math.min(W3, H4) * 0.34, outer = Math.hypot(cx, cy);
    const g = c.createRadialGradient(cx, cy, inner, cx, cy, outer);
    g.addColorStop(0, "rgba(4,6,14,0)");
    g.addColorStop(0.6, `rgba(4,6,14,${edge * 0.35})`);
    g.addColorStop(1, `rgba(4,6,14,${edge})`);
    c.fillStyle = g;
    c.fillRect(0, 0, W3, H4);
  });
}
function lightPool(scene, key, hex) {
  canvasTex(scene, key, 320, 320, (c) => glow(c, 160, 160, 160, hex, 0.9));
}

// conductor/skill_seeds/phaser__twinstick__medium/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
var SOUNDS = ["click_001", "confirmation_001", "error_004", "impactGeneric_light_000", "impactPlate_light_000", "impactSoft_heavy_000", "powerUp3", "phaserUp1", "lowDown", "jingles_HIT03", "jingles_HIT00"];
var ENEMY_COLORS = { chaser: 14704730, shooter: 5951940, dasher: 15902298, boss: 11557585 };
var ER = { chaser: 12, shooter: 13, dasher: 11, boss: 34 };
var CYAN = 7070719;
var PINK = 16739286;
function bakeArena(scene) {
  canvasTex(scene, "arena", W, H, (c, w, h) => {
    const r = rng(90817), R = (a, b) => a + (b - a) * r();
    const pick = (a) => a[Math.floor(r() * a.length)];
    const base = c.createLinearGradient(0, 0, w, h);
    base.addColorStop(0, "#121a33");
    base.addColorStop(1, "#0c1222");
    c.fillStyle = base;
    c.fillRect(0, 0, w, h);
    const P = 96;
    for (let y = 0; y < h; y += P) for (let x = 0; x < w; x += P) {
      const sh = R(-0.02, 0.025), v = Math.round(23 + sh * 255), col = `rgb(${v},${Math.round(v + 10)},${Math.round(v + 34)})`;
      c.fillStyle = col;
      c.fillRect(x + 3, y + 3, P - 6, P - 6);
      c.fillStyle = "rgba(255,255,255,0.05)";
      c.fillRect(x + 3, y + 3, P - 6, 2);
      c.fillRect(x + 3, y + 3, 2, P - 6);
      c.fillStyle = "rgba(0,0,0,0.3)";
      c.fillRect(x + 3, y + P - 5, P - 6, 2);
      c.fillRect(x + P - 5, y + 3, 2, P - 6);
      if (r() < 0.22) {
        c.strokeStyle = "rgba(0,0,0,0.35)";
        c.lineWidth = 1;
        c.beginPath();
        c.moveTo(x + R(10, 40), y + R(10, 86));
        c.lineTo(x + R(50, 86), y + R(10, 86));
        c.stroke();
      }
      if (r() < 0.12) {
        c.fillStyle = "rgba(0,0,0,0.25)";
        c.beginPath();
        c.arc(x + R(20, 76), y + R(20, 76), R(3, 5), 0, Math.PI * 2);
        c.fill();
        c.strokeStyle = "rgba(255,255,255,0.08)";
        c.stroke();
      }
    }
    for (let x = 0; x <= w; x += P * 2) {
      c.fillStyle = "rgba(107,227,255,0.10)";
      c.fillRect(x - 1, 0, 2, h);
    }
    for (let y = 0; y <= h; y += P * 2) {
      c.fillStyle = "rgba(107,227,255,0.10)";
      c.fillRect(0, y - 1, w, 2);
    }
    for (let i = 0; i < 26; i++) glow(c, R(0, w), R(0, h), R(30, 80), pick([0, 1706530, 2755614]), R(0.4, 0.8));
    for (let i = 0; i < 9; i++) glow(c, R(0, w), R(0, h), R(40, 90), pick([PINK, CYAN]), R(0.05, 0.12));
    const band = 14;
    c.save();
    c.beginPath();
    c.rect(0, 0, w, band);
    c.rect(0, h - band, w, band);
    c.rect(0, 0, band, h);
    c.rect(w - band, 0, band, h);
    c.clip();
    for (let k = -h; k < w + h; k += 26) {
      c.fillStyle = "rgba(255,205,70,0.55)";
      c.beginPath();
      c.moveTo(k, 0);
      c.lineTo(k + 13, 0);
      c.lineTo(k + 13 - h, h);
      c.lineTo(k - h, h);
      c.closePath();
      c.fill();
    }
    c.restore();
    c.fillStyle = "rgba(0,0,0,0.35)";
    c.fillRect(band, band, w - band * 2, 2);
    const cx = w / 2, cy = h / 2;
    for (const [rr, a] of [[210, 0.28], [236, 0.16], [120, 0.1]]) {
      c.strokeStyle = rgba(CYAN, a);
      c.lineWidth = 2;
      c.beginPath();
      c.arc(cx, cy, rr, 0, Math.PI * 2);
      c.stroke();
    }
    for (let i = 0; i < 48; i++) {
      const a = i / 48 * Math.PI * 2;
      c.strokeStyle = rgba(PINK, 0.22);
      c.lineWidth = 2;
      c.beginPath();
      c.moveTo(cx + Math.cos(a) * 210, cy + Math.sin(a) * 210);
      c.lineTo(cx + Math.cos(a) * 218, cy + Math.sin(a) * 218);
      c.stroke();
    }
    glow(c, cx, cy, 90, CYAN, 0.06);
    const plate = (x, y, s) => {
      shadow(c, x + 4, y + 5, s * 0.6, s * 0.4, 0.4);
      c.save();
      c.translate(x, y);
      c.rotate(R(-0.4, 0.4));
      c.fillStyle = "#243152";
      c.beginPath();
      c.moveTo(-s / 2, -s / 2);
      c.lineTo(s / 2, -s / 2 + 4);
      c.lineTo(s / 2 - 6, s / 2);
      c.lineTo(-s / 2 + 3, s / 2 - 5);
      c.closePath();
      c.fill();
      c.strokeStyle = "#0a0f1c";
      c.lineWidth = 2;
      c.stroke();
      c.strokeStyle = rgba(CYAN, 0.35);
      c.lineWidth = 1;
      c.beginPath();
      c.moveTo(-s / 3, 0);
      c.lineTo(s / 4, -2);
      c.stroke();
      c.restore();
    };
    const barrel = (x, y, s) => {
      shadow(c, x + 4, y + 5, s, s * 0.5, 0.45);
      litFill(c, x, y, s, 8018490, 2890768);
      c.beginPath();
      c.arc(x, y, s, 0, Math.PI * 2);
      c.fill();
      outline(c, "#080a12", 2);
      c.strokeStyle = "rgba(0,0,0,0.5)";
      c.lineWidth = 2;
      c.beginPath();
      c.arc(x, y, s * 0.62, 0, Math.PI * 2);
      c.stroke();
      glow(c, x, y, s * 0.4, PINK, 0.35);
    };
    const crate = (x, y, s) => {
      shadow(c, x + 5, y + 6, s * 0.7, s * 0.36, 0.42);
      c.save();
      c.translate(x, y);
      c.rotate(R(-0.2, 0.2));
      c.fillStyle = "#2e3a5c";
      c.fillRect(-s / 2, -s / 2, s, s);
      c.strokeStyle = "#4a5c86";
      c.lineWidth = 2;
      c.strokeRect(-s / 2 + 3, -s / 2 + 3, s - 6, s - 6);
      c.beginPath();
      c.moveTo(-s / 2 + 3, -s / 2 + 3);
      c.lineTo(s / 2 - 3, s / 2 - 3);
      c.moveTo(s / 2 - 3, -s / 2 + 3);
      c.lineTo(-s / 2 + 3, s / 2 - 3);
      c.stroke();
      c.strokeStyle = "#080a12";
      c.lineWidth = 2;
      c.strokeRect(-s / 2, -s / 2, s, s);
      c.restore();
    };
    const cable = (x, y) => {
      c.strokeStyle = "rgba(0,0,0,0.5)";
      c.lineWidth = 5;
      c.lineCap = "round";
      const pts = [0, 1, 2, 3].map(() => [x + R(-60, 60), y + R(-60, 60)]);
      c.beginPath();
      c.moveTo(x, y);
      c.bezierCurveTo(pts[0][0], pts[0][1], pts[1][0], pts[1][1], pts[2][0], pts[2][1]);
      c.stroke();
      c.strokeStyle = rgba(pick([CYAN, PINK]), 0.85);
      c.lineWidth = 2;
      c.stroke();
    };
    const spot = () => {
      let x = R(40, w - 40), y = R(40, h - 40);
      for (let t = 0; t < 8 && Math.hypot(x - cx, y - cy) < 120; t++) {
        x = R(40, w - 40);
        y = R(40, h - 40);
      }
      return [x, y];
    };
    for (let i = 0; i < 22; i++) {
      const [x, y] = spot();
      plate(x, y, R(26, 40));
    }
    for (let i = 0; i < 10; i++) {
      const [x, y] = spot();
      barrel(x, y, R(10, 14));
    }
    for (let i = 0; i < 8; i++) {
      const [x, y] = spot();
      crate(x, y, R(28, 36));
    }
    for (let i = 0; i < 90; i++) {
      c.fillStyle = rgba(pick([CYAN, PINK, 16777215]), R(0.25, 0.7));
      c.fillRect(R(0, w), R(0, h), 2, 2);
    }
  });
}
function drawEnemy(c, kind, r) {
  const S = r * 2 + 16, cx = S / 2, cy = S / 2 - 3, col = ENEMY_COLORS[kind];
  const dark = kind === "chaser" ? 7214128 : kind === "shooter" ? 1200203 : kind === "dasher" ? 10111516 : 3938908;
  const light = kind === "chaser" ? 16751280 : kind === "shooter" ? 11075568 : kind === "dasher" ? 16767392 : 15116543;
  shadow(c, cx + 2, cy + r * 0.9, r * 1, r * 0.38, 0.4);
  c.beginPath();
  if (kind === "chaser") {
    for (let i = 0; i < 12; i++) {
      const a = i / 12 * Math.PI * 2, rr = i % 2 ? r * 0.72 : r * 1.12;
      c.lineTo(cx + Math.cos(a) * rr, cy + Math.sin(a) * rr);
    }
    c.closePath();
    litFill(c, cx, cy, r, light, dark);
    c.fill();
    outline(c, "#1a0410", 2.5);
  } else if (kind === "shooter") {
    c.roundRect(cx - r, cy - r, r * 2, r * 2, 5);
    litFill(c, cx, cy, r, light, dark);
    c.fill();
    outline(c, "#04161a", 2.5);
    c.fillStyle = "#0b2a28";
    c.beginPath();
    c.roundRect(cx + r * 0.2, cy - r * 0.22, r * 1.25, r * 0.44, 2);
    c.fill();
    outline(c, "#04161a", 1.5);
  } else if (kind === "dasher") {
    c.moveTo(cx + r * 1.2, cy);
    c.lineTo(cx - r * 0.9, cy - r * 0.95);
    c.lineTo(cx - r * 0.5, cy);
    c.lineTo(cx - r * 0.9, cy + r * 0.95);
    c.closePath();
    litFill(c, cx, cy, r, light, dark);
    c.fill();
    outline(c, "#2a1206", 2.5);
    c.fillStyle = "rgba(255,255,255,0.7)";
    c.beginPath();
    c.moveTo(cx + r * 0.9, cy);
    c.lineTo(cx, cy - r * 0.35);
    c.lineTo(cx, cy + r * 0.35);
    c.closePath();
    c.fill();
  } else {
    c.arc(cx, cy, r, 0, Math.PI * 2);
    litFill(c, cx, cy, r, light, dark);
    c.fill();
    outline(c, "#120818", 3);
    c.strokeStyle = "rgba(255,255,255,0.45)";
    c.lineWidth = 2;
    c.beginPath();
    c.arc(cx, cy, r - 6, 0, Math.PI * 2);
    c.stroke();
    for (let i = 0; i < 6; i++) {
      const a = i / 6 * Math.PI * 2;
      c.fillStyle = "#2a1238";
      c.beginPath();
      c.arc(cx + Math.cos(a) * r * 0.82, cy + Math.sin(a) * r * 0.82, 4, 0, Math.PI * 2);
      c.fill();
      outline(c, "#120818", 1.5);
    }
  }
  glow(c, cx, cy, r * 0.6, col, 0.6);
  c.fillStyle = kind === "dasher" ? "#fff3dd" : "#ffffff";
  c.beginPath();
  c.arc(cx + (kind === "dasher" ? r * 0.2 : 0), cy, r * (kind === "boss" ? 0.3 : 0.2), 0, Math.PI * 2);
  c.fill();
  c.fillStyle = rgba(col, 1);
  c.beginPath();
  c.arc(cx + (kind === "dasher" ? r * 0.2 : 0), cy, r * (kind === "boss" ? 0.16 : 0.1), 0, Math.PI * 2);
  c.fill();
}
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
    bakeArena(this);
    vignette(this, "vignette", W, H, 0.8);
    lightPool(this, "lightpool", CYAN);
    canvasTex(this, "hero", 48, 48, (c) => {
      glow(c, 9, 24, 12, PINK, 0.6);
      c.beginPath();
      c.moveTo(42, 24);
      c.lineTo(32, 13);
      c.lineTo(14, 11);
      c.lineTo(6, 24);
      c.lineTo(14, 37);
      c.lineTo(32, 35);
      c.closePath();
      litFill(c, 24, 24, 20, 13039359, 1862302);
      c.fill();
      outline(c, "#04101e", 2.5);
      c.fillStyle = "rgba(255,255,255,0.22)";
      c.beginPath();
      c.ellipse(20, 17, 8, 3, -0.3, 0, Math.PI * 2);
      c.fill();
      c.fillStyle = "#1d2538";
      c.beginPath();
      c.roundRect(28, 18, 16, 5, 2);
      c.fill();
      c.beginPath();
      c.roundRect(28, 25, 16, 5, 2);
      c.fill();
      outline(c, "#04101e", 1.5);
      c.fillStyle = "#0b1d33";
      c.beginPath();
      c.ellipse(21, 24, 7, 5, 0, 0, Math.PI * 2);
      c.fill();
      outline(c, "#04101e", 1.5);
      glow(c, 21, 23, 7, CYAN, 0.9);
      c.fillStyle = "#ffffff";
      c.beginPath();
      c.arc(22, 22.5, 2, 0, Math.PI * 2);
      c.fill();
    });
    canvasTex(this, "hero_shadow", 48, 24, (c) => shadow(c, 24, 12, 19, 7, 0.45));
    ["chaser", "shooter", "dasher", "boss"].forEach((k) => {
      const r = ER[k], S = r * 2 + 16;
      canvasTex(this, "e_" + k, S, S, (c) => drawEnemy(c, k, r));
      silhouette(this, "e_" + k, "f_" + k);
    });
    canvasTex(this, "shot", 24, 10, (c) => {
      glow(c, 12, 5, 12, CYAN, 0.7);
      const g = c.createLinearGradient(0, 0, 24, 0);
      g.addColorStop(0, "#2aa8e0");
      g.addColorStop(1, "#eafaff");
      c.fillStyle = g;
      c.beginPath();
      c.roundRect(1, 2, 22, 6, 3);
      c.fill();
      c.fillStyle = "#ffffff";
      c.beginPath();
      c.roundRect(11, 3.5, 9, 3, 1.5);
      c.fill();
    });
    canvasTex(this, "ebolt", 22, 22, (c) => {
      glow(c, 11, 11, 11, 16726634, 0.8);
      c.fillStyle = "#ff9aa8";
      c.beginPath();
      c.arc(11, 11, 5, 0, Math.PI * 2);
      c.fill();
      c.fillStyle = "#ffffff";
      c.beginPath();
      c.arc(10, 10, 2, 0, Math.PI * 2);
      c.fill();
    });
    canvasTex(this, "shieldfx", 64, 64, (c) => {
      glow(c, 32, 32, 30, CYAN, 0.22);
      c.strokeStyle = rgba(CYAN, 0.95);
      c.lineWidth = 3;
      c.beginPath();
      c.arc(32, 32, 26, 0, Math.PI * 2);
      c.stroke();
      c.strokeStyle = "rgba(255,255,255,0.6)";
      c.lineWidth = 1.5;
      c.beginPath();
      c.arc(32, 32, 22, -2.2, -0.9);
      c.stroke();
    });
    [["rapid", 16765286], ["spread", 16748451], ["shield", CYAN], ["health", 8315009]].forEach(([k, col]) => canvasTex(this, "d_" + k, 30, 30, (c) => {
      glow(c, 15, 15, 15, col, 0.55);
      c.fillStyle = rgba(col, 1);
      c.beginPath();
      c.roundRect(3, 3, 24, 24, 7);
      c.fill();
      outline(c, "#0a0f1c", 2);
      c.fillStyle = "rgba(255,255,255,0.35)";
      c.beginPath();
      c.roundRect(5, 5, 20, 7, 4);
      c.fill();
      c.fillStyle = "#ffffff";
      if (k === "rapid") {
        c.fillRect(8, 9, 14, 3);
        c.fillRect(8, 14, 14, 3);
        c.fillRect(8, 19, 14, 3);
      } else if (k === "spread") {
        c.beginPath();
        c.moveTo(15, 7);
        c.lineTo(7, 23);
        c.lineTo(23, 23);
        c.closePath();
        c.fill();
      } else if (k === "shield") {
        c.beginPath();
        c.moveTo(8, 9);
        c.lineTo(22, 9);
        c.lineTo(15, 23);
        c.closePath();
        c.fill();
      } else {
        c.fillRect(13, 7, 4, 16);
        c.fillRect(7, 13, 16, 4);
      }
    }));
    canvasTex(this, "halo", 64, 64, (c) => glow(c, 32, 32, 32, 16777215, 0.9));
    canvasTex(this, "spark", 16, 16, (c) => glow(c, 8, 8, 8, 16777215, 1));
    makeButtonTexture(this, "btn", 150, 38, 1844544, 16739286);
    makeButtonTexture(this, "btn_big", 260, 56, 1844544, 16739286);
    this.scene.start("MainMenu");
  }
};

// conductor/skill_seeds/phaser__twinstick__medium/units/integration_pass/integration_pass/scenes/MainMenuScene.ts
import Phaser3 from "phaser";
var MainMenuScene = class extends Phaser3.Scene {
  constructor() {
    super("MainMenu");
  }
  create() {
    const cfg = cfgOf(this);
    this.add.image(0, 0, "arena").setOrigin(0);
    this.add.image(0, 0, "vignette").setOrigin(0).setDepth(1);
    this.add.image(W / 2 + 4, 372, "hero_shadow").setDepth(4);
    const hero = this.add.image(W / 2, 360, "hero");
    for (let i = 0; i < 22; i++) {
      const k = ["chaser", "shooter", "dasher"][i % 3], a = i / 22 * Math.PI * 2, e = this.add.image(W / 2 + Math.cos(a) * 340, 360 + Math.sin(a) * 200, "e_" + k).setAlpha(0.9).setDepth(3);
      this.tweens.add({ targets: e, x: W / 2 + Math.cos(a) * 90, y: 360 + Math.sin(a) * 60, duration: 2400 + i * 70, repeat: -1, ease: "Sine.easeIn", repeatDelay: 300 });
    }
    hero.setDepth(5);
    label(this, W / 2, 110, cfg.title, 64, cfg.accent).setStroke("#000", 8);
    label(this, W / 2, 168, `Clear ${cfg.waves} waves. Aim with the mouse, hold to fire, dash to dodge.`, 17, "#cfd8f0");
    button(this, W / 2, 470, "DEPLOY", () => {
      sfx(this, "confirmation_001");
      this.scene.start("Game");
    }, "btn_big");
    label(this, W / 2, 515, "WASD / arrows move \xB7 mouse aims \xB7 hold click or J to fire \xB7 SPACE / SHIFT dashes", 13, "#9fb0d8");
    const b = best.get("twinstick");
    if (b) label(this, W / 2, 24, "BEST " + b, 16, cfg.accent);
    this.input.keyboard?.once("keydown-ENTER", () => this.scene.start("Game"));
    this.input.keyboard?.once("keydown-SPACE", () => this.scene.start("Game"));
  }
};

// conductor/skill_seeds/phaser__twinstick__medium/units/integration_pass/integration_pass/scenes/GameScene.ts
import Phaser5 from "phaser";

// conductor/skill_seeds/phaser__twinstick__medium/units/integration_pass/integration_pass/addons/host.ts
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

// conductor/skill_seeds/phaser__twinstick__medium/units/integration_pass/integration_pass/addons/accessibility/index.ts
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

// conductor/skill_seeds/phaser__twinstick__medium/units/integration_pass/integration_pass/addons/achievements/index.ts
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

// conductor/skill_seeds/phaser__twinstick__medium/units/integration_pass/integration_pass/addons/daily_challenge/index.ts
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

// conductor/skill_seeds/phaser__twinstick__medium/units/integration_pass/integration_pass/addons/leaderboard/index.ts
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

// conductor/skill_seeds/phaser__twinstick__medium/units/integration_pass/integration_pass/addons/index.ts
var ADDONS = [
  [addon, {}],
  [addon2, { "milestones": [500, 2e3, 5e3] }],
  [addon3, { "bannerMs": 3e3 }],
  [addon4, { "keep": 10, "show": 5 }]
];

// conductor/skill_seeds/phaser__twinstick__medium/units/integration_pass/integration_pass/addons_glue.ts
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

// conductor/skill_seeds/phaser__twinstick__medium/units/twinstick_system/Twinstick.ts
var W2 = 960;
var H3 = 540;
var PR = 12;
var BASE = {
  chaser: { hp: 20, speed: 92, dmg: 10, r: 12 },
  shooter: { hp: 26, speed: 52, dmg: 8, r: 13 },
  dasher: { hp: 16, speed: 70, dmg: 14, r: 11 },
  boss: { hp: 650, speed: 48, dmg: 18, r: 34 }
};
var Twinstick = class {
  constructor(o = {}) {
    __publicField(this, "t", 0);
    __publicField(this, "px", W2 / 2);
    __publicField(this, "py", H3 / 2);
    __publicField(this, "ix", 0);
    __publicField(this, "iy", 0);
    __publicField(this, "aim", 0);
    __publicField(this, "firing", false);
    __publicField(this, "hp");
    __publicField(this, "maxHp");
    __publicField(this, "invuln", 0);
    __publicField(this, "dashT", 0);
    __publicField(this, "dashCd", 0);
    __publicField(this, "dx", 0);
    __publicField(this, "dy", 0);
    __publicField(this, "rapid", 0);
    __publicField(this, "spread", 0);
    __publicField(this, "shield", 0);
    __publicField(this, "wave", 0);
    __publicField(this, "kills", 0);
    __publicField(this, "breakT", 1.5);
    __publicField(this, "over", false);
    __publicField(this, "won", false);
    __publicField(this, "events", []);
    __publicField(this, "enemies", []);
    __publicField(this, "bolts", []);
    __publicField(this, "drops", []);
    __publicField(this, "queue", []);
    __publicField(this, "mult");
    __publicField(this, "waves");
    __publicField(this, "r");
    __publicField(this, "cool", 0);
    __publicField(this, "spawnT", 0);
    __publicField(this, "nextId", 1);
    this.r = (o.seed ?? 1) >>> 0 || 1;
    this.mult = o.speed ?? 1;
    this.waves = Math.max(1, o.waves ?? 6);
    this.hp = this.maxHp = o.hp ?? 100;
  }
  rnd() {
    this.r = Math.imul(this.r, 1664525) + 1013904223 >>> 0;
    return this.r / 4294967296;
  }
  get dashing() {
    return this.dashT > 0;
  }
  get alive() {
    return this.enemies.length + this.queue.length;
  }
  move(x, y) {
    const l = Math.hypot(x, y);
    this.ix = l > 1 ? x / l : x;
    this.iy = l > 1 ? y / l : y;
  }
  aimAt(x, y) {
    this.aim = Math.atan2(y - this.py, x - this.px);
  }
  fire(b) {
    this.firing = b;
  }
  dash() {
    if (this.dashCd > 0 || this.dashT > 0 || this.over || this.won) return false;
    const l = Math.hypot(this.ix, this.iy);
    this.dx = l ? this.ix / l : Math.cos(this.aim);
    this.dy = l ? this.iy / l : Math.sin(this.aim);
    this.dashT = 0.2;
    this.dashCd = 1.1;
    this.invuln = Math.max(this.invuln, 0.28);
    this.events.push(["dash"]);
    return true;
  }
  step(dt) {
    if (this.over || this.won) return;
    const n = Math.max(1, Math.ceil(dt / (1 / 90))), h = dt / n;
    for (let i = 0; i < n && !this.over && !this.won; i++) this.sub(h);
  }
  sub(dt) {
    this.t += dt;
    this.invuln = Math.max(0, this.invuln - dt);
    this.dashCd = Math.max(0, this.dashCd - dt);
    this.rapid = Math.max(0, this.rapid - dt);
    this.spread = Math.max(0, this.spread - dt);
    this.shield = Math.max(0, this.shield - dt);
    const sp = this.dashT > 0 ? 640 : 230, vx = this.dashT > 0 ? this.dx : this.ix, vy = this.dashT > 0 ? this.dy : this.iy;
    this.dashT = Math.max(0, this.dashT - dt);
    this.px = Math.max(PR, Math.min(W2 - PR, this.px + vx * sp * dt));
    this.py = Math.max(PR, Math.min(H3 - PR, this.py + vy * sp * dt));
    this.waveLogic(dt);
    this.enemyAI(dt);
    this.shooting(dt);
    this.boltsStep(dt);
    this.dropsStep(dt);
    this.contact();
    if (this.hp <= 0) {
      this.over = true;
      this.events.push(["over"]);
    }
  }
  waveLogic(dt) {
    if (this.queue.length) {
      this.spawnT -= dt;
      if (this.spawnT <= 0) {
        this.spawnT = 0.45 / this.mult;
        this.spawnOne(this.queue.shift());
      }
      return;
    }
    if (this.enemies.length) return;
    if (this.wave >= this.waves) {
      this.won = true;
      this.events.push(["win"]);
      return;
    }
    this.breakT -= dt;
    if (this.breakT > 0) return;
    this.wave++;
    this.breakT = 2.2;
    this.events.push(["wave", this.wave]);
    const w = this.wave, q = [];
    if (w === this.waves && w >= 3) q.push("boss");
    for (let i = 0; i < 5 + w * 2; i++) q.push("chaser");
    for (let i = 0; i < Math.floor(w * 0.9); i++) q.push("shooter");
    for (let i = 0; i < Math.max(0, w - 2); i++) q.push("dasher");
    for (let i = q.length - 1; i > 0; i--) {
      const j = Math.floor(this.rnd() * (i + 1));
      [q[i], q[j]] = [q[j], q[i]];
    }
    this.queue = q;
    this.spawnT = 0.3;
  }
  spawnOne(kind) {
    const b = BASE[kind], side = Math.floor(this.rnd() * 4), u = this.rnd();
    const x = side === 0 ? -20 : side === 1 ? W2 + 20 : u * W2, y = side === 2 ? -20 : side === 3 ? H3 + 20 : u * H3;
    const hp = b.hp * (1 + this.wave * 0.06) * this.mult;
    this.enemies.push({ id: this.nextId++, kind, x, y, vx: 0, vy: 0, hp, maxHp: hp, speed: b.speed * (0.9 + this.rnd() * 0.2) * (0.85 + this.mult * 0.15), dmg: b.dmg * this.mult, r: b.r, cool: 1 + this.rnd(), state: 0, flash: 0 });
  }
  enemyAI(dt) {
    for (const e of this.enemies) {
      e.flash = Math.max(0, e.flash - dt);
      e.cool -= dt;
      const dx = this.px - e.x, dy = this.py - e.y, d = Math.hypot(dx, dy) || 1, ux = dx / d, uy = dy / d;
      if (e.kind === "chaser") {
        e.x += ux * e.speed * dt;
        e.y += uy * e.speed * dt;
      } else if (e.kind === "shooter") {
        const want = d > 300 ? 1 : d < 200 ? -1 : 0;
        e.x += ux * e.speed * want * dt;
        e.y += uy * e.speed * want * dt;
        e.x += -uy * 24 * dt;
        e.y += ux * 24 * dt;
        if (e.cool <= 0 && d < 560) {
          e.cool = (1.7 + this.rnd() * 0.5) / this.mult;
          this.bolts.push({ x: e.x, y: e.y, vx: ux * 230, vy: uy * 230, dmg: e.dmg, life: 4, enemy: true, r: 5 });
          this.events.push(["eshoot"]);
        }
      } else if (e.kind === "dasher") {
        if (e.state === 0) {
          e.x += ux * e.speed * dt;
          e.y += uy * e.speed * dt;
          if (e.cool <= 0 && d < 330) {
            e.state = 1;
            e.cool = 0.65;
            e.vx = ux;
            e.vy = uy;
          }
        } else if (e.state === 1) {
          if (e.cool <= 0) {
            e.state = 2;
            e.cool = 0.5;
          }
        } else {
          e.x += e.vx * 420 * dt;
          e.y += e.vy * 420 * dt;
          if (e.cool <= 0) {
            e.state = 0;
            e.cool = 1.6 + this.rnd();
          }
        }
      } else {
        e.x += ux * e.speed * dt;
        e.y += uy * e.speed * dt;
        if (e.cool <= 0) {
          e.cool = 2.2 / this.mult;
          e.state++;
          const n = 14, off = this.rnd() * 6.28;
          for (let i = 0; i < n; i++) {
            const a = off + i / n * 6.283;
            this.bolts.push({ x: e.x, y: e.y, vx: Math.cos(a) * 200, vy: Math.sin(a) * 200, dmg: 9 * this.mult, life: 5, enemy: true, r: 5 });
          }
          if (e.state % 2 === 0) {
            this.queue.push("chaser", "chaser", "chaser");
          }
          this.events.push(["burst"]);
        }
      }
      e.x = Math.max(-60, Math.min(W2 + 60, e.x));
      e.y = Math.max(-60, Math.min(H3 + 60, e.y));
    }
    const es = this.enemies;
    for (let i = 0; i < es.length; i++) for (let j = i + 1; j < es.length; j++) {
      const a = es[i], b = es[j], dx = b.x - a.x, dy = b.y - a.y, m = a.r + b.r - 3;
      if (Math.abs(dx) > m || Math.abs(dy) > m) continue;
      const d = Math.hypot(dx, dy);
      if (d >= m || d === 0) continue;
      const push = (m - d) * 5 * dt / d;
      if (a.kind !== "boss") {
        a.x -= dx * push;
        a.y -= dy * push;
      }
      if (b.kind !== "boss") {
        b.x += dx * push;
        b.y += dy * push;
      }
    }
  }
  shooting(dt) {
    this.cool -= dt;
    if (!this.firing || this.cool > 0) return;
    this.cool = this.rapid > 0 ? 0.075 : 0.15;
    const n = this.spread > 0 ? 3 : 1;
    for (let i = 0; i < n; i++) {
      const a = this.aim + (i - (n - 1) / 2) * 0.2 + (this.rnd() - 0.5) * 0.04;
      this.bolts.push({ x: this.px, y: this.py, vx: Math.cos(a) * 720, vy: Math.sin(a) * 720, dmg: 9, life: 0.85, enemy: false, r: 4 });
    }
    this.events.push(["shoot"]);
  }
  boltsStep(dt) {
    for (const b of this.bolts) {
      const x0 = b.x, y0 = b.y;
      b.x += b.vx * dt;
      b.y += b.vy * dt;
      b.life -= dt;
      if (b.enemy) {
        if (this.invuln <= 0 && (b.x - this.px) ** 2 + (b.y - this.py) ** 2 < (PR + b.r - 2) ** 2) {
          b.life = 0;
          this.hurt(b.dmg);
        }
        continue;
      }
      for (const e of this.enemies) {
        if (e.hp <= 0) continue;
        const sx = b.x - x0, sy = b.y - y0, l2 = sx * sx + sy * sy || 1, t = Math.max(0, Math.min(1, ((e.x - x0) * sx + (e.y - y0) * sy) / l2)), cx = x0 + sx * t - e.x, cy = y0 + sy * t - e.y;
        if (cx * cx + cy * cy > (e.r + b.r) ** 2) continue;
        b.life = 0;
        e.hp -= b.dmg;
        e.flash = 0.08;
        this.events.push(["hit", e]);
        if (e.hp <= 0) this.kill(e);
        break;
      }
    }
    this.bolts = this.bolts.filter((b) => b.life > 0 && b.x > -30 && b.x < W2 + 30 && b.y > -30 && b.y < H3 + 30);
    this.enemies = this.enemies.filter((e) => e.hp > 0);
  }
  kill(e) {
    this.kills++;
    this.events.push(["kill", e]);
    const roll = this.rnd();
    if (e.kind === "boss" || roll < 0.2) this.drops.push({ x: e.x, y: e.y, kind: ["rapid", "spread", "shield", "health"][Math.floor(this.rnd() * 4)], life: 10 });
  }
  dropsStep(dt) {
    for (const d of this.drops) {
      d.life -= dt;
      if ((d.x - this.px) ** 2 + (d.y - this.py) ** 2 > (PR + 14) ** 2) continue;
      d.life = 0;
      this.events.push(["pickup", d.kind]);
      if (d.kind === "rapid") this.rapid = 9;
      else if (d.kind === "spread") this.spread = 9;
      else if (d.kind === "shield") this.shield = 10;
      else this.hp = Math.min(this.maxHp, this.hp + 25);
    }
    this.drops = this.drops.filter((d) => d.life > 0);
  }
  hurt(dmg) {
    if (this.shield > 0) {
      this.shield = 0;
      this.invuln = 0.6;
      this.events.push(["block"]);
      return;
    }
    this.hp -= dmg;
    this.invuln = 0.55;
    this.events.push(["hurt", dmg]);
  }
  contact() {
    if (this.invuln > 0) return;
    for (const e of this.enemies) {
      const hot = e.kind !== "dasher" || e.state === 2 || (e.x - this.px) ** 2 + (e.y - this.py) ** 2 < (e.r + PR) ** 2;
      if (hot && (e.x - this.px) ** 2 + (e.y - this.py) ** 2 < (e.r + PR - 3) ** 2) {
        this.hurt(e.dmg);
        break;
      }
    }
  }
};

// conductor/skill_seeds/phaser__twinstick__medium/units/integration_pass/integration_pass/scenes/GameScene.ts
var SPEED = { easy: 0.8, normal: 1, hard: 1.25 };
var BURST = { chaser: 16747174, shooter: 9367776, dasher: 16760944, boss: 15116543 };
var DROP = { rapid: 16765286, spread: 16748451, shield: 7070719, health: 8315009 };
var GameScene = class extends Phaser5.Scene {
  constructor() {
    super("Game");
    __publicField(this, "g");
    __publicField(this, "hero");
    __publicField(this, "heroShadow");
    __publicField(this, "light");
    __publicField(this, "fx");
    __publicField(this, "eImg", /* @__PURE__ */ new Map());
    __publicField(this, "bImg", []);
    __publicField(this, "dImg", []);
    __publicField(this, "dGlow", []);
    __publicField(this, "hud");
    __publicField(this, "bars");
    __publicField(this, "bursts");
    __publicField(this, "keys");
    __publicField(this, "ended", false);
    __publicField(this, "ad");
    __publicField(this, "shotSfx", 0);
    __publicField(this, "hurtUntil", 0);
  }
  create() {
    const cfg = cfgOf(this), d = ["easy", "normal", "hard"].includes(cfg.difficulty) ? cfg.difficulty : "normal";
    this.g = new Twinstick({ speed: SPEED[d], waves: Math.max(1, cfg.waves), hp: Math.max(20, cfg.hp), seed: runSeed() });
    this.eImg.clear();
    this.bImg = [];
    this.dImg = [];
    this.dGlow = [];
    this.ended = false;
    this.ad = startAddons(this, cfg.title, () => Math.round(this.g.kills * 15 + this.g.wave * 100));
    this.add.image(0, 0, "arena").setOrigin(0).setDepth(0);
    this.heroShadow = this.add.image(this.g.px, this.g.py + 13, "hero_shadow").setDepth(2);
    this.light = this.add.image(this.g.px, this.g.py, "lightpool").setDepth(20).setBlendMode(Phaser5.BlendModes.ADD).setAlpha(0.28);
    this.hero = this.add.image(this.g.px, this.g.py, "hero").setDepth(10);
    this.fx = this.add.image(0, 0, "shieldfx").setDepth(11).setVisible(false);
    this.bursts = this.add.particles(0, 0, "spark", { speed: { min: 50, max: 190 }, lifespan: { min: 280, max: 460 }, scale: { start: 0.75, end: 0 }, alpha: { start: 0.9, end: 0 }, blendMode: "ADD", emitting: false }).setDepth(8);
    this.add.image(0, 0, "vignette").setOrigin(0).setDepth(25);
    this.bars = this.add.graphics().setDepth(30);
    this.hud = this.add.text(16, 14, "", { ...FONT, fontSize: "15px", color: cfg.accent, stroke: "#000", strokeThickness: 3 }).setDepth(31);
    this.keys = this.input.keyboard.addKeys({ left: "LEFT", right: "RIGHT", up: "UP", down: "DOWN", a: "A", d: "D", w: "W", s: "S", j: "J", space: "SPACE", shift: "SHIFT" });
    this.input.keyboard?.on("keydown-SPACE", () => this.g.dash());
    this.input.keyboard?.on("keydown-SHIFT", () => this.g.dash());
    this.input.mouse?.disableContextMenu();
    this.input.on("pointerdown", (p) => {
      if (p.rightButtonDown()) this.g.dash();
    });
    this.cameras.main.fadeIn(250);
    window.__twinstick = this.g;
  }
  update(_t, delta) {
    if (this.ended) return;
    this.ad.update(_t, delta);
    const g = this.g, k = this.keys, dt = Math.min(delta, 50) / 1e3, p = this.input.activePointer;
    g.move((k.right.isDown || k.d.isDown ? 1 : 0) - (k.left.isDown || k.a.isDown ? 1 : 0), (k.down.isDown || k.s.isDown ? 1 : 0) - (k.up.isDown || k.w.isDown ? 1 : 0));
    g.aimAt(p.x, p.y);
    g.fire(p.leftButtonDown() || k.j.isDown);
    g.step(dt);
    for (const e of g.events.splice(0)) this.handle(e);
    this.render();
    if (g.over || g.won) {
      this.ended = true;
      const score = Math.round(g.kills * 15 + g.wave * 100 + (g.won ? 1500 + g.hp * 5 : 0));
      this.ad.end(g.won, score);
      this.time.delayedCall(g.won ? 900 : 1e3, () => this.scene.start("GameOver", { won: g.won, score, seconds: g.t, kills: g.kills, wave: g.wave }));
    }
  }
  handle(e) {
    const [kind, arg] = e, cfg = cfgOf(this);
    if (kind === "shoot") {
      if (this.time.now - this.shotSfx > 90) {
        sfx(this, "impactGeneric_light_000", 0.12, 1.6);
        this.shotSfx = this.time.now;
      }
    } else if (kind === "kill") {
      const en = arg, boss = en.kind === "boss", col = BURST[en.kind];
      this.bursts.setParticleTint(col);
      this.bursts.emitParticleAt(en.x, en.y, boss ? 40 : 9);
      this.bursts.setParticleTint(16777215);
      this.bursts.emitParticleAt(en.x, en.y, boss ? 8 : 2);
      const ring = this.add.circle(en.x, en.y, 6, col, 0.55).setDepth(8).setBlendMode(Phaser5.BlendModes.ADD);
      this.tweens.add({ targets: ring, scale: boss ? 7 : 2.8, alpha: 0, duration: boss ? 500 : 260, ease: "Cubic.easeOut", onComplete: () => ring.destroy() });
      sfx(this, "impactPlate_light_000", boss ? 0.7 : 0.25, boss ? 0.6 : 1.1);
      if (boss) this.cameras.main.shake(400, 0.02);
    } else if (kind === "hurt") {
      sfx(this, "lowDown", 0.5);
      this.cameras.main.shake(130, 9e-3);
      this.cameras.main.flash(90, 255, 60, 90, false);
      this.hurtUntil = this.time.now + 120;
    } else if (kind === "block") {
      sfx(this, "impactPlate_light_000", 0.6);
      floatText(this, this.g.px, this.g.py - 30, "BLOCKED", "#6be3ff", 18);
    } else if (kind === "dash") {
      sfx(this, "phaserUp1", 0.35, 1.5);
      this.bursts.setParticleTint(7070719);
      this.bursts.emitParticleAt(this.g.px, this.g.py, 14);
    } else if (kind === "pickup") {
      sfx(this, "powerUp3", 0.5);
      floatText(this, this.g.px, this.g.py - 30, String(arg).toUpperCase(), "#ffd166", 18);
    } else if (kind === "wave") {
      sfx(this, "confirmation_001", 0.5);
      label(this, W / 2, H / 2 - 60, arg === this.g.waves && this.g.waves >= 3 ? "FINAL WAVE" : "WAVE " + arg, 44, cfg.accent).setDepth(35).setAlpha(1);
      this.tweens.add({ targets: this.children.list[this.children.list.length - 1], alpha: 0, y: H / 2 - 100, duration: 1500, onComplete: (_t, o) => o[0]?.destroy() });
    } else if (kind === "burst") {
      sfx(this, "impactSoft_heavy_000", 0.5, 0.7);
    } else if (kind === "win") sfx(this, "jingles_HIT03", 0.6);
  }
  render() {
    const g = this.g, t = this.time.now / 1e3;
    this.hero.setPosition(g.px, g.py).setRotation(g.aim).setAlpha(g.invuln > 0 && !g.dashing ? Math.floor(g.t * 18) % 2 ? 0.4 : 1 : 1).setTint(this.time.now < this.hurtUntil ? 16740464 : g.dashing ? 7070719 : g.rapid > 0 ? 16765286 : 16777215);
    this.heroShadow.setPosition(g.px + 2, g.py + 13);
    this.light.setPosition(g.px, g.py).setAlpha(0.26 + 0.03 * Math.sin(t * 6));
    this.fx.setVisible(g.shield > 0).setPosition(g.px, g.py).setAlpha(g.shield < 2 ? Math.floor(g.t * 10) % 2 ? 0.3 : 1 : 1);
    for (const e of g.enemies) {
      let im = this.eImg.get(e);
      if (!im) {
        im = this.add.image(e.x, e.y, "e_" + e.kind).setDepth(e.kind === "boss" ? 6 : 5).setScale(0.3);
        this.tweens.add({ targets: im, scale: 1, duration: 170, ease: "Back.easeOut" });
        this.eImg.set(e, im);
      }
      im.setPosition(e.x, e.y).setTexture(e.flash > 0 ? "f_" + e.kind : "e_" + e.kind);
      im.setTint(e.kind === "dasher" && e.state === 1 ? 16728128 : 16777215);
      if (e.kind === "dasher" && e.state >= 1) im.setRotation(Math.atan2(e.vy, e.vx));
    }
    if (this.eImg.size > g.enemies.length) {
      const live = new Set(g.enemies);
      for (const [e, im] of this.eImg) if (!live.has(e)) {
        im.destroy();
        this.eImg.delete(e);
      }
    }
    while (this.bImg.length < g.bolts.length) this.bImg.push(this.add.image(0, 0, "shot").setDepth(7));
    while (this.bImg.length > g.bolts.length) this.bImg.pop().destroy();
    g.bolts.forEach((b, i) => this.bImg[i].setTexture(b.enemy ? "ebolt" : "shot").setPosition(b.x, b.y).setRotation(b.enemy ? 0 : Math.atan2(b.vy, b.vx)));
    while (this.dImg.length < g.drops.length) {
      this.dGlow.push(this.add.image(0, 0, "halo").setDepth(3).setBlendMode(Phaser5.BlendModes.ADD));
      this.dImg.push(this.add.image(0, 0, "d_rapid").setDepth(4));
    }
    while (this.dImg.length > g.drops.length) {
      this.dGlow.pop().destroy();
      this.dImg.pop().destroy();
    }
    g.drops.forEach((d, i) => {
      const y = d.y + Math.sin(g.t * 5 + i) * 3, blink = d.life < 2 ? Math.floor(g.t * 8) % 2 ? 0.3 : 1 : 1;
      this.dImg[i].setTexture("d_" + d.kind).setPosition(d.x, y).setAlpha(blink);
      this.dGlow[i].setPosition(d.x, y).setTint(DROP[d.kind] ?? 16777215).setAlpha(blink * (0.5 + 0.2 * Math.sin(t * 6 + i)));
    });
    const bs = this.bars;
    bs.clear();
    bs.fillStyle(724764, 0.55).fillRoundedRect(8, 8, 300, 30, 6);
    bs.fillStyle(0, 0.6).fillRect(16, H - 22, 240, 12).fillRect(16, H - 38, 110, 6);
    bs.fillStyle(g.hp < g.maxHp * 0.3 ? 16734810 : 8315009, 1).fillRect(17, H - 21, 238 * Math.max(0, g.hp) / g.maxHp, 10);
    bs.fillStyle(g.dashCd > 0 ? 5601177 : 7070719, 1).fillRect(17, H - 37, 108 * (g.dashCd > 0 ? 1 - g.dashCd / 1.1 : 1), 4);
    const wv = Math.max(1, g.wave);
    this.hud.setText(`WAVE ${wv}/${g.waves}    LEFT ${g.alive}    KILLS ${g.kills}`);
  }
};

// conductor/skill_seeds/phaser__twinstick__medium/units/integration_pass/integration_pass/scenes/GameOverScene.ts
import Phaser6 from "phaser";
var GameOverScene = class extends Phaser6.Scene {
  constructor() {
    super("GameOver");
  }
  create(data) {
    const cfg = cfgOf(this);
    this.add.rectangle(0, 0, W, H, 1054510).setOrigin(0);
    sfx(this, data.won ? "jingles_HIT03" : "jingles_HIT00");
    label(this, W / 2, 120, data.won ? "SIEGE BROKEN" : "OVERRUN", 54, data.won ? cfg.accent : "#ff7b7b").setStroke("#000", 8);
    const m = Math.floor(data.seconds / 60), s = Math.floor(data.seconds % 60);
    label(this, W / 2, 190, `${m}:${String(s).padStart(2, "0")}   \xB7   wave ${data.wave}   \xB7   ${data.kills} kills`, 20, "#cfd8f0");
    label(this, W / 2, 255, "SCORE " + data.score, 34);
    const prev = best.get("twinstick");
    if (data.score > prev) {
      best.set("twinstick", data.score);
      label(this, W / 2, 308, "NEW BEST!", 20, cfg.accent);
    } else label(this, W / 2, 308, "BEST " + prev, 16, "#9fb0d8");
    button(this, W / 2 - 150, 410, "AGAIN", () => this.scene.start("Game"), "btn_big");
    button(this, W / 2 + 150, 410, "MENU", () => this.scene.start("MainMenu"), "btn_big");
    this.input.keyboard?.once("keydown-ENTER", () => this.scene.start("Game"));
  }
};

// conductor/skill_seeds/phaser__twinstick__medium/units/integration_pass/integration_pass/main.ts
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
