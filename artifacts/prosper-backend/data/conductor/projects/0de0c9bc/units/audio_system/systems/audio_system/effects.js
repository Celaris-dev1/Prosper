/**
 * Sound effect keys used throughout the game.
 */
export const EAT_SOUND_KEY = 'eat';
export const DEATH_SOUND_KEY = 'death';

/**
 * Configuration for sound effects.
 * Each entry maps a key to a file path (relative to the assets folder).
 */
export const SOUND_FILES = {
  [EAT_SOUND_KEY]: 'assets/audio/eat.wav',
  [DEATH_SOUND_KEY]: 'assets/audio/death.wav'
};

/**
 * Returns the file path for a given sound key.
 * @param {string} key - Sound key.
 * @returns {string} File path.
 */
export function getSoundFile(key) {
  return SOUND_FILES[key] || null;
}