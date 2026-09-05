export const OBSTACLE_TYPES = {
  SPIKE: 'spike',
  BARRIER: 'barrier',
} as const;

export type ObstacleType = typeof OBSTACLE_TYPES[keyof typeof OBSTACLE_TYPES];

export interface ObstacleConfig {
  width: number;
  height: number;
  damage: number;
  isFatal: boolean;
}

export const OBSTACLE_CONFIG: Record<ObstacleType, ObstacleConfig> = {
  [OBSTACLE_TYPES.SPIKE]: {
    width: 32,
    height: 32,
    damage: 1,
    isFatal: true,
  },
  [OBSTACLE_TYPES.BARRIER]: {
    width: 64,
    height: 64,
    damage: 1,
    isFatal: true,
  },
};

export const INVULNERABILITY_DURATION = 1000; // milliseconds
export const NEAR_MISS_DISTANCE = 10; // pixels