/**
 * Music definitions and helpers.
 * Handles background music tracks with loop and volume control.
 */

export type MusicKey = 'bgm_main' | 'bgm_menu' | 'bgm_win';

export interface MusicDefinition {
  key: string;
  path: string;
  volume: number;
  loop: boolean;
  rate: number;
}

export const MUSIC_CONFIG: Record<MusicKey, MusicDefinition> = {
  bgm_main: { key: 'bgm_main', path: 'assets/audio/bgm_main.mp3', volume: 0.5, loop: true, rate: 1.0 },
  bgm_menu: { key: 'bgm_menu', path: 'assets/audio/bgm_menu.mp3', volume: 0.45, loop: true, rate: 1.0 },
  bgm_win: { key: 'bgm_win', path: 'assets/audio/bgm_win.mp3', volume: 0.6, loop: false, rate: 1.0 }
};

export function isValidMusicKey(key: string): key is MusicKey {
  return key in MUSIC_CONFIG;
}

export function getMusicDefinition(key: MusicKey): MusicDefinition {
  return MUSIC_CONFIG[key];
}

export function getAllMusicKeys(): MusicKey[] {
  return Object.keys(MUSIC_CONFIG) as MusicKey[];
}

/**
 * Music state for persistence and cross-scene management.
 */
export interface MusicState {
  currentKey: MusicKey | null;
  isPlaying: boolean;
  volume: number;
  isMuted: boolean;
}