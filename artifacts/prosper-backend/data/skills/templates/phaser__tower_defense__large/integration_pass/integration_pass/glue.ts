import Phaser from 'phaser';
import type { GameContext } from './scenes/GameScene';

// Bastion Pass — integration glue. Wires the map, waves, towers, projectiles,
// economy and HUD together into a playable tower-defense run.
// Economy state (gold/lives) is owned HERE as plain numbers: we never read
// private members of sibling managers (prior gate failure root cause).

interface Pt { x: number; y: number; }

interface TowerCfg {
  name: string; range: number; fireCooldown: number; damage: number; cost: number;
  projectileSpeed: number; splash: boolean; slow: boolean;
  turretKey: string; projectileKey: string;
}

interface TowerInst {
  x: number; y: number; gx: number; gy: number; spotId: string;
  type: string; level: number; invested: number;
  range: number; damage: number; fireCooldown: number; cd: number;
  /** What the tower was built for, and the cooldown the add-ons read. */
  cost: number; fireRate: number;
  /** Bumped on every shot so callers can see the tower actually fired. */
  lastShot: number;
  base: Phaser.GameObjects.Image; turret: Phaser.GameObjects.Image;
  /** Same object as `turret`: add-ons probe `tower.sprite.active`. */
  sprite: Phaser.GameObjects.Image;
  ring: Phaser.GameObjects.Image | null;
}

interface EnemyInst {
  sprite: Phaser.Physics.Arcade.Image;
  kind: string; hp: number; maxHp: number; speed: number;
  bounty: number; livesCost: number; dist: number;
  slowFactor: number; slowUntil: number;
}

interface ProjInst {
  sprite: Phaser.Physics.Arcade.Image;
  target: EnemyInst | null;
  damage: number; speed: number; splash: boolean; slow: boolean;
}

interface SpawnItem { kind: string; atMs: number; hp: number; speed: number; bounty: number; livesCost: number; texture: string; scale: number; }

const START_GOLD = 140;
const START_LIVES = 10;
const TILE = 64;
const NEXT_WAVE_DELAY_MS = 12000;
/** Build phase before the first wave comes on its own if nobody calls it. */
const FIRST_WAVE_DELAY_MS = 9000;

const WAYPOINTS: Pt[] = [
  { x: -32, y: 416 }, { x: 256, y: 416 }, { x: 256, y: 160 }, { x: 640, y: 160 },
  { x: 640, y: 672 }, { x: 1024, y: 672 }, { x: 1024, y: 352 }, { x: 1312, y: 352 },
];

const SPOT_XY: Pt[] = [
  { x: 192, y: 320 }, { x: 192, y: 512 }, { x: 320, y: 224 }, { x: 320, y: 96 },
  { x: 448, y: 288 }, { x: 576, y: 224 }, { x: 576, y: 96 }, { x: 704, y: 576 },
  { x: 704, y: 736 }, { x: 832, y: 608 }, { x: 960, y: 576 }, { x: 960, y: 736 },
  { x: 1152, y: 288 }, { x: 1152, y: 416 },
];

const TOWER_CFGS: Record<string, TowerCfg> = {
  archer: { name: 'ARCHER', range: 190, fireCooldown: 550, damage: 3, cost: 50, projectileSpeed: 420, splash: false, slow: false, turretKey: 'turret_gun', projectileKey: 'projectile_bullet' },
  cannon: { name: 'CANNON', range: 160, fireCooldown: 1200, damage: 8, cost: 90, projectileSpeed: 300, splash: true, slow: false, turretKey: 'turret_cannon', projectileKey: 'projectile_shell' },
  frost: { name: 'FROST', range: 170, fireCooldown: 800, damage: 2, cost: 70, projectileSpeed: 340, splash: false, slow: true, turretKey: 'turret_frost', projectileKey: 'projectile_rocket' },
};

/** The HUD unit and the tower_upgrades add-on address the archer tower as
 *  'gun'; every other caller uses 'archer'. Accept both spellings. */
const TYPE_ALIASES: Record<string, string> = { gun: 'archer' };

interface WaveDef { entries: { kind: string; count: number; intervalMs: number }[]; reward: number; }

const KIND_STATS: Record<string, { hp: number; speed: number; bounty: number; livesCost: number; texture: string; scale: number }> = {
  green: { hp: 3, speed: 70, bounty: 8, livesCost: 1, texture: 'enemy_green', scale: 1.1 },
  brown: { hp: 5, speed: 55, bounty: 10, livesCost: 1, texture: 'enemy_brown', scale: 1.1 },
  red: { hp: 3, speed: 115, bounty: 12, livesCost: 1, texture: 'enemy_red', scale: 1.0 },
  grey: { hp: 9, speed: 50, bounty: 15, livesCost: 1, texture: 'enemy_tank_green', scale: 1.0 },
  tank: { hp: 20, speed: 40, bounty: 25, livesCost: 2, texture: 'enemy_tank_sand', scale: 1.2 },
  boss: { hp: 130, speed: 30, bounty: 100, livesCost: 5, texture: 'enemy_boss', scale: 2.0 },
};

const WAVES: WaveDef[] = [
  { entries: [{ kind: 'green', count: 6, intervalMs: 1100 }], reward: 25 },
  { entries: [{ kind: 'green', count: 8, intervalMs: 900 }, { kind: 'brown', count: 3, intervalMs: 1500 }], reward: 30 },
  { entries: [{ kind: 'red', count: 8, intervalMs: 750 }], reward: 35 },
  { entries: [{ kind: 'brown', count: 6, intervalMs: 1000 }, { kind: 'grey', count: 4, intervalMs: 1600 }], reward: 40 },
  { entries: [{ kind: 'red', count: 10, intervalMs: 650 }, { kind: 'green', count: 6, intervalMs: 900 }], reward: 45 },
  { entries: [{ kind: 'grey', count: 8, intervalMs: 900 }, { kind: 'tank', count: 3, intervalMs: 2200 }], reward: 55 },
  { entries: [{ kind: 'red', count: 12, intervalMs: 550 }, { kind: 'tank', count: 4, intervalMs: 1800 }], reward: 65 },
  { entries: [{ kind: 'green', count: 8, intervalMs: 800 }, { kind: 'boss', count: 1, intervalMs: 0 }], reward: 150 },
];

interface Run {
  gold: number; lives: number; score: number;
  wave: number; totalWaves: number; waveInProgress: boolean;
  over: boolean; defeatFired: boolean;
  enemies: Phaser.Physics.Arcade.Group;
  projectiles: Phaser.Physics.Arcade.Group;
  towers: TowerInst[];
  spots: { id: string; x: number; y: number; gx: number; gy: number; occupied: boolean }[];
  queue: SpawnItem[];
  nextWaveAt: number;
  /** Enemies ever put on the field; add-ons and the play gate read this. */
  spawnedCount: number;
  selectedType: string;
  extraTypes: Record<string, TowerCfg>;
  buttons: Record<string, Phaser.GameObjects.Text>;
  waveBtn: Phaser.GameObjects.Text;
  goldText: Phaser.GameObjects.Text; livesText: Phaser.GameObjects.Text; waveText: Phaser.GameObjects.Text;
  pathLen: number;
}

const runs = new WeakMap<GameContext, Run>();

// ---- path helpers -------------------------------------------------------
let segLens: number[] = [];
let cum: number[] = [0];

function buildPath(): number {
  segLens = []; cum = [0];
  for (let i = 0; i < WAYPOINTS.length - 1; i++) {
    const d = Phaser.Math.Distance.Between(WAYPOINTS[i].x, WAYPOINTS[i].y, WAYPOINTS[i + 1].x, WAYPOINTS[i + 1].y);
    segLens.push(d); cum.push(cum[cum.length - 1] + d);
  }
  return cum[cum.length - 1];
}

function posAt(d: number): Pt {
  const total = cum[cum.length - 1];
  const dd = Phaser.Math.Clamp(d, 0, total);
  for (let i = 0; i < segLens.length; i++) {
    if (dd <= cum[i + 1] || i === segLens.length - 1) {
      const t = segLens[i] > 0 ? (dd - cum[i]) / segLens[i] : 0;
      return {
        x: Phaser.Math.Linear(WAYPOINTS[i].x, WAYPOINTS[i + 1].x, t),
        y: Phaser.Math.Linear(WAYPOINTS[i].y, WAYPOINTS[i + 1].y, t),
      };
    }
  }
  return { x: WAYPOINTS[0].x, y: WAYPOINTS[0].y };
}

function projectToPath(x: number, y: number): number {
  let best = Infinity; let bestD = 0;
  for (let i = 0; i < segLens.length; i++) {
    const ax = WAYPOINTS[i].x, ay = WAYPOINTS[i].y;
    const bx = WAYPOINTS[i + 1].x, by = WAYPOINTS[i + 1].y;
    const dx = bx - ax, dy = by - ay;
    const len2 = dx * dx + dy * dy;
    const t = len2 > 0 ? Phaser.Math.Clamp(((x - ax) * dx + (y - ay) * dy) / len2, 0, 1) : 0;
    const px = ax + dx * t, py = ay + dy * t;
    const dist = Phaser.Math.Distance.Between(x, y, px, py);
    if (dist < best) { best = dist; bestD = cum[i] + t * segLens[i]; }
  }
  return bestD;
}

// ---- host plumbing ------------------------------------------------------
function host(ctx: GameContext): any { return (ctx as any).host; }

function emit(ctx: GameContext, event: string, ...args: any[]): void {
  const h = host(ctx);
  if (h && typeof h.emit === 'function') { try { h.emit(event, ...args); } catch { /* no listeners */ } }
}

function sfx(ctx: GameContext, key: string, volume = 0.3): void {
  const m = ctx.sys.audioManager;
  if (m) { try { m.playKey(key, volume); } catch { } }
}

function boom(ctx: GameContext, x: number, y: number): void {
  const scene = ctx.scene;
  if (!scene.textures.exists('explosion_1')) return;
  const fx = scene.add.image(x, y, 'explosion_1').setDepth(20).setScale(0.5);
  scene.tweens.add({ targets: fx, alpha: 0, scale: 0.9, duration: 320, onComplete: () => fx.destroy() });
}

function banner(ctx: GameContext, text: string, color = '#ffe47a'): void {
  const scene = ctx.scene;
  const t = scene.add.text(ctx.width / 2, ctx.height * 0.35, text, {
    fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '36px', color, stroke: '#1a1a1a', strokeThickness: 6,
  }).setOrigin(0.5).setDepth(60).setAlpha(0);
  scene.tweens.add({ targets: t, alpha: 1, yoyo: true, hold: 700, duration: 200, onComplete: () => t.destroy() });
}

function setGold(ctx: GameContext, n: number): void {
  const run = runs.get(ctx)!;
  run.gold = Phaser.Math.Clamp(Math.round(n), 0, 999999);
  ctx.state.gold = run.gold;
  emit(ctx, 'gold_changed', run.gold);
  refreshHud(ctx);
}

function setLives(ctx: GameContext, n: number): void {
  const run = runs.get(ctx)!;
  run.lives = Phaser.Math.Clamp(Math.round(n), 0, 999);
  ctx.state.lives = run.lives;
  emit(ctx, 'lives_changed', run.lives);
  refreshHud(ctx);
}

function addScore(ctx: GameContext, n: number): void {
  const run = runs.get(ctx)!;
  run.score += Math.max(0, Math.round(n));
  ctx.state.score = run.score;
}

function refreshHud(ctx: GameContext): void {
  const run = runs.get(ctx);
  if (!run) return;
  run.goldText.setText('GOLD ' + run.gold);
  run.livesText.setText('LIVES ' + run.lives);
  run.waveText.setText('WAVE ' + run.wave + '/' + run.totalWaves);
  if (run.waveInProgress) run.waveBtn.setText('WAVE IN PROGRESS');
  else if (run.wave >= run.totalWaves) run.waveBtn.setText(run.lives > 0 ? 'VICTORY!' : 'DEFEATED');
  else run.waveBtn.setText(run.wave === 0 ? 'START WAVE 1' : 'NEXT WAVE ' + (run.wave + 1));
  for (const key of Object.keys(run.buttons)) {
    const cfg = run.extraTypes[key] ?? TOWER_CFGS[key];
    if (!cfg) continue;
    const sel = run.selectedType === key;
    const afford = run.gold >= cfg.cost;
    run.buttons[key]
      .setText(cfg.name + ' ' + cfg.cost + 'G')
      .setColor(sel ? '#7fd8ff' : afford ? '#ffffff' : '#888888');
  }
}

// ---- enemies ------------------------------------------------------------
function spawnEnemyInst(ctx: GameContext, run: Run, item: SpawnItem): EnemyInst | null {
  const scene = ctx.scene;
  const texture = scene.textures.exists(item.texture) ? item.texture : 'enemy_green';
  const start = posAt(item.dist ?? 0);
  const sprite = run.enemies.create(start.x, start.y, texture) as Phaser.Physics.Arcade.Image;
  if (!sprite) return null;
  sprite.setDepth(10).setScale(item.scale);
  sprite.setData('kind', item.kind);
  // Add-ons drive the boss and its minions by reading and writing `hp` and
  // `pathProgress` straight off the sprite, so mirror both there.
  sprite.setData('hp', item.hp);
  sprite.setData('pathProgress', 0);
  const e: EnemyInst = {
    sprite, kind: item.kind, hp: item.hp, maxHp: item.hp, speed: item.speed,
    bounty: item.bounty, livesCost: item.livesCost, dist: item.dist ?? 0,
    slowFactor: 1, slowUntil: 0,
  };
  sprite.setData('inst', e);
  run.spawnedCount += 1;
  return e;
}

function killEnemy(ctx: GameContext, run: Run, e: EnemyInst): void {
  const gold = e.bounty;
  setGold(ctx, run.gold + gold);
  addScore(ctx, gold * 10);
  emit(ctx, 'enemy_killed', e.sprite, e.kind, gold);
  sfx(ctx, 'sfx_gold', 0.2);
  boom(ctx, e.sprite.x, e.sprite.y);
  e.sprite.destroy();
}

function leakEnemy(ctx: GameContext, run: Run, e: EnemyInst): void {
  emit(ctx, 'enemy_leaked', e.sprite, e.kind);
  sfx(ctx, 'sfx_explode', 0.3);
  e.sprite.destroy();
  setLives(ctx, run.lives - e.livesCost);
  banner(ctx, 'BREACH! -' + e.livesCost + ' LIVES', '#ff8a8a');
  if (run.lives <= 0 && !run.defeatFired) {
    run.defeatFired = true;
    run.over = true;
    emit(ctx, 'level_complete', 1, false);
    ctx.gameOver({ score: run.score, won: false, message: 'The keep has fallen!' });
  }
}

// ---- waves --------------------------------------------------------------
function startWave(ctx: GameContext): void {
  const run = runs.get(ctx);
  if (!run || run.over || run.waveInProgress) return;
  if (run.wave >= run.totalWaves) return;
  run.wave += 1;
  const def = WAVES[Math.min(run.wave, WAVES.length) - 1];
  run.queue = [];
  let t = 0;
  for (const entry of def.entries) {
    const stats = KIND_STATS[entry.kind] ?? KIND_STATS.green;
    for (let i = 0; i < entry.count; i++) {
      run.queue.push({
        kind: entry.kind, atMs: t, hp: stats.hp, speed: stats.speed,
        bounty: stats.bounty, livesCost: stats.livesCost,
        texture: stats.texture, scale: stats.scale, dist: 0,
      });
      t += entry.intervalMs;
    }
  }
  run.waveInProgress = true;
  run.nextWaveAt = 0;
  banner(ctx, 'WAVE ' + run.wave, '#7fd8ff');
  sfx(ctx, 'sfx_confirm', 0.3);
  emit(ctx, 'wave_started', run.wave, { enemies: def.entries, goldReward: def.reward });
  refreshHud(ctx);
}

function clearWave(ctx: GameContext, run: Run): void {
  const def = WAVES[Math.min(run.wave, WAVES.length) - 1];
  run.waveInProgress = false;
  setGold(ctx, run.gold + def.reward);
  addScore(ctx, def.reward * 5);
  emit(ctx, 'wave_cleared', run.wave, def.reward);
  banner(ctx, 'WAVE ' + run.wave + ' CLEARED +' + def.reward + 'G', '#a5ff9a');
  sfx(ctx, 'sfx_upgrade', 0.3);
  if (run.wave >= run.totalWaves) {
    run.over = true;
    emit(ctx, 'level_complete', 1, true);
    ctx.gameOver({ score: run.score, won: true, message: 'The pass is held. Victory!' });
    return;
  }
  run.nextWaveAt = ctx.scene.time.now + NEXT_WAVE_DELAY_MS;
  refreshHud(ctx);
}

// ---- towers -------------------------------------------------------------
function cfgFor(run: Run, type: string): TowerCfg | null {
  const key = TYPE_ALIASES[type] ?? type;
  return run.extraTypes[key] ?? TOWER_CFGS[key] ?? null;
}

/**
 * Place a tower on a spot. `requireGold` is cleared for capability callers:
 * add-ons pay through `spendGold` and then call `towerSystem.placeTower`, so
 * re-checking funds here refused the very placement they had already paid for.
 */
function placeTower(
  ctx: GameContext, run: Run, type: string, spot: Run['spots'][number], requireGold = true
): TowerInst | null {
  const cfg = cfgFor(run, type);
  if (!cfg) return null;
  if (requireGold && run.gold < cfg.cost) { banner(ctx, 'NOT ENOUGH GOLD', '#ff8a8a'); sfx(ctx, 'sfx_click', 0.15); return null; }
  const scene = ctx.scene;
  const canonical = TYPE_ALIASES[type] ?? type;
  const base = scene.add.image(spot.x, spot.y, 'tower_base').setDepth(8).setScale(0.9);
  const turret = scene.add.image(spot.x, spot.y, cfg.turretKey).setDepth(9).setScale(0.9);
  const tower: TowerInst = {
    x: spot.x, y: spot.y, gx: spot.gx, gy: spot.gy, spotId: spot.id,
    type: canonical, level: 1, invested: cfg.cost,
    range: cfg.range, damage: cfg.damage, fireCooldown: cfg.fireCooldown, cd: 0,
    cost: cfg.cost, fireRate: cfg.fireCooldown, lastShot: 0,
    base, turret, sprite: turret, ring: null,
  };
  run.towers.push(tower);
  spot.occupied = true;
  setGold(ctx, run.gold - cfg.cost);
  sfx(ctx, 'sfx_click', 0.25);
  emit(ctx, 'tower_placed', tower, canonical, spot.gx, spot.gy);
  return tower;
}

function upgradeCostOf(tower: TowerInst): number {
  return Math.round(40 * tower.level + 20);
}

function upgradeTower(ctx: GameContext, run: Run, tower: TowerInst): void {
  if (tower.level >= 3) { banner(ctx, 'MAX LEVEL', '#ff8a8a'); return; }
  const cost = upgradeCostOf(tower);
  if (run.gold < cost) { banner(ctx, 'NOT ENOUGH GOLD', '#ff8a8a'); return; }
  tower.level += 1;
  tower.invested += cost;
  tower.range = Math.round(tower.range * 1.15);
  tower.damage = Math.round(tower.damage * 1.4);
  tower.fireCooldown = Math.max(150, Math.round(tower.fireCooldown * 0.85));
  tower.fireRate = tower.fireCooldown;
  tower.turret.setScale(0.9 + tower.level * 0.12);
  setGold(ctx, run.gold - cost);
  sfx(ctx, 'sfx_upgrade', 0.3);
  banner(ctx, 'TOWER LEVEL ' + tower.level, '#7fd8ff');
  emit(ctx, 'tower_upgraded', tower, tower.type, tower.level);
}

function sellTower(ctx: GameContext, run: Run, tower: TowerInst): void {
  const refund = Math.round(tower.invested * 0.5);
  tower.base.destroy(); tower.turret.destroy();
  if (tower.ring) tower.ring.destroy();
  const spot = run.spots.find(s => s.id === tower.spotId);
  if (spot) spot.occupied = false;
  run.towers.splice(run.towers.indexOf(tower), 1);
  setGold(ctx, run.gold + refund);
  sfx(ctx, 'sfx_click', 0.2);
  banner(ctx, 'SOLD +' + refund + 'G', '#ffe47a');
  emit(ctx, 'tower_sold', tower, tower.type, refund);
}

function fireProjectile(ctx: GameContext, run: Run, tower: TowerInst, target: EnemyInst, cfg: TowerCfg): void {
  const scene = ctx.scene;
  const key = scene.textures.exists(cfg.projectileKey) ? cfg.projectileKey : 'projectile_bullet';
  const sprite = run.projectiles.create(tower.x, tower.y - 12, key) as Phaser.Physics.Arcade.Image;
  if (!sprite) return;
  sprite.setDepth(12).setScale(0.5);
  const p: ProjInst = {
    sprite, target, damage: tower.damage, speed: cfg.projectileSpeed,
    splash: cfg.splash, slow: cfg.slow,
  };
  sprite.setData('inst', p);
  sfx(ctx, 'sfx_select', 0.12);
}

function damageEnemy(ctx: GameContext, run: Run, e: EnemyInst, amount: number): void {
  e.hp -= amount;
  // Health is mirrored onto the sprite so the boss add-on (and the play gate)
  // can watch a fight progress without reaching into the instance.
  if (e.sprite && e.sprite.active) e.sprite.setData('hp', e.hp);
  if (e.hp <= 0) killEnemy(ctx, run, e);
}

function applySplash(ctx: GameContext, run: Run, x: number, y: number, damage: number): void {
  const radius = 80;
  for (const child of run.enemies.getChildren() as Phaser.Physics.Arcade.Image[]) {
    const e: EnemyInst | undefined = child.getData('inst');
    if (!e || e.hp <= 0) continue;
    if (Phaser.Math.Distance.Between(x, y, e.sprite.x, e.sprite.y) <= radius) {
      damageEnemy(ctx, run, e, Math.round(damage * 0.7));
    }
  }
  boom(ctx, x, y);
  sfx(ctx, 'sfx_explode', 0.25);
}

// ---- setup --------------------------------------------------------------
export async function setup(ctx: GameContext): Promise<void> {
  const scene = ctx.scene;
  const width = ctx.width;
  const height = ctx.height;
  scene.physics.world.setBounds(0, 0, width, height);
  scene.cameras.main.setBackgroundColor('#2d5a27');

  const pathLen = buildPath();

  // --- map render (real catalog textures only) ---
  const cols = Math.ceil(width / TILE);
  const rows = Math.ceil(height / TILE);
  for (let gy = 0; gy < rows; gy++) {
    for (let gx = 0; gx < cols; gx++) {
      scene.add.image(gx * TILE + TILE / 2, gy * TILE + TILE / 2, 'tile_grass').setDepth(0).setDisplaySize(TILE, TILE);
    }
  }
  for (let d = 0; d < pathLen; d += TILE) {
    const p = posAt(d);
    scene.add.image(p.x, p.y, 'tile_dirt_path').setDepth(1).setDisplaySize(TILE, TILE);
  }
  const decor: [string, Pt[]] = [
    ['tile_bush_a', [{ x: 128, y: 128 }, { x: 896, y: 224 }, { x: 384, y: 736 }]],
    ['tile_rock_a', [{ x: 768, y: 96 }, { x: 1200, y: 640 }]],
    ['tile_bush_b', [{ x: 64, y: 700 }, { x: 512, y: 512 }]],
    ['tile_rock_b', [{ x: 1088, y: 128 }]],
  ];
  for (const [key, pts] of decor) {
    if (!scene.textures.exists(key)) continue;
    for (const p of pts) scene.add.image(p.x, p.y, key).setDepth(2).setScale(0.9);
  }

  const spots: Run['spots'] = SPOT_XY.map((p, i) => ({
    id: 'spot' + i, x: p.x, y: p.y,
    gx: Math.floor(p.x / TILE), gy: Math.floor(p.y / TILE), occupied: false,
  }));
  for (const s of spots) {
    scene.add.image(s.x, s.y, 'tile_build_pad').setDepth(3).setDisplaySize(TILE, TILE);
  }
  // the keep at the path exit
  const keepKey = scene.textures.exists('hint_keep_sprite') ? 'hint_keep_sprite' : 'tower_base';
  scene.add.image(1248, 352, keepKey).setDepth(5).setScale(1.4);
  scene.add.image(1248, 288, 'tower_base').setDepth(4).setScale(1.2);

  const enemies = scene.physics.add.group();
  const projectiles = scene.physics.add.group();

  // --- HUD ---
  const style = { fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '18px', color: '#ffffff', stroke: '#1a1a1a', strokeThickness: 4 };
  const goldText = scene.add.text(12, 12, '', style).setDepth(30);
  const livesText = scene.add.text(150, 12, '', style).setDepth(30);
  const waveText = scene.add.text(290, 12, '', style).setDepth(30);
  const credits = scene.add.text(width - 12, height - 10, 'CC0 tower defense art', {
    fontFamily: 'Arial, sans-serif', fontSize: '10px', color: '#cfe6cf',
  }).setOrigin(1, 1).setDepth(30);

  const waveBtn = scene.add.text(width / 2, height - 24, 'START WAVE 1', {
    fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '18px', color: '#ffe47a',
    backgroundColor: '#333355', stroke: '#0b0820', strokeThickness: 2, padding: { x: 14, y: 6 },
  }).setOrigin(0.5).setInteractive({ pixelSniff: false }).setDepth(30)
    .on('pointerdown', () => startWave(ctx));

  const buttons: Record<string, Phaser.GameObjects.Text> = {};
  const types = Object.keys(TOWER_CFGS);
  const startX = 90;
  types.forEach((t, i) => {
    const btn = scene.add.text(startX + i * 130, height - 24, '', {
      fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '14px', color: '#ffffff',
      backgroundColor: '#333355', stroke: '#0b0820', strokeThickness: 2, padding: { x: 10, y: 6 },
    }).setOrigin(0.5).setInteractive({ pixelSniff: false }).setDepth(30)
      .on('pointerdown', () => { selectType(ctx, t); });
    buttons[t] = btn;
  });

  const run: Run = {
    gold: START_GOLD, lives: START_LIVES, score: 0,
    wave: 0, totalWaves: WAVES.length, waveInProgress: false,
    over: false, defeatFired: false,
    enemies, projectiles, towers: [], spots, queue: [],
    nextWaveAt: scene.time.now + FIRST_WAVE_DELAY_MS, spawnedCount: 0, selectedType: 'archer', extraTypes: {},
    buttons, waveBtn, goldText, livesText, waveText, pathLen,
  };
  runs.set(ctx, run);
  ctx.state.score = 0;
  ctx.state.gold = run.gold;
  ctx.state.lives = run.lives;
  refreshHud(ctx);

  // --- input: place / upgrade / sell ---
  scene.input.on('pointerdown', (pointer: Phaser.Input.Pointer) => {
    if (run.over) return;
    if (pointer.y > height - 48) return; // HUD strip
    const spot = run.spots.find(s => Phaser.Math.Distance.Between(pointer.x, pointer.y, s.x, s.y) < TILE * 0.7);
    if (!spot) return;
    const tower = run.towers.find(t => t.spotId === spot.id);
    if (tower) {
      if (pointer.rightButtonDown()) sellTower(ctx, run, tower);
      else upgradeTower(ctx, run, tower);
    } else {
      placeTower(ctx, run, run.selectedType, spot);
    }
  });
  scene.input.mouse?.disableContextMenu();
  // keyboard: 1/2/3 select tower types, SPACE starts next wave
  const keys = scene.input.keyboard!;
  keys.on('keydown-ONE', () => selectType(ctx, 'archer'));
  keys.on('keydown-TWO', () => selectType(ctx, 'cannon'));
  keys.on('keydown-THREE', () => selectType(ctx, 'frost'));
  keys.on('keydown-SPACE', () => startWave(ctx));

  provideCaps(ctx, run);
  emit(ctx, 'level_started', 1);
  emit(ctx, 'game_started');
}

function selectType(ctx: GameContext, type: string): void {
  const run = runs.get(ctx);
  if (!run || !cfgFor(run, type)) return;
  run.selectedType = type;
  sfx(ctx, 'sfx_select', 0.2);
  banner(ctx, 'SELECTED: ' + type.toUpperCase(), '#7fd8ff');
  refreshHud(ctx);
}

// ---- host capabilities --------------------------------------------------
function provideCaps(ctx: GameContext, run: Run): void {
  const h = host(ctx);
  if (!h || typeof h.provide !== 'function') return;
  const pathSystem = {
    waypoints: WAYPOINTS,
    getTileAt: (x: number, y: number) => {
      const gx = Math.floor(x / TILE), gy = Math.floor(y / TILE);
      const spot = run.spots.find(s => s.gx === gx && s.gy === gy);
      return spot ? { gx, gy, x: spot.x, y: spot.y, type: 'b' } : null;
    },
    getBuildPads: () => run.spots.map(s => ({ x: s.x, y: s.y, gx: s.gx, gy: s.gy })),
    renderMap: () => { /* already rendered in setup */ },
  };
  const towerSystem = {
    towers: run.towers,
    projectiles: run.projectiles,
    placeTower: (type: string, gx: number, gy: number, x: number, y: number) => {
      const spot = run.spots.find(s => s.gx === gx && s.gy === gy) ??
        run.spots.find(s => Phaser.Math.Distance.Between(x, y, s.x, s.y) < TILE * 1.2);
      if (!spot || spot.occupied) return null;
      return placeTower(ctx, run, type, spot, false);
    },
    getTowerAt: (gx: number, gy: number) => run.towers.find(t => t.gx === gx && t.gy === gy) ?? null,
    upgradeTower: (t: TowerInst) => { upgradeTower(ctx, run, t); },
    sellTower: (t: TowerInst) => { sellTower(ctx, run, t); },
  };
  const waveSystem = {
    get currentWave() { return run.wave; },
    get totalWaves() { return run.totalWaves; },
    get waveInProgress() { return run.waveInProgress; },
    get enemiesSpawned() { return run.spawnedCount; },
    get enemiesRemaining() { return run.enemies.getLength() + run.queue.length; },
    /** Add-ons assign 0 here to drop what is still queued so the wave can close. */
    set enemiesRemaining(v: number) { if (!v) run.queue.length = 0; },
    startNextWave: () => startWave(ctx),
    isWaveComplete: () => !run.waveInProgress,
    /** Retire one enemy through the real kill path (add-ons call this). */
    killEnemy: (target: any) => {
      const e = enemyFromTarget(target);
      if (e) killEnemy(ctx, run, e);
    },
  };
  try {
    h.provide({
      scene: ctx.scene,
      waypoints: WAYPOINTS,
      enemies: run.enemies,
      pathSystem,
      towerSystem,
      waveSystem,
      addGold: (n: number) => setGold(ctx, run.gold + (Number(n) || 0)),
      getGold: () => run.gold,
      spendGold: (n: number) => {
        const amt = Number(n) || 0;
        if (amt <= 0) return true;
        if (run.gold < amt) return false;
        setGold(ctx, run.gold - amt);
        return true;
      },
      startNextWave: () => startWave(ctx),
      setTotalWaves: (n: number) => {
        const v = Math.max(1, Math.floor(Number(n) || WAVES.length));
        run.totalWaves = v;
        refreshHud(ctx);
      },
      totalWaves: () => run.totalWaves,
      waveNumber: () => run.wave,
      totalWaveCount: () => run.totalWaves,
      isWaveInProgress: () => run.waveInProgress,
      addScore: (n: number) => addScore(ctx, n),
      buildPads: () => run.spots.map(s => ({ x: s.x, y: s.y, gx: s.gx, gy: s.gy })),
      registerTowerType: (type: string, config: any) => {
        if (!type || typeof type !== 'string' || !config) return;
        const cfg: TowerCfg = {
          name: String(config.name || type).toUpperCase(),
          range: Number(config.range) || 180,
          fireCooldown: Number(config.fireRate) || 700,
          damage: Number(config.damage) || 3,
          cost: Number(config.cost) || 60,
          projectileSpeed: Number(config.projectileSpeed) || 320,
          splash: !!config.splash,
          slow: !!config.slow,
          turretKey: sceneTexture(ctx, config.turretKey, 'turret_gun'),
          projectileKey: sceneTexture(ctx, config.projectileKey, 'projectile_bullet'),
        };
        run.extraTypes[type] = cfg;
        if (!run.buttons[type]) {
          const scene = ctx.scene;
          const i = Object.keys(run.buttons).length;
          const btn = scene.add.text(90 + i * 130, ctx.height - 52, '', {
            fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '14px', color: '#ffffff',
            backgroundColor: '#333355', stroke: '#0b0820', strokeThickness: 2, padding: { x: 10, y: 6 },
          }).setOrigin(0.5).setInteractive({ pixelSniff: false }).setDepth(30)
            .on('pointerdown', () => selectType(ctx, type));
          run.buttons[type] = btn;
        }
        refreshHud(ctx);
      },
      selectTowerType: (type: string) => selectType(ctx, type),
      spawnEnemy: (kind: string, x: number, y: number, def: any) => {
        const stats = KIND_STATS[kind] ?? KIND_STATS.green;
        const item: SpawnItem = {
          kind: String(kind || 'green'),
          atMs: 0,
          hp: Number(def?.health) || stats.hp,
          speed: Number(def?.speed) || stats.speed,
          bounty: Number(def?.bounty) || stats.bounty,
          livesCost: Number(def?.livesCost) || stats.livesCost,
          texture: sceneTexture(ctx, def?.texture, stats.texture),
          scale: Number(def?.scale) || stats.scale,
          dist: projectToPath(Number(x) || 0, Number(y) || 0),
        };
        const e = spawnEnemyInst(ctx, run, item);
        // Callers treat the return value as a live enemy (`.active`, hp data).
        return e ? e.sprite : null;
      },
      gameOver: (won: boolean, message: string) => {
        if (run.over) return;
        run.over = true;
        emit(ctx, 'level_complete', 1, !!won);
        ctx.gameOver({ score: run.score, won: !!won, message: String(message || '') });
      },
      player: null,
    });
  } catch { /* host not present — base game still runs */ }
}

function sceneTexture(ctx: GameContext, key: unknown, fallback: string): string {
  const k = typeof key === 'string' ? key : '';
  return ctx.scene.textures.exists(k) ? k : fallback;
}

/** Resolve the EnemyInst behind whatever an add-on hands us: a group child
 *  sprite, or the instance itself. */
function enemyFromTarget(target: any): EnemyInst | null {
  if (!target) return null;
  if (target.sprite && typeof target.getData === 'function') {
    return (target.getData('inst') as EnemyInst | undefined) ?? null;
  }
  if (target.sprite) return target as EnemyInst;
  return null;
}

// ---- per-frame tick -----------------------------------------------------
export function tick(ctx: GameContext, time: number, delta: number): void {
  const run = runs.get(ctx);
  if (!run || run.over) return;
  const dt = Math.min(delta, 50);

  // spawn due enemies
  if (run.waveInProgress && run.queue.length > 0) {
    const remaining: SpawnItem[] = [];
    for (const item of run.queue) {
      if (item.atMs <= 0) spawnEnemyInst(ctx, run, item);
      else remaining.push({ ...item, atMs: item.atMs - dt });
    }
    run.queue = remaining;
  }

  // move enemies along the path
  for (const child of run.enemies.getChildren() as Phaser.Physics.Arcade.Image[]) {
    const e: EnemyInst | undefined = child.getData('inst');
    if (!e || !child.active) continue;
    if (e.slowUntil > 0 && time >= e.slowUntil) { e.slowFactor = 1; e.slowUntil = 0; }
    e.dist += e.speed * e.slowFactor * (dt / 1000);
    if (e.dist >= run.pathLen) { leakEnemy(ctx, run, e); continue; }
    const p = posAt(e.dist);
    child.setPosition(p.x, p.y);
    child.setData('pathProgress', e.dist);
  }

  // towers acquire + fire
  for (const tower of run.towers) {
    tower.cd -= dt;
    if (tower.cd > 0) continue;
    let best: EnemyInst | null = null; let bestDist = Infinity;
    for (const child of run.enemies.getChildren() as Phaser.Physics.Arcade.Image[]) {
      const e: EnemyInst | undefined = child.getData('inst');
      if (!e || e.hp <= 0 || !child.active) continue;
      const d = Phaser.Math.Distance.Between(tower.x, tower.y, child.x, child.y);
      if (d <= tower.range && d < bestDist) { best = e; bestDist = d; }
    }
    if (best) {
      tower.cd = tower.fireCooldown;
      tower.lastShot += 1;
      const cfg = cfgFor(run, tower.type);
      if (cfg) {
        fireProjectile(ctx, run, tower, best, cfg);
        tower.turret.setRotation(Phaser.Math.Angle.Between(tower.x, tower.y, best.sprite.x, best.sprite.y));
      }
    }
  }

  // projectiles home in and hit
  for (const child of run.projectiles.getChildren() as Phaser.Physics.Arcade.Image[]) {
    const p: ProjInst | undefined = child.getData('inst');
    if (!p || !child.active) continue;
    const target = p.target;
    if (!target || target.hp <= 0 || !target.sprite.active) { child.destroy(); continue; }
    const angle = Phaser.Math.Angle.Between(child.x, child.y, target.sprite.x, target.sprite.y);
    const step = p.speed * (dt / 1000);
    child.setPosition(child.x + Math.cos(angle) * step, child.y + Math.sin(angle) * step);
    child.setRotation(angle);
    if (Phaser.Math.Distance.Between(child.x, child.y, target.sprite.x, target.sprite.y) < 14) {
      child.destroy();
      if (p.slow) {
        target.slowFactor = Math.max(0.35, target.slowFactor * 0.5);
        target.slowUntil = time + 2000;
      }
      if (p.splash) applySplash(ctx, run, child.x, child.y, p.damage);
      else damageEnemy(ctx, run, target, p.damage);
    }
  }

  // wave completion
  if (run.waveInProgress && run.queue.length === 0 && run.enemies.getLength() === 0) {
    clearWave(ctx, run);
  } else if (!run.waveInProgress && !run.over && run.nextWaveAt > 0 && time >= run.nextWaveAt) {
    startWave(ctx);
  }

  refreshHud(ctx);
}