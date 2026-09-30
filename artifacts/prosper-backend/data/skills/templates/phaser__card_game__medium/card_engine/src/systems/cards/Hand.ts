import { CardInstance } from './CardInstance';

export class Hand {
  static readonly MAX_HAND_SIZE = 10;

  private cards: CardInstance[] = [];

  get size(): number {
    return this.cards.length;
  }

  get cardsRef(): readonly CardInstance[] {
    return this.cards;
  }

  add(cards: CardInstance[]): number {
    let added = 0;
    for (const card of cards) {
      if (this.cards.length >= Hand.MAX_HAND_SIZE) {
        // overflow cards go back to caller via return count; caller discards them
        break;
      }
      this.cards.push(card);
      added++;
    }
    return added;
  }

  /** Remove and return a card by its unique instance ID. Throws if not in hand. */
  removeByInstanceId(instanceId: string): CardInstance {
    const idx = this.cards.findIndex((c) => c.instanceId === instanceId);
    if (idx === -1) {
      throw new Error(`Card instance not in hand: ${instanceId}`);
    }
    return this.cards.splice(idx, 1)[0];
  }

  getByInstanceId(instanceId: string): CardInstance | null {
    return this.cards.find((c) => c.instanceId === instanceId) ?? null;
  }

  contains(instanceId: string): boolean {
    return this.cards.some((c) => c.instanceId === instanceId);
  }

  clear(): CardInstance[] {
    const out = this.cards;
    this.cards = [];
    return out;
  }
}