import Phaser from 'phaser';
import {
  BoardSystem, MatchEngine, HudUiSystem,
  type TileColor,
} from './systems';
import type { GameContext } from './scenes/GameScene';

const COLS = 8;
const ROWS = 8;
const TILE = 56;
const BOARD_X = 256;                                     // centred: 960 - 8 * 56 = 512, split evenly
const BOARD_Y = 64;
const TILE_SCALE = 1;                                    // gem textures are drawn at display size (48px in a 56px cell)
const GEM_TINT: Record<string, number> = { blue: 0x3fa9ff, green: 0x3ddc84, grey: 0xc3cde0, purple: 0xb36bff, red: 0xff4d6d, yellow: 0xffd83d };
let LEVELS = 5;
const MOVE_LIMITS = [25, 22, 19, 17, 15];
const TARGET_SCORES = [300, 600, 1000, 1600, 2400];

interface Run {
  scene: Phaser.Scene;
  board: BoardSystem;
  engine: MatchEngine;
  hud: HudUiSystem;
  tiles: (Phaser.GameObjects.Image | null)[][];
  grid: (TileColor | null)[][];
  level: number;
  movesLeft: number;
  targetScore: number;
  selected: { x: number; y: number; sprite: Phaser.GameObjects.Image } | null;
  ring: Phaser.GameObjects.Image;
  hintGlow: Phaser.GameObjects.Image | null;
  idleSince: number;
  cascade: boolean;
  over: boolean;
}

const runs = new WeakMap<GameContext, Run>();

const SWAP_DUR = 120;
const FALL_DUR = 180;
const CLEAR_DUR = 160;

// Shared board instance for the util logic (no scene required).
const board = new BoardSystem({ cols: COLS, rows: ROWS, tileSize: TILE, originX: BOARD_X, originY: BOARD_Y });

// A little push on both gems of a swap: they swell and settle, so the move reads as physical.
function punch(scene: Phaser.Scene, a: Phaser.GameObjects.Image, b: Phaser.GameObjects.Image): void {
  scene.tweens.add({ targets: [a, b], scale: TILE_SCALE * 1.16, duration: SWAP_DUR / 2, yoyo: true, ease: 'Sine.easeInOut' });
}

function sfx(scene: Phaser.Scene, key: string, volume = 0.3): void {
  if (scene.cache.audio.exists(key)) scene.sound.play(key, { volume });
}

// Every await in a cascade must settle, or the input lock never clears: a
// tween whose target is destroyed or that gets stopped (level reset) never
// fires onComplete. Resolve on complete OR stop, with a safety timer.
function tween(scene: Phaser.Scene, targets: any, props: any, duration: number): Promise<void> {
  return new Promise(res => {
    let done = false;
    const finish = () => { if (!done) { done = true; res(); } };
    setTimeout(finish, duration + 400);
    if (!targets || Object.keys(props).length === 0) {
      scene.time.delayedCall(duration, finish);
      return;
    }
    scene.tweens.add({ targets, ...props, duration, onComplete: finish, onStop: finish });
  });
}

function gridMatches(grid: (TileColor | null)[][]): { cells: [number, number][]; color: TileColor; length: number }[] {
  return board.findMatches(grid);
}

function isAdjacent(x1: number, y1: number, x2: number, y2: number): boolean {
  const dx = Math.abs(x1 - x2), dy = Math.abs(y1 - y2);
  return (dx === 1 && dy === 0) || (dx === 0 && dy === 1);
}

export async function setup(ctx: GameContext): Promise<void> {
  const { scene, width, height } = ctx;
  scene.physics.world.setBounds(0, 0, width, height);
  scene.cameras.main.setBackgroundColor('#0a0a1a');
  scene.add.image(0, 0, 'puz_bg').setOrigin(0).setDepth(-10);
  // Sparkles drifting up behind the board.
  scene.add.particles(0, 0, 'particle', {
    x: { min: 0, max: width }, y: { min: height * 0.55, max: height + 20 }, lifespan: 7000,
    speedY: { min: -24, max: -58 }, speedX: { min: -8, max: 8 }, scale: { min: 0.08, max: 0.22 },
    alpha: { start: 0.45, end: 0 }, tint: [0x7fd8ff, 0xffd83d, 0xb36bff], frequency: 240, blendMode: 'ADD',
  }).setDepth(-9);

  // Board: a framed panel (gold rim, soft shadow) with a dark cell behind every gem, checkerboard-tinted.
  const boardW = COLS * TILE;
  const boardH = ROWS * TILE;
  const panel = scene.add.graphics().setDepth(-4);
  panel.fillStyle(0x000000, 0.35).fillRoundedRect(BOARD_X - 12, BOARD_Y - 8, boardW + 32, boardH + 32, 22);
  panel.fillStyle(0x0c1636, 0.94).fillRoundedRect(BOARD_X - 16, BOARD_Y - 16, boardW + 32, boardH + 32, 18);
  panel.lineStyle(3, 0xffd83d, 0.7).strokeRoundedRect(BOARD_X - 16, BOARD_Y - 16, boardW + 32, boardH + 32, 18);
  panel.lineStyle(1, 0xffffff, 0.12).strokeRoundedRect(BOARD_X - 10, BOARD_Y - 10, boardW + 20, boardH + 20, 13);
  const cells = scene.add.graphics().setDepth(-3);
  for (let y = 0; y < ROWS; y++) for (let x = 0; x < COLS; x++) {
    const px = BOARD_X + x * TILE + 3, py = BOARD_Y + y * TILE + 3, sz = TILE - 6;
    cells.fillStyle((x + y) % 2 ? 0x18224a : 0x1d2a5c, 1).fillRoundedRect(px, py, sz, sz, 9);
    cells.fillStyle(0xffffff, 0.06).fillRoundedRect(px + 2, py + 2, sz - 4, 7, 5);
  }

  // Manual classes: the pipeline does not build these, the glue must.
  const engine = new MatchEngine(scene, { board: board });
  const hud = new HudUiSystem(scene, { board: board, matchEngine: engine });

  const tiles: (Phaser.GameObjects.Image | null)[][] = [];
  const grid: (TileColor | null)[][] = board.createFreshGrid();

  for (let y = 0; y < ROWS; y++) {
    tiles[y] = [];
    for (let x = 0; x < COLS; x++) {
      const p = board.cellToPixel(x, y);
      const c = grid[y][x]!;
      const img = scene.add.image(p.x, p.y, board.textureFor(c)).setDepth(5).setScale(TILE_SCALE).setAlpha(0);
      scene.tweens.add({ targets: img, scale: TILE_SCALE, alpha: 1, duration: 120, delay: (x + y) * 10, ease: 'Back.out' });
      tiles[y][x] = img;
    }
  }

  // Hint: a green ring around a playable gem, pulsing.
  const hintGlow = scene.add.image(0, 0, 'select_ring').setDepth(8).setTint(0x7dffb0).setVisible(false);
  scene.tweens.add({ targets: hintGlow, alpha: [0.3, 1, 0.3], duration: 700, repeat: -1 });
  // Selection: a white ring that breathes around the chosen gem.
  const ring = scene.add.image(0, 0, 'select_ring').setDepth(9).setVisible(false);
  scene.tweens.add({ targets: ring, scale: 1.14, duration: 420, yoyo: true, repeat: -1, ease: 'Sine.easeInOut' });

  const run: Run = {
    scene, board, engine, hud, tiles, grid,
    level: 1, movesLeft: MOVE_LIMITS[0], targetScore: TARGET_SCORES[0],
    selected: null, ring, hintGlow, idleSince: 0, cascade: false, over: false,
  };
  runs.set(ctx, run);
  ctx.state.score = 0;
  hud.updateHud(run.level, run.movesLeft, run.targetScore);
  engine.reset();

  scene.input.on('pointerdown', (ptr: Phaser.Input.Pointer) => onPointerDown(ctx, ptr));
}

function onPointerDown(ctx: GameContext, ptr: Phaser.Input.Pointer): void {
  const run = runs.get(ctx);
  if (!run || run.over || run.cascade) return;
  const { board, tiles, grid } = run;
  if (ptr.x < BOARD_X || ptr.x >= BOARD_X + COLS * TILE || ptr.y < BOARD_Y || ptr.y >= BOARD_Y + ROWS * TILE) {
    if (run.hintGlow) run.hintGlow.setVisible(false);
    return;
  }
  const cell = board.pixelToCell(ptr.x, ptr.y);
  if (cell.x < 0 || cell.x >= COLS || cell.y < 0 || cell.y >= ROWS) return;
  if (!grid[cell.y][cell.x]) return;
  sfx(ctx.scene, 'sfx_select', 0.18);
  if (run.selected && run.selected.x === cell.x && run.selected.y === cell.y) {
    clearSelection(run);
  } else if (run.selected && isAdjacent(run.selected.x, run.selected.y, cell.x, cell.y)) {
    const sx = run.selected.x, sy = run.selected.y;
    clearSelection(run);
    swapTiles(ctx, sx, sy, cell.x, cell.y);
  } else {
    run.selected = { x: cell.x, y: cell.y, sprite: tiles[cell.y][cell.x]! };
    const p = board.cellToPixel(cell.x, cell.y);
    run.ring.setPosition(p.x, p.y).setVisible(true);
  }
  run.idleSince = ctx.scene.time.now;
}

function clearSelection(run: Run): void {
  run.ring.setVisible(false);
  run.selected = null;
}

async function swapTiles(ctx: GameContext, x1: number, y1: number, x2: number, y2: number): Promise<void> {
  const run = runs.get(ctx)!;
  run.cascade = true;
  const { scene, board, tiles, grid } = run;
  const p1 = board.cellToPixel(x1, y1);
  const p2 = board.cellToPixel(x2, y2);
  const s1 = tiles[y1][x1]!;
  const s2 = tiles[y2][x2]!;
  // swap sprite refs
  tiles[y1][x1] = s2;
  tiles[y2][x2] = s1;
  // swap grid colors
  const tmpC = grid[y1][x1];
  grid[y1][x1] = grid[y2][x2];
  grid[y2][x2] = tmpC;
  // animate
  scene.tweens.add({ targets: [s1, s2], x: [p2.x, p1.x], y: [p2.y, p1.y], duration: SWAP_DUR, ease: 'Back.easeInOut' });
  punch(scene, s1, s2);
  await tween(scene, s1, {}, SWAP_DUR + 10);
  sfx(scene, 'sfx_select', 0.12);

  // check if swap made a match
  const ms = gridMatches(run.grid);
  if (ms.length === 0) {
    // swap back
    tiles[y1][x1] = s1;
    tiles[y2][x2] = s2;
    const tmpC2 = grid[y1][x1];
    grid[y1][x1] = grid[y2][x2];
    grid[y2][x2] = tmpC2;
    scene.tweens.add({ targets: [s1, s2], x: [p1.x, p2.x], y: [p1.y, p2.y], duration: SWAP_DUR, ease: 'Back.easeInOut' });
    punch(scene, s1, s2);
    await tween(scene, s1, {}, SWAP_DUR + 10);
    run.cascade = false;
    return;
  }

  // valid swap - consume a move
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

async function processCascade(ctx: GameContext): Promise<void> {
  const run = runs.get(ctx);
  if (!run) return;
  // Loop, not recursion, and always release the input lock, whatever throws.
  try {
    for (let step = 0; step < 30 && !run.over; step++) {
      const ms = gridMatches(run.grid);
      if (ms.length === 0) break;
      await doMatchClear(ctx, ms);
      await dropTiles(ctx);
      await refillTiles(ctx);
    }
  } catch (e) {
    console.error('[glue] cascade failed', e);
  } finally {
    run.cascade = false;
  }
}

async function doMatchClear(ctx: GameContext, matches: { cells: [number, number][]; color: TileColor; length: number }[]): Promise<void> {
  const run = runs.get(ctx)!;
  const { scene, tiles, grid, engine } = run;

  // collect all cells to clear and classify specials
  const clearCells = new Set<string>();
  const matchInfos: { cells: [number, number][]; color: TileColor; length: number; special: string }[] = [];

  for (const m of matches) {
    const special = engine.classify(m.cells, m.color);
    matchInfos.push({ ...m, special });
    for (const [x, y] of m.cells) {
      clearCells.add(x + ',' + y);
    }
  }

  // score
  let totalScore = 0;
  for (const mi of matchInfos) {
    const matchInfo = { cells: mi.cells, color: mi.color, length: mi.length, special: mi.special as any };
    totalScore += engine.scoreMatch(matchInfo as any);
  }
  engine.addScore(totalScore);
  run.hud.showCombo(engine.combo > 1 ? engine.combo : 1);

  // animate clear
  const promises: Promise<void>[] = [];
  for (const key of clearCells) {
    const [x, y] = key.split(',').map(Number);
    const sp = tiles[y][x];
    if (sp) {
      promises.push(tween(scene, sp, { alpha: 0, scale: 0.1 }, CLEAR_DUR));
      const gem = grid[y][x];
      boom(scene, sp.x, sp.y, gem ? GEM_TINT[gem] : 0xffffff);
    }
  }
  await Promise.all(promises);
  sfx(scene, 'sfx_match', 0.2);

  // destroy cleared tiles and update grid
  for (const key of clearCells) {
    const [x, y] = key.split(',').map(Number);
    if (tiles[y][x]) { tiles[y][x]!.destroy(); tiles[y][x] = null; }
    grid[y][x] = null;
  }

  // handle specials (simple: line bomb clears a row, color bomb clears all of that color)
  for (const mi of matchInfos) {
    if (mi.special === 'line_bomb') {
      // clear a random row
      const ry = Math.floor(Math.random() * ROWS);
      for (let x = 0; x < COLS; x++) {
        if (grid[ry][x]) {
          if (tiles[ry][x]) { tiles[ry][x]!.destroy(); tiles[ry][x] = null; }
          grid[ry][x] = null;
        }
      }
    } else if (mi.special === 'color_bomb') {
      // clear all of that color
      for (let y = 0; y < ROWS; y++) {
        for (let x = 0; x < COLS; x++) {
          if (grid[y][x] === mi.color) {
            if (tiles[y][x]) { tiles[y][x]!.destroy(); tiles[y][x] = null; }
            grid[y][x] = null;
          }
        }
      }
    }
  }
  engine.bumpCombo();
}

async function dropTiles(ctx: GameContext): Promise<void> {
  const run = runs.get(ctx)!;
  const { scene, tiles, grid } = run;
  sfx(scene, 'sfx_drop', 0.15);

  const tweens: Promise<void>[] = [];
  for (let x = 0; x < COLS; x++) {
    let writeY = ROWS - 1;
    for (let y = ROWS - 1; y >= 0; y--) {
      if (grid[y][x] && tiles[y][x]) {
        if (y !== writeY) {
          tiles[writeY][x] = tiles[y][x]!;
          tiles[y][x] = null;
          grid[writeY][x] = grid[y][x]!;
          grid[y][x] = null;
          const px = run.board.cellToPixel(x, writeY);
          tweens.push(tween(scene, tiles[writeY][x]!, { x: px.x, y: px.y }, FALL_DUR));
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

async function refillTiles(ctx: GameContext): Promise<void> {
  const run = runs.get(ctx)!;
  const { scene, tiles, grid } = run;
  const tweens: Promise<void>[] = [];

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
  sfx(scene, 'sfx_drop', 0.15);
}

// One particle emitter per scene; each burst takes the colour of the gem that popped.
const pops = new WeakMap<Phaser.Scene, Phaser.GameObjects.Particles.ParticleEmitter>();
function boom(scene: Phaser.Scene, x: number, y: number, color: number): void {
  let em = pops.get(scene);
  if (!em) {
    em = scene.add.particles(0, 0, 'particle', {
      speed: { min: 90, max: 240 }, lifespan: 460, scale: { start: 0.55, end: 0 }, alpha: { start: 1, end: 0 },
      gravityY: 260, blendMode: 'ADD', emitting: false,
    }).setDepth(20);
    pops.set(scene, em);
  }
  em.setParticleTint(color);
  em.emitParticleAt(x, y, 10);
  const ring = scene.add.image(x, y, 'glow').setDepth(19).setTint(color).setScale(0.7).setAlpha(0.9);
  scene.tweens.add({ targets: ring, scale: 1.7, alpha: 0, duration: 340, ease: 'Quad.out', onComplete: () => ring.destroy() });
}

function checkWinLose(ctx: GameContext): void {
  const run = runs.get(ctx)!;
  if (run.cascade) return;
  const score = Math.floor(run.engine.getScore());
  ctx.state.score = score;
  if (score >= run.targetScore) {
    // level complete
    sfx(ctx.scene, 'sfx_win', 0.5);
    run.over = true;
    if (run.level >= LEVELS) {
      saveBest(ctx, score);
      ctx.gameOver({ score, won: true, message: 'GEM CASCADE!\nAll levels cleared!' });
    } else {
      run.level += 1;
      run.movesLeft = MOVE_LIMITS[run.level - 1];
      run.targetScore = TARGET_SCORES[run.level - 1];
      run.hud.updateHud(run.level, run.movesLeft, run.targetScore);
      banner(ctx.scene, 'LEVEL ' + run.level, '#7dffb0');
      ctx.scene.time.delayedCall(1200, () => { run.over = false; });
    }
    return;
  }
  if (run.movesLeft <= 0) {
    saveBest(ctx, score);
    run.over = true;
    ctx.gameOver({ score, won: false, message: 'Out of moves!' });
    sfx(ctx.scene, 'sfx_lose', 0.5);
  }
}

function saveBest(ctx: GameContext, score: number): void {
  try {
    const best = Number(localStorage.getItem('gem_cascade_best')) || 0;
    if (score > best) localStorage.setItem('gem_cascade_best', String(score));
  } catch { /* storage blocked */ }
}

function banner(scene: Phaser.Scene, text: string, color = '#ffd83d'): void {
  const { width, height } = scene.scale;
  const t = scene.add.text(width / 2, height * 0.38, text, {
    fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '48px', color, stroke: '#0a0a1a', strokeThickness: 10,
  }).setOrigin(0.5).setDepth(40).setAlpha(0);
  scene.tweens.add({ targets: t, alpha: 1, yoyo: true, hold: 700, duration: 250, onComplete: () => t.destroy() });
}

function findHint(ctx: GameContext): { x: number; y: number } | null {
  const run = runs.get(ctx);
  if (!run || !run.hintGlow) return null;
  const { grid } = run;
  for (let y = 0; y < ROWS; y++) {
    for (let x = 0; x < COLS; x++) {
      const c = grid[y][x];
      if (!c) continue;
      for (const [dx, dy] of [[-1, 0], [1, 0], [0, -1], [0, 1]] as const) {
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

export function tick(ctx: GameContext, time: number, delta: number): void {
  const run = runs.get(ctx);
  if (!run || run.over || run.cascade) return;
  // idle hint
  if (time - run.idleSince > 5000 && !run.selected) {
    const hint = findHint(ctx);
    if (hint && run.hintGlow) {
      const p = run.board.cellToPixel(hint.x, hint.y);
      run.hintGlow.setPosition(p.x, p.y).setVisible(true);
    }
  }
  ctx.state.score = Math.floor(run.engine.getScore());
}

export function teardown(ctx: GameContext): void {
  runs.delete(ctx);
}

/** Knobs from asset_manifest/config.json (called by the preloader before the first scene; see skill_seeds/add_knobs.py). */
export function applyKnobs(c: Record<string, any>): void {
  const n = (v: any, lo: number, hi: number, d: number) => (typeof v === 'number' && isFinite(v) ? Math.min(hi, Math.max(lo, v)) : d);
  LEVELS = Math.round(n(c.levels, 1, 5, LEVELS));
  const move = c.difficulty === 'easy' ? 4 : c.difficulty === 'hard' ? -3 : 0;   // easy: more moves, hard: fewer
  for (let i = 0; i < MOVE_LIMITS.length; i++) MOVE_LIMITS[i] = Math.max(5, MOVE_LIMITS[i] + move);
}
