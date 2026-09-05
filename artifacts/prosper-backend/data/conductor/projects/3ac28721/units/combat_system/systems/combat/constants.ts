export const HAZARD_TYPES = ['spike', 'fire', 'enemy'] as const;
export type HazardType = typeof HAZARD_TYPES[number];

export const DAMAGE_VALUES: Record<HazardType, number> = {
  spike: 10,
  fire: 15,
  enemy: 20,
};

export const PLAYER_INVULNERABLE_DURATION = 1000; // ms
export const MAX_PLAYER_LIVES = 3;