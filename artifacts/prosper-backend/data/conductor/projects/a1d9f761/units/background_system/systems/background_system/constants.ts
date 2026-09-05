export interface BackgroundLayerConfig {
  key: string;
  speed: number;
  assetKey: string;
}

export const BACKGROUND_LAYER_CONFIGS: BackgroundLayerConfig[] = [
  { key: 'bg-far', speed: 0.1, assetKey: 'bg-far' },
  { key: 'bg-mid', speed: 0.3, assetKey: 'bg-mid' },
  { key: 'bg-near', speed: 0.6, assetKey: 'bg-near' },
];

export const BACKGROUND_DEFAULT_DEPTH = -10;
export const BACKGROUND_DEFAULT_ALPHA = 1;
export const BACKGROUND_INTERPOLATION_FACTOR = 0.1;
export const BACKGROUND_VELOCITY_OFFSET_FACTOR = 0.01;
export const BACKGROUND_ASSET_BASE_PATH = 'assets/backgrounds/';