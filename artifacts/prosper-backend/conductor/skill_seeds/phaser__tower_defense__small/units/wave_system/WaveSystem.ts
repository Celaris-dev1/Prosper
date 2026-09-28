import Phaser from 'phaser';

export type EnemyKind = 'soldier' | 'tank' | 'boss';

export interface WaveConfig {
  kind: EnemyKind;
  count: number;
  health: number;
  speed: number;
}

export interface WaveDefinition {
  enemies: WaveConfig[];
  goldReward: number;
}

const SOLDIER_TEXTURES = ['enemy_green', 'enemy_red', 'enemy_brown', 'enemy_grey'];

const ENEMY_STATS: Record<EnemyKind, { textures: string[]; scale: number; baseSpeed: number }> = {
  soldier: { textures: SOLDIER_TEXTURES, scale: 1.3, baseSpeed: 70 },
  tank: { textures: ['enemy_tank_green', 'enemy_tank_sand'], scale: 0.9, baseSpeed: 45 },
  boss: { textures: ['enemy_boss'], scale: 1.5, baseSpeed: 28 },
};

export class WaveSystem {
  readonly scene: Phaser.Scene;
  readonly enemies: Phaser.Physics.Arcade.Group;
  readonly waypoints: { x: number; y: number }[] = [];
  currentWave = 0;
  waveInProgress = false;
  enemiesRemaining = 0;
  enemiesSpawned = 0;
  elapsed = 0;
  totalWaves = 8;
  onStartWave?: (wave: number, def: WaveDefinition) => void;
  onEnemyKilled?: (enemy: any, kind: EnemyKind) => void;
  onWaveComplete?: (wave: number) => void;
  onEnemyLeak?: (enemy: any, kind: EnemyKind) => void;

  private readonly waveDefs: WaveDefinition[] = [
    { enemies: [{ kind: 'soldier', count: 8, health: 1, speed: 70 }], goldReward: 30 },
    { enemies: [{ kind: 'soldier', count: 12, health: 1, speed: 75 }, { kind: 'tank', count: 2, health: 4, speed: 45 }], goldReward: 50 },
    { enemies: [{ kind: 'soldier', count: 15, health: 1, speed: 80 }, { kind: 'tank', count: 3, health: 5, speed: 48 }], goldReward: 70 },
    { enemies: [{ kind: 'soldier', count: 20, health: 1, speed: 85 }, { kind: 'tank', count: 4, health: 6, speed: 50 }], goldReward: 90 },
    { enemies: [{ kind: 'soldier', count: 25, health: 1, speed: 90 }, { kind: 'tank', count: 5, health: 7, speed: 52 }], goldReward: 120 },
    { enemies: [{ kind: 'soldier', count: 30, health: 1, speed: 95 }, { kind: 'tank', count: 4, health: 8, speed: 54 }, { kind: 'tank', count: 2, health: 7, speed: 52 }], goldReward: 150 },
    { enemies: [{ kind: 'soldier', count: 40, health: 1, speed: 100 }, { kind: 'tank', count: 6, health: 8, speed: 56 }], goldReward: 200 },
    { enemies: [{ kind: 'soldier', count: 20, health: 1, speed: 110 }, { kind: 'tank', count: 8, health: 10, speed: 58 }, { kind: 'boss', count: 1, health: 30, speed: 28 }], goldReward: 400 },
  ];

  private soldierIdx = 0;

  constructor(scene: Phaser.Scene, waypoints: { x: number; y: number }[] = []) {
    this.scene = scene;
    this.waypoints = waypoints;
    this.enemies = scene.physics.add.group({
      classType: Phaser.Physics.Arcade.Image,
      maxSize: 80,
      runChildUpdate: false,
    });
    this.setupWaveDefinitions();
  }

  setWaveCount(count: number): void {
    this.totalWaves = count;
  }

  private setupWaveDefinitions(): void {
    // Wave definitions are set above
  }

   startNextWave(): WaveDefinition | null {
     if (this.currentWave >= this.totalWaves) return null;
     this.currentWave += 1;
     this.waveInProgress = true;
     const def = this.waveDefs[this.currentWave - 1] ?? this.waveDefs[this.waveDefs.length - 1];
     this.onStartWave?.(this.currentWave, def);

     // Spawn enemies one by one with proper spacing:
     // soldiers ~700ms apart, tanks ~1200ms apart
     const SPAWN_INTERVAL_SOLDIER = 700;
     const SPAWN_INTERVAL_TANK = 1200;
     let delay = 1500;
     for (const cfg of def.enemies) {
       const interval = cfg.kind === 'tank' ? SPAWN_INTERVAL_TANK : SPAWN_INTERVAL_SOLDIER;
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

  private spawnEnemy(kind: EnemyKind, stats: { textures: string[]; scale: number; baseSpeed: number }, cfg: WaveConfig): any {
    const startWp = this.waypoints[0] ?? { x: 0, y: 0 };
    // Pick a texture: cycle through soldier colors, or alternate tank colors
    let texture: string;
    if (kind === 'soldier') {
      texture = stats.textures[this.soldierIdx % stats.textures.length];
      this.soldierIdx++;
    } else {
      texture = stats.textures[Math.floor(Math.random() * stats.textures.length)];
    }
    if (!this.scene.textures.exists(texture)) {
      console.warn('[wave] texture missing:', texture);
      return null;
    }
    const enemy = this.enemies.get(startWp.x, startWp.y, texture) as Phaser.Physics.Arcade.Image | null;
    if (!enemy) return null;
    enemy.setActive(true).setVisible(true);
    enemy.setScale(stats.scale);
    enemy.setData('kind', kind);
    enemy.setData('hp', cfg.health);
    enemy.setData('maxHp', cfg.health);
    enemy.setData('speed', cfg.speed);
    enemy.setData('pathIndex', 0);
    enemy.setData('pathProgress', 0);
    enemy.setData('slowed', false);
    (enemy.body as Phaser.Physics.Arcade.Body).setSize(enemy.width * 0.5, enemy.height * 0.5, true);
    return enemy;
  }

  update(time: number, delta: number): void {
    this.elapsed = Math.max(this.elapsed, time);
    const enemies = this.enemies.getChildren() as Phaser.Physics.Arcade.Image[];
    for (const enemy of enemies) {
      if (!enemy.active || !enemy.body || enemy.getData('reachedEnd')) continue;
      this.moveAlongPath(enemy, delta / 1000);
      const pathIndex = enemy.getData('pathIndex');
      if (pathIndex >= this.waypoints.length - 1) {
        this.enemyReachedEnd(enemy);
      }
    }
  }

  private moveAlongPath(enemy: Phaser.Physics.Arcade.Image, dt: number): void {
    if (this.waypoints.length < 2) return;
    let pathIndex = enemy.getData('pathIndex');
    let prog = enemy.getData('pathProgress');
    const speed = enemy.getData('speed') * dt;
    let factor = 1;
    if (enemy.getData('slowed')) factor = enemy.getData('slowFactor') || 0.5;
    prog += speed * factor;

    while (prog >= 0 && pathIndex < this.waypoints.length - 1) {
      const wp1 = this.waypoints[pathIndex];
      const wp2 = this.waypoints[pathIndex + 1];
      const segLen = Phaser.Math.Distance.Between(wp1.x, wp1.y, wp2.x, wp2.y);
      if (prog < segLen) break;
      prog -= segLen;
      pathIndex += 1;
      enemy.setData('pathIndex', pathIndex);
    }

    if (pathIndex < this.waypoints.length - 1) {
      const wp1 = this.waypoints[pathIndex];
      const wp2 = this.waypoints[pathIndex + 1];
      const segLen = Phaser.Math.Distance.Between(wp1.x, wp1.y, wp2.x, wp2.y);
      const u = segLen > 0 ? prog / segLen : 0;
      const nx = wp1.x + (wp2.x - wp1.x) * Math.min(u, 1);
      const ny = wp1.y + (wp2.y - wp1.y) * Math.min(u, 1);
      enemy.setPosition(nx, ny);
      enemy.setData('pathProgress', prog);
    }
  }

  private enemyReachedEnd(enemy: Phaser.Physics.Arcade.Image): void {
    if (enemy.getData('reachedEnd')) return;
    enemy.setData('reachedEnd', true);
    const kind = enemy.getData('kind') as EnemyKind;
    this.enemiesRemaining = Math.max(0, this.enemiesRemaining - 1);
    this.onEnemyLeak?.(enemy, kind);
    this.scene.events.emit('wave:leak', enemy);
    enemy.disableBody(true, true);
    enemy.setVisible(false);
  }

  killEnemy(enemy: Phaser.Physics.Arcade.Image): number {
    if (enemy.getData('killed')) return 0;
    enemy.setData('killed', true);
    const kind = enemy.getData('kind') as EnemyKind;
    if (!kind) return 0;
    this.enemiesRemaining = Math.max(0, this.enemiesRemaining - 1);
    this.onEnemyKilled?.(enemy, kind);
    const gold = kind === 'tank' ? 15 : kind === 'boss' ? 50 : 8;
    return gold;
  }

  isWaveComplete(): boolean {
    return this.waveInProgress && this.enemiesSpawned > 0 && this.enemiesRemaining <= 0;
  }

  startBossWave(): boolean {
    return this.currentWave === this.totalWaves;
  }

  destroy(): void {
    this.enemies.clear(true, true);
    this.enemies.destroy(true);
  }
}