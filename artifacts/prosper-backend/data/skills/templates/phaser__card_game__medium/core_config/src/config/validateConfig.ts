/**
 * validateConfig.ts — Fail-fast integrity validation for all config modules.
 * Throws descriptive Errors on any inconsistency; logs a summary on success.
 */
import { GAME_CONFIG, INTENT_DEFINITIONS, type IntentType } from './GameConfig';
import { CARD_DEFINITIONS, CARD_INDEX, REWARD_POOL } from './CardsConfig';
import { ENEMY_DEFINITIONS, ENEMY_INDEX, ENCOUNTER_ORDER } from './EnemiesConfig';
import { STARTING_DECK_IDS } from './DeckConfig';

export interface ValidationResult {
  readonly ok: boolean;
  readonly errors: readonly string[];
}

function isNonNegativeInt(v: unknown, label: string, errors: string[]): void {
  if (typeof v !== 'number' || !Number.isInteger(v) || v < 0) {
    errors.push(`${label} must be a non-negative integer, got ${JSON.stringify(v)}`);
  }
}

function isPositiveInt(v: unknown, label: string, errors: string[]): void {
  if (typeof v !== 'number' || !Number.isInteger(v) || v <= 0) {
    errors.push(`${label} must be a positive integer, got ${JSON.stringify(v)}`);
  }
}

function checkGameConfig(errors: string[]): void {
  isPositiveInt(GAME_CONFIG.energyPerTurn, 'GAME_CONFIG.energyPerTurn', errors);
  isPositiveInt(GAME_CONFIG.drawCount, 'GAME_CONFIG.drawCount', errors);
  isPositiveInt(GAME_CONFIG.maxHandSize, 'GAME_CONFIG.maxHandSize', errors);
  isPositiveInt(GAME_CONFIG.playerStartingHp, 'GAME_CONFIG.playerStartingHp', errors);
  isPositiveInt(GAME_CONFIG.playerMaxHp, 'GAME_CONFIG.playerMaxHp', errors);
  isPositiveInt(GAME_CONFIG.rewardCardCount, 'GAME_CONFIG.rewardCardCount', errors);
  isPositiveInt(GAME_CONFIG.combatEncountersPerRun, 'GAME_CONFIG.combatEncountersPerRun', errors);
  if (GAME_CONFIG.playerStartingHp > GAME_CONFIG.playerMaxHp) {
    errors.push('GAME_CONFIG.playerStartingHp exceeds playerMaxHp');
  }
  const [lo, hi] = GAME_CONFIG.rewardGoldRange;
  if (lo > hi) {
    errors.push('GAME_CONFIG.rewardGoldRange is inverted (min > max)');
  }
  if (GAME_CONFIG.drawCount > GAME_CONFIG.maxHandSize) {
    errors.push('GAME_CONFIG.drawCount exceeds maxHandSize');
  }
  for (const key of Object.keys(INTENT_DEFINITIONS) as IntentType[]) {
    const def = INTENT_DEFINITIONS[key];
    if (!def || def.type !== key) {
      errors.push(`INTENT_DEFINITIONS["${key}"] is missing or has mismatched type`);
    }
  }
}

function checkCardsConfig(errors: string[]): void {
  const seen = new Set<string>();
  for (const card of CARD_DEFINITIONS) {
    if (seen.has(card.id)) {
      errors.push(`Duplicate card id: ${card.id}`);
    }
    seen.add(card.id);
    isNonNegativeInt(card.cost, `card "${card.id}" cost`, errors);
    isPositiveInt(card.value, `card "${card.id}" value`, errors);
    if (!card.assetKey) {
      errors.push(`card "${card.id}" has empty assetKey`);
    }
    if (CARD_INDEX[card.id] !== card) {
      errors.push(`CARD_INDEX missing or mismatched for card "${card.id}"`);
    }
  }
  for (const id of REWARD_POOL) {
    if (!Object.prototype.hasOwnProperty.call(CARD_INDEX, id)) {
      errors.push(`REWARD_POOL references unknown card id "${id}"`);
    }
  }
}

function checkEnemiesConfig(errors: string[]): void {
  const seen = new Set<string>();
  for (const enemy of ENEMY_DEFINITIONS) {
    if (seen.has(enemy.id)) {
      errors.push(`Duplicate enemy id: ${enemy.id}`);
    }
    seen.add(enemy.id);
    isPositiveInt(enemy.hp, `enemy "${enemy.id}" hp`, errors);
    if (ENEMY_INDEX[enemy.id] !== enemy) {
      errors.push(`ENEMY_INDEX missing or mismatched for enemy "${enemy.id}"`);
    }
  }
  for (const id of ENCOUNTER_ORDER) {
    if (!Object.prototype.hasOwnProperty.call(ENEMY_INDEX, id)) {
      errors.push(`ENCOUNTER_ORDER references unknown enemy id "${id}"`);
    }
  }
  if (ENCOUNTER_ORDER.length !== GAME_CONFIG.combatEncountersPerRun) {
    errors.push(
      `ENCOUNTER_ORDER length (${ENCOUNTER_ORDER.length}) does not match combatEncountersPerRun (${GAME_CONFIG.combatEncountersPerRun})`,
    );
  }
}

function checkDeckConfig(errors: string[]): void {
  if (STARTING_DECK_IDS.length === 0) {
    errors.push('STARTING_DECK_IDS is empty');
  }
  for (const id of STARTING_DECK_IDS) {
    if (!Object.prototype.hasOwnProperty.call(CARD_INDEX, id)) {
      errors.push(`STARTING_DECK_IDS references unknown card id "${id}"`);
    }
  }
}

export function validateConfig(): ValidationResult {
  const errors: string[] = [];
  checkGameConfig(errors);
  checkCardsConfig(errors);
  checkEnemiesConfig(errors);
  checkDeckConfig(errors);
  if (errors.length > 0) {
    throw new Error(`Config validation failed:\n  - ${errors.join('\n  - ')}`);
  }
  return { ok: true, errors };
}