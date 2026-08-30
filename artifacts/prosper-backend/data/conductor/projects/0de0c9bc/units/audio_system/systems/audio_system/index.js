import SoundManager from './sound_manager.js';
import { loadAudio } from './load_audio.js';
import { EAT_SOUND_KEY, DEATH_SOUND_KEY } from './effects.js';
import VolumeControl from './volume_control.js';

/**
 * Main entry point for the audio system.
 * Provides a singleton SoundManager instance and helper functions.
 */
const audioSystem = {
  manager: null,
  volumeControl: new VolumeControl(),

  /**
   * Initializes the audio system with a Phaser scene.
   * @param {Phaser.Scene} scene - The active Phaser scene.
   */
  init(scene) {
    if (this.manager) {
      console.warn('Audio system already initialized.');
      return this.manager;
    }
    loadAudio(scene);
    this.manager = new SoundManager(scene, this.volumeControl);
    this.manager.unlockAudio();
    return this.manager;
  },

  /**
   * Plays the eat sound effect.
   */
  playEat() {
    if (this.manager) {
      this.manager.playEat();
    }
  },

  /**
   * Plays the death sound effect.
   */
  playDeath() {
    if (this.manager) {
      this.manager.playDeath();
    }
  },

  /**
   * Sets the global volume (0.0 to 1.0).
   * @param {number} volume - Volume level.
   */
  setVolume(volume) {
    if (this.manager) {
      this.manager.setVolume(volume);
    }
    this.volumeControl.setVolume(volume);
  },

  /**
   * Gets the current global volume.
   * @returns {number} Current volume.
   */
  getVolume() {
    return this.volumeControl.getVolume();
  },

  /**
   * Unlocks audio context (call on first user interaction).
   */
  unlock() {
    if (this.manager) {
      this.manager.unlockAudio();
    }
  }
};

export default audioSystem;
export { SoundManager, loadAudio, EAT_SOUND_KEY, DEATH_SOUND_KEY, VolumeControl };