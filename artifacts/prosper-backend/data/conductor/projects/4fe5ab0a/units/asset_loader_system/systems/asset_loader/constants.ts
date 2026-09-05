export const ASSET_KEYS = {
  PLAYER: 'player',
  COIN: 'coin',
  BOMB: 'bomb',
} as const;

export const ASSET_PATHS = {
  PLAYER: 'assets/player.png',
  COIN: 'assets/coin.png',
  BOMB: 'assets/bomb.png',
} as const;

export type AssetKey = keyof typeof ASSET_KEYS;