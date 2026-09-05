import { SimulationConfig, SimulationRunResult, PlayerConfig, EnemyConfig, WaveConfig } from './types';

export class Simulator {
  private random: () => number;

  constructor(seed?: number) {
    this.random = this.createRandom(seed ?? Date.now());
  }

  private createRandom(seed: number): () => number {
    let a = seed;
    return function() {
      a |= 0; a = a + 0x6D2B79F5 | 0;
      let t = Math.imul(a ^ a >>> 15, 1 | a);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    }
  }

  run(config: SimulationConfig): SimulationRunResult[] {
    this.validateConfig(config);
    const results: SimulationRunResult[] = [];
    for (let i = 0; i < config.runs; i++) {
      results.push(this.simulateRun(i, config));
    }
    return results;
  }

  private validateConfig(config: SimulationConfig): void {
    if (!config || typeof config !== 'object') {
      throw new Error('SimulationConfig is required');
    }
    if (!Number.isInteger(config.runs) || config.runs <= 0) {
      throw new Error('runs must be a positive integer');
    }
    if (!config.player || typeof config.player !== 'object') {
      throw new Error('player config is required');
    }
    const p = config.player;
    if (p.health <= 0 || p.damage <= 0 || p.fireRate <= 0 || p.speed <= 0) {
      throw new Error('player health, damage, fireRate, and speed must be positive');
    }
    if (!Array.isArray(config.waves) || config.waves.length === 0) {
      throw new Error('waves must be a non-empty array');
    }
    for (const wave of config.waves) {
      if (!wave || typeof wave !== 'object') {
        throw new Error('each wave must be an object');
      }
      if (!Number.isInteger(wave.enemyCount) || wave.enemyCount <= 0) {
        throw new Error('wave.enemyCount must be a positive integer');
      }
      if (wave.spawnInterval <= 0) {
        throw new Error('wave.spawnInterval must be positive');
      }
      const e = wave.enemyConfig;
      if (!e || typeof e !== 'object') {
        throw new Error('wave.enemyConfig is required');
      }
      if (e.health <= 0 || e.damage <= 0 || e.speed <= 0 || e.scoreValue <= 0) {
        throw new Error('enemy health, damage, speed, and scoreValue must be positive');
      }
    }
  }

  private simulateRun(runId: number, config: SimulationConfig): SimulationRunResult {
    // Simulation state
    const player = {
      x: 400, // screen width 800
      y: 550, // bottom
      health: config.player.health,
      damage: config.player.damage,
      fireRate: config.player.fireRate,
      speed: config.player.speed,
      cooldown: 0,
    };
    const enemies: { x: number; y: number; health: number; damage: number; speed: number; scoreValue: number }[] = [];
    let time = 0;
    let damageTaken = 0;
    let enemiesKilled = 0;
    let score = 0;
    let playerSurvived = true;
    let timeToKill = 0;
    let allWavesCleared = false;

    // Wave scheduling
    const waveQueue = config.waves.map((wave, index) => ({
      wave,
      index,
      spawnTimer: 0,
      remaining: wave.enemyCount,
      started: false,
    }));

    const dt = 1/60; // 60 FPS
    const maxTime = 120; // 2 minutes max

    while (time < maxTime && playerSurvived && !allWavesCleared) {
      // Update player cooldown
      if (player.cooldown > 0) player.cooldown -= dt;

      // Spawn enemies from waves
      for (const w of waveQueue) {
        if (w.remaining > 0) {
          if (!w.started) {
            w.started = true;
            w.spawnTimer = 0;
          } else {
            w.spawnTimer += dt;
            if (w.spawnTimer >= w.wave.spawnInterval) {
              w.spawnTimer -= w.wave.spawnInterval;
              // spawn enemy at random x
              const enemy = {
                x: this.random() * 800,
                y: -20,
                health: w.wave.enemyConfig.health,
                damage: w.wave.enemyConfig.damage,
                speed: w.wave.enemyConfig.speed,
                scoreValue: w.wave.enemyConfig.scoreValue,
              };
              enemies.push(enemy);
              w.remaining--;
            }
          }
        }
      }

      // Move enemies down
      for (const enemy of enemies) {
        enemy.y += enemy.speed * dt;
      }

      // Player AI: move towards nearest enemy (or stay if none)
      if (enemies.length > 0) {
        // find nearest enemy
        let nearest = enemies[0];
        let minDist = Math.hypot(nearest.x - player.x, nearest.y - player.y);
        for (const e of enemies) {
          const d = Math.hypot(e.x - player.x, e.y - player.y);
          if (d < minDist) { minDist = d; nearest = e; }
        }
        // move towards nearest enemy's x
        const dx = nearest.x - player.x;
        if (Math.abs(dx) > 5) {
          player.x += Math.sign(dx) * player.speed * dt;
        }
      }

      // Player shooting
      if (player.cooldown <= 0 && enemies.length > 0) {
        // shoot at nearest enemy
        const target = enemies.reduce((min, e) => {
          const d = Math.hypot(e.x - player.x, e.y - player.y);
          return d < min.dist ? { e, dist: d } : min;
        }, { e: enemies[0], dist: Infinity }).e;
        // apply damage
        target.health -= player.damage;
        player.cooldown = 1 / player.fireRate;
        if (target.health <= 0) {
          // remove enemy
          const idx = enemies.indexOf(target);
          if (idx > -1) enemies.splice(idx, 1);
          enemiesKilled++;
          score += target.scoreValue;
        }
      }

      // Check collisions: enemy reaches player's y
      for (const enemy of enemies) {
        if (enemy.y >= player.y - 20) { // collision threshold
          player.health -= enemy.damage;
          damageTaken += enemy.damage;
          // remove enemy
          const idx = enemies.indexOf(enemy);
          if (idx > -1) enemies.splice(idx, 1);
          if (player.health <= 0) {
            playerSurvived = false;
            break;
          }
        }
      }

      // Check if all waves cleared and no enemies left
      const allSpawned = waveQueue.every(w => w.remaining === 0);
      if (allSpawned && enemies.length === 0) {
        allWavesCleared = true;
        timeToKill = time;
      }

      time += dt;
    }

    if (!allWavesCleared) {
      // if time exceeded or player died, set timeToKill to maxTime or time
      timeToKill = time;
    }

    return {
      runId,
      playerSurvived,
      timeToKill,
      damageTaken,
      enemiesKilled,
      score,
    };
  }
}