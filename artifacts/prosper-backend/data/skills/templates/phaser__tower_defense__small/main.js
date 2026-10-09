var __defProp = Object.defineProperty;
var __defNormalProp = (obj, key, value) => key in obj ? __defProp(obj, key, { enumerable: true, configurable: true, writable: true, value }) : obj[key] = value;
var __publicField = (obj, key, value) => __defNormalProp(obj, typeof key !== "symbol" ? key + "" : key, value);

// conductor/skill_seeds/phaser__tower_defense__small/units/integration_pass/integration_pass/main.ts
import Phaser8 from "phaser";

// conductor/skill_seeds/phaser__tower_defense__small/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
import Phaser4 from "phaser";

// ---- Art: every texture and decoration is drawn here with Phaser Graphics at load time, so nothing is downloaded ----
function mulberry(seed) {
  let a = seed >>> 0;
  return function () {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
function keyHash(key) {
  let h = 7;
  for (let i = 0; i < key.length; i++) h = (h * 31 + key.charCodeAt(i)) >>> 0;
  return h;
}
function bake(scene, key, w, h, draw) {
  if (scene.textures.exists(key)) return;
  const g = scene.make.graphics({ x: 0, y: 0, add: false });
  draw(g, mulberry(keyHash(key)));
  g.generateTexture(key, w, h);
  g.destroy();
}
// Draws a filled circle on an s x s tile, repeated across the edges so grass tiles seamlessly.
function wrapCircle(g, x, y, r, s) {
  for (const dx of [-s, 0, s]) for (const dy of [-s, 0, s]) {
    const cx = x + dx, cy = y + dy;
    if (cx + r < 0 || cx - r > s || cy + r < 0 || cy - r > s) continue;
    g.fillCircle(cx, cy, r);
  }
}
function hexPts(cx, cy, r) {
  const pts = [];
  for (let i = 0; i < 6; i++) pts.push({ x: cx + Math.cos(i * Math.PI / 3) * r, y: cy + Math.sin(i * Math.PI / 3) * r });
  return pts;
}
function drawGrass(g, R) {
  const S = 64;
  g.fillStyle(0x5c9c42, 1);
  g.fillRect(0, 0, S, S);
  const tones = [0x6aab4d, 0x4f8c37, 0x76b65a, 0x468232];
  for (let i = 0; i < 26; i++) {
    g.fillStyle(tones[i % 4], 0.42);
    wrapCircle(g, R() * S, R() * S, 3 + R() * 7, S);
  }
  for (let i = 0; i < 110; i++) {
    g.fillStyle(R() < 0.5 ? 0x9bd873 : 0x3c7530, 0.7);
    g.fillRect(Math.floor(R() * S), Math.floor(R() * S), 1, 1);
  }
  for (let i = 0; i < 22; i++) {
    const x = R() * 60 + 2, y = R() * 58 + 4;
    g.lineStyle(1, 0x3a7329, 0.85);
    g.lineBetween(x, y, x - 1.5, y - 4);
    g.lineBetween(x, y, x + 1.5, y - 3.5);
  }
}
function drawDirt(g, R) {
  const S = 64;
  g.fillStyle(0xa7794a, 1);
  g.fillRect(0, 0, S, S);
  for (let i = 0; i < 40; i++) {
    g.fillStyle(R() < 0.5 ? 0xb98b5a : 0x8e6239, 0.5);
    g.fillCircle(R() * S, R() * S, 1.5 + R() * 3);
  }
  for (let i = 0; i < 6; i++) {
    const x = 8 + R() * 48, y = 8 + R() * 48, r = 2.6 + R() * 2.2;
    g.fillStyle(0x3a2a1c, 0.35);
    g.fillEllipse(x + 1, y + 2, r * 2.4, r * 1.6);
    g.fillStyle(R() < 0.5 ? 0x9b9385 : 0x857d70, 1);
    g.fillEllipse(x, y, r * 2.4, r * 1.6);
    g.fillStyle(0xc6bfb3, 0.8);
    g.fillEllipse(x - 0.6, y - 0.8, r, r * 0.6);
  }
  for (let i = 0; i < 14; i++) {
    g.fillStyle(0x6c4727, 0.55);
    g.fillRect(R() * S, R() * S, 3, 1);
  }
}
function drawPad(g) {
  g.fillStyle(0x000000, 0.3);
  g.fillRoundedRect(5, 8, 56, 54, 10);
  g.fillStyle(0x4f555d, 1);
  g.fillRoundedRect(3, 3, 58, 58, 11);
  g.fillStyle(0x858c95, 1);
  g.fillRoundedRect(5, 5, 54, 54, 9);
  g.fillStyle(0xaab1b9, 1);
  g.fillRoundedRect(7, 6, 50, 10, 5);
  g.fillStyle(0x666d76, 0.8);
  g.fillRoundedRect(7, 48, 50, 7, 3);
  g.lineStyle(1, 0x596069, 0.9);
  g.lineBetween(18, 22, 24, 30);
  g.lineBetween(24, 30, 21, 39);
  g.lineBetween(40, 40, 48, 45);
  g.lineStyle(2, 0x737b85, 1);
  g.strokeRoundedRect(8, 8, 48, 48, 7);
  for (const [x, y] of [[13, 13], [51, 13], [13, 51], [51, 51]]) {
    g.fillStyle(0x4b5159, 1);
    g.fillCircle(x, y, 2.6);
    g.fillStyle(0xc9d0d8, 0.85);
    g.fillCircle(x - 0.7, y - 0.7, 1);
  }
}
function drawRoundTree(g, dark) {
  g.fillStyle(0x000000, 0.25);
  g.fillEllipse(36, 62, 40, 14);
  g.fillStyle(0x6b4a2e, 1);
  g.fillRect(33, 42, 6, 20);
  const c = dark ? [0x1f4d1c, 0x2b6626, 0x3f8a36, 0x6fb55a] : [0x26591f, 0x367a2b, 0x4c9a3c, 0x7cc161];
  g.fillStyle(c[0], 1);
  g.fillCircle(36, 34, 22);
  g.fillCircle(22, 42, 13);
  g.fillCircle(50, 42, 13);
  g.fillStyle(c[1], 1);
  g.fillCircle(36, 30, 19);
  g.fillCircle(24, 38, 12);
  g.fillCircle(48, 38, 12);
  g.fillStyle(c[2], 1);
  g.fillCircle(32, 26, 11);
  g.fillCircle(44, 27, 9);
  g.fillStyle(c[3], 0.9);
  g.fillCircle(28, 21, 4);
  g.fillCircle(42, 19, 3);
}
function drawPine(g) {
  g.fillStyle(0x000000, 0.25);
  g.fillEllipse(36, 62, 30, 12);
  g.fillStyle(0x6b4a2e, 1);
  g.fillRect(33, 48, 6, 14);
  const tiers = [[4, 36, 22, 0x1f4d1c], [16, 50, 26, 0x2b6626], [28, 58, 30, 0x367a2b]];
  for (const [top, bottom, hw, col] of tiers) {
    g.fillStyle(col, 1);
    g.fillTriangle(36, top, 36 - hw, bottom, 36 + hw, bottom);
    g.fillStyle(0x7cc161, 0.8);
    g.fillTriangle(36, top + 2, 36 - hw * 0.45, bottom - 4, 36 - hw * 0.1, bottom - 4);
  }
}
function drawRock(g, pts) {
  g.fillStyle(0x000000, 0.25);
  g.fillEllipse(24, 37, 38, 8);
  g.fillStyle(0x596270, 1);
  g.fillPoints(pts, true);
  const inner = pts.map((p) => ({ x: 24 + (p.x - 24) * 0.62 - 2, y: 20 + (p.y - 20) * 0.56 - 3 }));
  g.fillStyle(0x8f99a5, 1);
  g.fillPoints(inner, true);
  g.fillStyle(0xc5ccd4, 0.6);
  g.fillCircle(inner[1].x + 2, inner[1].y + 2, 2);
}
function drawBush(g, R) {
  g.fillStyle(0x000000, 0.22);
  g.fillEllipse(20, 32, 34, 9);
  g.fillStyle(0x2e6b2a, 1);
  g.fillCircle(20, 20, 13);
  g.fillCircle(11, 24, 9);
  g.fillCircle(29, 24, 9);
  g.fillStyle(0x4a9a3e, 1);
  g.fillCircle(17, 16, 8);
  g.fillCircle(27, 19, 6);
  for (let i = 0; i < 4; i++) {
    g.fillStyle(R() < 0.5 ? 0xe4505e : 0xf3c64e, 1);
    g.fillCircle(12 + R() * 18, 14 + R() * 14, 1.4);
  }
}
function drawFlower(g, petal) {
  g.fillStyle(petal, 1);
  for (let i = 0; i < 5; i++) {
    const a = i * Math.PI * 2 / 5;
    g.fillCircle(5 + Math.cos(a) * 2.8, 5 + Math.sin(a) * 2.8, 2.1);
  }
  g.fillStyle(0xffe066, 1);
  g.fillCircle(5, 5, 1.7);
}
function drawBase(g, ring, glow) {
  g.fillStyle(0x000000, 0.3);
  g.fillCircle(38, 39, 33);
  g.fillStyle(0x3d434b, 1);
  g.fillCircle(36, 36, 33);
  g.fillStyle(0x7d848e, 1);
  g.fillCircle(36, 36, 30);
  g.fillStyle(0x9aa2ab, 1);
  g.fillCircle(33, 32, 20);
  g.lineStyle(5, ring, 1);
  g.strokeCircle(36, 36, 25);
  g.fillStyle(glow, 0.55);
  g.fillCircle(36, 36, 9);
  g.fillStyle(0x4b525b, 1);
  for (let i = 0; i < 6; i++) {
    g.fillCircle(36 + Math.cos(i * Math.PI / 3) * 30, 36 + Math.sin(i * Math.PI / 3) * 30, 2);
  }
}
function drawTurretGun(g) {
  g.fillStyle(0x6b4f25, 1);
  g.fillCircle(48, 48, 17);
  g.fillStyle(0xc9a050, 1);
  g.fillCircle(48, 47, 14);
  g.fillStyle(0xf0d990, 0.85);
  g.fillCircle(44, 43, 5);
  g.fillStyle(0x3b3f47, 1);
  g.fillRect(56, 42, 28, 6);
  g.fillRect(56, 50, 28, 6);
  g.fillStyle(0x9aa1ab, 0.8);
  g.fillRect(56, 42, 28, 1.5);
  g.fillRect(56, 50, 28, 1.5);
  g.fillStyle(0x17191e, 1);
  g.fillRect(80, 41, 4, 8);
  g.fillRect(80, 49, 4, 8);
}
function drawTurretCannon(g) {
  g.fillStyle(0x1f242b, 1);
  g.fillCircle(48, 48, 20);
  g.fillStyle(0x4a5360, 1);
  g.fillCircle(48, 48, 16);
  g.fillStyle(0x6c7786, 0.8);
  g.fillCircle(44, 44, 6);
  g.fillStyle(0x2b3038, 1);
  g.fillRect(52, 40, 34, 16);
  g.fillStyle(0x566070, 1);
  g.fillRect(52, 40, 34, 4);
  g.fillStyle(0xb8422e, 1);
  g.fillRect(64, 38, 5, 20);
  g.fillStyle(0x9aa3ae, 1);
  g.fillRect(82, 36, 6, 24);
  g.fillStyle(0x15181d, 1);
  g.fillRect(84, 40, 4, 16);
}
function drawTurretFrost(g) {
  g.fillStyle(0x23607a, 1);
  g.fillCircle(48, 48, 20);
  g.fillStyle(0x58c4e3, 1);
  g.fillPoints(hexPts(48, 48, 16), true);
  g.fillStyle(0xbff1ff, 0.9);
  g.fillPoints(hexPts(48, 48, 9), true);
  g.fillStyle(0x9be9ff, 1);
  g.fillTriangle(56, 40, 90, 48, 56, 56);
  g.fillStyle(0xe6fbff, 0.9);
  g.fillTriangle(60, 44, 82, 48, 60, 47);
  g.fillStyle(0xffffff, 0.95);
  g.fillCircle(48, 48, 3);
}
function makeArtTextures(scene) {
  for (let i = 0; i < 4; i++) bake(scene, "grass_" + i, 64, 64, (g, R) => drawGrass(g, R));
  for (let i = 0; i < 3; i++) bake(scene, "path_" + i, 64, 64, (g, R) => drawDirt(g, R));
  bake(scene, "pad", 64, 64, (g) => drawPad(g));
  bake(scene, "tree_round_0", 72, 72, (g) => drawRoundTree(g, false));
  bake(scene, "tree_round_1", 72, 72, (g) => drawRoundTree(g, true));
  bake(scene, "tree_pine", 72, 72, (g) => drawPine(g));
  bake(scene, "rock_0", 48, 40, (g) => drawRock(g, [{ x: 6, y: 30 }, { x: 9, y: 14 }, { x: 22, y: 5 }, { x: 36, y: 8 }, { x: 43, y: 20 }, { x: 38, y: 33 }, { x: 18, y: 36 }]));
  bake(scene, "rock_1", 48, 40, (g) => drawRock(g, [{ x: 4, y: 26 }, { x: 12, y: 10 }, { x: 28, y: 4 }, { x: 41, y: 12 }, { x: 45, y: 28 }, { x: 32, y: 36 }, { x: 10, y: 35 }]));
  bake(scene, "bush_0", 40, 36, (g, R) => drawBush(g, R));
  bake(scene, "flower_0", 10, 10, (g) => drawFlower(g, 0xf7f3e8));
  bake(scene, "flower_1", 10, 10, (g) => drawFlower(g, 0xff7aa2));
  bake(scene, "flower_2", 10, 10, (g) => drawFlower(g, 0x8fb4ff));
  bake(scene, "base_gun", 72, 72, (g) => drawBase(g, 0xc9a050, 0xf0d990));
  bake(scene, "base_cannon", 72, 72, (g) => drawBase(g, 0xb8422e, 0xffa35c));
  bake(scene, "base_frost", 72, 72, (g) => drawBase(g, 0x58c4e3, 0xbff1ff));
  bake(scene, "tur_gun", 96, 96, (g) => drawTurretGun(g));
  bake(scene, "tur_cannon", 96, 96, (g) => drawTurretCannon(g));
  bake(scene, "tur_frost", 96, 96, (g) => drawTurretFrost(g));
  bake(scene, "proj_bullet", 20, 8, (g) => {
    g.fillStyle(0xffe066, 0.35); g.fillEllipse(10, 4, 20, 8);
    g.fillStyle(0xffd23f, 1); g.fillRect(2, 2, 16, 4);
    g.fillStyle(0xffffff, 1); g.fillRect(10, 3, 8, 2);
  });
  bake(scene, "proj_shell", 14, 14, (g) => {
    g.fillStyle(0x000000, 0.3); g.fillCircle(8, 8, 6.5);
    g.fillStyle(0x3b3f46, 1); g.fillCircle(7, 7, 6);
    g.fillStyle(0x6f7681, 1); g.fillCircle(6, 6, 3.5);
    g.fillStyle(0xd7dce3, 0.9); g.fillCircle(5, 5, 1.2);
  });
  bake(scene, "proj_frost", 16, 16, (g) => {
    g.fillStyle(0x7fdcff, 0.35); g.fillCircle(8, 8, 8);
    g.fillStyle(0x9ee8ff, 1); g.fillCircle(8, 8, 5);
    g.fillStyle(0xffffff, 1); g.fillCircle(7, 7, 2);
  });
  bake(scene, "spark", 8, 8, (g) => { g.fillStyle(0xffffff, 1); g.fillCircle(4, 4, 4); });
  bake(scene, "ring", 64, 64, (g) => { g.lineStyle(4, 0xffffff, 1); g.strokeCircle(32, 32, 28); });
  bake(scene, "flash", 32, 32, (g) => {
    g.fillStyle(0xffe08a, 0.35); g.fillCircle(16, 16, 16);
    g.fillStyle(0xfff2b0, 0.75); g.fillCircle(16, 16, 10);
    g.fillStyle(0xffffff, 1); g.fillCircle(16, 16, 5);
  });
  bake(scene, "shadow_soft", 64, 32, (g) => {
    for (let i = 0; i < 5; i++) {
      g.fillStyle(0x000000, 0.1);
      g.fillEllipse(32, 16, 60 - i * 10, 28 - i * 5);
    }
  });
  bake(scene, "icon_coin", 20, 20, (g) => {
    g.fillStyle(0x8a5a00, 1); g.fillCircle(10, 10, 9.5);
    g.fillStyle(0xffc83a, 1); g.fillCircle(10, 10, 8);
    g.lineStyle(1.5, 0xb7791f, 1); g.strokeCircle(10, 10, 4.5);
    g.fillStyle(0xfff0a0, 1); g.fillCircle(7, 7, 2);
  });
  bake(scene, "icon_heart", 20, 20, (g) => {
    g.fillStyle(0x7a1c28, 1);
    g.fillCircle(6.5, 7.5, 5); g.fillCircle(13.5, 7.5, 5);
    g.fillTriangle(1.5, 9, 18.5, 9, 10, 18.5);
    g.fillStyle(0xff5a6a, 1);
    g.fillCircle(6.5, 7, 4.2); g.fillCircle(13.5, 7, 4.2);
    g.fillTriangle(2.5, 9, 17.5, 9, 10, 17);
    g.fillStyle(0xffffff, 0.7); g.fillCircle(5, 5.5, 1.2);
  });
  bake(scene, "icon_wave", 20, 20, (g) => {
    g.fillStyle(0xc9d6e8, 1); g.fillRect(4, 2, 2, 16);
    g.fillStyle(0x7fdcff, 1); g.fillTriangle(6, 3, 17, 7, 6, 11);
    g.fillStyle(0x3d8fb8, 1); g.fillTriangle(6, 11, 17, 7, 6, 13);
  });
}
// Short-lived particles: sparks fly out of (x, y) and fade. Used for hits, placement and kills.
function burst(scene, x, y, color, n, spread) {
  for (let i = 0; i < n; i++) {
    const a = Math.random() * Math.PI * 2;
    const d = spread * (0.35 + Math.random() * 0.65);
    const p = scene.add.image(x, y, "spark").setTint(color).setDepth(8).setScale(0.5 + Math.random() * 0.6);
    scene.tweens.add({
      targets: p, x: x + Math.cos(a) * d, y: y + Math.sin(a) * d - 4, alpha: 0, scale: 0.1,
      duration: 300 + Math.random() * 220, ease: "Quad.easeOut", onComplete: () => p.destroy()
    });
  }
}
function ring(scene, x, y, radius, color) {
  const r = scene.add.image(x, y, "ring").setTint(color).setDepth(8).setScale(0.3).setAlpha(0.9);
  scene.tweens.add({ targets: r, scale: radius / 28, alpha: 0, duration: 280, ease: "Quad.easeOut", onComplete: () => r.destroy() });
}

// conductor/skill_seeds/phaser__tower_defense__small/units/path_system/PathSystem.ts
import Phaser from "phaser";
var _PathSystem = class _PathSystem {
  constructor(scene, options = {}) {
    __publicField(this, "scene");
    __publicField(this, "tileSize");
    __publicField(this, "cols");
    __publicField(this, "rows");
    __publicField(this, "map");
    __publicField(this, "pathCells");
    __publicField(this, "waypoints", []);
    __publicField(this, "tileSprites", []);
    this.scene = scene;
    this.tileSize = options.tileSize ?? 64;
    this.cols = options.cols ?? 15;
    this.rows = options.rows ?? 8;
    const parseResult = this.buildMap();
    this.map = parseResult.map;
    this.pathCells = parseResult.pathCells;
    this.waypoints = this.computeWaypoints();
  }
  buildMap() {
    const grid = [];
    const pathCells = [];
    const pathSet = new Set(_PathSystem.PATH_ORDER.map(([c, r]) => `${c},${r}`));
    const padSet = new Set(_PathSystem.BUILD_PADS.map(([c, r]) => `${c},${r}`));
    for (const [c, r] of _PathSystem.PATH_ORDER) {
      pathCells.push({ gx: c, gy: r });
    }
    for (let r = 0; r < this.rows; r++) {
      const row = [];
      for (let c = 0; c < this.cols; c++) {
        const key = `${c},${r}`;
        if (padSet.has(key)) {
          row.push("b");
        } else if (pathSet.has(key)) {
          row.push("r");
        } else if (Math.random() < 0.08) {
          row.push(Math.random() < 0.5 ? "d1" : "d2");
        } else {
          row.push("g");
        }
      }
      grid.push(row);
    }
    return { map: grid, pathCells };
  }
  computeWaypoints() {
    const pts = [];
    const half = this.tileSize / 2;
    for (const pc of this.pathCells) {
      pts.push({ x: pc.gx * this.tileSize + half, y: pc.gy * this.tileSize + half });
    }
    return pts.length > 0 ? pts : [{ x: this.tileSize * this.cols / 2, y: 0 }];
  }
  renderMap() {
    const R = mulberry(20260);
    const S = this.tileSize, half = S / 2;
    const inside = (c, r) => c >= 0 && r >= 0 && c < this.cols && r < this.rows;
    const at = (c, r) => (inside(c, r) ? this.map[r][c] : null);
    const add = (o) => {
      this.tileSprites.push(o);
      return o;
    };
    const TINTS = [0xffffff, 0xf0ffe6, 0xe4f5d6, 0xf6fff0];
    const ROT = [0, 90, 180, 270];
    // Large soft colour patches break up the repetition of the grass tiles.
    const patches = add(this.scene.add.graphics().setDepth(-9.8));
    for (let i = 0; i < 22; i++) {
      patches.fillStyle(R() < 0.5 ? 0x7cbc5a : 0x3f7a2e, 0.13);
      patches.fillEllipse(R() * this.cols * S, R() * this.rows * S, 90 + R() * 140, 60 + R() * 70);
    }
    // Ground: dirt road, grass everywhere else, stone pads on build slots.
    for (let r = 0; r < this.rows; r++) {
      for (let c = 0; c < this.cols; c++) {
        const x = c * S + half, y = r * S + half;
        const t = this.map[r][c];
        if (t === "r") {
          add(this.scene.add.image(x, y, "path_" + Math.floor(R() * 3)).setDepth(-9).setAngle(ROT[Math.floor(R() * 4)]));
          continue;
        }
        add(this.scene.add.image(x, y, "grass_" + Math.floor(R() * 4)).setDepth(-10).setAngle(ROT[Math.floor(R() * 4)]).setTint(TINTS[Math.floor(R() * 4)]));
        if (t === "b") add(this.scene.add.image(x, y, "pad").setDepth(-7));
      }
    }
    // Road edges: a dark lip wherever the road meets grass.
    const edges = add(this.scene.add.graphics().setDepth(-9));
    for (let r = 0; r < this.rows; r++) {
      for (let c = 0; c < this.cols; c++) {
        if (this.map[r][c] !== "r") continue;
        const x0 = c * S, y0 = r * S;
        const open = (cc, rr) => inside(cc, rr) && this.map[rr][cc] !== "r";
        edges.fillStyle(0x4a2f17, 0.5);
        if (open(c, r - 1)) edges.fillRect(x0, y0, S, 5);
        if (open(c, r + 1)) edges.fillRect(x0, y0 + S - 5, S, 5);
        if (open(c - 1, r)) edges.fillRect(x0, y0, 5, S);
        if (open(c + 1, r)) edges.fillRect(x0 + S - 5, y0, 5, S);
        edges.fillStyle(0x000000, 0.12);
        if (open(c, r - 1)) edges.fillRect(x0, y0 + 5, S, 2);
        if (open(c, r + 1)) edges.fillRect(x0, y0 + S - 7, S, 2);
        if (open(c - 1, r)) edges.fillRect(x0 + 5, y0, 2, S);
        if (open(c + 1, r)) edges.fillRect(x0 + S - 7, y0, 2, S);
      }
    }
    // Scenery off the road: trees and bushes away from the road and pads, rocks, flower clusters.
    const calm = (c, r) => {
      for (let dr = -1; dr <= 1; dr++) for (let dc = -1; dc <= 1; dc++) {
        const t = at(c + dc, r + dr);
        if (t === "r" || t === "b") return false;
      }
      return true;
    };
    for (let r = 0; r < this.rows; r++) {
      for (let c = 0; c < this.cols; c++) {
        const t = this.map[r][c];
        if (t === "r" || t === "b") continue;
        const x = c * S + half + (R() - 0.5) * 26;
        const y = r * S + half + (R() - 0.5) * 22;
        const roll = R();
        if (t === "d1") {
          add(this.scene.add.image(x, y, "bush_0").setDepth(-6).setScale(0.85));
        } else if (t === "d2") {
          add(this.scene.add.image(x, y, R() < 0.5 ? "rock_0" : "rock_1").setDepth(-6).setScale(0.9).setTint(0xd9e3cc));
        } else if (roll < 0.12 && calm(c, r)) {
          const key = roll < 0.05 ? "tree_pine" : R() < 0.5 ? "tree_round_0" : "tree_round_1";
          add(this.scene.add.image(x, y + 6, key).setDepth(-5).setScale(0.9).setOrigin(0.5, 0.82));
        } else if (roll < 0.2) {
          add(this.scene.add.image(x, y, "bush_0").setDepth(-6).setScale(0.5));
        } else if (roll < 0.26) {
          add(this.scene.add.image(x, y, R() < 0.5 ? "rock_0" : "rock_1").setDepth(-6).setScale(0.55).setTint(0xd9e3cc));
        } else if (roll < 0.36) {
          const n = 2 + Math.floor(R() * 2);
          for (let i = 0; i < n; i++) {
            const fx = c * S + 10 + R() * (S - 20), fy = r * S + 10 + R() * (S - 20);
            add(this.scene.add.image(fx, fy, "flower_" + Math.floor(R() * 3)).setDepth(-8).setScale(1.1));
          }
        }
      }
    }
  }
    getBuildPads() {
    const pads = [];
    for (let r = 0; r < this.rows; r++) {
      for (let c = 0; c < this.cols; c++) {
        if (this.map[r][c] === "b") {
          pads.push({
            x: c * this.tileSize + this.tileSize / 2,
            y: r * this.tileSize + this.tileSize / 2,
            gx: c,
            gy: r
          });
        }
      }
    }
    return pads;
  }
  getTileAt(worldX, worldY) {
    const gx = Math.floor(worldX / this.tileSize);
    const gy = Math.floor(worldY / this.tileSize);
    if (gx < 0 || gx >= this.cols || gy < 0 || gy >= this.rows) return null;
    return {
      type: this.map[gy][gx],
      gx,
      gy,
      x: gx * this.tileSize + this.tileSize / 2,
      y: gy * this.tileSize + this.tileSize / 2
    };
  }
  getPathLength() {
    let len = 0;
    for (let i = 1; i < this.waypoints.length; i++) {
      len += Phaser.Math.Distance.Between(
        this.waypoints[i - 1].x,
        this.waypoints[i - 1].y,
        this.waypoints[i].x,
        this.waypoints[i].y
      );
    }
    return len;
  }
  getPositionAt(t) {
    if (this.waypoints.length === 0) return { x: 0, y: 0 };
    if (this.waypoints.length === 1) return this.waypoints[0];
    const segLen = this.getPathLength();
    let dist = t * segLen;
    for (let i = 1; i < this.waypoints.length; i++) {
      const segStart = this.waypoints[i - 1];
      const segEnd = this.waypoints[i];
      const segDist = Phaser.Math.Distance.Between(segStart.x, segStart.y, segEnd.x, segEnd.y);
      if (dist <= segDist) {
        const u = segDist > 0 ? dist / segDist : 0;
        return {
          x: segStart.x + (segEnd.x - segStart.x) * u,
          y: segStart.y + (segEnd.y - segStart.y) * u
        };
      }
      dist -= segDist;
    }
    return this.waypoints[this.waypoints.length - 1];
  }
  update(_time, _delta) {
  }
  destroy() {
    this.tileSprites.forEach((s) => {
      try {
        s.destroy();
      } catch {
      }
    });
    this.tileSprites = [];
  }
};
// Ordered path cells from left edge (entry) to right edge (exit).
// 15 cols x 8 rows, 64px tiles. Path is exactly 1 tile wide with 5 turns.
// Turns (direction changes): right -> down -> right -> down -> right -> up -> right
__publicField(_PathSystem, "PATH_ORDER", [
  // Segment 1: enter at left (col 0), go RIGHT along row 3
  [0, 3],
  [1, 3],
  [2, 3],
  [3, 3],
  [4, 3],
  [5, 3],
  // Turn DOWN (turn 1)
  [5, 4],
  [5, 5],
  [5, 6],
  // Segment 2: go RIGHT along row 6 (turn 2 at end)
  [6, 6],
  [7, 6],
  [8, 6],
  [9, 6],
  [10, 6],
  // Turn UP (turn 3)
  [10, 5],
  [10, 4],
  // Segment 3: go RIGHT along row 4 (turn 4 at end)
  [11, 4],
  [12, 4],
  [13, 4],
  // Turn DOWN (turn 5)
  [13, 5],
  [13, 6],
  [13, 7],
  // Segment 4: go RIGHT along row 7 to exit at right edge
  [14, 7]
]);
// Build pads: 14 pads placed adjacent to path (never on path cells)
// Each pad touches a path cell directly (N/S/E/W of a path cell).
__publicField(_PathSystem, "BUILD_PADS", [
  [0, 2],
  [2, 2],
  [4, 2],
  [5, 2],
  [11, 3],
  [1, 4],
  [3, 4],
  [10, 3],
  [9, 4],
  [8, 5],
  [7, 5],
  [12, 5],
  [12, 7],
  [14, 6]
]);
var PathSystem = _PathSystem;

// conductor/skill_seeds/phaser__tower_defense__small/units/tower_system/TowerSystem.ts
import Phaser2 from "phaser";
var TOWER_TYPES = {
  gun: { name: "Gun Tower", range: 220, fireRate: 400, damage: 2, cost: 40, projectileSpeed: 280, splash: false, slow: false, turretKey: "tur_gun", projectileKey: "proj_bullet" },
  cannon: { name: "Cannon", range: 180, fireRate: 900, damage: 4, cost: 75, projectileSpeed: 180, splash: true, slow: false, turretKey: "tur_cannon", projectileKey: "proj_shell" },
  frost: { name: "Frost Tower", range: 200, fireRate: 600, damage: 1, cost: 60, projectileSpeed: 200, splash: false, slow: true, turretKey: "tur_frost", projectileKey: "proj_frost" }
};
var TOWER_COLORS = { gun: 0xf2c14e, cannon: 0xff8a4c, frost: 0x7fdcff };
var TOWER_TRAILS = { gun: 0xffe38a, cannon: 0xffa35c, frost: 0xb4f4ff };
var TURRET_SCALE = 0.62;
// Three pips above a tower show its level (1 to 3).
function drawPips(tower) {
  const g = tower.pips;
  g.clear();
  for (let i = 0; i < 3; i++) {
    const px = tower.x + (i - 1) * 9, py = tower.y - 41;
    g.fillStyle(0x000000, 0.5);
    g.fillCircle(px, py + 1, 4);
    g.fillStyle(i < tower.level ? 0xffd65a : 0x4a5263, 1);
    g.fillCircle(px, py, 3.2);
  }
}
var TowerSystem = class {
  constructor(scene) {
    this.scene = scene;
    this.towers = [];
    this.trailGfx = scene.add.graphics().setDepth(6.5);
    this.projectiles = scene.physics.add.group({
      allowGravity: false,
      runChildUpdate: false
    });
  }
  placeTower(type, gx, gy, x, y) {
    const config2 = TOWER_TYPES[type];
    if (!this.scene.textures.exists("tower_base") || !this.scene.textures.exists(config2.turretKey)) {
      console.warn("[tower] texture missing for", type);
      return null;
    }
    const baseKey = this.scene.textures.exists("base_" + type) ? "base_" + type : "tower_base";
    const shadow = this.scene.add.image(x + 5, y + 7, "shadow_soft").setDepth(4).setScale(1.1);
    const sprite = this.scene.physics.add.image(x, y, baseKey);
    sprite.setDepth(5);
    sprite.setScale(0.8);
    sprite.setOrigin(0.5);
    const body = sprite.body;
    body.setCircle(Math.max(8, sprite.displayWidth * 0.25), 0, 0);
    const turret = this.scene.add.image(x, y, config2.turretKey);
    turret.setDepth(6);
    turret.setScale(TURRET_SCALE);
    turret.setOrigin(0.5);
    const pips = this.scene.add.graphics().setDepth(7);
    const tower = {
      type,
      level: 1,
      x,
      y,
      gx,
      gy,
      range: config2.range,
      fireRate: config2.fireRate,
      damage: config2.damage,
      projectileSpeed: config2.projectileSpeed,
      splash: config2.splash,
      slow: config2.slow,
      lastShot: 0,
      cost: config2.cost,
      upgradeCost: Math.round(config2.cost * 1.5),
      sprite,
      turret,
      shadow,
      pips
    };
    sprite.setScale(0.3);
    turret.setScale(0.2);
    this.scene.tweens.add({ targets: sprite, scale: 0.8, duration: 260, ease: "Back.easeOut" });
    this.scene.tweens.add({ targets: turret, scale: TURRET_SCALE, duration: 300, ease: "Back.easeOut" });
    this.towers.push(tower);
    drawPips(tower);
    burst(this.scene, x, y, 0xd9c49a, 10, 34);
    return tower;
  }
  getTowerAt(gx, gy) {
    return this.towers.find((t) => t.gx === gx && t.gy === gy) ?? null;
  }
  upgradeTower(tower) {
    if (tower.level >= 3) return false;
    tower.level += 1;
    tower.damage = Math.round(tower.damage * 1.8);
    tower.range = Math.round(tower.range * 1.15);
    tower.fireRate = Math.round(tower.fireRate * 0.85);
    tower.projectileSpeed = Math.round(tower.projectileSpeed * 1.1);
    tower.upgradeCost = Math.round(tower.upgradeCost * 1.8);
    tower.turret.setTint(16777130);
    drawPips(tower);
    this.scene.tweens.add({ targets: tower.turret, scale: TURRET_SCALE * 1.15, duration: 140, yoyo: true, ease: "Quad.easeOut" });
    burst(this.scene, tower.x, tower.y, 0xffd67a, 12, 40);
    return true;
  }
  sellTower(tower) {
    const refund = Math.round(tower.cost + tower.upgradeCost * 0.5 * (tower.level - 1));
    const idx = this.towers.indexOf(tower);
    if (idx >= 0) this.towers.splice(idx, 1);
    for (const o of [tower.sprite, tower.turret, tower.shadow, tower.pips]) {
      try {
        o.destroy();
      } catch {
      }
    }
    burst(this.scene, tower.x, tower.y, 0xffd67a, 8, 30);
    return refund;
  }
  update(time, delta) {
    for (const tower of this.towers) {
      if (!tower.sprite.active) continue;
      if (time < tower.lastShot + tower.fireRate) continue;
      const enemies = this.scene.children.list.filter((o) => {
        const key = o && o.texture?.key;
        return key && /enemy|tank|boss/.test(key);
      });
      if (enemies.length === 0) continue;
      let target = null;
      let bestDist = Infinity;
      for (const enemy of enemies) {
        const e = enemy;
        if (!e.active || !e.body) continue;
        const dist = Phaser.Math.Distance.Between(tower.x, tower.y, e.x, e.y);
        if (dist < tower.range && dist < bestDist) {
          bestDist = dist;
          target = e;
        }
      }
      if (!target) continue;
      tower.lastShot = time;
      const angle = Math.atan2(target.y - tower.y, target.x - tower.x);
      tower.turret.rotation = angle;
      this.fireProjectile(tower, target);
    }
    this.trailGfx.clear();
    this.projectiles.children.iterate((child) => {
      if (!child || !child.active) return true;
      const target = child.getData("target");
      if (!target || !target.active) {
        child.destroy();
        return true;
      }
      const dx = target.x - child.x;
      const dy = target.y - child.y;
      const dist = Math.hypot(dx, dy);
      if (dist < 12) {
        this.onProjectileHit(child);
        return true;
      }
      const speed = child.speed || 250;
      child.body.setVelocity(dx / dist * speed, dy / dist * speed);
      child.setRotation(Math.atan2(dy, dx));
      const tr = child.trail || (child.trail = []);
      tr.push({ x: child.x, y: child.y });
      if (tr.length > 9) tr.shift();
      const col = child.getData("trailColor") ?? 0xffffff;
      for (let i = 1; i < tr.length; i++) {
        const k = i / tr.length;
        this.trailGfx.lineStyle(1 + k * 3, col, k * 0.6);
        this.trailGfx.lineBetween(tr[i - 1].x, tr[i - 1].y, tr[i].x, tr[i].y);
      }
      return true;
    });
  }
  fireProjectile(tower, target) {
    const cfg = TOWER_TYPES[tower.type];
    const projKey = cfg.projectileKey;
    if (!this.scene.textures.exists(projKey)) return;
    const ang = Math.atan2(target.y - tower.y, target.x - tower.x);
    const muzzle = tower.type === "cannon" ? 50 : 44;
    const proj = this.scene.physics.add.image(tower.x + Math.cos(ang) * muzzle, tower.y + Math.sin(ang) * muzzle, projKey);
    proj.setDepth(7);
    proj.setRotation(ang);
    proj.setData("tower", tower);
    proj.setData("damage", tower.damage);
    proj.setData("splash", tower.splash);
    proj.setData("slow", tower.slow);
    proj.setData("target", target);
    proj.setData("trailColor", TOWER_TRAILS[tower.type] ?? 0xffffff);
    proj.trail = [];
    proj.speed = tower.projectileSpeed;
    this.projectiles.add(proj);
    this.scene.time.delayedCall(2500, () => {
      if (proj.active) proj.destroy();
    });
    const fl = this.scene.add.image(tower.x + Math.cos(ang) * (muzzle + 6), tower.y + Math.sin(ang) * (muzzle + 6), "flash").setDepth(8).setScale(0.8);
    this.scene.tweens.add({ targets: fl, alpha: 0, scale: 1.4, duration: 130, onComplete: () => fl.destroy() });
    this.scene.tweens.add({ targets: tower.turret, scale: TURRET_SCALE * 0.88, duration: 60, yoyo: true });
    if (this.scene.cache.audio.exists("sfx_click")) {
      this.scene.sound.play("sfx_click", { volume: 0.1 });
    }
  }
  onProjectileHit(proj) {
    const tower = proj.getData("tower");
    const target = proj.getData("target");
    if (!target || !target.active) {
      proj.destroy();
      return;
    }
    const col = TOWER_TRAILS[tower.type] ?? 0xffffff;
    if (tower.slow) {
      target.setData("slowed", true);
      target.setData("slowFactor", 0.5);
    }
    if (tower.splash) {
      ring(this.scene, target.x, target.y, 70, 0xff8a4c);
      burst(this.scene, target.x, target.y, 0xff9c60, 12, 44);
      const nearby = this.scene.children.list.filter((o) => {
        const key = o && o.texture?.key;
        if (!key || !/enemy|tank|boss/.test(key)) return false;
        const e = o;
        return Phaser.Math.Distance.Between(target.x, target.y, e.x, e.y) < 70;
      });
      for (const e of nearby) this.damageEnemy(e, tower.damage);
    } else {
      burst(this.scene, target.x, target.y, col, 6, 22);
      this.damageEnemy(target, tower.damage);
    }
    proj.destroy();
  }
  damageEnemy(enemy, dmg) {
    if (!enemy.active) return;
    const hp = (enemy.getData("hp") || 1) - dmg;
    enemy.setData("hp", hp);
    if (hp <= 0) {
      enemy.setData("hp", 0);
      burst(this.scene, enemy.x, enemy.y, 0xffe08a, 9, 34);
      if (this.scene.anims.exists("explosion")) {
        const fx = this.scene.add.sprite(enemy.x, enemy.y, "explosion_1").setDepth(20).setScale(0.4);
        fx.play("explosion");
        fx.once("animationcomplete", () => fx.destroy());
      }
      if (this.scene.cache.audio.exists("sfx_explode")) {
        this.scene.sound.play("sfx_explode", { volume: 0.2 });
      }
      this.scene.events.emit("tower:kill", enemy);
      enemy.destroy();
    } else {
      enemy.setTint(16755370);
      this.scene.time.delayedCall(70, () => {
        if (enemy.active) enemy.clearTint();
      });
    }
  }
  destroy() {
    this.towers.forEach((t) => {
      for (const o of [t.sprite, t.turret, t.shadow, t.pips]) {
        try {
          o.destroy();
        } catch {
        }
      }
    });
    this.towers.length = 0;
    try {
      this.trailGfx.destroy();
    } catch {
    }
    this.projectiles.destroy(true);
  }
};

// conductor/skill_seeds/phaser__tower_defense__small/units/wave_system/WaveSystem.ts
import Phaser3 from "phaser";
var SOLDIER_TEXTURES = ["enemy_green", "enemy_red", "enemy_brown", "enemy_grey"];
var ENEMY_STATS = {
  soldier: { textures: SOLDIER_TEXTURES, scale: 1.3, baseSpeed: 70 },
  tank: { textures: ["enemy_tank_green", "enemy_tank_sand"], scale: 0.9, baseSpeed: 45 },
  boss: { textures: ["enemy_boss"], scale: 1.5, baseSpeed: 28 }
};
var WaveSystem = class {
  constructor(scene, waypoints = []) {
    __publicField(this, "scene");
    __publicField(this, "enemies");
    __publicField(this, "waypoints", []);
    __publicField(this, "currentWave", 0);
    __publicField(this, "waveInProgress", false);
    __publicField(this, "enemiesRemaining", 0);
    __publicField(this, "enemiesSpawned", 0);
    __publicField(this, "elapsed", 0);
    __publicField(this, "totalWaves", 8);
    __publicField(this, "onStartWave");
    __publicField(this, "onEnemyKilled");
    __publicField(this, "onWaveComplete");
    __publicField(this, "onEnemyLeak");
    __publicField(this, "waveDefs", [
      { enemies: [{ kind: "soldier", count: 8, health: 1, speed: 70 }], goldReward: 30 },
      { enemies: [{ kind: "soldier", count: 12, health: 1, speed: 75 }, { kind: "tank", count: 2, health: 4, speed: 45 }], goldReward: 50 },
      { enemies: [{ kind: "soldier", count: 15, health: 1, speed: 80 }, { kind: "tank", count: 3, health: 5, speed: 48 }], goldReward: 70 },
      { enemies: [{ kind: "soldier", count: 20, health: 1, speed: 85 }, { kind: "tank", count: 4, health: 6, speed: 50 }], goldReward: 90 },
      { enemies: [{ kind: "soldier", count: 25, health: 1, speed: 90 }, { kind: "tank", count: 5, health: 7, speed: 52 }], goldReward: 120 },
      { enemies: [{ kind: "soldier", count: 30, health: 1, speed: 95 }, { kind: "tank", count: 4, health: 8, speed: 54 }, { kind: "tank", count: 2, health: 7, speed: 52 }], goldReward: 150 },
      { enemies: [{ kind: "soldier", count: 40, health: 1, speed: 100 }, { kind: "tank", count: 6, health: 8, speed: 56 }], goldReward: 200 },
      { enemies: [{ kind: "soldier", count: 20, health: 1, speed: 110 }, { kind: "tank", count: 8, health: 10, speed: 58 }, { kind: "boss", count: 1, health: 30, speed: 28 }], goldReward: 400 }
    ]);
    __publicField(this, "soldierIdx", 0);
    this.scene = scene;
    this.waypoints = waypoints;
    this.enemies = scene.physics.add.group({
      classType: Phaser3.Physics.Arcade.Image,
      maxSize: 80,
      runChildUpdate: false
    });
    this.setupWaveDefinitions();
    this.shadowGfx = scene.add.graphics().setDepth(2);
    this.hpGfx = scene.add.graphics().setDepth(4.6);
  }
  setWaveCount(count) {
    this.totalWaves = count;
  }
  setupWaveDefinitions() {
  }
  startNextWave() {
    if (this.currentWave >= this.totalWaves) return null;
    this.currentWave += 1;
    this.waveInProgress = true;
    const def = this.waveDefs[this.currentWave - 1] ?? this.waveDefs[this.waveDefs.length - 1];
    this.onStartWave?.(this.currentWave, def);
    const SPAWN_INTERVAL_SOLDIER = 700;
    const SPAWN_INTERVAL_TANK = 1200;
    let delay = 1500;
    for (const cfg of def.enemies) {
      const interval = cfg.kind === "tank" ? SPAWN_INTERVAL_TANK : SPAWN_INTERVAL_SOLDIER;
      for (let i = 0; i < cfg.count; i++) {
        const kind = cfg.kind;
        const stats = ENEMY_STATS[kind];
        const startWp = this.waypoints[0] ?? { x: 0, y: 0 };
        this.scene.time.delayedCall(delay, () => {
          const enemy = this.spawnEnemy(kind, stats, cfg);
          if (enemy) {
            this.enemiesSpawned += 1;
            this.enemiesRemaining += 1;
          }
        });
        delay += interval;
      }
    }
    return def;
  }
  spawnEnemy(kind, stats, cfg) {
    const startWp = this.waypoints[0] ?? { x: 0, y: 0 };
    let texture;
    if (kind === "soldier") {
      texture = stats.textures[this.soldierIdx % stats.textures.length];
      this.soldierIdx++;
    } else {
      texture = stats.textures[Math.floor(Math.random() * stats.textures.length)];
    }
    if (!this.scene.textures.exists(texture)) {
      console.warn("[wave] texture missing:", texture);
      return null;
    }
    const enemy = this.enemies.get(startWp.x, startWp.y, texture);
    if (!enemy) return null;
    enemy.setActive(true).setVisible(true);
    enemy.setScale(stats.scale);
    enemy.setDepth(4);
    enemy.setData("kind", kind);
    enemy.setData("hp", cfg.health);
    enemy.setData("maxHp", cfg.health);
    enemy.setData("speed", cfg.speed);
    enemy.setData("pathIndex", 0);
    enemy.setData("pathProgress", 0);
    enemy.setData("slowed", false);
    enemy.body.setSize(enemy.width * 0.5, enemy.height * 0.5, true);
    return enemy;
  }
  update(time, delta) {
    this.elapsed = Math.max(this.elapsed, time);
    this.drawEnemyLayer();
    const enemies = this.enemies.getChildren();
    for (const enemy of enemies) {
      if (!enemy.active || !enemy.body || enemy.getData("reachedEnd")) continue;
      this.moveAlongPath(enemy, delta / 1e3);
      const pathIndex = enemy.getData("pathIndex");
      if (pathIndex >= this.waypoints.length - 1) {
        this.enemyReachedEnd(enemy);
      }
    }
  }
  // Shadows and health bars for every live enemy, redrawn each frame in two shared layers.
  drawEnemyLayer() {
    const sg = this.shadowGfx, hg = this.hpGfx;
    sg.clear();
    hg.clear();
    for (const e of this.enemies.getChildren()) {
      if (!e.active || !e.visible) continue;
      const w = e.displayWidth, h = e.displayHeight;
      sg.fillStyle(0x000000, 0.28);
      sg.fillEllipse(e.x + 2, e.y + h * 0.26, w * 0.5, h * 0.2);
      const maxHp = e.getData("maxHp") || 1;
      const hp = Math.max(0, e.getData("hp") ?? maxHp);
      const bw = Math.max(18, w * 0.5), bh = maxHp > 1 ? 5 : 4;
      const bx = e.x - bw / 2, by = e.y - h * 0.3 - 7;
      const ratio = Math.max(0, Math.min(1, hp / maxHp));
      hg.fillStyle(0x05070d, 0.75);
      hg.fillRoundedRect(bx - 1, by - 1, bw + 2, bh + 2, 2);
      hg.fillStyle(ratio > 0.6 ? 0x6fe37a : ratio > 0.3 ? 0xffd65a : 0xff6b6b, 1);
      hg.fillRect(bx, by, bw * ratio, bh);
    }
  }
  moveAlongPath(enemy, dt) {
    if (this.waypoints.length < 2) return;
    let pathIndex = enemy.getData("pathIndex");
    let prog = enemy.getData("pathProgress");
    const speed = enemy.getData("speed") * dt;
    let factor = 1;
    if (enemy.getData("slowed")) factor = enemy.getData("slowFactor") || 0.5;
    prog += speed * factor;
    while (prog >= 0 && pathIndex < this.waypoints.length - 1) {
      const wp1 = this.waypoints[pathIndex];
      const wp2 = this.waypoints[pathIndex + 1];
      const segLen = Phaser3.Math.Distance.Between(wp1.x, wp1.y, wp2.x, wp2.y);
      if (prog < segLen) break;
      prog -= segLen;
      pathIndex += 1;
      enemy.setData("pathIndex", pathIndex);
    }
    if (pathIndex < this.waypoints.length - 1) {
      const wp1 = this.waypoints[pathIndex];
      const wp2 = this.waypoints[pathIndex + 1];
      const segLen = Phaser3.Math.Distance.Between(wp1.x, wp1.y, wp2.x, wp2.y);
      const u = segLen > 0 ? prog / segLen : 0;
      const nx = wp1.x + (wp2.x - wp1.x) * Math.min(u, 1);
      const ny = wp1.y + (wp2.y - wp1.y) * Math.min(u, 1);
      enemy.setPosition(nx, ny);
      enemy.setData("pathProgress", prog);
    }
  }
  enemyReachedEnd(enemy) {
    if (enemy.getData("reachedEnd")) return;
    enemy.setData("reachedEnd", true);
    const kind = enemy.getData("kind");
    this.enemiesRemaining = Math.max(0, this.enemiesRemaining - 1);
    this.onEnemyLeak?.(enemy, kind);
    this.scene.events.emit("wave:leak", enemy);
    enemy.disableBody(true, true);
    enemy.setVisible(false);
  }
  killEnemy(enemy) {
    if (enemy.getData("killed")) return 0;
    enemy.setData("killed", true);
    const kind = enemy.getData("kind");
    if (!kind) return 0;
    this.enemiesRemaining = Math.max(0, this.enemiesRemaining - 1);
    this.onEnemyKilled?.(enemy, kind);
    const gold = kind === "tank" ? 15 : kind === "boss" ? 50 : 8;
    return gold;
  }
  isWaveComplete() {
    return this.waveInProgress && this.enemiesSpawned > 0 && this.enemiesRemaining <= 0;
  }
  startBossWave() {
    return this.currentWave === this.totalWaves;
  }
  destroy() {
    this.enemies.clear(true, true);
    this.enemies.destroy(true);
    try {
      this.shadowGfx.destroy();
      this.hpGfx.destroy();
    } catch {
    }
  }
};

// conductor/skill_seeds/phaser__tower_defense__small/units/integration_pass/integration_pass/systems.ts
function createSystems(scene) {
  const sys = {};
  try {
    sys.pathSystem = new PathSystem(scene);
  } catch (e) {
    console.error("[systems] PathSystem failed", e);
  }
  try {
    sys.towerSystem = new TowerSystem(scene);
  } catch (e) {
    console.error("[systems] TowerSystem failed", e);
  }
  try {
    sys.waveSystem = new WaveSystem(scene);
  } catch (e) {
    console.error("[systems] WaveSystem failed", e);
  }
  return sys;
}
var SIBLING_SCENES = {};

// conductor/skill_seeds/phaser__tower_defense__small/units/integration_pass/integration_pass/glue.ts
var MAX_WAVES = 8;
var STARTING_GOLD = 120;
var STARTING_LIVES = 10;
function emit(ctx, event, ...args) {
  const host = ctx.host;
  if (host && typeof host.emit === "function") {
    try {
      host.emit(event, ...args);
    } catch {
    }
  }
}
function provideCaps(ctx, run) {
  const host = ctx.host;
  if (!host || typeof host.provide !== "function") return;
  try {
    host.provide({
      scene: ctx.scene,
      waypoints: run.pathSystem.waypoints,
      enemies: run.waveSystem.enemies,
      pathSystem: run.pathSystem,
      towerSystem: run.towerSystem,
      waveSystem: run.waveSystem,
      addGold: (n) => {
        run.gold += n;
        ctx.state.gold = run.gold;
        emit(ctx, "gold_changed", run.gold);
        refreshHud(ctx);
      },
      getGold: () => run.gold,
      spendGold: (n) => {
        if (run.gold < n) return false;
        run.gold -= n;
        ctx.state.gold = run.gold;
        emit(ctx, "gold_changed", run.gold);
        refreshHud(ctx);
        return true;
      },
      startNextWave: () => startWave(ctx),
      setTotalWaves: (n) => {
        run.waveSystem.totalWaves = n;
      },
      totalWaves: () => run.waveSystem.totalWaves,
      waveNumber: () => run.waveCounter,
      totalWaveCount: () => run.waveSystem.totalWaves,
      isWaveInProgress: () => run.waveSystem.waveInProgress,
      waveInProgress: run.waveSystem.waveInProgress,
      addScore: (n) => {
        ctx.state.score = (ctx.state.score || 0) + n;
      },
      buildPads: () => run.pathSystem.getBuildPads(),
      registerTowerType: (type, config2) => {
        if (!type || typeof type !== "string") return;
        TOWER_COSTS[type] = typeof config2?.cost === "number" ? config2.cost : 60;
        TOWER_TYPES[type] = {
          name: config2 && config2.name || type,
          range: config2?.range ?? 200,
          fireRate: config2?.fireRate ?? 600,
          damage: config2?.damage ?? 2,
          cost: config2?.cost ?? 60,
          projectileSpeed: config2?.projectileSpeed ?? 260,
          splash: !!config2?.splash,
          slow: !!config2?.slow,
          turretKey: config2?.turretKey || "turret_gun",
          projectileKey: config2?.projectileKey || "projectile_bullet"
        };
        refreshHud(ctx);
      },
      selectTowerType: (type) => {
        if (TOWER_COSTS[type] !== void 0) selectTowerType(ctx, type);
      },
      spawnEnemy: (kind, x, y, def) => spawnCustomEnemy(ctx, run, kind, x, y, def),
      gameOver: (won, message) => ctx.gameOver({ score: ctx.state.score, won, message }),
      player: null
    });
  } catch {
  }
}
var runs = /* @__PURE__ */ new WeakMap();
var TOWER_COSTS = { gun: 40, cannon: 75, frost: 60 };
function sfx(scene, key, volume = 0.35) {
  if (scene.cache.audio.exists(key)) scene.sound.play(key, { volume });
}
function boom(scene, x, y) {
  if (!scene.anims.exists("explosion")) return;
  const fx = scene.add.sprite(x, y, "explosion_1").setDepth(20).setScale(0.35);
  fx.play("explosion");
  fx.once("animationcomplete", () => fx.destroy());
}
function readBest() {
  try {
    return Number(localStorage.getItem("bastion_road_best")) || 0;
  } catch {
    return 0;
  }
}
function saveBest(score) {
  try {
    if (score > readBest()) localStorage.setItem("bastion_road_best", String(score));
  } catch {
  }
}
function banner(scene, text, color = "#ffe47a") {
  const { width, height } = scene.scale;
  const t = scene.add.text(width / 2, height * 0.38, text, {
    fontFamily: "Arial Black, Arial, sans-serif",
    fontSize: "44px",
    color,
    stroke: "#1a1a1a",
    strokeThickness: 8
  }).setOrigin(0.5).setDepth(40).setAlpha(0);
  scene.tweens.add({ targets: t, alpha: 1, yoyo: true, hold: 900, duration: 250, onComplete: () => t.destroy() });
}
function spawnCustomEnemy(ctx, run, kind, x, y, def) {
  const texture = def?.texture || (kind === "boss" ? "enemy_boss" : kind === "tank" ? "enemy_tank_green" : "enemy_green");
  if (!ctx.scene.textures.exists(texture)) {
    const fallback = kind === "boss" ? "enemy_boss" : kind === "tank" ? "enemy_tank_green" : "enemy_green";
    if (ctx.scene.textures.exists(fallback)) {
    }
  }
  const textureKey = ctx.scene.textures.exists(texture) ? texture : "enemy_green";
  const enemy = run.waveSystem.enemies.get(x, y, textureKey);
  if (!enemy) return null;
  enemy.setActive(true).setVisible(true);
  const scale = def?.scale ?? (kind === "boss" ? 2 : kind === "tank" ? 1 : 1.3);
  enemy.setScale(scale);
  enemy.setDepth(4);
  enemy.setData("kind", kind);
  enemy.setData("hp", def?.health ?? 1);
  enemy.setData("maxHp", def?.health ?? 1);
  enemy.setData("speed", def?.speed ?? 70);
  enemy.setData("pathIndex", 0);
  enemy.setData("pathProgress", 0);
  enemy.setData("slowed", false);
  enemy.body.setSize(enemy.width * 0.5, enemy.height * 0.5, true);
  run.waveSystem.enemiesSpawned += 1;
  run.waveSystem.enemiesRemaining += 1;
  return enemy;
}
async function setup(ctx) {
  const { scene, width, height } = ctx;
  scene.physics.world.setBounds(0, 0, width, height);
  scene.cameras.main.setBackgroundColor("#2d5a27");
  const pathSystem = ctx.sys.pathSystem ?? new PathSystem(scene);
  const towerSystem = ctx.sys.towerSystem ?? new TowerSystem(scene);
  const waveSystem = ctx.sys.waveSystem ?? new WaveSystem(scene, pathSystem.waypoints);
  pathSystem.renderMap();
  waveSystem.waypoints = pathSystem.waypoints;
  const hud = buildHud(ctx);
  const hoverGfx = scene.add.graphics().setDepth(3);
  const run = {
    pathSystem,
    towerSystem,
    waveSystem,
    ...hud,
    hoverGfx,
    pointer: null,
    waveCounter: 0,
    gold: STARTING_GOLD,
    lives: STARTING_LIVES,
    selectedTowerType: "gun",
    over: false
  };
  runs.set(ctx, run);
  ctx.state.score = 0;
  ctx.state.gold = STARTING_GOLD;
  ctx.state.lives = STARTING_LIVES;
  highlightTowerButton(ctx);
  refreshHud(ctx);
  waveSystem.onEnemyKilled = (enemy, kind) => {
    const gold = kind === "boss" ? 50 : kind === "tank" ? 15 : 8;
    run.gold += gold;
    ctx.state.score = (ctx.state.score || 0) + gold * 10;
    ctx.state.gold = run.gold;
    emit(ctx, "enemy_killed", enemy, kind, gold);
    emit(ctx, "gold_changed", run.gold);
    sfx(ctx.scene, "sfx_gold", 0.2);
    boom(ctx.scene, enemy.x, enemy.y);
    refreshHud(ctx);
  };
  waveSystem.onStartWave = (wave, def) => {
    refreshHud(ctx);
    emit(ctx, "wave_started", wave, def);
  };
  waveSystem.onEnemyLeak = (enemy, kind) => {
    emit(ctx, "enemy_leaked", enemy, kind);
    run.lives = Math.max(0, run.lives - 1);
    ctx.state.lives = run.lives;
    emit(ctx, "lives_changed", run.lives);
    sfx(ctx.scene, "sfx_explode", 0.3);
    banner(ctx.scene, `LIVES ${run.lives}`, "#ff8a8a");
    refreshHud(ctx);
    if (run.lives <= 0) {
      run.over = true;
      saveBest(ctx.state.score || 0);
      emit(ctx, "level_complete", 1, false);
      ctx.gameOver({ score: ctx.state.score, won: false, message: "Enemies breached the road!" });
    }
  };
  scene.events.on("tower:kill", (enemy) => {
    waveSystem.killEnemy(enemy);
  });
  setupInput(ctx, scene);
  provideCaps(ctx, run);
  emit(ctx, "level_started", 1);
  emit(ctx, "game_started");
}
// A rounded HUD button: a Container with a bevelled face, an optional icon, and a label. Hover and selected states are painted.
function makeButton(scene, x, y, w, h, label, onClick, opts = {}) {
  const bg = scene.add.graphics();
  const kids = [bg];
  let textX = 0;
  if (opts.icon) {
    kids.push(scene.add.image(-w / 2 + 20, 0, opts.icon).setScale(opts.iconScale || 0.3));
    textX = 10;
  }
  const txt = scene.add.text(textX, 0, label, {
    fontFamily: "Arial Black, Arial, sans-serif",
    fontSize: "14px",
    color: "#ffffff",
    stroke: "#05070d",
    strokeThickness: 3
  }).setOrigin(0.5);
  kids.push(txt);
  const c = scene.add.container(x, y, kids).setDepth(31);
  const hit = scene.add.zone(x, y, w, h).setOrigin(0.5).setDepth(31).setInteractive();
  const btn = {
    container: c,
    label: txt,
    selected: false,
    enabled: true,
    hover: false,
    paint() {
      bg.clear();
      bg.fillStyle(0x000000, 0.5);
      bg.fillRoundedRect(-w / 2 + 2, -h / 2 + 3, w, h, 9);
      bg.fillStyle(this.selected ? 0x9fe6ff : 0x0b0f1a, 1);
      bg.fillRoundedRect(-w / 2 - 1, -h / 2 - 1, w + 2, h + 2, 10);
      const face = !this.enabled ? 0x3a3f4c : this.selected ? 0x2d6a96 : this.hover ? 0x46557a : 0x2a3450;
      bg.fillStyle(face, 1);
      bg.fillRoundedRect(-w / 2, -h / 2, w, h, 9);
      bg.fillStyle(0xffffff, this.enabled ? 0.14 : 0.05);
      bg.fillRoundedRect(-w / 2 + 3, -h / 2 + 2, w - 6, h * 0.45, 6);
      txt.setColor(!this.enabled ? "#8a909c" : this.selected ? "#9fe6ff" : "#ffffff");
    },
    setLabel(t) {
      if (txt.text !== t) txt.setText(t);
    },
    setSelected(v) {
      this.selected = v;
      this.paint();
    },
    setEnabled(v) {
      this.enabled = v;
      this.paint();
    }
  };
  hit.on("pointerover", () => {
    btn.hover = true;
    btn.paint();
  });
  hit.on("pointerout", () => {
    btn.hover = false;
    btn.paint();
  });
  hit.on("pointerdown", () => {
    if (btn.enabled) onClick();
  });
  btn.paint();
  btn.hit = hit;
  return btn;
}
// Top bar (gold, lives, wave, score) and bottom bar (wave button and tower picker), with icons.
function buildHud(ctx) {
  const { scene, width, height } = ctx;
  const TOP = 40, BOT = 40, botY = height - BOT, midY = botY + BOT / 2;
  const top = scene.add.graphics().setDepth(29);
  top.fillStyle(0x0a1019, 0.88);
  top.fillRect(0, 0, width, TOP);
  top.fillStyle(0xf2c14e, 0.9);
  top.fillRect(0, TOP - 2, width, 2);
  const bottom = scene.add.graphics().setDepth(29);
  bottom.fillStyle(0x0a1019, 0.92);
  bottom.fillRect(0, botY, width, BOT);
  bottom.fillStyle(0x3b4c66, 1);
  bottom.fillRect(0, botY, width, 2);
  const text = (x, color) => scene.add.text(x, TOP / 2, "", {
    fontFamily: "Arial Black, Arial, sans-serif",
    fontSize: "17px",
    color,
    stroke: "#05070d",
    strokeThickness: 4
  }).setOrigin(0, 0.5).setDepth(31);
  scene.add.image(22, TOP / 2, "icon_coin").setDepth(31);
  const goldText = text(40, "#ffd65a");
  scene.add.image(196, TOP / 2, "icon_heart").setDepth(31);
  const livesText = text(214, "#ff9a9a");
  scene.add.image(352, TOP / 2, "icon_wave").setDepth(31);
  const waveText = text(370, "#9fe6ff");
  const scoreText = scene.add.text(width - 16, TOP / 2, "", {
    fontFamily: "Arial, sans-serif",
    fontSize: "15px",
    color: "#c9d6e8",
    stroke: "#05070d",
    strokeThickness: 3
  }).setOrigin(1, 0.5).setDepth(31);
  scene.add.text(width - 16, midY, "Click a pad to build", {
    fontFamily: "Arial, sans-serif",
    fontSize: "13px",
    color: "#9db0c8"
  }).setOrigin(1, 0.5).setDepth(31);
  const nextWaveBtn = makeButton(scene, 112, midY, 180, 32, "START WAVE 1", () => startWave(ctx));
  const types = ["gun", "cannon", "frost"];
  const towerButtons = types.map((t, i) => {
    const b = makeButton(scene, width / 2 + (i - 1) * 176, midY, 160, 32, `${t.toUpperCase()} (${TOWER_COSTS[t]}G)`, () => selectTowerType(ctx, t), {
      icon: TOWER_TYPES[t].turretKey,
      iconScale: 0.3
    });
    b.type = t;
    return b;
  });
  return { goldText, livesText, waveText, scoreText, nextWaveBtn, towerButtons };
}
function refreshHud(ctx) {
  const run = runs.get(ctx);
  if (!run) return;
  run.goldText.setText("GOLD " + run.gold);
  run.livesText.setText("LIVES " + run.lives);
  run.waveText.setText("WAVE " + run.waveCounter + "/" + run.waveSystem.totalWaves);
  run.scoreText.setText("SCORE " + (ctx.state.score || 0));
  const btn = run.nextWaveBtn;
  if (run.waveCounter >= run.waveSystem.totalWaves) {
    btn.setLabel(run.lives > 0 ? "VICTORY" : "DEFEATED");
    btn.setEnabled(false);
  } else if (run.waveSystem.waveInProgress) {
    btn.setLabel("IN PROGRESS");
    btn.setEnabled(false);
  } else {
    btn.setLabel(run.waveCounter === 0 ? "START WAVE 1" : "NEXT WAVE " + (run.waveCounter + 1));
    btn.setEnabled(true);
  }
}
function highlightTowerButton(ctx) {
  const run = runs.get(ctx);
  if (!run) return;
  run.towerButtons.forEach((btn) => btn.setSelected(btn.type === run.selectedTowerType));
}
function selectTowerType(ctx, type) {
  const run = runs.get(ctx);
  if (!run) return;
  run.selectedTowerType = type;
  highlightTowerButton(ctx);
  banner(ctx.scene, `SELECTED: ${type.toUpperCase()}`, "#7fd8ff");
}
// Hovering a build pad shows the range of the tower that would go there (or the tower already on it), in the tower's colour.
function drawHover(ctx, run) {
  const g = run.hoverGfx;
  g.clear();
  const p = run.pointer;
  if (!p || run.over || p.y < 40 || p.y > ctx.height - 40) return;
  const tile = run.pathSystem.getTileAt(p.x, p.y);
  if (!tile || tile.type !== "b") return;
  const existing = run.towerSystem.getTowerAt(tile.gx, tile.gy);
  const type = existing ? existing.type : run.selectedTowerType;
  const range = existing ? existing.range : TOWER_TYPES[type].range;
  const col = TOWER_COLORS[type] ?? 0xffffff;
  const affordable = existing !== null || run.gold >= TOWER_COSTS[type];
  g.fillStyle(col, 0.1);
  g.fillCircle(tile.x, tile.y, range);
  g.lineStyle(2, col, 0.75);
  g.strokeCircle(tile.x, tile.y, range);
  g.lineStyle(3, affordable ? 0xffe47a : 0xff8a8a, 0.95);
  g.strokeRoundedRect(tile.x - 29, tile.y - 29, 58, 58, 10);
}
function setupInput(ctx, scene) {
  scene.input.on("pointermove", (pointer) => {
    const run = runs.get(ctx);
    if (run) run.pointer = { x: pointer.x, y: pointer.y };
  });
  scene.input.on("pointerdown", (pointer) => {
    const run = runs.get(ctx);
    if (!run || run.over) return;
    const x = pointer.x;
    const y = pointer.y;
    if (y > ctx.height - 32) return;
    const tile = run.pathSystem.getTileAt(x, y);
    if (!tile) return;
    if (tile.type === "b") {
      const existing = run.towerSystem.getTowerAt(tile.gx, tile.gy);
      if (existing) {
        selectExistingTower(ctx, existing);
        return;
      }
      const cost = TOWER_COSTS[run.selectedTowerType];
      if (run.gold < cost) {
        banner(ctx.scene, "NOT ENOUGH GOLD", "#ff8a8a");
        sfx(ctx.scene, "sfx_click", 0.15);
        return;
      }
      run.gold -= cost;
      ctx.state.gold = run.gold;
      emit(ctx, "gold_changed", run.gold);
      refreshHud(ctx);
      const tower = run.towerSystem.placeTower(run.selectedTowerType, tile.gx, tile.gy, tile.x, tile.y);
      if (tower) {
        emit(ctx, "tower_placed", tower, run.selectedTowerType, tile.gx, tile.gy);
        sfx(ctx.scene, "sfx_click", 0.25);
      }
    }
  });
}
var upgradeOverlay = null;
function selectExistingTower(ctx, tower) {
  const run = runs.get(ctx);
  if (!run || run.over) return;
  if (upgradeOverlay) {
    try {
      upgradeOverlay.destroy();
    } catch {
    }
  }
  const parts = tower.level < 3 ? [`UPGRADE (${tower.upgradeCost}G)`, `SELL (${Math.round(tower.cost * 0.5)}G)`] : [`SELL (${Math.round(tower.cost * 0.5)}G)`];
  upgradeOverlay = ctx.scene.add.text(tower.x, tower.y - 50, parts.join(" | "), {
    fontFamily: "Arial, sans-serif",
    fontSize: "13px",
    color: "#ffffff",
    backgroundColor: "#333355",
    stroke: "#0b0820",
    strokeThickness: 2,
    padding: { x: 6, y: 4 }
  }).setOrigin(0.5).setDepth(35);
  const doUpgrade = () => {
    if (run.gold < tower.upgradeCost) {
      banner(ctx.scene, "NOT ENOUGH GOLD", "#ff8a8a");
      return;
    }
    if (run.towerSystem.upgradeTower(tower)) {
      run.gold -= tower.upgradeCost;
      ctx.state.gold = run.gold;
      emit(ctx, "gold_changed", run.gold);
      refreshHud(ctx);
      sfx(ctx.scene, "sfx_upgrade", 0.3);
      banner(ctx.scene, "TOWER UPGRADED", "#7fd8ff");
      emit(ctx, "tower_upgraded", tower, tower.type, tower.level);
      updateOverlay(ctx, tower);
    }
  };
  const doSell = () => {
    const refund = run.towerSystem.sellTower(tower);
    run.gold += refund;
    ctx.state.gold = run.gold;
    emit(ctx, "gold_changed", run.gold);
    refreshHud(ctx);
    sfx(ctx.scene, "sfx_click", 0.2);
    banner(ctx.scene, "SOLD + " + refund + "G", "#ffe47a");
    emit(ctx, "tower_sold", tower, tower.type, refund);
    if (upgradeOverlay) {
      try {
        upgradeOverlay.destroy();
      } catch {
      }
      upgradeOverlay = null;
    }
  };
  upgradeOverlay.setInteractive({ pixelSniff: false });
  upgradeOverlay.on("pointerdown", (pointer) => {
    const isSell = pointer.x > tower.x + 30;
    if (tower.level < 3 && !isSell) {
      doUpgrade();
    } else {
      doSell();
    }
  });
  ctx.scene.time.delayedCall(3e3, () => {
    if (upgradeOverlay) {
      try {
        upgradeOverlay.destroy();
      } catch {
      }
      upgradeOverlay = null;
    }
  });
}
function updateOverlay(ctx, tower) {
  if (!upgradeOverlay) return;
  if (tower.level < 3) {
    upgradeOverlay.setText(`UPGRADE (${tower.upgradeCost}G) | SELL (${Math.round(tower.cost * 0.5)}G)`);
  } else {
    upgradeOverlay.setText(`SELL (${Math.round(tower.cost * 0.5)}G)`);
  }
}
function startWave(ctx) {
  const run = runs.get(ctx);
  if (!run || run.over || run.waveSystem.waveInProgress) return;
  if (run.waveCounter >= run.waveSystem.totalWaves) return;
  run.waveCounter += 1;
  banner(ctx.scene, "WAVE " + run.waveCounter, "#ff9900");
  sfx(ctx.scene, "sfx_confirm", 0.4);
  run.waveSystem.startNextWave();
  refreshHud(ctx);
}
function tick(ctx, time, delta) {
  const run = runs.get(ctx);
  if (!run || run.over) return;
  drawHover(ctx, run);
  if (run.waveSystem.isWaveComplete()) {
    if (run.waveCounter >= run.waveSystem.totalWaves && run.lives > 0) {
      run.over = true;
      saveBest(ctx.state.score || 0);
      emit(ctx, "wave_cleared", run.waveCounter, 500);
      emit(ctx, "level_complete", 1, true);
      ctx.gameOver({ score: ctx.state.score, won: true, message: "All waves defended!" });
    } else if (run.waveCounter < run.waveSystem.totalWaves) {
      banner(ctx.scene, "WAVE " + run.waveCounter + " CLEARED +500G", "#7dffb0");
      run.gold += 500;
      ctx.state.gold = run.gold;
      ctx.state.score = (ctx.state.score || 0) + 500;
      run.waveSystem.waveInProgress = false;
      emit(ctx, "wave_cleared", run.waveCounter, 500);
      emit(ctx, "gold_changed", run.gold);
      refreshHud(ctx);
    }
  }
}
function applyKnobs(c) {
  const n = (v, lo, hi, d) => typeof v === "number" && isFinite(v) ? Math.min(hi, Math.max(lo, v)) : d;
  MAX_WAVES = Math.round(n(c.waves, 1, 8, MAX_WAVES));
  STARTING_GOLD = Math.round(n(c.startGold, 50, 1e3, STARTING_GOLD));
  STARTING_LIVES = Math.round(n(c.lives, 1, 50, STARTING_LIVES));
}

// conductor/skill_seeds/phaser__tower_defense__small/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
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
    this.load.image("tile_grass", "asset_manifest/assets/downloaded/tile_grass/towerDefense_tile024.png");
    this.load.image("tile_dirt_path", "asset_manifest/assets/downloaded/tile_dirt_path/towerDefense_tile050.png");
    this.load.image("tile_build_pad", "asset_manifest/assets/downloaded/tile_build_pad/towerDefense_tile038.png");
    this.load.image("tile_bush_a", "asset_manifest/assets/downloaded/tile_bush_a/towerDefense_tile130.png");
    this.load.image("tile_bush_b", "asset_manifest/assets/downloaded/tile_bush_b/towerDefense_tile131.png");
    this.load.image("tile_rock_a", "asset_manifest/assets/downloaded/tile_rock_a/towerDefense_tile135.png");
    this.load.image("tile_rock_b", "asset_manifest/assets/downloaded/tile_rock_b/towerDefense_tile136.png");
    this.load.image("tower_base", "asset_manifest/assets/downloaded/tower_base/towerDefense_tile181.png");
    this.load.image("turret_gun", "asset_manifest/assets/downloaded/turret_gun/towerDefense_tile203.png");
    this.load.image("turret_cannon", "asset_manifest/assets/downloaded/turret_cannon/towerDefense_tile205.png");
    this.load.image("turret_frost", "asset_manifest/assets/downloaded/turret_frost/towerDefense_tile206.png");
    this.load.image("enemy_green", "asset_manifest/assets/downloaded/enemy_green/towerDefense_tile245.png");
    this.load.image("enemy_red", "asset_manifest/assets/downloaded/enemy_red/towerDefense_tile246.png");
    this.load.image("enemy_brown", "asset_manifest/assets/downloaded/enemy_brown/towerDefense_tile247.png");
    this.load.image("enemy_grey", "asset_manifest/assets/downloaded/enemy_grey/towerDefense_tile248.png");
    this.load.image("enemy_tank_green", "asset_manifest/assets/downloaded/enemy_tank_green/towerDefense_tile268.png");
    this.load.image("enemy_tank_sand", "asset_manifest/assets/downloaded/enemy_tank_sand/towerDefense_tile269.png");
    this.load.image("tank_turret_green", "asset_manifest/assets/downloaded/tank_turret_green/towerDefense_tile249.png");
    this.load.image("tank_turret_sand", "asset_manifest/assets/downloaded/tank_turret_sand/towerDefense_tile250.png");
    this.load.image("enemy_boss", "asset_manifest/assets/downloaded/enemy_boss/towerDefense_tile271.png");
    this.load.image("projectile_bullet", "asset_manifest/assets/downloaded/projectile_bullet/towerDefense_tile272.png");
    this.load.image("projectile_shell", "asset_manifest/assets/downloaded/projectile_shell/towerDefense_tile274.png");
    this.load.image("projectile_rocket", "asset_manifest/assets/downloaded/projectile_rocket/towerDefense_tile251.png");
    this.load.image("explosion_1", "asset_manifest/assets/downloaded/explosion_1/towerDefense_tile019.png");
    this.load.image("explosion_2", "asset_manifest/assets/downloaded/explosion_2/towerDefense_tile020.png");
    this.load.image("explosion_3", "asset_manifest/assets/downloaded/explosion_3/towerDefense_tile021.png");
    this.load.image("fire_1", "asset_manifest/assets/downloaded/fire_1/towerDefense_tile295.png");
    this.load.image("fire_2", "asset_manifest/assets/downloaded/fire_2/towerDefense_tile296.png");
    this.load.image("fire_3", "asset_manifest/assets/downloaded/fire_3/towerDefense_tile297.png");
    this.load.image("fire_4", "asset_manifest/assets/downloaded/fire_4/towerDefense_tile298.png");
    this.load.audio("sfx_click", "asset_manifest/assets/downloaded/sfx_click/sfx_click_001.ogg");
    this.load.audio("sfx_confirm", "asset_manifest/assets/downloaded/sfx_confirm/sfx_confirm_001.ogg");
    this.load.audio("sfx_explode", "asset_manifest/assets/downloaded/sfx_explode/sfx_explode_001.ogg");
    this.load.audio("sfx_gold", "asset_manifest/assets/downloaded/sfx_gold/sfx_gold_001.ogg");
    this.load.audio("sfx_upgrade", "asset_manifest/assets/downloaded/sfx_upgrade/sfx_upgrade_001.ogg");
    this.load.audio("sfx_select", "asset_manifest/assets/downloaded/sfx_select/sfx_select_001.ogg");
  }
  create() {
    makeArtTextures(this);
    applyKnobs(this.cache.json.get("config") || {});
    this.anims.create({
      key: "explosion",
      frames: [
        { key: "explosion_1" },
        { key: "explosion_2" },
        { key: "explosion_3" }
      ],
      frameRate: 15,
      repeat: 0
    });
    this.anims.create({
      key: "fire",
      frames: [
        { key: "fire_1" },
        { key: "fire_2" },
        { key: "fire_3" },
        { key: "fire_4" }
      ],
      frameRate: 10,
      repeat: -1
    });
    this.scene.start("main_menu");
  }
  update() {
  }
};

// conductor/skill_seeds/phaser__tower_defense__small/units/integration_pass/integration_pass/scenes/MainMenuScene.ts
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
    const bg = this.add.tileSprite(0, 0, width, height, "grass_0").setOrigin(0, 0);
    this.tweens.add({ targets: bg, tilePositionY: -512, duration: 14e3, repeat: -1 });
    this.add.text(width / 2, height * 0.28, (this.cache.json.get("config") || {}).title || "BASTION ROAD", {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "60px",
      color: "#7fd8ff",
      stroke: "#0b0820",
      strokeThickness: 10
    }).setOrigin(0.5);
    this.add.text(width / 2, height * 0.38, "Defense the road against 8 waves of enemies", {
      fontFamily: "Arial, sans-serif",
      fontSize: "18px",
      color: "#ffffff",
      stroke: "#0b0820",
      strokeThickness: 4
    }).setOrigin(0.5);
    this.add.text(width / 2, height * 0.44, "Click build pads to place towers \u2022 Click towers to upgrade/sell", {
      fontFamily: "Arial, sans-serif",
      fontSize: "15px",
      color: "#c9d6e8",
      stroke: "#0b0820",
      strokeThickness: 3
    }).setOrigin(0.5);
    const prompt = this.add.text(width / 2, height * 0.52, "PRESS SPACE OR CLICK TO START", {
      fontFamily: "Arial, sans-serif",
      fontSize: "24px",
      color: "#ffe47a",
      stroke: "#0b0820",
      strokeThickness: 5
    }).setOrigin(0.5);
    this.tweens.add({ targets: prompt, alpha: 0.35, duration: 600, yoyo: true, repeat: -1 });
    this.add.text(width / 2, height - 12, "Arrow keys / WASD to pan  -   Click to place towers  -   Space to start wave", {
      fontFamily: "Arial, sans-serif",
      fontSize: "14px",
      color: "#c9d6e8",
      stroke: "#0b0820",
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

// conductor/skill_seeds/phaser__tower_defense__small/units/integration_pass/integration_pass/scenes/GameScene.ts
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

// conductor/skill_seeds/phaser__tower_defense__small/units/integration_pass/integration_pass/scenes/GameOverScene.ts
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
    this.add.tileSprite(0, 0, width, height, won ? "grass_0" : "path_0").setOrigin(0, 0).setAlpha(0.5);
    const head = data.message || (won ? "Sector Clear!" : "Game Over");
    this.add.text(width / 2, height * 0.28, head, {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "52px",
      color: won ? "#7dffb0" : "#ff8a8a",
      stroke: "#0b0820",
      strokeThickness: 9
    }).setOrigin(0.5);
    this.add.image(width / 2 - 60, height * 0.47, won ? "explosion_1" : "enemy_tank_green").setScale(won ? 1.4 : 1);
    this.add.text(width / 2 - 55, height * 0.47, "SCORE " + (data.score ?? 0), {
      fontFamily: "Arial, sans-serif",
      fontSize: "30px",
      color: "#ffe47a",
      stroke: "#0b0820",
      strokeThickness: 5
    }).setOrigin(0, 0.5);
    let best = 0;
    try {
      best = Number(localStorage.getItem("bastion_road_best")) || 0;
    } catch {
    }
    this.add.text(width / 2, height * 0.57, "BEST " + Math.max(best, data.score ?? 0), {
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
      this.input.once("pointerdown", go);
    });
  }
  update() {
  }
};

// conductor/skill_seeds/phaser__tower_defense__small/units/integration_pass/integration_pass/main.ts
var config = {
  type: Phaser8.AUTO,
  parent: "game",
  width: 960,
  height: 540,
  backgroundColor: "#2d5a27",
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
