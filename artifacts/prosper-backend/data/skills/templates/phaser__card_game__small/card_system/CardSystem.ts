import Phaser from 'phaser';

export type CardSuit = 'spades' | 'clubs' | 'hearts' | 'diamonds';
export type CardRank = 'A' | '2' | '3' | '4' | '5' | '6' | '7' | '8' | '9' | '10' | 'J' | 'Q' | 'K';

export interface CardDef {
  id: string;
  suit: CardSuit;
  rank: CardRank;
  name: string;
  type: 'attack' | 'heavy_attack' | 'heal' | 'block';
  cost: number;
  value: number;
  texture: string;
}

export interface Card {
  def: CardDef;
  instanceId: string;
  rankNum: number;
}

const SUIT_META: Record<CardSuit, { type: CardDef['type']; color: number }> = {
  spades:   { type: 'attack',       color: 0x3a5a8c },
  clubs:    { type: 'heavy_attack', color: 0x2e7d32 },
  hearts:   { type: 'heal',         color: 0xc62828 },
  diamonds: { type: 'block',        color: 0xb7870e },
};

// A=1 ... J=11, Q=12, K=13. Used to scale effect strength and cost.
export function rankNumber(rank: CardRank): number {
  const n = parseInt(rank, 10);
  if (Number.isFinite(n)) return n;
  return { J: 11, Q: 12, K: 13 }[rank] ?? 1;
}

const RANK_COST: Record<CardRank, number> = {
  A: 1, '2': 1, '3': 1, '4': 1, '5': 1, '6': 2, '7': 2, '8': 2, '9': 2, '10': 2, J: 3, Q: 3, K: 3,
};

const RANK_NAME: Record<CardRank, string> = {
  A: 'Ace', '2': 'Two', '3': 'Three', '4': 'Four', '5': 'Five', '6': 'Six', '7': 'Seven',
  '8': 'Eight', '9': 'Nine', '10': 'Ten', J: 'Jack', Q: 'Queen', K: 'King',
};

// Scaled effect strength by type: ATK = 3 + rank/2, BLOCK = 2 + rank/2, HEAL = 2 + rank/3.
export function cardValue(rank: CardRank, type: CardDef['type']): number {
  const r = rankNumber(rank);
  if (type === 'attack' || type === 'heavy_attack') return Math.round(3 + r / 2);
  if (type === 'block') return Math.round(2 + r / 2);
  if (type === 'heal') return Math.round(2 + r / 3);
  return 0;
}

export const CARD_DEFS: CardDef[] = (() => {
  const defs: CardDef[] = [];
  const ranks: CardRank[] = ['A', '5', '10', 'K'];
  const suits: CardSuit[] = ['spades', 'clubs', 'hearts', 'diamonds'];
  for (const suit of suits) {
    for (const rank of ranks) {
      const suitKey = suit === 'spades' ? 'spade' : suit === 'clubs' ? 'club' : suit === 'hearts' ? 'heart' : 'diamond';
      const rankKey = rank === '10' ? '10' : rank.toLowerCase();
      const type = SUIT_META[suit].type;
      const def: CardDef = {
        id: `${suitKey}_${rankKey}`,
        suit,
        rank,
        name: `${RANK_NAME[rank]} of ${suit}`,
        type,
        cost: RANK_COST[rank],
        value: cardValue(rank, type),
        texture: `card_${suitKey}_${rankKey}`,
      };
      defs.push(def);
    }
  }
  return defs;
})();

export class CardSystem {
  readonly scene: Phaser.Scene;
  readonly drawPile: Card[] = [];
  readonly discardPile: Card[] = [];
  readonly hand: Card[] = [];
  readonly deck: Card[] = [];
  readonly dropPile: Card[] = [];
  drawCount = 5;
  private rngSeed: number;

  constructor(scene: Phaser.Scene, seed?: number) {
    this.scene = scene;
    this.rngSeed = seed ?? Date.now() % 1000000;
    this.buildStarterDeck();
  }

  private rng(): number {
    this.rngSeed = (this.rngSeed * 1103515245 + 12345) & 0x7fffffff;
    return this.rngSeed / 0x7fffffff;
  }

  shuffle(): void {
    for (let i = this.drawPile.length - 1; i > 0; i--) {
      const j = Math.floor(this.rng() * (i + 1));
      [this.drawPile[i], this.drawPile[j]] = [this.drawPile[j], this.drawPile[i]];
    }
  }

  private buildStarterDeck(): void {
    this.deck = [];
    const base: { suit: CardSuit; rank: CardRank; n: number }[] = [
      { suit: 'spades', rank: '5', n: 6 },
      { suit: 'clubs', rank: 'A', n: 3 },
      { suit: 'clubs', rank: '5', n: 2 },
      { suit: 'clubs', rank: 'K', n: 1 },
      { suit: 'hearts', rank: 'A', n: 3 },
      { suit: 'hearts', rank: '5', n: 1 },
      { suit: 'diamonds', rank: 'A', n: 2 },
      { suit: 'diamonds', rank: '5', n: 2 },
    ];
    for (const b of base) {
      for (let i = 0; i < b.n; i++) {
        const def = CARD_DEFS.find(d => d.suit === b.suit && d.rank === b.rank);
        if (def) this.deck.push({ def, instanceId: `${b.suit}-${b.rank}-${i}`, rankNum: rankNumber(b.rank) });
      }
    }
    this.drawPile = [...this.deck];
    this.shuffle();
    this.discardPile.length = 0;
  }

  draw(n: number = this.drawCount): Card[] {
    const drawn: Card[] = [];
    for (let i = 0; i < n; i++) {
      if (this.drawPile.length === 0) {
        if (this.discardPile.length === 0) return drawn;
        this.drawPile.push(...this.discardPile.splice(0));
        this.shuffle();
      }
      const c = this.drawPile.shift()!;
      c.rankNum = c.rankNum || rankNumber(c.def.rank);
      drawn.push(c);
    }
    return drawn;
    return drawn;
  }

  discardAllFromHand(): void {
    this.discardPile.push(...this.hand.splice(0));
  }

  addToDeck(def: CardDef): void {
    this.deck.push({ def, instanceId: `${def.id}-${this.deck.length}-${Date.now}`, rankNum: rankNumber(def.rank) });
    // Also add to draw pile if game is in progress
    if (this.drawPile.length > 0 || this.discardPile.length > 0) {
      this.drawPile.push({ def, instanceId: `${def.id}-${this.deck.length}-reward`, rankNum: rankNumber(def.rank) });
      this.shuffle();
    }
  }

  getHand(): readonly Card[] {
    return this.hand;
  }

  canAfford(card: Card, energy: number): boolean {
    return energy >= card.def.cost;
  }

  getCardTexture(card: Card): string {
    return card.def.texture;
  }
}
