/**
 * GameConfig.ts — Foundation constants for Grave Hand.
 * Every tunable value lives here. No magic numbers elsewhere.
 */
export const GAME_CONFIG = {
  energyPerTurn: 3,
  drawCount: 5,
  maxHandSize: 10,
  playerStartingHp: 50,
  playerMaxHp: 50,
  rewardCardCount: 3,
  rewardGoldRange: [10, 20] as [number, number],
  combatEncountersPerRun: 3,
  deckReshuffleEnabled: true,
} as const;

export type GameConfig = typeof GAME_CONFIG;

/** Intent types a crypt monster can telegraph. */
export type IntentType = 'attack' | 'block' | 'buff' | 'heal';

export interface IntentDefinition {
  readonly type: IntentType;
  readonly label: string;
  /** Asset key from the asset manifest used to render this intent. */
  readonly iconKey: string;
}

export const INTENT_DEFINITIONS: Readonly<Record<IntentType, IntentDefinition>> = {
  attack: { type: 'attack', label: 'Attack', iconKey: 'intent_attack' },
  block: { type: 'block', label: 'Block', iconKey: 'intent_block' },
  buff: { type: 'buff', label: 'Buff', iconKey: 'intent_buff' },
  heal: { type: 'heal', label: 'Heal', iconKey: 'player_health' },
};

export const ASSET_KEYS = {
  cardBack: 'card_back',
  cardEmpty: 'card_empty',
  cardSlot: 'card_slot',
  background: 'background',
  enemyDie: 'enemy_die',
  enemyDieBoss: 'enemy_die_boss',
  playerEnergy: 'player_energy',
  playerHealth: 'player_health',
  rewardCards: ['reward_card_1', 'reward_card_2', 'reward_card_3'] as const,
  sfx: {
    attack: 'sfx_attack',
    block: 'sfx_block',
    cardPlay: 'sfx_card_play',
    draw: 'sfx_draw',
    enemyHit: 'sfx_enemy_hit',
    heal: 'sfx_heal',
    select: 'sfx_select',
    endTurn: 'sfx_end_turn',
    lose: 'sfx_lose',
    win: 'sfx_win',
  } as const,
} as const;

export function getEnergyPerTurn(): number {
  return GAME_CONFIG.energyPerTurn;
}

export function getDrawCount(): number {
  return GAME_CONFIG.drawCount;
}