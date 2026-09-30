import { ECONOMY } from 'shared_constants/systems/constants/economy';
import { TOWERS, MAX_TOWER_TIER, type TowerDefinition } from 'shared_constants/systems/constants/towers';
import { GoldLedger, type GoldMutationResult } from './GoldLedger';
import { economyEvents } from './economy_events';

export interface TransactionResult extends GoldMutationResult {
  ok: boolean;
  detail?: string;
}

export interface KillPayoutInput {
  bounty: number;
  isBoss?: boolean;
  enemyType?: string;
}

/**
 * High-level economy transactions: kill payouts (including boss bonus and
 * batched simultaneous kills in one frame), tower placement, upgrades and
 * sell refunds. All gold movement goes through the GoldLedger — this module
 * never mutates gold directly.
 */
export class Transactions {
  constructor(private readonly ledger: GoldLedger) {}

  // ---- Kill payouts -------------------------------------------------------

  /** Pay out a single enemy kill; bosses get the configured bonus multiplier. */
  payoutKill(input: KillPayoutInput): TransactionResult {
    const bounty = Math.floor(Number.isFinite(input.bounty) ? input.bounty : 0);
    const isBoss = input.isBoss === true;
    const total = isBoss
      ? Math.floor(bounty * ECONOMY.bossBountyMultiplier)
      : bounty;
    const reason = isBoss ? `boss_kill:${input.enemyType ?? 'boss'}` : `kill:${input.enemyType ?? 'enemy'}`;
    const res = this.ledger.credit(total, reason, 'combat');
    economyEvents.emit('gold_credited', total, this.ledger.balance, reason, 'combat');
    return { ...res, ok: res.accepted };
  }

  /**
   * Pay out many kills that resolved in the same frame as a single batched
   * credit (one ledger mutation, one event) so the HUD updates once.
   */
  payoutKills(kills: KillPayoutInput[]): TransactionResult {
    let total = 0;
    let bossCount = 0;
    for (const k of kills) {
      const bounty = Math.floor(Number.isFinite(k.bounty) ? k.bounty : 0);
      if (k.isBoss) {
        total += Math.floor(bounty * ECONOMY.bossBountyMultiplier);
        bossCount++;
      } else {
        total += bounty;
      }
    }
    const reason = `kills_batch:${kills.length}${bossCount ? `:boss:${bossCount}` : ''}`;
    const res = this.ledger.credit(total, reason, 'combat');
    economyEvents.emit('gold_credited', total, this.ledger.balance, reason, 'combat');
    return { ...res, ok: res.accepted };
  }

  // ---- Tower placement ----------------------------------------------------

  placementCost(towerType: string): number {
    const def: TowerDefinition | undefined = TOWERS[towerType];
    if (!def) return -1;
    return Math.floor(def.cost);
  }

  /** Attempt to buy a tower. Fails cleanly when type is unknown or funds are short. */
  buyTower(towerType: string): TransactionResult {
    const cost = this.placementCost(towerType);
    if (cost < 0) {
      economyEvents.emit('gold_rejected', 0, this.ledger.balance, `unknown_tower:${towerType}`, 'build');
      return { accepted: false, gold: this.ledger.balance, requested: 0, clamped: false, reason: `unknown_tower:${towerType}`, ok: false, detail: 'Unknown tower type' };
    }
    const res = this.ledger.debit(cost, `place:${towerType}`, 'build');
    if (!res) {
      economyEvents.emit('gold_rejected', cost, this.ledger.balance, `place:${towerType}`, 'build');
      return {
        accepted: false,
        gold: this.ledger.balance,
        requested: cost,
        clamped: false,
        reason: `place:${towerType}`,
        ok: false,
        detail: 'Insufficient funds'
      };
    }
    economyEvents.emit('gold_debited', cost, this.ledger.balance, `place:${towerType}`, 'build');
    return { ...res, ok: true };
  }

  // ---- Upgrades -----------------------------------------------------------

  upgradeCost(towerType: string, currentTier: number): number {
    const def = TOWERS[towerType];
    if (!def) return -1;
    const tier = Math.floor(currentTier);
    if (tier < 0 || tier >= MAX_TOWER_TIER) return -1;
    const tiers = def.tiers;
    if (!tiers || tier + 1 >= tiers.length) return -1;
    return Math.floor(tiers[tier + 1].cost);
  }

  /** Attempt an upgrade to the next tier. Fails at max tier or when short on gold. */
  upgradeTower(towerType: string, currentTier: number): TransactionResult {
    const cost = this.upgradeCost(towerType, currentTier);
    const reason = `upgrade:${towerType}:${currentTier}->${currentTier + 1}`;
    if (cost < 0) {
      economyEvents.emit('gold_rejected', 0, this.ledger.balance, reason, 'build');
      return { accepted: false, gold: this.ledger.balance, requested: 0, clamped: false, reason, ok: false, detail: 'Max tier or unknown tower' };
    }
    const res = this.ledger.debit(cost, reason, 'build');
    if (!res) {
      economyEvents.emit('gold_rejected', cost, this.ledger.balance, reason, 'build');
      return { accepted: false, gold: this.ledger.balance, requested: cost, clamped: false, reason, ok: false, detail: 'Insufficient funds' };
    }
    economyEvents.emit('gold_debited', cost, this.ledger.balance, reason, 'build');
    return { ...res, ok: true };
  }

  // ---- Selling (allowed any time, including mid-wave) ---------------------

  /** Refund a fraction of total gold invested in the tower. */
  sellTower(towerType: string, tiersOwned: number): TransactionResult {
    const def = TOWERS[towerType];
    if (!def || !def.tiers || def.tiers.length === 0) {
      return { accepted: false, gold: this.ledger.balance, requested: 0, clamped: false, reason: `sell:${towerType}`, ok: false, detail: 'Unknown tower type' };
    }
    const owned = Math.max(1, Math.min(Math.floor(Number.isFinite(tiersOwned) ? tiersOwned : 1), def.tiers.length));
    let invested = 0;
    for (let i = 0; i < owned; i++) invested += Math.floor(def.tiers[i].cost);
    const refund = Math.floor(invested * ECONOMY.sellRefundRatio);
    const reason = `sell:${towerType}:tiers:${owned}`;
    const res = this.ledger.credit(refund, reason, 'build');
    economyEvents.emit('gold_credited', refund, this.ledger.balance, reason, 'build');
    return { ...res, ok: true };
  }

  // ---- Wave / interest bonuses -------------------------------------------

  waveClearBonus(waveIndex: number): TransactionResult {
    const bonus = Math.floor(ECONOMY.waveClearBonus + waveIndex * ECONOMY.waveBonusGrowth);
    const reason = `wave_clear:${waveIndex}`;
    const res = this.ledger.credit(bonus, reason, 'wave_director');
    economyEvents.emit('gold_credited', bonus, this.ledger.balance, reason, 'wave_director');
    return { ...res, ok: res.accepted };
  }
}