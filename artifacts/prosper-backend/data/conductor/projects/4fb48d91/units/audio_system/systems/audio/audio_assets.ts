export const AudioAssets = {
    backgroundMusic: 'bgm',
    laser: 'laser',
    explosion: 'explosion',
    powerup: 'powerup'
} as const;

export type AudioAssetKey = keyof typeof AudioAssets;