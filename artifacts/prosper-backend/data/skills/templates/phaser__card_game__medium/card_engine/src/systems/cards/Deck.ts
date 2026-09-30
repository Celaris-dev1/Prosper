import { CardInstance } from './CardInstance';

export class Deck {
  private drawPile: CardInstance[] = [];
  private discardPile: CardInstance[] = [];

  constructor(cards: CardInstance[] = []) {
    this.drawPile = cards.slice();
  }

  get drawCount(): number {
    return this.drawPile.length;
  }

  get discardCount(): number {
    return this.discardPile.length;
  }

  get totalCards(): number {
    return this.drawPile.length + this.discardPile.length;
  }

  shuffle(rng: () => number = Math.random): void {
    // Fisher-Yates
    for (let i = this.drawPile.length - 1; i > 0; i--) {
      const j = Math.floor(rng() * (i + 1));
      const tmp = this.drawPile[i];
      this.drawPile[i] = this.drawPile[j];
      this.drawPile[j] = tmp;
    }
  }

  /** Draw up to n cards, reshuffling the discard pile mid-draw when the draw pile empties. */
  draw(n: number, rng: () => number = Math.random): CardInstance[] {
    if (n < 0) {
      throw new Error('Draw count must be non-negative');
    }
    const drawn: CardInstance[] = [];
    for (let i = 0; i < n; i++) {
      if (this.drawPile.length === 0) {
        if (this.discardPile.length === 0) {
          break; // nothing left anywhere — partial hand
        }
        this.reshuffle(rng);
      }
      const card = this.drawPile.pop();
      if (card) {
        drawn.push(card);
      }
    }
    return drawn;
  }

  /** Move all discard cards back into the (empty) draw pile and shuffle. */
  reshuffle(rng: () => number = Math.random): void {
    if (this.drawPile.length > 0) {
      throw new Error('Cannot reshuffle while draw pile is non-empty');
    }
    this.drawPile = this.discardPile.slice();
    this.discardPile = [];
    this.shuffle(rng);
  }

  discard(cards: CardInstance[]): void {
    for (const card of cards) {
      this.discardPile.push(card);
    }
  }

  discardOne(card: CardInstance): void {
    this.discardPile.push(card);
  }

  /** All cards currently in the deck (draw + discard), for save/inspection. */
  allCards(): CardInstance[] {
    return this.drawPile.concat(this.discardPile);
  }
}