import { CARDS } from './CardsConfig';

/**
 * The player's starting deck, expressed as card IDs (with duplicates).
 * Validated against CardsConfig at boot by validateConfig.
 */
export const STARTING_DECK: string[] = [
  'strike',
  'strike',
  'strike',
  'strike',
  'guard',
  'guard',
  'guard',
  'mend',
  'wild_swing',
  'lucky_charm',
];

/**
 * Alias of STARTING_DECK exposed under the name some modules import.
 */
export const STARTING_DECK_IDS: readonly string[] = STARTING_DECK;

/** Card IDs eligible to appear as post-combat rewards. */
export const REWARD_POOL: string[] = [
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

/** Get a fresh copy of the starting deck (callers may shuffle/mutate it). */
export function getStartingDeck(): string[] {
  return [...STARTING_DECK];
}

/** Get a fresh copy of the reward pool. */
export function getRewardPool(): string[] {
  return [...REWARD_POOL];
}

/** True if the given card ID exists in the card catalog. */
export function cardIdExists(id: string): boolean {
  return Object.prototype.hasOwnProperty.call(CARDS, id);
}