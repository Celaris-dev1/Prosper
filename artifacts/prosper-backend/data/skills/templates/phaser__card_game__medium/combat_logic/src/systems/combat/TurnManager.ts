/**
 * Combat Logic Core — TurnManager
 * Turn-based combat state machine: player turn (3 energy, 5 cards), enemy
 * turn resolution, block decay at turn start, and win/loss detection.
 */

import { CombatState, CombatPhase, CombatStateError } from './CombatState';
import { IntentSystem, Intent } from './IntentSystem';
import { EffectResolver, Effect, EffectResult } from './EffectResolver';

export interface TurnManagerConfig {
  energyPerTurn: number;
  drawCount: number;
}

export interface DrawRequest {
  count: number;
}

export interface DrawOutcome {
  drawn: number;
  /** True when the deck+discard could not fully satisfy the request. */
  short: boolean;
}

/** Minimal deck/hand interface so TurnManager can drive card flow without
 *  importing the card_engine unit directly (integration_pass wires it). */
export interface DeckLike {
  draw(count: number): unknown[];
}

export interface HandLike {
  add(cards: unknown[]): void;
  size(): number;
}

export const DEFAULT_TURN_CONFIG: TurnManagerConfig = {
  energyPerTurn: 3,
  drawCount: 5,
};

export class TurnManager {
  public readonly state: CombatState;
  public readonly intents: IntentSystem;
  public readonly effects: EffectResolver;
  private config: TurnManagerConfig;
  private deck: DeckLike | null;
  private hand: HandLike | null;

  constructor(
    playerMaxHp: number,
    enemyMaxHp: number,
    intentPattern: { kind: string; value: number }[],
    config: Partial<TurnManagerConfig> = {},
    deck: DeckLike | null = null,
    hand: HandLike | null = null
  ) {
    this.state = new CombatState(playerMaxHp, enemyMaxHp);
    this.intents = new IntentSystem(this.state, intentPattern as never);
    this.effects = new EffectResolver(this.state);
    this.config = { ...DEFAULT_TURN_CONFIG, ...config };
    this.deck = deck;
    this.hand = hand;
  }

  /**
   * Start the combat: begins turn 1. Decays block (none yet), refreshes
   * energy, draws cards, and telegraphs the enemy's intent.
   */
  public startCombat(): Intent {
    this.state.turn = 1;
    this.state.phase = 'player_turn';
    this.beginPlayerTurn();
    return this.intents.telegraphNextIntent();
  }

  /**
   * Begin a player turn: decay player block, refresh energy, draw cards.
   */
  private beginPlayerTurn(): void {
    this.state.decayBlock(this.state.player);
    this.state.setEnergy(this.config.energyPerTurn);
    this.drawCards(this.config.drawCount);
  }

  /**
   * Draw up to `count` cards from the deck into the hand (if wired).
   */
  public drawCards(count: number): DrawOutcome {
    if (!Number.isFinite(count) || count < 0) {
      throw new CombatStateError('draw count must be non-negative');
    }
    if (!this.deck || !this.hand) {
      return { drawn: 0, short: true };
    }
    const cards = this.deck.draw(count);
    this.hand.add(cards);
    return { drawn: cards.length, short: cards.length < count };
  }

  /**
   * Play a card effect during the player's turn. Validates energy cost,
   * spends it, and applies the effect. Rejects when combat is over or
   * it is not the player's turn.
   */
  public playCard(energyCost: number, effect: Effect): EffectResult {
    if (this.state.phase === 'won' || this.state.phase === 'lost') {
      throw new CombatStateError('combat is over; no further actions allowed');
    }
    if (this.state.phase !== 'player_turn') {
      throw new CombatStateError('cards can only be played during the player turn');
    }
    if (!Number.isFinite(energyCost) || energyCost < 0) {
      throw new CombatStateError('energy cost must be non-negative');
    }
    this.state.spendEnergy(energyCost);
    const result = this.effects.applyPlayerEffect(effect);
    // Re-evaluate outcome: if the enemy died from this card, the player wins
    // immediately (simultaneous lethal: enemy death wins for the player).
    this.state.evaluateOutcome();
    return result;
  }

  /**
   * End the player's turn: resolve the enemy's telegraphed intent, decay
   * enemy block, check win/loss, then start the next player turn.
   * Returns the resolved intent summary and the new telegraph.
   */
  public endTurn(): { resolved: { kind: string; value: number; damageDealt: number }; nextIntent: Intent | null } {
    if (this.state.phase === 'won' || this.state.phase === 'lost') {
      throw new CombatStateError('combat is over; no further actions allowed');
    }
    if (this.state.phase !== 'player_turn') {
      throw new CombatStateError('it is not the player turn');
    }

    this.state.phase = 'enemy_turn';
    // Enemy block decays at the start of its own turn.
    this.state.decayBlock(this.state.enemy);
    const resolved = this.intents.resolveIntent();

    // Win/loss after the enemy acts. Simultaneous lethal (enemy died from a
    // thorn-like effect during its attack) is resolved by evaluateOutcome,
    // which prioritizes enemy death as a player victory.
    this.state.evaluateOutcome();

    if (this.state.phase === 'won' || this.state.phase === 'lost') {
      return { resolved, nextIntent: null };
    }

    this.state.turn += 1;
    this.state.phase = 'player_turn';
    this.beginPlayerTurn();
    const nextIntent = this.intents.telegraphNextIntent();
    return { resolved, nextIntent };
  }

  /** Current combat phase. */
  public getPhase(): CombatPhase {
    return this.state.phase;
  }

  /** Current turn number (1-based). */
  public getTurn(): number {
    return this.state.turn;
  }

  /** Remaining player energy this turn. */
  public getEnergy(): number {
    return this.state.energy;
  }
}