import type { AddonModule, AddonHost, AddonInstance } from '../host';
import type { EnemySpec } from './types';

export interface ExtraFightsOpts {
  extraFights: number;
  eliteFights: number;
  bossPhases: number;
  baseEnemyHp: number;
  hpPerFight: number;
  eliteHpMult: number;
  elitePips: number;
  bossPhaseHp: number;
  bossPhasePips: number;
  eliteRewardChance: number;
}

interface LiveState {
  fightIndex: number;
  totalFights: number;
  isBossFight: boolean;
  enemyHp: number;
  enemyMaxHp: number;
}

const ENEMY_TEXTURES = ['enemy_die', 'enemy_die_boss'];
const INTENT_TYPES: any[] = ['attack', 'block', 'heal', 'buff'];

function pickTexture(scene: any, boss: boolean): string {
  if (boss) {
    if (scene.textures.exists('enemy_die_boss')) return 'enemy_die_boss';
  }
  return 'enemy_die';
}

function hpForFight(opts: ExtraFightsOpts, fightIndex: number, total: number): number {
  const isBoss = fightIndex >= total - 1;
  if (isBoss) return Math.max(22, opts.bossPhaseHp + Math.floor(fightIndex * 1.5));
  const elite = fightIndex >= total - opts.eliteFights - 1 && opts.eliteFights > 0;
  const base = opts.baseEnemyHp + fightIndex * opts.hpPerFight;
  return elite ? Math.round(base * opts.eliteHpMult) : base;
}

function pipsForFight(opts: ExtraFightsOpts, fightIndex: number, total: number): number {
  const isBoss = fightIndex >= total - 1;
  if (isBoss) return opts.bossPhasePips;
  const elite = fightIndex >= total - opts.eliteFights - 1 && opts.eliteFights > 0;
  return elite ? opts.elitePips : Math.min(1 + fightIndex, 6);
}

export const addon: AddonModule = {
  id: 'extra_fights',
  needs: ['setTotalFights', 'setEnemySpec', 'startFight', 'battle', 'dealEnemyDamage'],
  install(host: AddonHost, opts: any): AddonInstance {
    const o: ExtraFightsOpts = {
      extraFights: 0, eliteFights: 0, bossPhases: 1, baseEnemyHp: 12, hpPerFight: 6,
      eliteHpMult: 1.5, elitePips: 3, bossPhaseHp: 22, bossPhasePips: 3, eliteRewardChance: 0,
      ...(opts || {}),
    };
    const state: LiveState = { fightIndex: 0, totalFights: 0, isBossFight: false, enemyHp: 0, enemyMaxHp: 0 };

    const onFightStart = (fightIndex: number, isBoss: boolean) => {
      state.fightIndex = fightIndex;
      state.totalFights = host.cap('battle').totalFights || o.extraFights + 4;
      state.isBossFight = isBoss;
    };

    const onEnemyHurt = (_dmg: number, newHp: number, maxHp: number) => {
      state.enemyHp = newHp;
      state.enemyMaxHp = maxHp;
    };

    host.on('fight_start', onFightStart);
    host.on('enemy_hurt', onEnemyHurt);

    // Scale total fights up immediately.
    const battle = host.cap('battle');
    const total = (battle.totalFights || 4) + o.extraFights;
    host.cap('setTotalFights')(total);
    state.totalFights = total;

    // Override enemy spec selection so every fight gets the right HP/pips/tint.
    host.cap('setEnemySpec')((fightIndex: number, isBoss: boolean) => {
      const hp = hpForFight(o, fightIndex, total);
      const pips = pipsForFight(o, fightIndex, total);
      const texture = pickTexture(host.scene, isBoss);
      const tint = isBoss ? 0xff6b6b : (pips >= 3 ? 0xcc6644 : 0x8899cc);
      const name = isBoss ? 'boss' : (pips >= 3 ? 'elite' : `fight${fightIndex}`);
      return {
        id: name + (fightIndex),
        health: hp,
        maxHealth: hp,
        pips,
        texture,
        isBoss,
        tint,
        name,
      } as EnemySpec;
    });

    const update = (_time: number, _delta: number) => {
      // Could spawn elite VFX, etc.
    };

    const selfTest = async (): Promise<{ ok: boolean; detail: string }> => {
      try {
        const t = host.cap('battle').totalFights;
        if (t < 4 + o.extraFights) {
          return { ok: false, detail: `totalFights ${t} < expected ${4 + o.extraFights}` };
        }
        // Jump to the last fight (boss) and verify it is playable.
        host.cap('startFight')(t - 1);
        await new Promise(r => host.scene.time.delayedCall(500, r));
        const b = host.cap('battle');
        if (!b.enemy || b.enemy.health <= 0) {
          return { ok: false, detail: 'boss enemy not spawned after startFight' };
        }
        // Damage the enemy to 0 via dealEnemyDamage (same path player attacks use).
        const before = b.enemy.health;
        host.cap('dealEnemyDamage')(before);
        await new Promise(r => host.scene.time.delayedCall(300, r));
        const after = host.cap('battle');
        if (after.enemy && after.enemy.health > 0) {
          return { ok: false, detail: `enemy still alive at ${after.enemy.health} HP` };
        }
        host.addScore(10);
        return { ok: true, detail: `totalFights=${t}, boss HP=${b.enemy.maxHealth}, defeated` };
      } catch (e: any) {
        return { ok: false, detail: 'self-test error: ' + (e.message || String(e)) };
      }
    };

    return {
      update,
      report() { return { totalFights: state.totalFights, extraFights: o.extraFights, currentFight: state.fightIndex }; },
      selfTest,
    };
  },
};

export type { EnemySpec } from './types';
