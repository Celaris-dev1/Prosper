/**
 * BattleChain — sequence of battles ending in a boss; drives run flow
 * (win -> reward -> next battle, boss win -> victory) and emits events.
 */
import { RunState } from './RunState';
import { RewardGenerator, RewardOption } from './RewardGenerator';

export interface BattleChainConfig {
  /** Ordered enemy ids; the LAST entry is the boss. */
  encounters: string[];
  playerMaxHp: number;
  startingDeck: string[];
  /** Full reward pool of card ids. */
  rewardPool: string[];
  /** Fallback pool used when the main pool is exhausted. */
  fallbackPool?: string[];
}

export class BattleChain {
  readonly state: RunState;
  readonly rewards: RewardGenerator;
  private config: BattleChainConfig | null = null;
  private pendingRewards: RewardOption[] | null = null;

  constructor(state: RunState, rewards?: RewardGenerator) {
    this.state = state;
    this.rewards = rewards ?? new RewardGenerator();
  }

  /** Begin a new run with the given chain config. */
  start(config: BattleChainConfig): void {
    if (!Array.isArray(config.encounters) || config.encounters.length === 0) {
      throw new Error('BattleChain: encounters must be non-empty');
    }
    this.config = config;
    this.state.startRun(config.startingDeck, config.playerMaxHp, config.encounters.length);
    this.emitBattleStarted();
  }

  /** Attach a config to a resumed (persisted) run without restarting it. */
  attach(config: BattleChainConfig): void {
    if (this.state.battleCount !== config.encounters.length) {
      // Stored run doesn't match this chain — treat as corruption.
      console.warn('[BattleChain] persisted battleCount mismatch; resetting run');
      this.state.reset();
      this.start(config);
      return;
    }
    this.config = config;
  }

  get currentEnemyId(): string {
    if (!this.config) throw new Error('BattleChain: not started');
    return this.config.encounters[this.state.battleIndex];
  }

  get isBoss(): boolean {
    return this.state.isBossBattle();
  }

  private emitBattleStarted(): void {
    this.state.events.emit('battle:started', {
      battleIndex: this.state.battleIndex,
      isBoss: this.isBoss,
      enemyId: this.currentEnemyId,
    });
  }

  /**
   * Report a battle result. On a win, either offers rewards (normal battle)
   * or triggers victory (boss). Returns the pending reward options, or null
   * when the run ended (victory/defeat).
   */
  reportBattleResult(won: boolean, playerHpAfter?: number): RewardOption[] | null {
    if (!this.config) throw new Error('BattleChain: not started');
    if (this.state.phase !== 'in_battle') return null;

    if (typeof playerHpAfter === 'number') this.state.setPlayerHp(playerHpAfter);

    if (!won) {
      this.state.setPhase('defeat');
      this.state.events.emit('battle:lost', { battleIndex: this.state.battleIndex });
      return null;
    }

    const wasBoss = this.isBoss;
    this.state.events.emit('battle:won', { battleIndex: this.state.battleIndex, isBoss: wasBoss });

    if (wasBoss) {
      // Boss defeat ends the run in victory — no reward step.
      this.state.setPhase('victory');
      this.state.events.emit('run:victory', { runId: this.state.runId });
      return null;
    }

    this.state.setPhase('reward');
    this.pendingRewards = this.rewards.generate(
      this.config.rewardPool,
      this.state.exhaustedPool,
      this.config.fallbackPool ?? [],
    );
    this.state.markOffered(this.pendingRewards.map((o) => o.cardId));
    this.state.events.emit('reward:offered', { options: this.pendingRewards.map((o) => o.cardId) });
    return this.pendingRewards;
  }

  /** Pick one of the offered rewards (by index). Returns the picked card id. */
  pickReward(index: number): string {
    if (!this.pendingRewards) throw new Error('BattleChain: no rewards pending');
    if (!Number.isInteger(index) || index < 0 || index >= this.pendingRewards.length) {
      throw new Error('BattleChain: reward index out of range');
    }
    const picked = this.pendingRewards[index].cardId;
    this.state.addCardToDeck(picked);
    this.state.events.emit('reward:picked', { cardId: picked });
    this.finishRewardStep();
    return picked;
  }

  /** Skip the reward step entirely. */
  skipReward(): void {
    if (!this.pendingRewards) throw new Error('BattleChain: no rewards pending');
    this.state.events.emit('reward:skipped', { options: this.pendingRewards.map((o) => o.cardId) });
    this.finishRewardStep();
  }

  private finishRewardStep(): void {
    this.pendingRewards = null;
    if (this.state.advanceBattle()) {
      this.emitBattleStarted();
    } else {
      // Shouldn't normally happen (boss handled in reportBattleResult), but guard.
      this.state.setPhase('victory');
      this.state.events.emit('run:victory', { runId: this.state.runId });
    }
  }
}