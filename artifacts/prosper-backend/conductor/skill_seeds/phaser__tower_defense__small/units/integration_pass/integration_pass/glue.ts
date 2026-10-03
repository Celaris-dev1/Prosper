import Phaser from 'phaser';
import { PathSystem, TowerSystem, WaveSystem, TOWER_TYPES } from './systems';
import type { GameContext } from './scenes/GameScene';

// Bastion Road: a top-down tower defense. Enemies march along a road path through
// 8 waves of rising difficulty. You place towers on grass build pads, aim and fire
// real projectiles, and earn gold for kills to place more towers. Survive all waves
// to win; let too many enemies through to lose.

let MAX_WAVES = 8;
let STARTING_GOLD = 120;
let STARTING_LIVES = 10;

function emit(ctx: GameContext, event: string, ...args: any[]): void {
  const host = (ctx as any).host;
  if (host && typeof host.emit === 'function') {
    try { host.emit(event, ...args); } catch { }
  }
}

function provideCaps(ctx: GameContext, run: Run): void {
  const host = (ctx as any).host;
  if (!host || typeof host.provide !== 'function') return;
  try {
    host.provide({
      scene: ctx.scene,
      waypoints: run.pathSystem.waypoints,
      enemies: run.waveSystem.enemies,
      pathSystem: run.pathSystem,
      towerSystem: run.towerSystem,
      waveSystem: run.waveSystem,
      addGold: (n: number) => { run.gold += n; ctx.state.gold = run.gold; emit(ctx, 'gold_changed', run.gold); refreshHud(ctx); },
      getGold: () => run.gold,
      spendGold: (n: number) => { if (run.gold < n) return false; run.gold -= n; ctx.state.gold = run.gold; emit(ctx, 'gold_changed', run.gold); refreshHud(ctx); return true; },
      startNextWave: () => startWave(ctx),
      setTotalWaves: (n: number) => { run.waveSystem.totalWaves = n; },
      totalWaves: () => run.waveSystem.totalWaves,
      waveNumber: () => run.waveCounter,
      totalWaveCount: () => run.waveSystem.totalWaves,
      isWaveInProgress: () => run.waveSystem.waveInProgress,
      waveInProgress: run.waveSystem.waveInProgress,
      addScore: (n: number) => { ctx.state.score = (ctx.state.score || 0) + n; },
      buildPads: () => run.pathSystem.getBuildPads(),
      registerTowerType: (type: string, config: any) => {
        if (!type || typeof type !== 'string') return;
        TOWER_COSTS[type] = typeof config?.cost === 'number' ? config.cost : 60;
        (TOWER_TYPES as any)[type] = {
          name: (config && config.name) || type,
          range: config?.range ?? 200,
          fireRate: config?.fireRate ?? 600,
          damage: config?.damage ?? 2,
          cost: config?.cost ?? 60,
          projectileSpeed: config?.projectileSpeed ?? 260,
          splash: !!config?.splash,
          slow: !!config?.slow,
          turretKey: config?.turretKey || 'turret_gun',
          projectileKey: config?.projectileKey || 'projectile_bullet',
        };
        refreshHud(ctx);
      },
      selectTowerType: (type: string) => { if (TOWER_COSTS[type] !== undefined) selectTowerType(ctx, type); },
      spawnEnemy: (kind: string, x: number, y: number, def: any) => spawnCustomEnemy(ctx, run, kind, x, y, def),
      gameOver: (won: boolean, message: string) => ctx.gameOver({ score: ctx.state.score, won, message }),
      player: null,
    });
  } catch { }
}

interface Run {
  pathSystem: PathSystem;
  towerSystem: TowerSystem;
  waveSystem: WaveSystem;
  goldText: Phaser.GameObjects.Text;
  livesText: Phaser.GameObjects.Text;
  waveText: Phaser.GameObjects.Text;
  nextWaveBtn: Phaser.GameObjects.Text;
  towerButtons: Phaser.GameObjects.Text[];
  waveCounter: number;
  gold: number;
  lives: number;
  selectedTowerType: string;
  over: boolean;
}

const runs = new WeakMap<GameContext, Run>();
const TOWER_COSTS: Record<string, number> = { gun: 40, cannon: 75, frost: 60 };

function sfx(scene: Phaser.Scene, key: string, volume = 0.35): void {
  if (scene.cache.audio.exists(key)) scene.sound.play(key, { volume });
}

function boom(scene: Phaser.Scene, x: number, y: number): void {
  if (!scene.anims.exists('explosion')) return;
  const fx = scene.add.sprite(x, y, 'explosion_1').setDepth(20).setScale(0.35);
  fx.play('explosion');
  fx.once('animationcomplete', () => fx.destroy());
}

function readBest(): number {
  try { return Number(localStorage.getItem('bastion_road_best')) || 0; } catch { return 0; }
}

function saveBest(score: number): void {
  try { if (score > readBest()) localStorage.setItem('bastion_road_best', String(score)); } catch { }
}

function banner(scene: Phaser.Scene, text: string, color = '#ffe47a'): void {
  const { width, height } = scene.scale;
  const t = scene.add.text(width / 2, height * 0.38, text, {
    fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '44px', color, stroke: '#1a1a1a', strokeThickness: 8,
  }).setOrigin(0.5).setDepth(40).setAlpha(0);
  scene.tweens.add({ targets: t, alpha: 1, yoyo: true, hold: 900, duration: 250, onComplete: () => t.destroy() });
}

function spawnCustomEnemy(ctx: GameContext, run: Run, kind: string, x: number, y: number, def: any): any {
  const texture = def?.texture || (kind === 'boss' ? 'enemy_boss' : kind === 'tank' ? 'enemy_tank_green' : 'enemy_green');
  if (!ctx.scene.textures.exists(texture)) {
    const fallback = kind === 'boss' ? 'enemy_boss' : kind === 'tank' ? 'enemy_tank_green' : 'enemy_green';
    if (ctx.scene.textures.exists(fallback)) {
      void 0;
    }
  }
  const textureKey = ctx.scene.textures.exists(texture) ? texture : 'enemy_green';
  const enemy = run.waveSystem.enemies.get(x, y, textureKey) as Phaser.Physics.Arcade.Image | null;
  if (!enemy) return null;
  enemy.setActive(true).setVisible(true);
  const scale = def?.scale ?? (kind === 'boss' ? 2.0 : kind === 'tank' ? 1.0 : 1.3);
  enemy.setScale(scale);
  enemy.setData('kind', kind);
  enemy.setData('hp', def?.health ?? 1);
  enemy.setData('maxHp', def?.health ?? 1);
  enemy.setData('speed', def?.speed ?? 70);
  enemy.setData('pathIndex', 0);
  enemy.setData('pathProgress', 0);
  enemy.setData('slowed', false);
  (enemy.body as Phaser.Physics.Arcade.Body).setSize(enemy.width * 0.5, enemy.height * 0.5, true);
  run.waveSystem.enemiesSpawned += 1;
  run.waveSystem.enemiesRemaining += 1;
  return enemy;
}

export async function setup(ctx: GameContext): Promise<void> {
  const { scene, width, height } = ctx;
  scene.physics.world.setBounds(0, 0, width, height);
  scene.cameras.main.setBackgroundColor('#2d5a27');

  const pathSystem: PathSystem = ctx.sys.pathSystem ?? new PathSystem(scene);
  const towerSystem: TowerSystem = ctx.sys.towerSystem ?? new TowerSystem(scene);
  const waveSystem: WaveSystem = ctx.sys.waveSystem ?? new WaveSystem(scene, pathSystem.waypoints);

  pathSystem.renderMap();
  waveSystem.waypoints = pathSystem.waypoints;

   // HUD: text in top-left strip at y=16, tower buttons bottom-center at y=518
   const HUD_TOP_Y = 16;
   const HUD_BOTTOM_Y = height - 22;  // y=518 for 540px height

   const style = { fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '18px', color: '#ffffff', stroke: '#1a1a1a', strokeThickness: 4 };
   const goldText = scene.add.text(12, HUD_TOP_Y, '', style).setDepth(30);
   const livesText = scene.add.text(140, HUD_TOP_Y, '', style).setDepth(30);
   const waveText = scene.add.text(260, HUD_TOP_Y, '', style).setDepth(30);
   // Start wave button: bottom-left, away from tower buttons
   const nextWaveBtn = scene.add.text(80, HUD_BOTTOM_Y, 'START WAVE 1', {
     fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '18px', color: '#ffe47a', stroke: '#1a1a1a', strokeThickness: 4,
   }).setOrigin(0, 0.5).setInteractive({ pixelSniff: false }).setDepth(30).on('pointerdown', () => startWave(ctx));

   // Tower buttons: bottom-center, each ~120x36 with tower icon label
   const towerButtons: Phaser.GameObjects.Text[] = [];
   const types: (keyof typeof TOWER_COSTS)[] = ['gun', 'cannon', 'frost'];
   const btnWidth = 120;
   const btnHeight = 36;
   const btnSpacing = 130;
   const totalWidth = (types.length - 1) * btnSpacing;
   const startX = width / 2 - totalWidth / 2;
   const btnY = height - 22;  // y=518 for 540px height

   types.forEach((t, i) => {
     const bx = startX + i * btnSpacing;
     const btn = scene.add.text(bx, btnY, `${t.toUpperCase()} (${TOWER_COSTS[t]}G)`, {
       fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '16px', color: '#ffffff', backgroundColor: '#333355',
       stroke: '#0b0820', strokeThickness: 2, padding: { x: 16, y: 6 },
       fixedWidth: btnWidth, fixedHeight: btnHeight,
     }).setOrigin(0.5).setInteractive({ pixelSniff: false }).setDepth(30)
       .on('pointerdown', () => selectTowerType(ctx, t));
     towerButtons.push(btn);
   });

  const run: Run = {
    pathSystem, towerSystem, waveSystem,
    goldText, livesText, waveText, nextWaveBtn, towerButtons,
    waveCounter: 0, gold: STARTING_GOLD, lives: STARTING_LIVES,
    selectedTowerType: 'gun', over: false,
  };
  runs.set(ctx, run);
  ctx.state.score = 0;
  ctx.state.gold = STARTING_GOLD;
  ctx.state.lives = STARTING_LIVES;
  highlightTowerButton(ctx);
  refreshHud(ctx);

  waveSystem.onEnemyKilled = (enemy: any, kind: string) => {
    const gold = kind === 'boss' ? 50 : kind === 'tank' ? 15 : 8;
    run.gold += gold;
    ctx.state.score = (ctx.state.score || 0) + gold * 10;
    ctx.state.gold = run.gold;
    emit(ctx, 'enemy_killed', enemy, kind, gold);
    emit(ctx, 'gold_changed', run.gold);
    sfx(ctx.scene, 'sfx_gold', 0.2);
    boom(ctx.scene, enemy.x, enemy.y);
    refreshHud(ctx);
  };
  // Wave completion is handled in tick() via isWaveComplete()
  waveSystem.onStartWave = (wave: number, def: any) => {
    nextWaveBtn.setText('IN PROGRESS');
    refreshHud(ctx);
    // The wave system's callback is the single source of truth for a wave
    // actually beginning, so this is the only place `wave_started` is emitted.
    emit(ctx, 'wave_started', wave, def);
  };
  waveSystem.onEnemyLeak = (enemy: any, kind: string) => {
    emit(ctx, 'enemy_leaked', enemy, kind);
    run.lives = Math.max(0, run.lives - 1);
    ctx.state.lives = run.lives;
    emit(ctx, 'lives_changed', run.lives);
    sfx(ctx.scene, 'sfx_explode', 0.3);
    banner(ctx.scene, `LIVES ${run.lives}`, '#ff8a8a');
    refreshHud(ctx);
    if (run.lives <= 0) {
      run.over = true;
      saveBest(ctx.state.score || 0);
      emit(ctx, 'level_complete', 1, false);
      ctx.gameOver({ score: ctx.state.score, won: false, message: 'Enemies breached the road!' });
    }
  };

  // Wire tower kills to wave system
  scene.events.on('tower:kill', (enemy: any) => {
    waveSystem.killEnemy(enemy);
  });

   setupInput(ctx, scene);
   provideCaps(ctx, run);
   emit(ctx, 'level_started', 1);
   emit(ctx, 'game_started');
}

function refreshHud(ctx: GameContext): void {
  const run = runs.get(ctx);
  if (!run) return;
  run.goldText.setText('GOLD ' + run.gold);
  run.livesText.setText('LIVES ' + run.lives);
  run.waveText.setText('WAVE ' + run.waveCounter + '/' + run.waveSystem.totalWaves);
  if (run.waveCounter >= run.waveSystem.totalWaves) {
    run.nextWaveBtn.setText(run.lives > 0 ? 'VICTORY' : 'DEFEATED');
  } else if (run.waveSystem.waveInProgress) {
    run.nextWaveBtn.setText('IN PROGRESS');
  } else {
    run.nextWaveBtn.setText(run.waveCounter === 0 ? 'START WAVE 1' : 'NEXT WAVE ' + (run.waveCounter + 1));
  }
}

function highlightTowerButton(ctx: GameContext): void {
  const run = runs.get(ctx);
  if (!run) return;
  run.towerButtons.forEach((btn, i) => {
    const types: (keyof typeof TOWER_COSTS)[] = ['gun', 'cannon', 'frost'];
    const sel = types[i] === run.selectedTowerType;
    btn.setColor(sel ? '#7fd8ff' : '#ffffff');
    btn.setBackgroundColor(sel ? '#3a5577' : '#333355');
  });
}

function selectTowerType(ctx: GameContext, type: string): void {
  const run = runs.get(ctx);
  if (!run) return;
  run.selectedTowerType = type;
  highlightTowerButton(ctx);
  banner(ctx.scene, `SELECTED: ${type.toUpperCase()}`, '#7fd8ff');
}

function setupInput(ctx: GameContext, scene: Phaser.Scene): void {
  scene.input.on('pointerdown', (pointer: Phaser.Input.Pointer) => {
    const run = runs.get(ctx);
    if (!run || run.over) return;
    const x = pointer.x;
    const y = pointer.y;
    if (y > ctx.height - 32) return;

    const tile = run.pathSystem.getTileAt(x, y);
    if (!tile) return;

    if (tile.type === 'b') {
      const existing = run.towerSystem.getTowerAt(tile.gx, tile.gy);
      if (existing) {
        selectExistingTower(ctx, existing);
        return;
      }
      const cost = TOWER_COSTS[run.selectedTowerType];
      if (run.gold < cost) {
        banner(ctx.scene, 'NOT ENOUGH GOLD', '#ff8a8a');
        sfx(ctx.scene, 'sfx_click', 0.15);
        return;
      }
      run.gold -= cost;
      ctx.state.gold = run.gold;
      emit(ctx, 'gold_changed', run.gold);
      refreshHud(ctx);
      const tower = run.towerSystem.placeTower(run.selectedTowerType as any, tile.gx, tile.gy, tile.x, tile.y);
      if (tower) {
        emit(ctx, 'tower_placed', tower, run.selectedTowerType, tile.gx, tile.gy);
        sfx(ctx.scene, 'sfx_click', 0.25);
      }
    }
  });
}

var upgradeOverlay: Phaser.GameObjects.Text | null = null;

function selectExistingTower(ctx: GameContext, tower: any): void {
  const run = runs.get(ctx);
  if (!run || run.over) return;
  if (upgradeOverlay) { try { upgradeOverlay.destroy(); } catch { } }

  const parts = tower.level < 3
    ? [`UPGRADE (${tower.upgradeCost}G)`, `SELL (${Math.round(tower.cost * 0.5)}G)`]
    : [`SELL (${Math.round(tower.cost * 0.5)}G)`];

  upgradeOverlay = ctx.scene.add.text(tower.x, tower.y - 50, parts.join(' | '), {
    fontFamily: 'Arial, sans-serif', fontSize: '13px', color: '#ffffff', backgroundColor: '#333355',
    stroke: '#0b0820', strokeThickness: 2, padding: { x: 6, y: 4 },
  }).setOrigin(0.5).setDepth(35);

  const doUpgrade = () => {
    if (run.gold < tower.upgradeCost) {
      banner(ctx.scene, 'NOT ENOUGH GOLD', '#ff8a8a');
      return;
    }
    if (run.towerSystem.upgradeTower(tower)) {
      run.gold -= tower.upgradeCost;
      ctx.state.gold = run.gold;
      emit(ctx, 'gold_changed', run.gold);
      refreshHud(ctx);
      sfx(ctx.scene, 'sfx_upgrade', 0.3);
      banner(ctx.scene, 'TOWER UPGRADED', '#7fd8ff');
      emit(ctx, 'tower_upgraded', tower, tower.type, tower.level);
      updateOverlay(ctx, tower);
    }
  };

  const doSell = () => {
    const refund = run.towerSystem.sellTower(tower);
    run.gold += refund;
    ctx.state.gold = run.gold;
    emit(ctx, 'gold_changed', run.gold);
    refreshHud(ctx);
    sfx(ctx.scene, 'sfx_click', 0.2);
    banner(ctx.scene, 'SOLD + ' + refund + 'G', '#ffe47a');
    emit(ctx, 'tower_sold', tower, tower.type, refund);
    if (upgradeOverlay) { try { upgradeOverlay.destroy(); } catch { } upgradeOverlay = null; }
  };

  upgradeOverlay.setInteractive({ pixelSniff: false });
  upgradeOverlay.on('pointerdown', (pointer: Phaser.Input.Pointer) => {
    // Check which part was clicked based on text position
    const isSell = pointer.x > tower.x + 30;
    if (tower.level < 3 && !isSell) {
      doUpgrade();
    } else {
      doSell();
    }
  });

  ctx.scene.time.delayedCall(3000, () => {
    if (upgradeOverlay) { try { upgradeOverlay.destroy(); } catch { } upgradeOverlay = null; }
  });
}

function updateOverlay(ctx: GameContext, tower: any): void {
  if (!upgradeOverlay) return;
  if (tower.level < 3) {
    upgradeOverlay.setText(`UPGRADE (${tower.upgradeCost}G) | SELL (${Math.round(tower.cost * 0.5)}G)`);
  } else {
    upgradeOverlay.setText(`SELL (${Math.round(tower.cost * 0.5)}G)`);
  }
}

function startWave(ctx: GameContext): void {
  const run = runs.get(ctx);
  if (!run || run.over || run.waveSystem.waveInProgress) return;
  if (run.waveCounter >= run.waveSystem.totalWaves) return;
  run.waveCounter += 1;
  banner(ctx.scene, 'WAVE ' + run.waveCounter, '#ff9900');
  sfx(ctx.scene, 'sfx_confirm', 0.4);
  // `wave_started` is emitted from the wave system's own onStartWave hook.
  run.waveSystem.startNextWave();
  refreshHud(ctx);
}

export function tick(ctx: GameContext, time: number, delta: number): void {
  const run = runs.get(ctx);
  if (!run || run.over) return;

  // Systems are updated by the GameScene system loop; only check wave state here
  if (run.waveSystem.isWaveComplete()) {
    if (run.waveCounter >= run.waveSystem.totalWaves && run.lives > 0) {
      run.over = true;
      saveBest(ctx.state.score || 0);
      emit(ctx, 'wave_cleared', run.waveCounter, 500);
      emit(ctx, 'level_complete', 1, true);
      ctx.gameOver({ score: ctx.state.score, won: true, message: 'All waves defended!' });
    } else if (run.waveCounter < run.waveSystem.totalWaves) {
      banner(ctx.scene, 'WAVE ' + run.waveCounter + ' CLEARED +500G', '#7dffb0');
      run.gold += 500;
      ctx.state.gold = run.gold;
      ctx.state.score = (ctx.state.score || 0) + 500;
      run.waveSystem.waveInProgress = false;
      emit(ctx, 'wave_cleared', run.waveCounter, 500);
      emit(ctx, 'gold_changed', run.gold);
      refreshHud(ctx);
    }
  }
}

export function teardown(ctx: GameContext): void {
  const run = runs.get(ctx);
  if (run) {
    if (upgradeOverlay) { try { upgradeOverlay.destroy(); } catch { } upgradeOverlay = null; }
    runs.delete(ctx);
  }
}

/** Knobs from asset_manifest/config.json (called by the preloader before the first scene; see skill_seeds/add_knobs.py). */
export function applyKnobs(c: Record<string, any>): void {
  const n = (v: any, lo: number, hi: number, d: number) => (typeof v === 'number' && isFinite(v) ? Math.min(hi, Math.max(lo, v)) : d);
  MAX_WAVES = Math.round(n(c.waves, 1, 8, MAX_WAVES));
  STARTING_GOLD = Math.round(n(c.startGold, 50, 1000, STARTING_GOLD));
  STARTING_LIVES = Math.round(n(c.lives, 1, 50, STARTING_LIVES));
}
