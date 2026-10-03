import Phaser from 'phaser';
import { LauncherSystem, StructureSystem, HudUiSystem, LevelDef } from './systems';
import type { GameContext } from './scenes/GameScene';

const SHOTS_PER_LEVEL = [3, 4, 5, 5, 6];
let TOTAL_LEVELS = 5;
let IMPACT_THRESHOLD = 3.5;
const GROUND_Y = 510;
const SLING_X = 180;
const SLING_Y = 430;

// Classic tower construction: base foundation, posts, planks as beams, stacked storeys in levels 2+
const LEVELS: LevelDef[] = [
  // Level 1: Wood only - simple 2-storey tower with horizontal beams
  {
    blocks: [
      { x: 480, y: 505, piece: 'square', material: 'wood' },
      { x: 560, y: 505, piece: 'square', material: 'wood' },
      { x: 640, y: 505, piece: 'square', material: 'wood' },
      { x: 480, y: 445, piece: 'post', material: 'wood' },
      { x: 640, y: 445, piece: 'post', material: 'wood' },
      { x: 560, y: 392, piece: 'plank', material: 'wood' },
      { x: 480, y: 385, piece: 'post', material: 'wood' },
      { x: 640, y: 385, piece: 'post', material: 'wood' },
      { x: 560, y: 332, piece: 'plank', material: 'wood' },
      { x: 560, y: 279, piece: 'square', material: 'wood' },
    ],
    enemies: [
      { x: 560, y: 295, type: 'alien', variant: 'beige' },
    ],
  },
  // Level 2: Stone (heavier) towers + wood roofs
  {
    blocks: [
      { x: 420, y: 505, piece: 'square', material: 'stone' },
      { x: 500, y: 505, piece: 'square', material: 'stone' },
      { x: 580, y: 505, piece: 'square', material: 'stone' },
      { x: 660, y: 505, piece: 'square', material: 'stone' },
      { x: 500, y: 445, piece: 'post', material: 'stone' },
      { x: 660, y: 445, piece: 'post', material: 'stone' },
      { x: 580, y: 392, piece: 'plank', material: 'wood' },
      { x: 500, y: 385, piece: 'post', material: 'stone' },
      { x: 660, y: 385, piece: 'post', material: 'stone' },
      { x: 580, y: 332, piece: 'plank', material: 'wood' },
      { x: 500, y: 279, piece: 'square', material: 'stone' },
      { x: 660, y: 279, piece: 'square', material: 'stone' },
      { x: 500, y: 226, piece: 'post', material: 'stone' },
      { x: 660, y: 226, piece: 'post', material: 'stone' },
      { x: 580, y: 173, piece: 'plank', material: 'wood' },
      { x: 580, y: 120, piece: 'square', material: 'stone' },
    ],
    enemies: [
      { x: 500, y: 300, type: 'alien', variant: 'green' },
      { x: 660, y: 300, type: 'alien', variant: 'pink' },
    ],
  },
  // Level 3: Glass (fragile) + wood + stone mix
  {
    blocks: [
      { x: 450, y: 505, piece: 'square', material: 'stone' },
      { x: 530, y: 505, piece: 'square', material: 'stone' },
      { x: 610, y: 505, piece: 'square', material: 'stone' },
      { x: 690, y: 505, piece: 'square', material: 'stone' },
      { x: 530, y: 445, piece: 'post', material: 'stone' },
      { x: 690, y: 445, piece: 'post', material: 'glass' },
      { x: 610, y: 392, piece: 'plank', material: 'wood' },
      { x: 530, y: 385, piece: 'post', material: 'glass' },
      { x: 690, y: 385, piece: 'post', material: 'stone' },
      { x: 610, y: 332, piece: 'plank', material: 'glass' },
      { x: 530, y: 279, piece: 'square', material: 'glass' },
      { x: 690, y: 279, piece: 'square', material: 'glass' },
      { x: 530, y: 226, piece: 'post', material: 'glass' },
      { x: 690, y: 226, piece: 'post', material: 'stone' },
      { x: 610, y: 173, piece: 'plank', material: 'glass' },
      { x: 530, y: 120, piece: 'square', material: 'glass' },
      { x: 690, y: 120, piece: 'square', material: 'glass' },
      { x: 610, y: 67, piece: 'post', material: 'glass' },
      { x: 610, y: 14, piece: 'plank', material: 'glass' },
    ],
    enemies: [
      { x: 530, y: 300, type: 'alien', variant: 'green' },
      { x: 690, y: 300, type: 'alien', variant: 'pink' },
      { x: 610, y: 240, type: 'alien', variant: 'beige' },
    ],
  },
  // Level 4: Two stone towers with glass bridges
  {
    blocks: [
      { x: 380, y: 505, piece: 'square', material: 'stone' },
      { x: 460, y: 505, piece: 'square', material: 'stone' },
      { x: 540, y: 505, piece: 'square', material: 'stone' },
      { x: 620, y: 505, piece: 'square', material: 'stone' },
      { x: 700, y: 505, piece: 'square', material: 'stone' },
      { x: 780, y: 505, piece: 'square', material: 'stone' },
      { x: 380, y: 445, piece: 'post', material: 'stone' },
      { x: 540, y: 445, piece: 'post', material: 'stone' },
      { x: 700, y: 445, piece: 'post', material: 'stone' },
      { x: 780, y: 445, piece: 'post', material: 'stone' },
      { x: 460, y: 392, piece: 'plank', material: 'wood' },
      { x: 620, y: 392, piece: 'plank', material: 'wood' },
      { x: 380, y: 385, piece: 'post', material: 'stone' },
      { x: 540, y: 385, piece: 'post', material: 'stone' },
      { x: 700, y: 385, piece: 'post', material: 'stone' },
      { x: 780, y: 385, piece: 'post', material: 'stone' },
      { x: 460, y: 332, piece: 'plank', material: 'wood' },
      { x: 620, y: 332, piece: 'plank', material: 'wood' },
      { x: 460, y: 279, piece: 'square', material: 'stone' },
      { x: 620, y: 279, piece: 'square', material: 'stone' },
      { x: 460, y: 226, piece: 'post', material: 'stone' },
      { x: 620, y: 226, piece: 'post', material: 'stone' },
      { x: 540, y: 173, piece: 'plank', material: 'wood' },
      { x: 540, y: 120, piece: 'square', material: 'stone' },
    ],
    enemies: [
      { x: 380, y: 300, type: 'alien', variant: 'green' },
      { x: 700, y: 300, type: 'alien', variant: 'pink' },
      { x: 540, y: 240, type: 'alien', variant: 'beige' },
      { x: 540, y: 80, type: 'alien', variant: 'blue' },
    ],
  },
  // Level 5: Three towers, complex structure with glass bridges
  {
    blocks: [
      { x: 380, y: 505, piece: 'square', material: 'stone' },
      { x: 460, y: 505, piece: 'square', material: 'stone' },
      { x: 540, y: 505, piece: 'square', material: 'stone' },
      { x: 620, y: 505, piece: 'square', material: 'stone' },
      { x: 700, y: 505, piece: 'square', material: 'stone' },
      { x: 780, y: 505, piece: 'square', material: 'stone' },
      { x: 860, y: 505, piece: 'square', material: 'stone' },
      { x: 940, y: 505, piece: 'square', material: 'stone' },
      { x: 460, y: 445, piece: 'post', material: 'stone' },
      { x: 620, y: 445, piece: 'post', material: 'wood' },
      { x: 780, y: 445, piece: 'post', material: 'stone' },
      { x: 940, y: 445, piece: 'post', material: 'stone' },
      { x: 540, y: 392, piece: 'plank', material: 'glass' },
      { x: 700, y: 392, piece: 'plank', material: 'glass' },
      { x: 860, y: 392, piece: 'plank', material: 'wood' },
      { x: 460, y: 385, piece: 'post', material: 'stone' },
      { x: 620, y: 385, piece: 'post', material: 'wood' },
      { x: 780, y: 385, piece: 'post', material: 'stone' },
      { x: 940, y: 385, piece: 'post', material: 'stone' },
      { x: 540, y: 332, piece: 'plank', material: 'wood' },
      { x: 700, y: 332, piece: 'plank', material: 'wood' },
      { x: 860, y: 332, piece: 'plank', material: 'wood' },
      { x: 540, y: 279, piece: 'square', material: 'glass' },
      { x: 700, y: 279, piece: 'square', material: 'glass' },
      { x: 860, y: 279, piece: 'square', material: 'glass' },
      { x: 540, y: 226, piece: 'post', material: 'glass' },
      { x: 700, y: 226, piece: 'post', material: 'glass' },
      { x: 860, y: 226, piece: 'post', material: 'stone' },
      { x: 620, y: 173, piece: 'plank', material: 'glass' },
      { x: 540, y: 120, piece: 'square', material: 'glass' },
      { x: 700, y: 120, piece: 'square', material: 'glass' },
      { x: 860, y: 120, piece: 'square', material: 'glass' },
      { x: 620, y: 67, piece: 'post', material: 'glass' },
      { x: 620, y: 14, piece: 'plank', material: 'glass' },
    ],
    enemies: [
      { x: 460, y: 300, type: 'alien', variant: 'green' },
      { x: 700, y: 300, type: 'alien', variant: 'pink' },
      { x: 940, y: 300, type: 'alien', variant: 'beige' },
      { x: 620, y: 240, type: 'alien', variant: 'blue' },
      { x: 620, y: 80, type: 'alien', variant: 'green' },
    ],
  },
];


interface Run {
  scene: Phaser.Scene;
  structure: StructureSystem;
  launcher: LauncherSystem;
  hud: HudUiSystem;
  level: number;
  shotsLeft: number;
  score: number;
  stars: number;
  launched: boolean;
  over: boolean;
  levelStarting: boolean;
}

const runs = new WeakMap<GameContext, Run>();

function sfx(scene: Phaser.Scene, key: string, volume = 0.35): void {
  if (scene.cache.audio.exists(key)) { scene.sound.play(key, { volume }); }
}

function boom(scene: Phaser.Scene, x: number, y: number, scale = 0.8): void {
  const fx = scene.add.image(x, y, 'explosion').setDepth(20).setScale(scale * 0.35).setAngle(Phaser.Math.Between(0, 359));
  scene.tweens.add({ targets: fx, scale, alpha: 0, duration: 400, ease: 'Quad.out', onComplete: () => fx.destroy() });
}

function flashBg(scene: Phaser.Scene, color = 0xffffff): void {
  const cam = scene.cameras.main;
  const { width, height } = scene.scale;
  const f = scene.add.image(width / 2, height / 2, 'explosion').setDepth(50).setDisplaySize(width, height).setOrigin(0.5).setAlpha(0.35);
  f.setTint(color);
  scene.tweens.add({ targets: f, alpha: 0, duration: 250, onComplete: () => f.destroy() });
}

function banner(scene: Phaser.Scene, text: string, color = '#ffe47a'): void {
  const { width, height } = scene.scale;
  const t = scene.add.text(width / 2, height * 0.38, text, {
    fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '44px', color, stroke: '#0b0820', strokeThickness: 8,
  }).setOrigin(0.5).setDepth(40).setAlpha(0);
  scene.tweens.add({ targets: t, alpha: 1, duration: 250, delay: 100 });
  scene.time.delayedCall(1150, () => {
    scene.tweens.add({ targets: t, alpha: 0, duration: 400, onComplete: () => t.destroy() });
  });
}

function readBest(): number {
  try { return Number(localStorage.getItem('crate_toppler_best')) || 0; } catch { return 0; }
}

function saveBest(score: number): void {
  try { if (score > readBest()) localStorage.setItem('crate_toppler_best', String(score)); } catch { /* storage blocked */ }
}

export async function setup(ctx: GameContext): Promise<void> {
  const { scene } = ctx;
  ctx.state.score = 0;

  scene.cameras.main.setBackgroundColor('#0b0820');
  scene.add.tileSprite(0, 0, ctx.width, ctx.height, 'background').setOrigin(0, 0).setDepth(-10);

  const structure = ctx.sys.structureSystem as StructureSystem;
  const launcher = new LauncherSystem(scene, { slingX: SLING_X, slingY: SLING_Y, projectileKey: 'projectile' });
  const hud = new HudUiSystem(scene, { width: ctx.width, height: ctx.height });

  structure.setLevels(LEVELS);
  structure.levelIndex = 0;

  const ground = scene.matter.add.image(ctx.width / 2, GROUND_Y + 30, 'ground');
  if (ground && ground.body) {
    (Phaser.Physics.Matter as any).Matter.Body.setStatic(ground.body, true);
    ground.body.label = 'ground';
  }
  ground.setScale(ctx.width / 70, 0.6);
  ground.setDepth(6);

  const matterWorld = scene.matter.world;
  matterWorld.on('collisionstart', (event: any) => {
    for (const pair of event.pairs) {
      const { bodyA, bodyB } = pair;
      const goA = (bodyA as any).gameObject as Phaser.Types.Physics.Matter.Image | undefined;
      const goB = (bodyB as any).gameObject as Phaser.Types.Physics.Matter.Image | undefined;
      if (!goA || !goB) { continue; }

      const isProjA = bodyA.label === 'projectile' || goA.getData('isProjectile');
      const isProjB = bodyB.label === 'projectile' || goB.getData('isProjectile');

      if (!isProjA && !isProjB) { continue; }

      let projBody: any = null;
      let otherBody: any = null;
      let otherGO: Phaser.Types.Physics.Matter.Image | undefined;

      if (isProjA && !isProjB) {
        projBody = bodyA; otherBody = bodyB; otherGO = goB;
      } else if (isProjB && !isProjA) {
        projBody = bodyB; otherBody = bodyA; otherGO = goA;
      } else { continue; }

      if (!otherGO || !otherGO.active) { continue; }

      const relVelX = projBody.velocity.x - otherBody.velocity.x;
      const relVelY = projBody.velocity.y - otherBody.velocity.y;
      const impulse = Math.hypot(relVelX, relVelY);

      if (otherGO.getData('isEnemy')) {
        if (impulse > IMPACT_THRESHOLD) {
          sfx(scene, 'sfx_hit', 0.25);
        }
        if (impulse > IMPACT_THRESHOLD + 2) {
          structure.killEnemy(otherGO);
          ctx.state.score = (ctx.state.score || 0) + 200;
          hud.setScore(ctx.state.score);
          boom(scene, otherGO.x, otherGO.y, 0.8);
          sfx(scene, 'sfx_die', 0.2);
        }
        continue;
      }

      const bs = otherGO.getData('blockState');
      if (bs && impulse > IMPACT_THRESHOLD) {
        structure.damageBlock(otherGO, impulse);
        if (impulse > IMPACT_THRESHOLD + 3) {
          scene.cameras.main.shake(120, 0.004);
        }
        flashBg(scene, 0xffffff);
      }
    }
  });

  const run: Run = {
    scene,
    structure,
    launcher,
    hud,
    level: 0,
    shotsLeft: SHOTS_PER_LEVEL[0],
    score: 0,
    stars: 0,
    launched: false,
    over: false,
    levelStarting: false,
  };
  runs.set(ctx, run);

  launcher.onLaunch = () => {
    run.shotsLeft -= 1;
    run.launched = true;
    hud.setShots(run.shotsLeft);
  };

  scene.input.keyboard?.once('keydown-R', () => {
    if (!run.over) { restartLevel(ctx); }
  });

  startLevel(ctx);
}

function startLevel(ctx: GameContext) {
  const run = runs.get(ctx);
  if (!run) return;
  const { scene, structure, launcher, hud } = run;
  structure.levelIndex = run.level;
  structure.clearLevel();
  structure.buildLevel();
  launcher.resetProjectile();
  run.shotsLeft = SHOTS_PER_LEVEL[run.level] || 3;
  run.launched = false;
  run.over = false;
  run.levelStarting = true;
  hud.setLevel(run.level + 1, TOTAL_LEVELS);
  hud.setShots(run.shotsLeft);
  hud.setScore(ctx.state.score || 0);

  banner(scene, 'LEVEL ' + (run.level + 1) + (run.level === 0 ? '  —  DRAG TO LAUNCH' : ''));
  sfx(scene, 'sfx_select', 0.3);

  scene.time.delayedCall(1200, () => {
    run.levelStarting = false;
  });
}

function restartLevel(ctx: GameContext) {
  startLevel(ctx);
}

export function tick(ctx: GameContext, time: number, delta: number): void {
  const run = runs.get(ctx);
  if (!run || run.over) return;
  const { scene, structure, launcher, hud } = run;

  launcher.update(time, delta);
  structure.update(time, delta);

  if (run.levelStarting) return;

  if (run.launched && launcher.isProjectileStopped()) {
    const enemies = structure.getEnemies();
    if (enemies.length === 0) {
      run.over = true;
      run.stars = Math.min(3, Math.max(1, Math.ceil((run.shotsLeft / SHOTS_PER_LEVEL[run.level]) * 3)));
      ctx.state.score = (ctx.state.score || 0) + run.level * 200 + run.shotsLeft * 100;
      hud.setScore(ctx.state.score);
      hud.setStars(run.stars);

      if (run.level >= TOTAL_LEVELS - 1) {
        saveBest(ctx.state.score || 0);
        sfx(scene, 'sfx_win', 0.5);
        banner(scene, 'VICTORY!', '#7dffb0');
        const stars = run.stars;
        scene.time.delayedCall(1500, () => {
          ctx.gameOver({ score: ctx.state.score || 0, won: true, message: 'Crate Toppler!', stars });
        });
      } else {
        sfx(scene, 'sfx_powerup', 0.3);
        banner(scene, 'LEVEL CLEAR!', '#7dffb0');
        scene.time.delayedCall(1500, () => {
          run.level += 1;
          startLevel(ctx);
        });
      }
      return;
    }

    if (run.shotsLeft <= 0) {
      run.over = true;
      saveBest(ctx.state.score || 0);
      sfx(scene, 'sfx_lose', 0.4);
      banner(scene, 'OUT OF SHOTS!', '#ff8a8a');
      scene.time.delayedCall(1000, () => {
        ctx.gameOver({ score: ctx.state.score || 0, won: false, message: 'Out of shots!' });
      });
    }
  }

  structure.update(time, delta);
}

export function teardown(ctx: GameContext) {
  const run = runs.get(ctx);
  if (run) {
    run.over = true;
    run.launcher?.destroy();
    run.hud?.destroy();
  }
  runs.delete(ctx);
}

/** Knobs from asset_manifest/config.json (called by the preloader before the first scene; see skill_seeds/add_knobs.py). */
export function applyKnobs(c: Record<string, any>): void {
  const n = (v: any, lo: number, hi: number, d: number) => (typeof v === 'number' && isFinite(v) ? Math.min(hi, Math.max(lo, v)) : d);
  TOTAL_LEVELS = Math.round(n(c.levels, 1, 5, TOTAL_LEVELS));
  IMPACT_THRESHOLD = (n(c.impactThreshold, 1, 10, IMPACT_THRESHOLD));
}
