var __defProp = Object.defineProperty;
var __defNormalProp = (obj, key, value) => key in obj ? __defProp(obj, key, { enumerable: true, configurable: true, writable: true, value }) : obj[key] = value;
var __publicField = (obj, key, value) => __defNormalProp(obj, typeof key !== "symbol" ? key + "" : key, value);

// conductor/skill_seeds/phaser__puzzle__small/units/integration_pass/integration_pass/main.ts
import Phaser6 from "phaser";

// conductor/skill_seeds/phaser__puzzle__small/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
import Phaser2 from "phaser";

// conductor/skill_seeds/phaser__puzzle__small/units/board_system/BoardSystem.ts
import Phaser from "phaser";
var BoardSystem = class {
  constructor(options = {}) {
    __publicField(this, "cols");
    __publicField(this, "rows");
    __publicField(this, "colors");
    __publicField(this, "tileSize");
    __publicField(this, "originX");
    __publicField(this, "originY");
    this.cols = options.cols ?? 8;
    this.rows = options.rows ?? 8;
    this.colors = options.colors ?? ["blue", "green", "grey", "purple", "red", "yellow"];
    this.tileSize = options.tileSize ?? 48;
    this.originX = options.originX ?? 96;
    this.originY = options.originY ?? 40;
  }
  randomColor() {
    return Phaser.Utils.Array.GetRandom(this.colors);
  }
  textureFor(color) {
    return "tile_" + color;
  }
  cellToPixel(x, y) {
    return {
      x: this.originX + x * this.tileSize + this.tileSize / 2,
      y: this.originY + y * this.tileSize + this.tileSize / 2
    };
  }
  pixelToCell(px, py) {
    return {
      x: Math.round((px - this.originX - this.tileSize / 2) / this.tileSize),
      y: Math.round((py - this.originY - this.tileSize / 2) / this.tileSize)
    };
  }
  isAdjacentTo(x1, y1, x2, y2) {
    const dx = Math.abs(x1 - x2);
    const dy = Math.abs(y1 - y2);
    return dx === 1 && dy === 0 || dx === 0 && dy === 1;
  }
  findMatches(grid) {
    const matches = [];
    const seen = /* @__PURE__ */ new Set();
    const rows = grid.length;
    const cols = grid[0]?.length ?? 0;
    const mark = (x, y) => {
      const k = x + "," + y;
      if (seen.has(k)) return false;
      seen.add(k);
      return true;
    };
    for (let y = 0; y < rows; y++) {
      let run = [];
      let runColor = null;
      for (let x = 0; x < cols; x++) {
        const c = grid[y][x];
        if (c && c === runColor && mark(x, y)) {
          run.push([x, y]);
        } else {
          if (run.length >= 3) matches.push({ cells: [...run], color: runColor, length: run.length });
          run = [];
          runColor = null;
          if (c && mark(x, y)) {
            runColor = c;
            run = [[x, y]];
          }
        }
      }
      if (run.length >= 3) matches.push({ cells: [...run], color: runColor, length: run.length });
    }
    seen.clear();
    for (let x = 0; x < cols; x++) {
      let run = [];
      let runColor = null;
      for (let y = 0; y < rows; y++) {
        const c = grid[y][x];
        if (c && c === runColor && mark(x, y)) {
          run.push([x, y]);
        } else {
          if (run.length >= 3) matches.push({ cells: [...run], color: runColor, length: run.length });
          run = [];
          runColor = null;
          if (c && mark(x, y)) {
            runColor = c;
            run = [[x, y]];
          }
        }
      }
      if (run.length >= 3) matches.push({ cells: [...run], color: runColor, length: run.length });
    }
    return matches;
  }
  hasLegalMove(grid) {
    const rows = grid.length;
    const cols = grid[0]?.length ?? 0;
    for (let y = 0; y < rows; y++) {
      for (let x = 0; x < cols; x++) {
        const c = grid[y][x];
        if (!c) continue;
        for (const [dx, dy] of [[-1, 0], [1, 0], [0, -1], [0, 1]]) {
          const nx = x + dx, ny = y + dy;
          if (nx < 0 || nx >= cols || ny < 0 || ny >= rows) continue;
          const nc = grid[ny][nx];
          if (!nc || nc === c) continue;
          const tmp = grid[y][x];
          grid[y][x] = grid[ny][nx];
          grid[ny][nx] = tmp;
          const ok = this.findMatches(grid).length > 0;
          grid[y][x] = tmp;
          grid[ny][nx] = tmp;
          if (ok) return true;
        }
      }
    }
    return false;
  }
  shuffleColors(grid) {
    const colors = [];
    for (let y = 0; y < grid.length; y++) {
      for (let x = 0; x < grid[y].length; x++) {
        if (grid[y][x]) colors.push(grid[y][x]);
      }
    }
    Phaser.Utils.Array.Shuffle(colors);
    let i = 0;
    for (let y = 0; y < grid.length; y++) {
      for (let x = 0; x < grid[y].length; x++) {
        if (grid[y][x] !== null) {
          grid[y][x] = colors[i++] ?? null;
        }
      }
    }
  }
  createFreshGrid() {
    const g = [];
    for (let y = 0; y < this.rows; y++) {
      const row = [];
      for (let x = 0; x < this.cols; x++) row.push(this.randomColor());
      g.push(row);
    }
    let tries = 0;
    while (this.findMatches(g).length > 0 && tries < 200) {
      for (let y = 0; y < this.rows; y++)
        for (let x = 0; x < this.cols; x++)
          g[y][x] = this.randomColor();
      tries++;
    }
    return g;
  }
  update() {
  }
};

// conductor/skill_seeds/phaser__puzzle__small/units/hud_ui_system/HudUiSystem.ts
var HudUiSystem = class {
  constructor(scene, options) {
    __publicField(this, "scene");
    __publicField(this, "board");
    __publicField(this, "matchEngine");
    __publicField(this, "width");
    __publicField(this, "height");
    __publicField(this, "scoreText");
    __publicField(this, "comboText");
    __publicField(this, "movesText");
    __publicField(this, "targetText");
    __publicField(this, "levelText");
    __publicField(this, "hintTween");
    __publicField(this, "boardX");
    __publicField(this, "boardW");
    this.scene = scene;
    this.board = options.board;
    this.matchEngine = options.matchEngine;
    this.width = options.width ?? scene.scale.width;
    this.height = options.height ?? scene.scale.height;
    this.boardX = options.board.originX ?? 96;
    this.boardW = (options.board.cols ?? 8) * (options.board.tileSize ?? 56);
    const style = { fontFamily: "Arial Black, Arial, sans-serif", fontSize: "22px", color: "#fff9e6", stroke: "#1a1a2e", strokeThickness: 5 };
    const smallStyle = { ...style, fontSize: "16px" };
    this.scoreText = scene.add.text(20, 20, "SCORE 0", style).setDepth(50);
    this.movesText = scene.add.text(20, 52, "MOVES 25", smallStyle).setDepth(50);
    this.targetText = scene.add.text(this.boardX + this.boardW + 20, 52, "TARGET 300", { ...smallStyle, align: "left" }).setDepth(50);
    this.levelText = scene.add.text(this.boardX + this.boardW + 20, 20, "LEVEL 1 / 5", { ...style, align: "left" }).setDepth(50);
    this.comboText = scene.add.text(this.width / 2, this.height * 0.2, "", { fontFamily: "Arial Black, Arial, sans-serif", fontSize: "48px", color: "#ffe47a", stroke: "#1a1a2e", strokeThickness: 8 }).setOrigin(0.5).setDepth(50);
    this.comboText.setVisible(false);
    this.hintTween = null;
  }
  updateHud(level, movesLeft, targetScore) {
    this.scoreText.setText("SCORE " + Math.floor(this.matchEngine.getScore()));
    this.movesText.setText("MOVES " + movesLeft);
    this.targetText.setText("TARGET " + targetScore);
    this.levelText.setText("LEVEL " + level + " / 5");
  }
  showCombo(combo) {
    if (combo > 1) {
      this.comboText.setText("COMBO x" + combo);
      this.comboText.setAlpha(0.7);
      this.comboText.setVisible(true);
      this.scene.tweens.add({ targets: this.comboText, alpha: 0, y: this.comboText.y - 40, duration: 600, onComplete: () => this.comboText.setVisible(false) });
      sfx(this.scene, "sfx_match", 0.15);
    }
  }
  showHint(glow) {
    glow.setVisible(true);
    if (this.hintTween) this.hintTween.stop();
    this.hintTween = this.scene.tweens.add({ targets: glow, alpha: [0.2, 0.8, 0.2], duration: 600, repeat: -1, yoyo: true });
  }
  hideHint(glow) {
    if (this.hintTween) {
      this.hintTween.stop();
      this.hintTween = null;
    }
    glow.setVisible(false);
  }
  update() {
  }
};
function sfx(scene, key, volume = 0.3) {
  if (scene.cache.audio.exists(key)) scene.sound.play(key, { volume });
}

// conductor/skill_seeds/phaser__puzzle__small/units/match_engine/MatchEngine.ts
var MatchEngine = class {
  constructor(scene, options) {
    __publicField(this, "board");
    __publicField(this, "scene");
    __publicField(this, "score");
    __publicField(this, "combo");
    __publicField(this, "comboTimer");
    this.scene = scene;
    this.board = options.board;
    this.score = 0;
    this.combo = 0;
    this.comboTimer = null;
  }
  classify(cells, color) {
    if (cells.length >= 5) return "line_bomb";
    if (cells.length === 4) return "blaster_row";
    if (cells.length === 3 && this.isLOrT(cells)) return "color_bomb";
    return "none";
  }
  isLOrT(cells) {
    const xs = [...new Set(cells.map((c) => c[0]))];
    const ys = [...new Set(cells.map((c) => c[1]))];
    if (xs.length === 2 && ys.length === 3) {
      const counts = xs.map((x) => cells.filter((c) => c[0] === x).length);
      return counts[0] === 2 && counts[1] === 1 || counts[0] === 1 && counts[1] === 2;
    }
    if (ys.length === 2 && xs.length === 3) {
      const counts = ys.map((y) => cells.filter((c) => c[1] === y).length);
      return counts[0] === 2 && counts[1] === 1 || counts[0] === 1 && counts[1] === 2;
    }
    return false;
  }
  scoreMatch(match) {
    let base = match.length * 10;
    if (match.special === "line_bomb") base = 100;
    else if (match.special === "color_bomb") base = 80;
    else if (match.special === "blaster_row") base = 40;
    const multiplier = 1 + this.combo * 0.1;
    return Math.round(base * multiplier);
  }
  bumpCombo() {
    if (this.comboTimer) this.comboTimer.remove(false);
    this.combo = Math.min(this.combo + 1, 8);
    this.comboTimer = this.scene.time.delayedCall(1500, () => {
      this.combo = 0;
      this.comboTimer = null;
    });
  }
  resetCombo() {
    if (this.comboTimer) {
      this.comboTimer.remove(false);
      this.comboTimer = null;
    }
    this.combo = 0;
  }
  addScore(points) {
    this.score += points;
  }
  getScore() {
    return this.score;
  }
  reset() {
    this.score = 0;
    this.resetCombo();
  }
  update() {
  }
};

// conductor/skill_seeds/phaser__puzzle__small/units/integration_pass/integration_pass/systems.ts
function createSystems(scene) {
  const sys = {};
  return sys;
}
var SIBLING_SCENES = {};

// conductor/skill_seeds/phaser__puzzle__small/units/integration_pass/integration_pass/glue.ts
var COLS = 8;
var ROWS = 8;
var TILE = 56;
var BOARD_X = 160;
var BOARD_Y = 70;
var TILE_SCALE = 1.4;
var LEVELS = 5;
var MOVE_LIMITS = [25, 22, 19, 17, 15];
var TARGET_SCORES = [300, 600, 1e3, 1600, 2400];
var runs = /* @__PURE__ */ new WeakMap();
var SWAP_DUR = 120;
var FALL_DUR = 180;
var CLEAR_DUR = 160;
var board = new BoardSystem({ cols: COLS, rows: ROWS, tileSize: TILE, originX: BOARD_X, originY: BOARD_Y });
function sfx2(scene, key, volume = 0.3) {
  if (scene.cache.audio.exists(key)) scene.sound.play(key, { volume });
}
function tween(scene, targets, props, duration) {
  return new Promise((res) => {
    let done = false;
    const finish = () => {
      if (!done) {
        done = true;
        res();
      }
    };
    setTimeout(finish, duration + 400);
    if (!targets || Object.keys(props).length === 0) {
      scene.time.delayedCall(duration, finish);
      return;
    }
    scene.tweens.add({ targets, ...props, duration, onComplete: finish, onStop: finish });
  });
}
function gridMatches(grid) {
  return board.findMatches(grid);
}
function isAdjacent(x1, y1, x2, y2) {
  const dx = Math.abs(x1 - x2), dy = Math.abs(y1 - y2);
  return dx === 1 && dy === 0 || dx === 0 && dy === 1;
}
async function setup(ctx) {
  const { scene, width, height } = ctx;
  scene.physics.world.setBounds(0, 0, width, height);
  scene.cameras.main.setBackgroundColor("#0a0a1a");
  const bg = scene.add.tileSprite(0, 0, width, height, "background").setOrigin(0).setDepth(-5);
  bg.setTintFill(657946, 657946, 986922, 986922);
  scene.tweens.add({ targets: bg, tilePositionY: -512, duration: 4e4, repeat: -1 });
  const boardW = COLS * TILE;
  const boardH = ROWS * TILE;
  const panel = scene.add.image(
    BOARD_X + boardW / 2,
    BOARD_Y + boardH / 2,
    "background"
  ).setDepth(-4).setDisplaySize(boardW + 12, boardH + 12).setTintFill(1513262).setAlpha(0.85);
  const topBand = scene.add.tileSprite(0, 0, width, BOARD_Y, "background").setOrigin(0, 0).setDepth(-4).setTintFill(657946).setAlpha(0.6);
  const engine = new MatchEngine(scene, { board });
  const hud = new HudUiSystem(scene, { board, matchEngine: engine });
  const tiles = [];
  const grid = board.createFreshGrid();
  for (let y = 0; y < ROWS; y++) {
    tiles[y] = [];
    for (let x = 0; x < COLS; x++) {
      const p = board.cellToPixel(x, y);
      const c = grid[y][x];
      const img = scene.add.image(p.x, p.y, board.textureFor(c)).setDepth(5).setScale(TILE_SCALE).setAlpha(0);
      scene.tweens.add({ targets: img, scale: TILE_SCALE, alpha: 1, duration: 120, delay: (x + y) * 10, ease: "Back.out" });
      tiles[y][x] = img;
    }
  }
  const hintGlow = scene.add.image(0, 0, "tile_yellow").setDepth(8).setDisplaySize(TILE - 4, TILE - 4).setTintFill(16776960).setAlpha(0.25).setVisible(false);
  scene.tweens.add({
    targets: hintGlow,
    alpha: [0.25, 0.75, 0.25],
    duration: 600,
    repeat: -1,
    yoyo: true
  });
  const run = {
    scene,
    board,
    engine,
    hud,
    tiles,
    grid,
    level: 1,
    movesLeft: MOVE_LIMITS[0],
    targetScore: TARGET_SCORES[0],
    selected: null,
    hintGlow,
    idleSince: 0,
    cascade: false,
    over: false
  };
  runs.set(ctx, run);
  ctx.state.score = 0;
  hud.updateHud(run.level, run.movesLeft, run.targetScore);
  engine.reset();
  scene.input.on("pointerdown", (ptr) => onPointerDown(ctx, ptr));
}
function onPointerDown(ctx, ptr) {
  const run = runs.get(ctx);
  if (!run || run.over || run.cascade) return;
  const { board: board2, tiles, grid } = run;
  if (ptr.x < BOARD_X || ptr.x >= BOARD_X + COLS * TILE || ptr.y < BOARD_Y || ptr.y >= BOARD_Y + ROWS * TILE) {
    if (run.hintGlow) run.hintGlow.setVisible(false);
    return;
  }
  const cell = board2.pixelToCell(ptr.x, ptr.y);
  if (cell.x < 0 || cell.x >= COLS || cell.y < 0 || cell.y >= ROWS) return;
  if (!grid[cell.y][cell.x]) return;
  sfx2(ctx.scene, "sfx_select", 0.18);
  if (run.selected && run.selected.x === cell.x && run.selected.y === cell.y) {
    run.selected.sprite.setTint(16777215);
    run.selected = null;
  } else if (run.selected && isAdjacent(run.selected.x, run.selected.y, cell.x, cell.y)) {
    const sx = run.selected.x, sy = run.selected.y;
    clearSelection(run);
    swapTiles(ctx, sx, sy, cell.x, cell.y);
  } else {
    if (run.selected) run.selected.sprite.setTint(16777215);
    run.selected = { x: cell.x, y: cell.y, sprite: tiles[cell.y][cell.x] };
    tiles[cell.y][cell.x].setTint(16776960);
  }
  run.idleSince = ctx.scene.time.now;
}
function clearSelection(run) {
  if (run.selected) {
    run.selected.sprite.setTint(16777215);
    run.selected = null;
  }
}
async function swapTiles(ctx, x1, y1, x2, y2) {
  const run = runs.get(ctx);
  run.cascade = true;
  const { scene, board: board2, tiles, grid } = run;
  const p1 = board2.cellToPixel(x1, y1);
  const p2 = board2.cellToPixel(x2, y2);
  const s1 = tiles[y1][x1];
  const s2 = tiles[y2][x2];
  tiles[y1][x1] = s2;
  tiles[y2][x2] = s1;
  const tmpC = grid[y1][x1];
  grid[y1][x1] = grid[y2][x2];
  grid[y2][x2] = tmpC;
  scene.tweens.add({ targets: [s1, s2], x: [p2.x, p1.x], y: [p2.y, p1.y], duration: SWAP_DUR, ease: "Power2" });
  await tween(scene, s1, {}, SWAP_DUR + 10);
  sfx2(scene, "sfx_select", 0.12);
  const ms = gridMatches(run.grid);
  if (ms.length === 0) {
    tiles[y1][x1] = s1;
    tiles[y2][x2] = s2;
    const tmpC2 = grid[y1][x1];
    grid[y1][x1] = grid[y2][x2];
    grid[y2][x2] = tmpC2;
    scene.tweens.add({ targets: [s1, s2], x: [p1.x, p2.x], y: [p1.y, p2.y], duration: SWAP_DUR, ease: "Power2" });
    await tween(scene, s1, {}, SWAP_DUR + 10);
    run.cascade = false;
    return;
  }
  if (!run.over) {
    run.movesLeft -= 1;
  }
  run.hud.updateHud(run.level, run.movesLeft, run.targetScore);
  ctx.state.score = run.engine.getScore();
  await processCascade(ctx);
  run.hud.updateHud(run.level, run.movesLeft, run.targetScore);
  ctx.state.score = run.engine.getScore();
  if (!run.over) {
    checkWinLose(ctx);
  }
}
async function processCascade(ctx) {
  const run = runs.get(ctx);
  if (!run) return;
  try {
    for (let step = 0; step < 30 && !run.over; step++) {
      const ms = gridMatches(run.grid);
      if (ms.length === 0) break;
      await doMatchClear(ctx, ms);
      await dropTiles(ctx);
      await refillTiles(ctx);
    }
  } catch (e) {
    console.error("[glue] cascade failed", e);
  } finally {
    run.cascade = false;
  }
}
async function doMatchClear(ctx, matches) {
  const run = runs.get(ctx);
  const { scene, tiles, grid, engine } = run;
  const clearCells = /* @__PURE__ */ new Set();
  const matchInfos = [];
  for (const m of matches) {
    const special = engine.classify(m.cells, m.color);
    matchInfos.push({ ...m, special });
    for (const [x, y] of m.cells) {
      clearCells.add(x + "," + y);
    }
  }
  let totalScore = 0;
  for (const mi of matchInfos) {
    const matchInfo = { cells: mi.cells, color: mi.color, length: mi.length, special: mi.special };
    totalScore += engine.scoreMatch(matchInfo);
  }
  engine.addScore(totalScore);
  run.hud.showCombo(engine.combo > 1 ? engine.combo : 1);
  const promises = [];
  for (const key of clearCells) {
    const [x, y] = key.split(",").map(Number);
    const sp = tiles[y][x];
    if (sp) {
      promises.push(tween(scene, sp, { alpha: 0, scale: 0.1 }, CLEAR_DUR));
      boom(scene, sp.x, sp.y, 16776960);
    }
  }
  await Promise.all(promises);
  sfx2(scene, "sfx_match", 0.2);
  for (const key of clearCells) {
    const [x, y] = key.split(",").map(Number);
    if (tiles[y][x]) {
      tiles[y][x].destroy();
      tiles[y][x] = null;
    }
    grid[y][x] = null;
  }
  for (const mi of matchInfos) {
    if (mi.special === "line_bomb") {
      const ry = Math.floor(Math.random() * ROWS);
      for (let x = 0; x < COLS; x++) {
        if (grid[ry][x]) {
          if (tiles[ry][x]) {
            tiles[ry][x].destroy();
            tiles[ry][x] = null;
          }
          grid[ry][x] = null;
        }
      }
    } else if (mi.special === "color_bomb") {
      for (let y = 0; y < ROWS; y++) {
        for (let x = 0; x < COLS; x++) {
          if (grid[y][x] === mi.color) {
            if (tiles[y][x]) {
              tiles[y][x].destroy();
              tiles[y][x] = null;
            }
            grid[y][x] = null;
          }
        }
      }
    }
  }
  engine.bumpCombo();
}
async function dropTiles(ctx) {
  const run = runs.get(ctx);
  const { scene, tiles, grid } = run;
  sfx2(scene, "sfx_drop", 0.15);
  const tweens = [];
  for (let x = 0; x < COLS; x++) {
    let writeY = ROWS - 1;
    for (let y = ROWS - 1; y >= 0; y--) {
      if (grid[y][x] && tiles[y][x]) {
        if (y !== writeY) {
          tiles[writeY][x] = tiles[y][x];
          tiles[y][x] = null;
          grid[writeY][x] = grid[y][x];
          grid[y][x] = null;
          const px = run.board.cellToPixel(x, writeY);
          tweens.push(tween(scene, tiles[writeY][x], { x: px.x, y: px.y }, FALL_DUR));
        }
        writeY--;
      }
    }
    for (let y = writeY; y >= 0; y--) {
      grid[y][x] = null;
      tiles[y][x] = null;
    }
  }
  await Promise.all(tweens);
}
async function refillTiles(ctx) {
  const run = runs.get(ctx);
  const { scene, tiles, grid } = run;
  const tweens = [];
  for (let x = 0; x < COLS; x++) {
    for (let y = 0; y < ROWS; y++) {
      if (!grid[y][x]) {
        const c = run.board.randomColor();
        grid[y][x] = c;
        const px = run.board.cellToPixel(x, y);
        const img = scene.add.image(px.x, px.y - TILE * 3, run.board.textureFor(c)).setDepth(5).setScale(TILE_SCALE);
        tiles[y][x] = img;
        tweens.push(tween(scene, img, { x: px.x, y: px.y }, FALL_DUR));
      }
    }
  }
  await Promise.all(tweens);
  sfx2(scene, "sfx_drop", 0.15);
}
function boom(scene, x, y, color) {
  const p = scene.add.image(x, y, "particle").setDepth(20).setScale(0.6).setTintFill(color);
  scene.tweens.add({ targets: p, scale: 1.2, alpha: 0, duration: 400, ease: "Back.out", onComplete: () => p.destroy() });
}
function checkWinLose(ctx) {
  const run = runs.get(ctx);
  if (run.cascade) return;
  const score = Math.floor(run.engine.getScore());
  ctx.state.score = score;
  if (score >= run.targetScore) {
    sfx2(ctx.scene, "sfx_win", 0.5);
    run.over = true;
    if (run.level >= LEVELS) {
      saveBest(ctx, score);
      ctx.gameOver({ score, won: true, message: "GEM CASCADE!\nAll levels cleared!" });
    } else {
      run.level += 1;
      run.movesLeft = MOVE_LIMITS[run.level - 1];
      run.targetScore = TARGET_SCORES[run.level - 1];
      run.hud.updateHud(run.level, run.movesLeft, run.targetScore);
      banner(ctx.scene, "LEVEL " + run.level, "#7dffb0");
      ctx.scene.time.delayedCall(1200, () => {
        run.over = false;
      });
    }
    return;
  }
  if (run.movesLeft <= 0) {
    saveBest(ctx, score);
    run.over = true;
    ctx.gameOver({ score, won: false, message: "Out of moves!" });
    sfx2(ctx.scene, "sfx_lose", 0.5);
  }
}
function saveBest(ctx, score) {
  try {
    const best = Number(localStorage.getItem("gem_cascade_best")) || 0;
    if (score > best) localStorage.setItem("gem_cascade_best", String(score));
  } catch {
  }
}
function banner(scene, text, color = "#ffd83d") {
  const { width, height } = scene.scale;
  const t = scene.add.text(width / 2, height * 0.38, text, {
    fontFamily: "Arial Black, Arial, sans-serif",
    fontSize: "48px",
    color,
    stroke: "#0a0a1a",
    strokeThickness: 10
  }).setOrigin(0.5).setDepth(40).setAlpha(0);
  scene.tweens.add({ targets: t, alpha: 1, yoyo: true, hold: 700, duration: 250, onComplete: () => t.destroy() });
}
function findHint(ctx) {
  const run = runs.get(ctx);
  if (!run || !run.hintGlow) return null;
  const { grid } = run;
  for (let y = 0; y < ROWS; y++) {
    for (let x = 0; x < COLS; x++) {
      const c = grid[y][x];
      if (!c) continue;
      for (const [dx, dy] of [[-1, 0], [1, 0], [0, -1], [0, 1]]) {
        const nx = x + dx, ny = y + dy;
        if (nx < 0 || nx >= COLS || ny < 0 || ny >= ROWS) continue;
        const nc = grid[ny][nx];
        if (!nc || nc === c) continue;
        const tmp = grid[y][x];
        grid[y][x] = grid[ny][nx];
        grid[ny][nx] = tmp;
        const hasMatch = gridMatches(grid).length > 0;
        grid[y][x] = tmp;
        grid[ny][nx] = nc;
        if (hasMatch) return { x: nx, y: ny };
      }
    }
  }
  return null;
}
function tick(ctx, time, delta) {
  const run = runs.get(ctx);
  if (!run || run.over || run.cascade) return;
  if (time - run.idleSince > 5e3 && !run.selected) {
    const hint = findHint(ctx);
    if (hint && run.hintGlow) {
      const p = run.board.cellToPixel(hint.x, hint.y);
      run.hintGlow.setPosition(p.x, p.y).setVisible(true);
    }
  }
  ctx.state.score = Math.floor(run.engine.getScore());
}
function applyKnobs(c) {
  const n = (v, lo, hi, d) => typeof v === "number" && isFinite(v) ? Math.min(hi, Math.max(lo, v)) : d;
  LEVELS = Math.round(n(c.levels, 1, 5, LEVELS));
  const move = c.difficulty === "easy" ? 4 : c.difficulty === "hard" ? -3 : 0;
  for (let i = 0; i < MOVE_LIMITS.length; i++) MOVE_LIMITS[i] = Math.max(5, MOVE_LIMITS[i] + move);
}

// conductor/skill_seeds/phaser__puzzle__small/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
var PreloaderScene = class extends Phaser2.Scene {
  constructor() {
    super("preloader");
  }
  preload() {
    this.load.json("config", "asset_manifest/config.json");
    const { width, height } = this.scale;
    const bar = this.add.rectangle(width / 2 - 150, height / 2, 4, 16, 16767037).setOrigin(0, 0.5);
    this.add.rectangle(width / 2, height / 2, 304, 20).setStrokeStyle(2, 16777215);
    this.load.on("progress", (p) => {
      bar.width = 4 + 296 * p;
    });
    this.load.on("loaderror", (f) => console.warn("[preloader] missing asset", f && f.key));
    this.load.image("tile_blue", "asset_manifest/assets/downloaded/tile_blue/element_blue_square.png");
    this.load.image("tile_green", "asset_manifest/assets/downloaded/tile_green/element_green_square.png");
    this.load.image("tile_grey", "asset_manifest/assets/downloaded/tile_grey/element_grey_square.png");
    this.load.image("tile_purple", "asset_manifest/assets/downloaded/tile_purple/element_purple_square.png");
    this.load.image("tile_red", "asset_manifest/assets/downloaded/tile_red/element_red_square.png");
    this.load.image("tile_yellow", "asset_manifest/assets/downloaded/tile_yellow/element_yellow_square.png");
    this.load.image("background", "asset_manifest/assets/downloaded/background/hud_board_bg.png");
    this.load.image("particle", "asset_manifest/assets/downloaded/particle/particleStar.png");
    this.load.audio("sfx_match", "asset_manifest/assets/downloaded/sfx_match/pluck_001.ogg");
    this.load.audio("sfx_drop", "asset_manifest/assets/downloaded/sfx_drop/drop_001.ogg");
    this.load.audio("sfx_select", "asset_manifest/assets/downloaded/sfx_select/select_003.ogg");
    this.load.audio("sfx_win", "asset_manifest/assets/downloaded/sfx_win/confirmation_002.ogg");
    this.load.audio("sfx_lose", "asset_manifest/assets/downloaded/sfx_lose/error_006.ogg");
  }
  create() {
    applyKnobs(this.cache.json.get("config") || {});
    this.scene.start("main_menu");
  }
  update() {
  }
};

// conductor/skill_seeds/phaser__puzzle__small/units/integration_pass/integration_pass/scenes/MainMenuScene.ts
import Phaser3 from "phaser";
var MainMenuScene = class extends Phaser3.Scene {
  constructor() {
    super("main_menu");
  }
  preload() {
  }
  create() {
    const { width, height } = this.scale;
    this.cameras.main.setBackgroundColor("#0a0a1a");
    const bg = this.add.tileSprite(0, 0, width, height, "background").setOrigin(0, 0).setDepth(-5);
    bg.setTintFill(657946, 657946, 986922, 986922);
    this.tweens.add({ targets: bg, tilePositionY: -512, duration: 4e4, repeat: -1 });
    const keys = ["tile_blue", "tile_green", "tile_grey", "tile_purple", "tile_red", "tile_yellow"];
    keys.forEach((key, i) => {
      const img = this.add.image(width / 2 + (i - (keys.length - 1) / 2) * 64, height * 0.6, key).setScale(1.1);
      this.tweens.add({ targets: img, y: img.y - 8, duration: 700, delay: i * 110, yoyo: true, repeat: -1, ease: "Sine.inOut" });
    });
    this.add.text(width / 2, height * 0.26, (this.cache.json.get("config") || {}).title || "GEM CASCADE", {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "64px",
      color: "#ffd83d",
      stroke: "#0a0a1a",
      strokeThickness: 10
    }).setOrigin(0.5);
    this.add.text(width / 2, height * 0.38, "Swap adjacent gems to clear lines of three", {
      fontFamily: "Arial, sans-serif",
      fontSize: "22px",
      color: "#ffffff",
      stroke: "#0a0a1a",
      strokeThickness: 4
    }).setOrigin(0.5);
    this.add.text(width / 2, height * 0.44, "4 in a row = blaster   L/T shape = colour bomb   5 in a row = line bomb", {
      fontFamily: "Arial, sans-serif",
      fontSize: "16px",
      color: "#d4b86a",
      stroke: "#0a0a1a",
      strokeThickness: 3
    }).setOrigin(0.5);
    const prompt = this.add.text(width / 2, height * 0.76, "CLICK OR PRESS SPACE / ENTER TO START", {
      fontFamily: "Arial, sans-serif",
      fontSize: "24px",
      color: "#7fd8ff",
      stroke: "#0a0a1a",
      strokeThickness: 5
    }).setOrigin(0.5);
    this.tweens.add({ targets: prompt, alpha: 0.35, duration: 600, yoyo: true, repeat: -1 });
    this.add.text(width / 2, height - 16, "Mouse or touch to drag swaps   -   Click gems to swap with neighbour", {
      fontFamily: "Arial, sans-serif",
      fontSize: "14px",
      color: "#8a94b8",
      stroke: "#0a0a1a",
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

// conductor/skill_seeds/phaser__puzzle__small/units/integration_pass/integration_pass/scenes/GameScene.ts
import Phaser4 from "phaser";
var OVERLAYS = [];
var GameScene = class extends Phaser4.Scene {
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
      if (!s || s.sys.settings.status >= Phaser4.Scenes.RUNNING) return res();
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

// conductor/skill_seeds/phaser__puzzle__small/units/integration_pass/integration_pass/scenes/GameOverScene.ts
import Phaser5 from "phaser";
var GameOverScene = class extends Phaser5.Scene {
  constructor() {
    super("game_over");
  }
  preload() {
  }
  create(data = {}) {
    const { width, height } = this.scale;
    const won = Boolean(data.won);
    this.cameras.main.setBackgroundColor("#0a0a1a");
    const bg = this.add.tileSprite(0, 0, width, height, "background").setOrigin(0, 0).setDepth(-5);
    bg.setTintFill(657946, 657946, 986922, 986922);
    this.tweens.add({ targets: bg, tilePositionY: -512, duration: 4e4, repeat: -1 });
    const head = data.message || (won ? "Level Cleared!" : "Game Over");
    this.add.text(width / 2, height * 0.3, head, {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "52px",
      color: won ? "#7fd8ff" : "#ff8a8a",
      stroke: "#0a0a1a",
      strokeThickness: 9
    }).setOrigin(0.5);
    const keys = ["tile_blue", "tile_green", "tile_grey", "tile_purple", "tile_red", "tile_yellow"];
    const gw = 5, gh = 2;
    for (let gy = 0; gy < gh; gy++) {
      for (let gx = 0; gx < gw; gx++) {
        this.add.image(40 + gx * 56 + 28, height - 100 + gy * 56 + 28, keys[(gx + gy * 2) % 6]).setScale(1.4).setDepth(-3);
        this.add.image(width - 40 - gx * 56 - 28, height - 100 + gy * 56 + 28, keys[(gx + gy * 2 + 3) % 6]).setScale(1.4).setDepth(-3);
      }
    }
    this.add.text(width / 2, height * 0.62, "SCORE " + (data.score ?? 0), {
      fontFamily: "Arial, sans-serif",
      fontSize: "30px",
      color: "#ffd83d",
      stroke: "#0a0a1a",
      strokeThickness: 5
    }).setOrigin(0.5);
    let best = 0;
    try {
      best = Number(localStorage.getItem("gem_cascade_best")) || 0;
    } catch {
    }
    if (data.score) {
      try {
        if (data.score > best) localStorage.setItem("gem_cascade_best", String(data.score));
      } catch {
      }
    }
    this.add.text(width / 2, height * 0.7, "BEST " + Math.max(best, data.score ?? 0), {
      fontFamily: "Arial, sans-serif",
      fontSize: "18px",
      color: "#8a94b8",
      stroke: "#0a0a1a",
      strokeThickness: 3
    }).setOrigin(0.5);
    const prompt = this.add.text(width / 2, height * 0.82, "PRESS SPACE OR CLICK TO CONTINUE", {
      fontFamily: "Arial, sans-serif",
      fontSize: "20px",
      color: "#ffffff",
      stroke: "#0a0a1a",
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

// conductor/skill_seeds/phaser__puzzle__small/units/integration_pass/integration_pass/main.ts
var config = {
  type: Phaser6.AUTO,
  parent: "game",
  width: 960,
  height: 540,
  backgroundColor: "#0a0a1a",
  pixelArt: true,
  physics: { default: "arcade", arcade: { gravity: { x: 0, y: 0 }, debug: false } },
  scale: { mode: Phaser6.Scale.FIT, autoCenter: Phaser6.Scale.CENTER_BOTH },
  scene: [PreloaderScene, MainMenuScene, GameScene, GameOverScene]
};
var game = new Phaser6.Game(config);
window.game = game;
var main_default = game;
export {
  main_default as default
};
