/**
 * CardsConfig.ts — All card definitions for Grave Hand.
 */
import type { IntentType } from './GameConfig';

export type CardType = 'attack' | 'block' | 'heal';

export interface CardDefinition {
  readonly id: string;
  readonly name: string;
  readonly type: CardType;
  /** Energy cost to play. Must be >= 0. */
  readonly cost: number;
  /** Numeric effect value (damage, block, or heal amount). Must be > 0. */
  readonly value: number;
  /** Asset key from the asset manifest used to render this card face. */
  readonly assetKey: string;
  readonly description: string;
}

export const CARD_DEFINITIONS: readonly CardDefinition[] = [
  {
    id: 'strike',
    name: 'Strike',
    type: 'attack',
    cost: 1,
    value: 6,
    assetKey: 'card_spade_a',
    description: 'Deal 6 damage.',
  },
  {
    id: 'heavy_strike',
    name: 'Heavy Strike',
    type: 'attack',
    cost: 2,
    value: 12,
    assetKey: 'card_spade_k',
    description: 'Deal 12 damage.',
  },
  {
    id: 'cleave',
    name: 'Cleave',
    type: 'attack',
    cost: 3,
    value: 18,
    assetKey: 'card_spade_10',
    description: 'Deal 18 damage.',
  },
  {
    id: 'guard',
    name: 'Guard',
    type: 'block',
    cost: 1,
    value: 5,
    assetKey: 'card_heart_a',
    description: 'Gain 5 block.',
  },
  {
    id: 'bulwark',
    name: 'Bulwark',
    type: 'block',
    cost: 2,
    value: 11,
    assetKey: 'card_heart_k',
    description: 'Gain 11 block.',
  },
  {
    id: 'fortify',
    name: 'Fortify',
    type: 'block',
    cost: 3,
    value: 16,
    assetKey: 'card_heart_10',
    description: 'Gain 16 block.',
  },
  {
    id: 'mend',
    name: 'Mend',
    type: 'heal',
    cost: 1,
    value: 4,
    assetKey: 'card_diamond_a',
    description: 'Heal 4 HP.',
  },
  {
    id: 'salve',
    name: 'Salve',
    type: 'heal',
    cost: 2,
    value: 9,
    assetKey: 'card_diamond_k',
    description: 'Heal 9 HP.',
  },
  {
    id: 'dark_prayer',
    name: 'Dark Prayer',
    type: 'heal',
    cost: 3,
    value: 14,
    assetKey: 'card_diamond_10',
    description: 'Heal 14 HP.',
  },
  {
    id: 'wild_swing',
    name: 'Wild Swing',
    type: 'attack',
    cost: 1,
    value: 4,
    assetKey: 'card_club_a',
    description: 'Deal 4 damage. Draw 1 card.',
  },
  {
    id: 'heavy_blow',
    name: 'Heavy Blow',
    type: 'attack',
    cost: 2,
    value: 14,
    assetKey: 'card_spade_q',
    description: 'Deal 14 damage.',
  },
  {
    id: 'grave_slash',
    name: 'Grave Slash',
    type: 'attack',
    cost: 1,
    value: 8,
    assetKey: 'card_spade_j',
    description: 'Deal 8 damage.',
  },
  {
    id: 'entomb',
    name: 'Entomb',
    type: 'block',
    cost: 2,
    value: 13,
    assetKey: 'card_heart_q',
    description: 'Gain 13 block.',
  },
  {
    id: 'crypt_wall',
    name: 'Crypt Wall',
    type: 'block',
    cost: 1,
    value: 7,
    assetKey: 'card_heart_j',
    description: 'Gain 7 block.',
  },
  {
    id: 'dark_pact',
    name: 'Dark Pact',
    type: 'heal',
    cost: 1,
    value: 6,
    assetKey: 'card_diamond_q',
    description: 'Heal 6 HP.',
  },
  {
    id: 'blood_communion',
    name: 'Blood Communion',
    type: 'heal',
    cost: 2,
    value: 11,
    assetKey: 'card_diamond_j',
    description: 'Heal 11 HP.',
  },
  {
    id: 'shovel_bash',
    name: 'Shovel Bash',
    type: 'attack',
    cost: 1,
    value: 5,
    assetKey: 'card_club_k',
    description: 'Deal 5 damage.',
  },
  {
    id: 'lucky_charm',
    name: 'Lucky Charm',
    type: 'block',
    cost: 0,
    value: 3,
    assetKey: 'card_club_q',
    description: 'Gain 3 block.',
  },
  {
    id: 'jokers_favor',
    name: "Joker's Favor",
    type: 'attack',
    cost: 1,
    value: 7,
    assetKey: 'card_joker',
    description: 'Deal 7 damage.',
  },
];

/**
 * Lookup map of card id -> CardDefinition, built from CARD_DEFINITIONS.
 */
export const CARDS: Readonly<Record<string, CardDefinition>> = Object.freeze(
  Object.fromEntries(CARD_DEFINITIONS.map((c) => [c.id, c])),
);

/**
 * Alias of CARDS kept for callers that refer to the catalog as an index.
 */
export const CARD_INDEX: Readonly<Record<string, CardDefinition>> = CARDS;

/**
 * Card IDs eligible to appear as post-combat rewards.
 * (DeckConfig re-exports its own copy; this one is the canonical source.)
 */
export const REWARD_POOL: readonly string[] = [
  'strike',
  'heavy_blow',
  'grave_slash',
  'guard',
  'entomb',
  'crypt_wall',
  'mend',
  'dark_pact',
  'blood_communion',
  'wild_swing',
  'shovel_bash',
  'lucky_charm',
  'jokers_favor',
];