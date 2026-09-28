import type { AddonModule, AddonHost, AddonInstance } from '../host';
import Phaser from 'phaser';

export interface BossOpts {
  hp: number;
  phases: number;
  phaseHpMult: number;
  multiAttack: number;
  summonTurn: number;
  buffAmount: number;
  phaseEffect: 'flash' | 'shake';
}

type IntentType = 'attack' | 'block' | 'heal' | 'buff' | 'multi_attack' | 'summon';

interface BossState {
  phase: number;
  maxPhase: number;
  currentMaxHp: number;
  phaseThresholds: number[];
  summonCount: number;
  defeated: boolean;
  spawned: boolean;
}

function getTexture(scene: any, boss: boolean): string {
  if (boss && scene.textures.exists('enemy_die_boss')) return 'enemy_die_boss';
  return 'enemy_die';
}

export const addon: AddonModule = {
  id: 'boss',
  needs: ['setEnemySpec', 'battle', 'enemySprite', 'setEnemyHp', 'dealEnemyDamage', 'showPhaseBanner', 'addScore', 'scene', 'width', 'height', 'hud', 'setEnemyIntent', 'totalFights', 'startFight'],
  install(host: AddonHost, opts: any): AddonInstance {
    const o: BossOpts = { hp: 30, phases: 2, phaseHpMult: 1.0, multiAttack: 2, summonTurn: 0, buffAmount: 1, phaseEffect: 'flash', ...(opts || {}) };
    const s: BossState = {
      phase: 1, maxPhase: o.phases, currentMaxHp: o.hp, phaseThresholds: [],
      summonCount: 0, defeated: false, spawned: false,
    };

    s.phaseThresholds = [];
    for (let i = 0; i < o.phases; i++) {
      s.phaseThresholds.push(Math.ceil(o.hp * Math.pow(o.phaseHpMult, i)));
    }

    let minions: Phaser.GameObjects.Container[] = [];

    // Register the enemy spec factory immediately during install.
    host.cap('setEnemySpec')((fightIndex: number, isBoss: boolean) => {
      if (!isBoss) return null;
      s.spawned = true;
      const health = s.phaseThresholds[0];
      return {
        id: 'boss_phase1',
        health,
        maxHealth: health,
        pips: o.multiAttack,
        texture: getTexture(host.scene, true),
        isBoss: true,
        tint: 0xff6b6b,
        name: 'boss',
      };
    });

    const onEnemyHurt = (_dmg: number, newHp: number, maxHp: number) => {
      if (!s.spawned || s.defeated) return;
      s.currentMaxHp = maxHp;
      maybePhaseTransition(newHp);
    };

    function maybePhaseTransition(currentHp: number): void {
      if (s.phase >= o.phases) return;
      const nextPhaseIdx = s.phase;
      // Only transition if HP is between 1 and the threshold (not at 0 = dead).
      if (currentHp > 0 && currentHp <= Math.ceil(s.phaseThresholds[nextPhaseIdx] * 0.5) && s.phase < o.phases) {
        s.phase += 1;
        const newMax = s.phaseThresholds[s.phase - 1];
        s.currentMaxHp = newMax;
        host.cap('setEnemyHp')(newMax, newMax);
        host.cap('hud').showPhaseBanner(`PHASE ${s.phase}!`, '#ff6b6b');
        doPhaseEffect();
        host.cap('setEnemyIntent')('attack' as IntentType, o.multiAttack);
      }
    }

    function doPhaseEffect(): void {
      const { scene, width, height } = host as any;
      if (o.phaseEffect === 'shake') {
        scene.cameras.main.shake(600, 0.01);
      } else {
        scene.cameras.main.flash(500, 255, 100, 100, true);
      }
    }

    let turnCounter = 0;
    const onFightStart = (_fightIndex: number, isBoss: boolean) => {
      if (!isBoss) return;
      s.spawned = true;
      s.phase = 1;
      s.defeated = false;
      turnCounter = 0;
    };

    const onTurnStart = (phase: string, turnNum: number) => {
      if (!s.spawned) return;
      turnCounter = turnNum;
      if (o.summonTurn > 0 && turnNum >= o.summonTurn && turnNum % o.summonTurn === 0 && s.summonCount < 3) {
        spawnMinion();
      }
    };

    function spawnMinion(): void {
      const { scene, width, height } = host as any;
      if (!scene) return;
      const tex = getTexture(scene, false);
      const x = width / 2 + 80 + Math.random() * 40;
      const y = height * 0.38 + (Math.random() - 0.5) * 60;
      const sprite = scene.add.image(x, y, tex).setScale(1.6).setTint(0x8888ff);
      sprite.setDepth(14);
      const c = scene.add.container(0, 0, [sprite]);
      minions.push(c);
      s.summonCount += 1;
      host.cap('hud').showPhaseBanner('SUMMON!', '#8888ff');
      scene.time.delayedCall(15000, () => {
        try { sprite.destroy(); } catch {}
        minions = minions.filter(m => m !== c);
      });
    }

    const onEnemyDefeated = () => {
      if (!s.spawned) return;
      s.defeated = true;
      const { scene, width, height } = host as any;
      if (scene && scene.add) {
        const gfx = scene.add.graphics({ lineWidth: 2 });
        gfx.setDepth(100);
        const circles: { x: number; y: number; r: number; a: number }[] = [];
        for (let i = 0; i < 24; i++) {
          circles.push({ x: width / 2, y: height * 0.42, r: 4, a: 1 });
        }
        scene.tweens.add({
          targets: circles,
          r: 24, a: 0,
          duration: 800,
          ease: 'Quad.out',
          repeat: 3,
          onEach: () => {
            gfx.clear();
            circles.forEach(c => { gfx.fillStyle(0xffaa00, c.a); gfx.fillCircle(c.x, c.y, c.r); });
          },
          onComplete: () => { gfx.clear(); try { gfx.destroy(); } catch {} },
        });
      }
      host.addScore(50);
    };

    host.on('fight_start', onFightStart);
    host.on('enemy_hurt', onEnemyHurt);
    host.on('enemy_defeated', onEnemyDefeated);
    host.on('turn_start', onTurnStart);

    const update = () => {};

    const selfTest = async (): Promise<{ ok: boolean; detail: string }> => {
      try {
        const battle = host.cap('battle');
        const total = battle.totalFights;
        // Jump to the boss fight.
        host.cap('startFight')(total - 1);
        await new Promise(r => host.scene.time.delayedCall(600, r));
        const b2 = host.cap('battle');
        if (!b2.enemy || !b2.enemy.isBoss) {
          return { ok: false, detail: 'boss did not spawn on last fight' };
        }
        const maxHp = b2.enemy.maxHealth;
        if (maxHp < 20) {
          return { ok: false, detail: `boss HP ${maxHp} too low, expected >= 20` };
        }
        // Damage boss to 0 via the real damage path.
        host.cap('dealEnemyDamage')(maxHp);
        await new Promise(r => host.scene.time.delayedCall(400, r));
        const b3 = host.cap('battle');
        if (b3.enemy && b3.enemy.health > 0) {
          return { ok: false, detail: `boss still at ${b3.enemy.health} HP after full damage` };
        }
        return { ok: true, detail: `boss spawned HP=${maxHp}, phases=${o.phases}, defeated` };
      } catch (e: any) {
        return { ok: false, detail: 'self-test error: ' + (e.message || String(e)) };
      }
    };

    return {
      update,
      destroy() {
        minions.forEach(m => { try { m.destroy(); } catch {} });
        minions = [];
      },
      report() {
        return { bossSpawned: s.spawned, bossPhase: s.phase, bossHp: s.spawned ? host.cap('battle')?.enemy?.health : 0 };
      },
      selfTest,
    };
  },
};
