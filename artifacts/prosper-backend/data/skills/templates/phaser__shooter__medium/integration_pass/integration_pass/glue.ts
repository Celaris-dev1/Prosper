import Phaser from 'phaser';
import {
  Runner,
  Spitter,
  Beetle,
  PlayerTurret,
  WaveBanners,
  TOTAL_WAVES,
  SPAWN,
  computeSpawnPoints,
  buildHiveNests,
  buildWallColliders,
} from './systems';
import type { GameContext } from './scenes/GameScene';

// Hive Breaker — top-down arena shooter glue.
// The player pilots a hover tank (WASD + mouse aim/fire) against waves of
// alien bugs swarming from arena-edge hive nests. Clear every wave to win.

type Img = Phaser.Physics.Arcade.Image;

interface EnemyLike {
  x: number;
  y: number;
  update(time: number, delta: number, target: { x: number; y: number } | null): void;
  applyDamage(amount: number): number;
  get isDead(): boolean;
  get hp(): number;
  sprite?: Img;
}

interface Run {
  player: Img;
  turret: PlayerTurret;
  banners: WaveBanners;
  playerShots: Phaser.Physics.Arcade.Group;
  enemyShots: Phaser.Physics.Arcade.Group;
  enemies: EnemyLike[];
  spawnPoints: Array<{ x: number; y: number }>;
  bg: Phaser.GameObjects.TileSprite;
  thruster: Phaser.GameObjects.Image;
  speed: number;
  speedBoostUntil: number;
  wave: number;
  betweenWaves: boolean;
  over: boolean;
  difficulty: number;
  nextWaveAt: number;
  waveSpawned: boolean;
  /** Waves appended past the wave table (extra_waves add-on). */
  extraWaves: number;
  /** When an empty wave may finally be closed, so add-ons can re-seed it. */
  clearCheckAt: number;
  /** Spawns already scheduled but not yet on screen. */
  pendingSpawns: number;
}

const runs = new WeakMap<GameContext, Run>();

const DEPTHS = { bg: -10, enemy: 5, pickup: 6, bullet: 8, effect: 20, ui: 30 };
const SHOT_SPEED = 640;
const ENEMY_SHOT_SPEED = 300;
const PLAYER_RADIUS = 26;
const INTERMISSION_MS = 1800;
/** Grace period that lets an add-on answer wave:clear with more bugs. */
const CLEAR_GRACE_MS = 500;

function clamp(v: number, lo: number, hi: number): number {
  return Math.min(hi, Math.max(lo, v));
}

function dist(ax: number, ay: number, bx: number, by: number): number {
  return Math.hypot(ax - bx, ay - by);
}

function sfx(ctx: GameContext, key: string, volume = 0.3): void {
  const am = ctx.sys.audioManager;
  if (am && am.exists(key)) am.play(key, { volume });
}

function hud(ctx: GameContext): any | null {
  const key = ctx.siblingScenes && (ctx.siblingScenes as any).HUDScene;
  if (!key) return null;
  const s = ctx.scene.scene.get(key);
  return s || null;
}

function addScore(ctx: GameContext, pts: number): void {
  ctx.state.score = (ctx.state.score || 0) + pts;
  const h = hud(ctx);
  if (h && typeof h.addScore === 'function') h.addScore(pts);
}

function boom(ctx: GameContext, x: number, y: number, big = false): void {
  if (ctx.sys.particleFX) ctx.sys.particleFX.explode(x, y, big);
  const fx = ctx.scene.add.image(x, y, 'explosion')
    .setDepth(DEPTHS.effect).setScale(big ? 1.4 : 0.7)
    .setAngle(Phaser.Math.Between(0, 359));
  ctx.scene.tweens.add({
    targets: fx, alpha: 0, scale: big ? 2.0 : 1.0, duration: 360,
    onComplete: () => fx.destroy(),
  });
}

function emit(ctx: GameContext, event: string, ...args: unknown[]): void {
  const host = (ctx as any).host;
  if (host && typeof host.emit === 'function') host.emit(event, ...args);
}

function boundsOf(ctx: GameContext) {
  const m = 36;
  return { left: m, top: m, right: ctx.width - m, bottom: ctx.height - m };
}

export async function setup(ctx: GameContext): Promise<void> {
  const { scene, width, height } = ctx;
  scene.physics.world.setBounds(0, 0, width, height);
  scene.physics.world.gravity.y = 0;
  scene.cameras.main.setBackgroundColor('#0b0820');

  const bg = scene.add.tileSprite(0, 0, width, height, 'background')
    .setOrigin(0).setDepth(DEPTHS.bg);

  // Arena walls + edge spawn points (hive nests live on the arena rim).
  try { buildWallColliders(scene, width, height); } catch { /* degrade gracefully */ }
  // The arena unit's defaults describe a 2400x1600 field; this scene is only
  // width x height, so the hive-nest ring has to be computed for THIS canvas.
  // With the 2400x1600 ring every bug spawned outside the view and was culled
  // the frame it appeared, which is why no waves ever reached the screen.
  let rimPoints: any[] = [];
  try {
    rimPoints = computeSpawnPoints(SPAWN.SPAWN_POINT_COUNT, width, height) as any[];
  } catch { /* fall back to corners below */ }
  const onRim = rimPoints.filter((p: any) => Number.isFinite(p.x) && Number.isFinite(p.y)
    && p.x > 8 && p.x < width - 8 && p.y > 8 && p.y < height - 8);
  let spawnPoints: Array<{ x: number; y: number }> = onRim.map((p: any) => ({ x: p.x, y: p.y }));
  try { buildHiveNests(scene, onRim); } catch { /* decoration only */ }
  if (!spawnPoints.length) {
    spawnPoints = [
      { x: 40, y: 40 }, { x: width - 40, y: 40 },
      { x: 40, y: height - 40 }, { x: width - 40, y: height - 40 },
      { x: width / 2, y: 30 }, { x: width / 2, y: height - 30 },
    ];
  }

  // Player hover tank.
  const player = scene.physics.add.sprite(width / 2, height / 2, 'player_ship');
  player.setDepth(DEPTHS.enemy + 1).setScale(0.6).setDamping(true);
  const body = player.body as Phaser.Physics.Arcade.Body;
  body.setCircle(player.width * 0.32, player.width * 0.18, player.height * 0.18);
  player.setDrag(600, 600);
  if (ctx.sys.arenaBuilder) ctx.sys.arenaBuilder.registerClamped(player as any);

  const thruster = scene.add.image(player.x, player.y + 26, 'thruster')
    .setDepth(DEPTHS.bg + 1).setScale(0.5).setAlpha(0.8);

  const playerShots = scene.physics.add.group({ allowGravity: false });
  const enemyShots = scene.physics.add.group({ allowGravity: false });

  const turret = new PlayerTurret({
    scene,
    chassis: player,
    cooldownMs: 190,
    onFire: (x: number, y: number, angle: number) => {
      const run = runs.get(ctx);
      if (!run || run.over) return;
      const shot = playerShots.create(x, y, 'laser_player') as Img;
      shot.setDepth(DEPTHS.bullet).setRotation(angle);
      shot.setVelocity(Math.cos(angle) * SHOT_SPEED, Math.sin(angle) * SHOT_SPEED);
      if (ctx.sys.muzzleFlashPool) ctx.sys.muzzleFlashPool.flash(x, y, 0.8);
      sfx(ctx, 'sfx_laser', 0.16);
    },
  });

  const banners = new WaveBanners({ scene, depth: DEPTHS.ui });

  const run: Run = {
    player, turret, banners, playerShots, enemyShots, enemies: [],
    spawnPoints, bg, thruster,
    speed: 320, speedBoostUntil: 0,
    wave: 0, betweenWaves: true, over: false, difficulty: 1,
    nextWaveAt: scene.time.now + 200, waveSpawned: false,
    extraWaves: 0, clearCheckAt: 0, pendingSpawns: 0,
  };
  runs.set(ctx, run);
  ctx.state.score = 0;

  // Health wiring.
  const ph = ctx.sys.playerHealth;
  if (ph) {
    ; (ph as any).events = (ph as any).events || {};
  }

  // Pickups.
  const pm = ctx.sys.pickupManager;
  if (pm) {
    pm.setPlayer(player);
    pm.setBounds(boundsOf(ctx));
    try { pm.connectPlayer(player); } catch { /* degrade gracefully */ }
  }

  const h = hud(ctx);
  if (h) {
    h.setHealth(100, 100);
    h.setWave(1, TOTAL_WAVES);
  }

  // Boss registry: the boss add-on adds its mothership sprite to this group,
  // so it must be a real Group and not a bare array.
  const bosses = scene.physics.add.group();
  bosses.setDepth(DEPTHS.enemy + 2);

  // Host capabilities for the add-ons.
  const host = (ctx as any).host;
  if (host && typeof host.provide === 'function') {
    const combatFacade = {
      playerProjectiles: playerShots,
      enemyProjectiles: enemyShots,
      firePlayer: (src: any) => { turret.update(16, src?.x ?? null, src?.y ?? null, true); },
      fireEnemy: (x: number, y: number, aim: { x: number; y: number }) => {
        const a = Math.atan2(aim.y - y, aim.x - x);
        const s = enemyShots.create(x, y, 'laser_enemy') as Img;
        s.setDepth(DEPTHS.bullet).setRotation(a);
        s.setVelocity(Math.cos(a) * ENEMY_SHOT_SPEED, Math.sin(a) * ENEMY_SHOT_SPEED);
      },
      options: { playerFireInterval: 190, enemyFireInterval: 900, projectileSpeed: SHOT_SPEED },
      playerDamage: 1,
    };
    const controllerFacade = {
      sprite: player,
      speed: run.speed,
      takeDamage: (_ms: number) => hurtPlayer(ctx, 1),
      kill: () => { if (ph) ph.kill(); },
    };
    const liveState = {
      get lives() { return ph && (ph as any).current > 0 ? 1 : 0; },
      get wave() { return run.wave; },
      get waveTotal() { return waveTotal(run); },
      get score() { return ctx.state.score || 0; },
      get over() { return run.over; },
      shielded: false,
      doubleShotUntil: 0,
      invulnerableUntil: 0,
    };
    // Add-ons read the run state both as properties and by calling it.
    const playerState: any = () => liveState;
    for (const k of ['lives', 'wave', 'waveTotal', 'score', 'over', 'shielded', 'doubleShotUntil', 'invulnerableUntil']) {
      Object.defineProperty(playerState, k, {
        get: () => (liveState as any)[k], enumerable: true, configurable: true,
      });
    }
    host.provide({
      scene,
      width,
      height,
      player,
      playerController: controllerFacade,
      playerState,
      playerBounds: new Phaser.Geom.Rectangle(36, 36, width - 72, height - 72),
      enemies: {
        spawn: (o: any) => spawnEnemy(ctx, o?.kind || 'fast', o?.x ?? width / 2, o?.y ?? 40, o?.health),
        spawnWave: (r?: number, c?: number, sx?: number, sy?: number, dx?: number, dy?: number) => {
          if (r && c && Number.isFinite(sx) && Number.isFinite(sy)) {
            spawnWaveEnemies(ctx, 110, { rows: r, cols: c, x: sx, y: sy, stepX: dx, stepY: dy });
          } else {
            spawnWaveEnemies(ctx);
          }
        },
        damage: (e: any, n: number) => damageEnemy(ctx, e, n),
        getEnemies: () => run.enemies,
        setDifficulty: (n: number) => { run.difficulty = clamp(n, 0.5, 3); },
        setTarget: () => { /* player is the implicit target */ },
      },
      // Required by the extra_waves add-on: scales the next spawns.
      setEnemyDifficulty: (n: number) => { run.difficulty = clamp(n, 0.5, 3); },
      drops: enemyShots, // add-ons may create decorative sprites here safely
      combat: combatFacade,
      playerProjectiles: playerShots,
      enemyProjectiles: enemyShots,
      addScore: (n: number) => addScore(ctx, n),
      hurtPlayer: (amount = 1) => hurtPlayer(ctx, amount),
      healPlayer: (amount = 25) => { if (ph) ph.heal(amount); },
      damageEnemy: (e: any, n = 1) => damageEnemy(ctx, e, n),
      startWave: () => startWave(ctx),
      startWaveAt: (n: number) => jumpToWave(ctx, n),
      clearScreenEnemies: (damage = 999) => {
        let killed = 0;
        for (const e of [...run.enemies]) if (damageEnemy(ctx, e, damage)) killed++;
        return killed;
      },
      setPlayerSpeed: (mult: number, ms = 0) => {
        run.speed = clamp(320 * mult, 80, 900);
        run.speedBoostUntil = ms > 0 ? scene.time.now + ms : 0;
      },
      enemySpawnBox: { x: 0, y: 0, w: width, h: 60 },
      bosses,
      depths: DEPTHS,
      state: ctx.state,
    });
  }
}

function spawnEnemy(ctx: GameContext, kind: string, x: number, y: number, health?: number): EnemyLike | null {
  const run = runs.get(ctx);
  if (!run || run.over) return null;
  const { scene, width, height } = ctx;
  const bounds = boundsOf(ctx);
  const scale = run.difficulty;
  let e: EnemyLike;
  try {
    if (kind === 'bruiser') {
      e = new Beetle({
        scene, x, y, bounds,
        health: health ?? Math.round(4 * scale),
        speedScale: scale,
        shellArmor: 1,
      } as any);
    } else if (kind === 'spit') {
      e = new Spitter({
        scene, x, y, bounds,
        health: health ?? Math.round(2 * scale),
        speedScale: scale,
        fireIntervalMs: Math.max(500, 1600 / scale),
        projectileSpeed: ENEMY_SHOT_SPEED,
        onSpit: (sx: number, sy: number, vx: number, vy: number) => {
          if (run.over) return;
          const s = run.enemyShots.create(sx, sy, 'laser_enemy') as Img;
          s.setDepth(DEPTHS.bullet).setRotation(Math.atan2(vy, vx));
          s.setVelocity(vx, vy);
          sfx(ctx, 'sfx_enemy_laser', 0.1);
        },
      } as any);
    } else {
      e = new Runner({
        scene, x, y, bounds,
        health: health ?? Math.round(1 * scale),
        speedScale: scale,
      } as any);
    }
  } catch {
    return null; // partial system failure: skip this spawn, keep playing
  }
  run.enemies.push(e);
  // Add-ons read `active` off enemy objects (homing targets, self-test counts).
  if (!('active' in (e as any))) {
    Object.defineProperty(e, 'active', { get: () => !e.isDead, configurable: true });
  }
  emit(ctx, 'enemy:spawned', e, kind, x, y);
  return e;
}

interface Formation {
  rows: number;
  cols: number;
  x: number;
  y: number;
  stepX?: number;
  stepY?: number;
}

function spawnWaveEnemies(ctx: GameContext, staggerMs = 120, formation?: Formation): void {
  const run = runs.get(ctx);
  if (!run || run.over) return;
  const { width, height } = ctx;
  const schedule = (kind: string, i: number, x?: number, y?: number) => {
    run.pendingSpawns++;
    ctx.scene.time.delayedCall(40 + i * staggerMs, () => {
      run.pendingSpawns = Math.max(0, run.pendingSpawns - 1);
      const p = (x === undefined || y === undefined)
        ? run.spawnPoints[Phaser.Math.Between(0, run.spawnPoints.length - 1)]
        : { x, y };
      spawnEnemy(ctx, kind, p.x, p.y);
    });
  };
  // Formation asked for by an add-on (extra_waves): a grid clamped on screen.
  if (formation) {
    const { rows, cols } = formation;
    const gx = formation.stepX || 80, gy = formation.stepY || 55;
    const kinds = ['fast', 'spit', 'bruiser', 'fast'];
    let i = 0;
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        schedule(
          kinds[(i + r) % kinds.length], i++,
          clamp(formation.x + (c - (cols - 1) / 2) * gx, 40, width - 40),
          clamp(formation.y + (r - (rows - 1) / 2) * gy, 40, height - 40),
        );
      }
    }
    return;
  }
  const w = run.wave;
  const fast = 3 + w * 2;
  const bruisers = Math.floor(w / 2);
  const spitters = Math.min(w, 4);
  let i = 0;
  for (let k = 0; k < fast; k++) schedule('fast', i++);
  for (let k = 0; k < bruisers; k++) schedule('bruiser', i++);
  for (let k = 0; k < spitters; k++) schedule('spit', i++);
}

/** Waves in this campaign: the wave table plus anything appended to it. */
function waveTotal(run: Run): number {
  return TOTAL_WAVES + Math.max(0, run.extraWaves);
}

/** Jump straight to wave n; a jump past the table extends the campaign. */
function jumpToWave(ctx: GameContext, n: number): void {
  const run = runs.get(ctx);
  if (!run || run.over) return;
  const target = clamp(Math.floor(Number(n) || 1), 1, TOTAL_WAVES + 20);
  if (target > TOTAL_WAVES) run.extraWaves = Math.max(run.extraWaves, target - TOTAL_WAVES);
  run.wave = target - 1;
  run.betweenWaves = true;
  run.clearCheckAt = 0;
  startWave(ctx);
}

function startWave(ctx: GameContext): void {
  const run = runs.get(ctx);
  if (!run || run.over || run.wave >= waveTotal(run)) return;
  run.wave += 1;
  run.betweenWaves = true;
  run.waveSpawned = false;
  run.clearCheckAt = 0;
  run.difficulty = 1 + run.wave * 0.12;
  try { run.banners.showWaveBanner(run.wave); } catch { /* banner optional */ }
  const h = hud(ctx);
  if (h) h.setWave(run.wave, waveTotal(run));
  const waveNo = run.wave;
  // The opening wave lands fast: the banner is a beat, not a wait.
  const lead = waveNo === 1 ? 300 : 700;
  ctx.scene.time.delayedCall(lead, () => {
    if (!runs.has(ctx) || run.over || run.wave !== waveNo) return;
    run.betweenWaves = false;
    run.waveSpawned = true;
    spawnWaveEnemies(ctx, waveNo === 1 ? 70 : 120);
    emit(ctx, 'wave:start', waveNo, waveTotal(run));
  });
}

/** Close the current wave: pay out, announce it, then advance or win. */
function finishWave(ctx: GameContext, time: number): void {
  const run = runs.get(ctx);
  if (!run || run.over) return;
  run.clearCheckAt = 0;
  addScore(ctx, 500 * run.wave);
  emit(ctx, 'wave:clear', run.wave);
  if (run.enemies.length > 0 || run.pendingSpawns > 0) {
    run.waveSpawned = true; // an add-on re-seeded this same wave
    return;
  }
  run.waveSpawned = false;
  if (run.wave >= waveTotal(run)) {
    endRun(ctx, true);
  } else {
    run.nextWaveAt = time + INTERMISSION_MS;
    ctx.scene.time.delayedCall(INTERMISSION_MS, () => startWave(ctx));
  }
}

function damageEnemy(ctx: GameContext, enemy: any, amount: number): boolean {
  const run = runs.get(ctx);
  if (!run || !enemy || run.over) return false;
  let destroyed = false;
  try {
    enemy.applyDamage(amount);
    destroyed = !!enemy.isDead;
  } catch {
    destroyed = true;
  }
  if (destroyed) killEnemy(ctx, enemy);
  return destroyed;
}

function killEnemy(ctx: GameContext, enemy: any): void {
  const run = runs.get(ctx);
  if (!run) return;
  const idx = run.enemies.indexOf(enemy);
  if (idx >= 0) run.enemies.splice(idx, 1);
  const x = enemy.x ?? 0, y = enemy.y ?? 0;
  const kind = String(enemy.getData?.('kind') || 'fast');
  const points = kind === 'bruiser' ? 300 : kind === 'spit' ? 200 : 100;
  boom(ctx, x, y, kind === 'bruiser');
  sfx(ctx, 'sfx_explode', 0.25);
  addScore(ctx, points);
  emit(ctx, 'enemy:killed', enemy, kind, points);
  // Health pickup drop chance.
  const pm = ctx.sys.pickupManager;
  if (pm && Math.random() < 0.16) {
    try {
      const p = pm.spawn(x, y);
      if (p) emit(ctx, 'powerup:drop', x, y, 'powerup_shield');
    } catch { /* degrade gracefully */ }
  }
}

function hurtPlayer(ctx: GameContext, amount = 1): void {
  const run = runs.get(ctx);
  if (!run || run.over) return;
  const ph = ctx.sys.playerHealth;
  let landed = true;
  if (ph) {
    landed = ph.takeDamage(amount, run.player.x, run.player.y - 50);
    if (!landed) return;
  } else {
    // Fallback when the health system is unavailable: simple 3-hit rule.
    run.player.setData('hits', (Number(run.player.getData('hits')) || 0) + 1);
    if (Number(run.player.getData('hits')) >= 3) { endRun(ctx, false); return; }
  }
  if (ctx.sys.screenShake) ctx.sys.screenShake.shake({ intensity: 0.008, durationMs: 180 });
  sfx(ctx, 'sfx_hurt', 0.4);
  boom(ctx, run.player.x, run.player.y, false);
  const h = hud(ctx);
  if (h && typeof h.onDamage === 'function') h.onDamage();
  if (ph) h && h.setHealth(ph.current, 100);
  emit(ctx, 'player:hurt', ph && ph.current > 0 ? 1 : 0);
  ctx.scene.tweens.add({
    targets: run.player, alpha: 0.3, yoyo: true, repeat: 5, duration: 90,
    onComplete: () => run.player.setAlpha(1),
  });
  if (ph && ph.isDead) endRun(ctx, false);
}

function endRun(ctx: GameContext, won: boolean): void {
  const run = runs.get(ctx);
  if (!run || run.over) return;
  run.over = true;
  if (won) {
    try { run.banners.showVictory(); } catch { /* optional */ }
    emit(ctx, 'sector:clear');
  } else {
    try { run.banners.showDefeat(); } catch { /* optional */ }
    boom(ctx, run.player.x, run.player.y, true);
    sfx(ctx, 'sfx_lose', 0.5);
    run.player.setVisible(false);
    (run.player.body as Phaser.Physics.Arcade.Body).enable = false;
  }
  emit(ctx, 'game:over', won, ctx.state.score || 0);
  ctx.scene.time.delayedCall(1300, () => ctx.gameOver({ won }));
}

export function tick(ctx: GameContext, time: number, delta: number): void {
  const run = runs.get(ctx);
  if (!run) return;
  const { scene, width, height } = ctx;
  const player = run.player;

  run.bg.tilePositionX += delta * 0.01;
  run.bg.tilePositionY -= delta * 0.013;

  if (run.over) {
    cullShots(ctx, width, height);
    return;
  }

  // --- Input & movement (WASD + mouse aim, hard requirement) ---
  const snap = ctx.sys.playerInput
    ? ctx.sys.playerInput.read(true)
    : { moveX: 0, moveY: 0, moving: false, firing: false, aimX: null, aimY: null };
  const speed = time < run.speedBoostUntil ? run.speed : 320;
  if (snap.moving) {
    const len = Math.hypot(snap.moveX, snap.moveY) || 1;
    player.setVelocity((snap.moveX / len) * speed, (snap.moveY / len) * speed);
  } else {
    player.setVelocity(player.body.velocity.x * 0.85, player.body.velocity.y * 0.85);
  }
  run.thruster.setPosition(player.x, player.y + 26)
    .setAlpha(snap.moving ? 0.95 : 0.45)
    .setScale(0.5, snap.moving ? 0.75 : 0.5);

  // --- Turret aim & fire ---
  run.turret.update(delta, snap.aimX, snap.aimY, !!snap.firing);

  // --- Enemies ---
  const target = { x: player.x, y: player.y };
  for (const e of [...run.enemies]) {
    try {
      e.update(time, delta, target);
    } catch { /* a broken enemy degrades to a static obstacle */ }
    if (e.isDead) { killEnemy(ctx, e); continue; }
    // Contact damage.
    if (dist(e.x, e.y, player.x, player.y) < PLAYER_RADIUS + 22) {
      hurtPlayer(ctx, 1);
      damageEnemy(ctx, e, 2);
    }
  }

  // --- Projectile collisions (manual circle tests; overlap order-proof) ---
  const shots = run.playerShots.getChildren() as Img[];
  for (const shot of shots) {
    if (!shot.active) continue;
    for (const e of [...run.enemies]) {
      if (!e || e.isDead) continue;
      if (dist(shot.x, shot.y, e.x, e.y) < 30) {
        shot.destroy();
        if (ctx.sys.particleFX) ctx.sys.particleFX.impact(shot.x, shot.y);
        damageEnemy(ctx, e, 1);
        break;
      }
    }
  }
  for (const shot of run.enemyShots.getChildren() as Img[]) {
    if (!shot.active) continue;
    if (dist(shot.x, shot.y, player.x, player.y) < PLAYER_RADIUS + 8) {
      shot.destroy();
      hurtPlayer(ctx, 1);
    }
  }
  cullShots(ctx, width, height);

  // --- Wave progression ---
  if (run.betweenWaves && run.wave === 0 && time >= run.nextWaveAt) {
    startWave(ctx);
  } else if (!run.betweenWaves && run.waveSpawned) {
    if (run.enemies.length > 0 || run.pendingSpawns > 0) {
      run.clearCheckAt = 0;
    } else if (run.clearCheckAt === 0) {
      run.clearCheckAt = time + CLEAR_GRACE_MS;
    } else if (time >= run.clearCheckAt) {
      finishWave(ctx, time);
    }
  } else {
    run.clearCheckAt = 0;
  }
}

function cullShots(ctx: GameContext, width: number, height: number): void {
  const run = runs.get(ctx);
  if (!run) return;
  const m = 60;
  for (const g of [run.playerShots, run.enemyShots]) {
    for (const o of g.getChildren() as Img[]) {
      if (o.active && (o.x < -m || o.x > width + m || o.y < -m || o.y > height + m)) o.destroy();
    }
  }
}