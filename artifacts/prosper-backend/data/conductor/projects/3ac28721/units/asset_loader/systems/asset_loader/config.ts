export interface ImageAsset {
  key: string;
  url: string;
}

export interface SpritesheetAsset {
  key: string;
  url: string;
  frameWidth: number;
  frameHeight: number;
}

export interface AudioAsset {
  key: string;
  urls: string[];
}

export interface TilemapAsset {
  key: string;
  url: string;
}

export interface AssetManifest {
  images?: ImageAsset[];
  spritesheets?: SpritesheetAsset[];
  audio?: AudioAsset[];
  tilemaps?: TilemapAsset[];
}

export const DEFAULT_MANIFEST: AssetManifest = {
  images: [
    { key: 'player', url: 'assets/player.png' },
    { key: 'coin', url: 'assets/coin.png' },
    { key: 'hazard', url: 'assets/hazard.png' },
    { key: 'background', url: 'assets/background.png' }
  ],
  spritesheets: [
    { key: 'player-anim', url: 'assets/player.png', frameWidth: 32, frameHeight: 32 }
  ],
  audio: [
    { key: 'jump', urls: ['assets/audio/jump.ogg', 'assets/audio/jump.mp3'] },
    { key: 'coin', urls: ['assets/audio/coin.ogg', 'assets/audio/coin.mp3'] }
  ],
  tilemaps: [
    { key: 'level1', url: 'assets/tilemaps/level1.json' }
  ]
};

export const FALLBACK_IMAGE_URL = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==';
export const FALLBACK_AUDIO_URL = 'data:audio/wav;base64,UklGRigAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQQAAACAgICA';

export function validateManifest(manifest: AssetManifest): boolean {
  if (!manifest) return false;
  const allAssets = [
    ...(manifest.images || []),
    ...(manifest.spritesheets || []),
    ...(manifest.audio || []).flatMap(a => a.urls.map(u => ({ key: a.key, url: u }))),
    ...(manifest.tilemaps || [])
  ];
  return allAssets.every(a => a.key && a.url && typeof a.key === 'string' && typeof a.url === 'string');
}