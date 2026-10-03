import Phaser from 'phaser';
import {
  CollectibleSystem,
  CombatSystem,
  HudOverlay,
  LevelFactory,
  LevelManager,
  PlayerController,
  ProgressState,
  updateFlyer,
  updateWalker,
} from './systems';
import type { GameContext } from './scenes/GameScene';

// Crystal Caverns: three levels (surface -> cave -> fortress). Score, crystals
// and lives carry between levels through the registry; a fresh run from the
// menu starts at the surface with three lives.

type LevelId = 'surface' | 'cave' | 'fortress';
const ORDER: LevelId[] = ['surface', 'cave', 'fortress'];
const TILE = 64;
const CARRY_KEY = 'cc_carry';
let START_LIVES = 5;
let STOMP_POINTS = 100;
let CRYSTAL_POINTS = 50;

const THEMES: Record<LevelId, { sky: number; tint: number; bgTint: number; title: string }> = {
  surface: { sky: 0x8fd3ff, tint: 0xffffff, bgTint: 0xd6efff, title: 'LEVEL 1 - GRASSY SURFACE' },
  cave: { sky: 0x1b1630, tint: 0xa9a2d8, bgTint: 0x4a4270, title: 'LEVEL 2 - UNDERGROUND CAVE' },
  fortress: { sky: 0x2a0d0a, tint: 0xffa07a, bgTint: 0x8a3020, title: 'LEVEL 3 - LAVA FORTRESS' },
};

interface Enemy extends Phaser.Physics.Arcade.Sprite {
  minX?: number; maxX?: number; minY?: number; maxY?: number; direction?: number; kind?: 'walker' | 'flyer';
}

interface Run {
  levelId: LevelId;
  manager: LevelManager;
  level: ReturnType<LevelManager['load']>;
  controller: PlayerController;
  player: Phaser.Physics.Arcade.Sprite;
  progress: ProgressState;
  collectibles: CollectibleSystem;
  combat: CombatSystem;
  hud: HudOverlay;
  enemies: Enemy[];
  movingTiles: Phaser.Physics.Arcade.Sprite[];
  bg: Phaser.GameObjects.TileSprite;
  lastVy: number;
  animClock: number;
  done: boolean;
}

let run: Run | null = null;

function sfx(scene: Phaser.Scene, key: string, volume = 0.5): void {
  if (scene.cache.audio.exists(key)) scene.sound.play(key, { volume });
}

function banner(scene: Phaser.Scene, text: string, color = '#ffe47a', ms = 1800): void {
  const t = scene.add.text(scene.scale.width / 2, scene.scale.height * 0.4, text, {
    fontFamily: 'Arial, sans-serif', fontSize: '34px', color, stroke: '#10102a', strokeThickness: 6,
  }).setOrigin(0.5).setScrollFactor(0).setDepth(200);
  scene.tweens.add({ targets: t, alpha: 0, delay: ms, duration: 500, onComplete: () => t.destroy() });
}

function addPoints(r: Run, points: number): void {
  const s = r.progress.snapshot();
  r.progress.restore({ ...s, score: s.score + points });
}

function spawnPickups(scene: Phaser.Scene, r: Run): void {
  const def: any = r.level.definition;
  const blocked = new Set<number>([...def.spikes.map((s: any) => s.col), def.checkpoint.col, def.playerStart.col]);
  const points: { x: number; y: number; kind: 'crystal' | 'heart' }[] = [];
  // Crystals floating over each stretch of ground, every few tiles.
  for (const span of def.ground) {
    for (let col = span.from + 2; col < span.to - 1 && col < def.goal.col - 1; col += 4) {
      if (!blocked.has(col)) points.push({ x: (col + 0.5) * TILE, y: (def.groundRow - 1.5) * TILE, kind: 'crystal' });
    }
  }
  // A row of crystals on each static platform: the reward for climbing.
  for (const p of def.platforms) {
    if (p.path) continue;
    for (let i = 0; i < p.length; i += 1) {
      points.push({ x: (p.col + i + 0.5) * TILE, y: (p.row - 0.9) * TILE, kind: 'crystal' });
    }
  }
  // One heart above the highest moving platform's route.
  const movers = def.platforms.filter((p: any) => p.path).sort((a: any, b: any) => a.row - b.row);
  if (movers.length) {
    const m = movers[0];
    const col = (m.path[0].col + m.path[m.path.length - 1].col) / 2 + m.length / 2;
    points.push({ x: col * TILE, y: (m.row - 1.4) * TILE, kind: 'heart' });
  }

  points.forEach((pt, i) => {
    const pickupDef = {
      id: `${r.levelId}-${pt.kind}-${i}`, kind: pt.kind, x: pt.x, y: pt.y,
      textureKey: pt.kind === 'heart' ? 'hud_heart' : 'coin',
      scoreValue: pt.kind === 'heart' ? 0 : CRYSTAL_POINTS,
    };
    const sprite = r.collectibles.createPickup(pickupDef) as unknown as Phaser.Physics.Arcade.Image | null;
    if (!sprite) return;
    sprite.setScale(pt.kind === 'heart' ? 0.6 : 0.7);
    scene.tweens.add({ targets: sprite, y: pt.y - 8, duration: 700 + (i % 5) * 60, yoyo: true, repeat: -1, ease: 'Sine.inOut' });
    scene.physics.add.overlap(r.player, sprite, () => {
      if (!sprite.active || r.done) return;
      if (!r.collectibles.collectPickup(pickupDef)) return;
      sfx(scene, pt.kind === 'heart' ? 'sfx_select' : 'sfx_coin');
      sprite.disableBody(true, false);
      scene.tweens.killTweensOf(sprite);
      scene.tweens.add({ targets: sprite, y: sprite.y - 40, alpha: 0, duration: 250, onComplete: () => sprite.destroy() });
      r.hud.refresh();
    });
  });
}

function spawnEnemies(ctx: GameContext, r: Run): void {
  const scene = ctx.scene;
  const def: any = r.level.definition;
  const factory = ctx.sys.enemyFactory;
  const tier = ORDER.indexOf(r.levelId);
  // Walkers patrol the ground spans after the first (more on later levels).
  def.ground.slice(1).forEach((span: any, i: number) => {
    if (i >= 2 + tier) return;
    let minX = (span.from + 1.5) * TILE;
    const maxX = (span.to - 1.5) * TILE;
    // Keep the checkpoint a safe spot: patrol only the stretch after it.
    const cpX = (def.checkpoint.col + 0.5) * TILE;
    if (cpX >= minX - TILE && cpX <= maxX) minX = cpX + 2.5 * TILE;
    if (maxX - minX < TILE * 3) return;
    const e = factory.create({ x: (minX + maxX) / 2, y: (def.groundRow - 0.7) * TILE, texture: 'enemy_walk_a', behavior: 'walker', minX, maxX }) as Enemy;
    e.kind = 'walker'; e.minX = minX; e.maxX = maxX; e.direction = -1;
    (e.body as Phaser.Physics.Arcade.Body).setGravityY(1500);
    scene.physics.add.collider(e, r.level.solids as any);
    r.enemies.push(e);
  });
  // Flyers bob over the gaps: one on the surface, two in the cave, three in the fortress.
  let flyers = 0;
  for (let i = def.ground.length - 1; i >= 1 && flyers < 1 + tier; i -= 1) {
    const gapX = ((def.ground[i - 1].to + def.ground[i].from) / 2) * TILE;
    // High enough that a single jump over the gap passes underneath; a double jump can stomp.
    const y = (def.groundRow - 4.6) * TILE;
    const e = factory.create({ x: gapX, y, texture: 'enemy_walk_a', behavior: 'flyer', minY: y - 28, maxY: y + 28 }) as Enemy;
    e.kind = 'flyer'; e.minY = y - 28; e.maxY = y + 28;
    (e.body as Phaser.Physics.Arcade.Body).setAllowGravity(false);
    e.setTint(0xff9de2);
    r.enemies.push(e);
    flyers += 1;
  }
  for (const e of r.enemies) {
    r.combat.trackEnemy(e as any);
    scene.physics.add.overlap(r.player, e, () => {
      if (r.done || !e.active) return;
      if (r.combat.resolveEnemyContact(e as any, scene.time.now) === 'stomp') {
        e.setTexture('enemy_flat');
        (e.body as Phaser.Physics.Arcade.Body).setVelocity(0, 0);
        scene.tweens.add({ targets: e, alpha: 0, duration: 400, delay: 250, onComplete: () => e.destroy() });
      }
    });
  }
}

function hurt(scene: Phaser.Scene, r: Run): void {
  r.collectibles.loseLife(1);
  sfx(scene, 'sfx_hurt');
  scene.cameras.main.shake(160, 0.008);
  r.hud.refresh();
}

function levelDone(ctx: GameContext, r: Run): void {
  if (r.done) return;
  const outcome = r.manager.triggerGoal();
  if (!outcome) return;
  r.done = true;
  const scene = ctx.scene;
  const body = r.player.body as Phaser.Physics.Arcade.Body;
  sfx(scene, 'sfx_select', 0.7);
  body.setVelocity(0, 0).setAcceleration(0, 0).setAllowGravity(false);
  ctx.state.score = r.progress.score;
  if (outcome.nextLevelId) {
    const s = r.progress.snapshot();
    scene.registry.set(CARRY_KEY, { level: outcome.nextLevelId, score: s.score, crystals: s.crystals, lives: s.lives });
    banner(scene, 'LEVEL COMPLETE!', '#b9f2d0', 1200);
    scene.time.delayedCall(1700, () => scene.scene.restart());
  } else {
    banner(scene, 'THE CAVERNS ARE CLEARED!', '#b9f2d0', 1200);
    scene.time.delayedCall(1700, () => ctx.gameOver({
      won: true, score: r.progress.score, message: `You Win! ${r.progress.crystals} crystal${r.progress.crystals === 1 ? "" : "s"}`,
    }));
  }
}

export async function setup(ctx: GameContext): Promise<void> {
  const scene = ctx.scene;
  const carry = scene.registry.get(CARRY_KEY) as { level: LevelId; score: number; crystals: number; lives: number } | undefined;
  scene.registry.remove(CARRY_KEY);
  const levelId: LevelId = carry && ORDER.includes(carry.level) ? carry.level : 'surface';
  const theme = THEMES[levelId];

  const manager = new LevelManager(new LevelFactory());
  const level = manager.load(scene as any, levelId);
  if (level.errorState) throw new Error(level.errorState.message);

  // The player and walkers carry their own gravity; world gravity stays off
  // so pickups and flyers hang in the air.
  scene.physics.world.gravity.y = 0;
  scene.physics.world.setBounds(0, 0, level.worldWidth, level.worldHeight + 400);
  scene.cameras.main.setBounds(0, 0, level.worldWidth, level.worldHeight);
  scene.cameras.main.setBackgroundColor(theme.sky);
  const bg = scene.add.tileSprite(0, 0, ctx.width, ctx.height, 'background')
    .setOrigin(0, 0).setScrollFactor(0).setDepth(-10).setTint(theme.bgTint);
  // Scale the 256px tile so one repeat spans the full screen height.
  const bgScale = ctx.height / scene.textures.get('background').getSourceImage().height;
  bg.setTileScale(bgScale, bgScale);
  if (levelId !== 'surface') {
    for (const obj of scene.children.list as any[]) {
      if (obj.texture && /^(ground_|platform_)/.test(obj.texture.key)) obj.setTint(theme.tint);
    }
  }

  const progress = new ProgressState({
    level: levelId, maxLives: START_LIVES,
    lives: carry ? carry.lives : START_LIVES, score: carry ? carry.score : 0, crystals: carry ? carry.crystals : 0,
  });
  ctx.state.score = progress.score;

  const controller = new PlayerController(scene, level.spawn.x, level.spawn.y - 8);
  const player = controller.sprite;
  player.setDepth(20).setCollideWorldBounds(false);

  const collectibles = new CollectibleSystem(scene as any, progress, {
    onGameOver: () => {
      if (!run || run.done) return;
      run.done = true;
      scene.registry.remove(CARRY_KEY);
      ctx.gameOver({ won: false, score: progress.score, message: 'Game Over' });
    },
  });
  const hud = new HudOverlay(scene as any, progress, { width: ctx.width, maxLives: START_LIVES, depth: 150 });
  const combat = new CombatSystem(scene as any, player as any, {
    onStomp: () => { if (run) { addPoints(run, STOMP_POINTS); sfx(scene, 'sfx_bump'); run.hud.refresh(); } },
    onPlayerHurt: () => { if (run) hurt(scene, run); },
  });

  // Floating platforms are one-way: jump up through them, land on top. (A
  // platform over the first spike otherwise cut every jump short.) Moving
  // platform tiles sit in their own dynamic groups, not on the built level,
  // so collect them here to collide with.
  for (const t of (level.platforms as any).getChildren?.() ?? []) {
    const b = t.body as Phaser.Physics.Arcade.StaticBody;
    b.checkCollision.down = b.checkCollision.left = b.checkCollision.right = false;
  }
  const movingTiles = (scene.children.list as any[]).filter(o =>
    o.body instanceof Phaser.Physics.Arcade.Body && o.texture && /^platform_/.test(o.texture.key));
  for (const t of movingTiles) {
    const b = t.body as Phaser.Physics.Arcade.Body;
    b.setImmovable(true).setAllowGravity(false);
    b.checkCollision.down = b.checkCollision.left = b.checkCollision.right = false;
  }

  const def: any = level.definition;
  const checkpointFlag = scene.add.image((def.checkpoint.col + 0.5) * TILE, (def.checkpoint.row + 0.5) * TILE, 'flag_b')
    .setDepth(6).setTint(0x777777).setScale(0.8);
  const goalFlag = scene.add.image((def.goal.col + 0.5) * TILE, (def.goal.row + 0.5) * TILE, 'flag_a').setDepth(6);
  scene.time.addEvent({ delay: 300, loop: true, callback: () => goalFlag.setTexture(goalFlag.texture.key === 'flag_a' ? 'flag_b' : 'flag_a') });

  run = {
    levelId, manager, level, controller, player, progress, collectibles, combat, hud,
    enemies: [], movingTiles, bg, lastVy: 0, animClock: 0, done: false,
  };
  const r = run;

  scene.physics.add.collider(player, level.solids as any);
  scene.physics.add.collider(player, level.platforms as any);
  if (movingTiles.length) scene.physics.add.collider(player, movingTiles);
  scene.physics.add.overlap(player, level.spikes as any, (_p, spike: any) => {
    if (!r.done) combat.applyDamage(1, spike, scene.time.now);
  });
  scene.physics.add.overlap(player, level.checkpointTrigger as any, () => {
    if (manager.activateCheckpoint(player as any)) {
      checkpointFlag.clearTint().setTexture('flag_a');
      sfx(scene, 'sfx_select');
      banner(scene, 'CHECKPOINT', '#9ff5ff', 900);
    }
  });
  scene.physics.add.overlap(player, level.goalTrigger as any, () => levelDone(ctx, r));

  spawnPickups(scene, r);
  spawnEnemies(ctx, r);

  scene.cameras.main.startFollow(player, true, 0.12, 0.12);
  scene.cameras.main.fadeIn(350);
  banner(scene, theme.title);
  hud.refresh();

  scene.events.once(Phaser.Scenes.Events.SHUTDOWN, () => {
    if (run === r) run = null;
    hud.destroy();
    controller.destroy();
  });
}

export function tick(ctx: GameContext, time: number, delta: number): void {
  const r = run;
  if (!r || r.done) return;
  const scene = ctx.scene;
  const body = r.player.body as Phaser.Physics.Arcade.Body;

  // Advance moving platforms and carry a player standing on one.
  const before = r.movingTiles.map(t => t.x);
  r.manager.update(delta);
  r.movingTiles.forEach((t, i) => {
    const tb = t.body as Phaser.Physics.Arcade.Body;
    tb.updateFromGameObject();
    const dx = t.x - before[i];
    if (dx && body.touching.down && Math.abs(body.bottom - tb.top) < 8 && body.right > tb.left && body.left < tb.right) {
      r.player.x += dx;
    }
  });

  r.controller.update(time, delta);
  if (r.lastVy > -200 && body.velocity.y < -450) sfx(scene, 'sfx_jump', 0.35);
  r.lastVy = body.velocity.y;

  r.animClock += delta;
  const flip = r.animClock > 220;
  if (flip) r.animClock = 0;
  for (const e of r.enemies) {
    if (!e.active || !(e.body as Phaser.Physics.Arcade.Body)?.enable) continue;
    if (e.kind === 'walker') updateWalker(e as any, delta); else updateFlyer(e as any, time);
    if (flip) e.setTexture(e.texture.key === 'enemy_walk_a' ? 'enemy_walk_b' : 'enemy_walk_a');
  }
  r.combat.update(time);

  // Fell into a gap: lose a life, then return to the last checkpoint.
  if (r.player.y > r.level.worldHeight + 60) {
    hurt(scene, r);
    if (r.progress.isGameOver) return;
    const pos = r.manager.respawn(r.player as any) ?? r.level.spawn;
    body.reset(pos.x, pos.y - 8);
    scene.cameras.main.flash(200, 255, 255, 255);
  }

  r.bg.tilePositionX = (scene.cameras.main.scrollX * 0.3) / r.bg.tileScaleX;
  ctx.state.score = r.progress.score;
  r.hud.refresh();
}

/** Knobs from asset_manifest/config.json (called by the preloader before the first scene; see skill_seeds/add_knobs.py). */
export function applyKnobs(c: Record<string, any>): void {
  const n = (v: any, lo: number, hi: number, d: number) => (typeof v === 'number' && isFinite(v) ? Math.min(hi, Math.max(lo, v)) : d);
  START_LIVES = Math.round(n(c.lives, 1, 9, START_LIVES));
  STOMP_POINTS = Math.round(n(c.stompPoints, 10, 500, STOMP_POINTS));
  CRYSTAL_POINTS = Math.round(n(c.crystalPoints, 10, 500, CRYSTAL_POINTS));
}
