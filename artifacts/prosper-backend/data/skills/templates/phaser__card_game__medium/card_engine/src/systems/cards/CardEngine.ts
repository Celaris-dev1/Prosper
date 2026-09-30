import { CardInstance } from './CardInstance';
import { Deck } from './Deck';
import { Hand } from './Hand';
import { getEnergyPerTurn, getDrawCount } from '../../../../core_config/src/config/GameConfig';

export type CardEngineErrorCode =
  | 'NOT_ENOUGH_ENERGY'
  | 'CARD_NOT_IN_HAND'
  | 'HAND_EMPTY'
  | 'HAND_FULL'
  | 'INVALID_CARD';

export class CardEngineError extends Error {
  readonly code: CardEngineErrorCode;
  readonly details: Record<string, unknown>;

  constructor(code: CardEngineErrorCode, message: string, details: Record<string, unknown> = {}) {
    super(message);
    this.name = 'CardEngineError';
    this.code = code;
    this.details = details;
  }
}

export interface PlayResult {
  card: CardInstance;
  energySpent: number;
  energyRemaining: number;
}

export class CardEngine {
  readonly deck: Deck;
  readonly hand: Hand;
  private energy: number;
  private energyPerTurn: number;
  private drawCount: number;
  private rng: () => number;

  constructor(deck: Deck, rng: () => number = Math.random) {
    this.deck = deck;
    this.hand = new Hand();
    this.rng = rng;
    this.energyPerTurn = getEnergyPerTurn();
    this.drawCount = getDrawCount();
    this.energy = this.energyPerTurn;
    this.deck.shuffle(this.rng);
  }

  get currentEnergy(): number {
    return this.energy;
  }

  get energyPerTurnValue(): number {
    return this.energyPerTurn;
  }

  get drawCountPerTurn(): number {
    return this.drawCount;
  }

  /** Start of a new turn: discard hand, reset energy, draw fresh cards. */
  startTurn(): CardInstance[] {
    const discarded = this.hand.clear();
    this.deck.discard(discarded);
    this.energy = this.energyPerTurn;
    return this.draw(this.drawCount);
  }

  /** Draw n cards into the hand; overflow beyond max hand size is discarded. */
  draw(n: number): CardInstance[] {
    const drawn = this.deck.draw(n, this.rng);
    const added = this.hand.add(drawn);
    if (added < drawn.length) {
      const overflow = drawn.slice(added);
      this.deck.discard(overflow);
    }
    return drawn;
  }

  /** Validate and play a card by instance ID. Returns the played card result or throws CardEngineError. */
  playCard(instanceId: string): PlayResult {
    if (typeof instanceId !== 'string' || instanceId.length === 0) {
      throw new CardEngineError('INVALID_CARD', 'A card instance id is required', { instanceId });
    }
    if (this.hand.size === 0) {
      throw new CardEngineError('HAND_EMPTY', 'Hand is empty', {});
    }
    const card = this.hand.getByInstanceId(instanceId);
    if (!card) {
      throw new CardEngineError('CARD_NOT_IN_HAND', `Card ${instanceId} is not in hand`, {
        instanceId,
      });
    }
    if (card.cost > this.energy) {
      throw new CardEngineError(
        'NOT_ENOUGH_ENERGY',
        `Not enough energy: need ${card.cost}, have ${this.energy}`,
        { cost: card.cost, energy: this.energy, instanceId }
      );
    }
    const played = this.hand.removeByInstanceId(instanceId);
    this.energy -= played.cost;
    this.deck.discardOne(played);
    return { card: played, energySpent: played.cost, energyRemaining: this.energy };
  }

  /** End of turn: discard remaining hand. */
  endTurn(): void {
    const discarded = this.hand.clear();
    this.deck.discard(discarded);
  }
}