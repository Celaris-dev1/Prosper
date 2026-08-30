import { EAT_SOUND_KEY, DEATH_SOUND_KEY } from './effects.js';

/**
 * Manages sound playback using Phaser's audio manager.
 * Handles volume control, audio unlocking, and fallback for missing files.
 */
class SoundManager {
  /**
   * @param {Phaser.Scene} scene - The Phaser scene.
   * @param {VolumeControl} volumeControl - Volume control instance.
   */
  constructor(scene, volumeControl) {
    this.scene = scene;
    this.volumeControl = volumeControl;
    this.volume = volumeControl.getVolume();
    this.audioUnlocked = false;
    this.soundCache = {};

    // Preload sound keys if they exist in the cache
    this._cacheSounds();
  }

  /**
   * Caches sound references from Phaser's cache.
   * @private
   */
  _cacheSounds() {
    const keys = [EAT_SOUND_KEY, DEATH_SOUND_KEY];
    keys.forEach(key => {
      if (this.scene.cache.audio.exists(key)) {
        this.soundCache[key] = this.scene.sound.add(key);
      } else {
        console.warn(`Audio file for key "${key}" not found.`);
      }
    });
  }

  /**
   * Unlocks the audio context (required by browsers).
   * Should be called on first user interaction.
   */
  unlockAudio() {
    if (this.audioUnlocked) return;
    if (this.scene.sound.locked) {
      this.scene.sound.unlock();
    }
    this.audioUnlocked = true;
  }

  /**
   * Plays the eat sound effect.
   * Handles rapid repeated calls by allowing multiple instances.
   */
  playEat() {
    this._play(EAT_SOUND_KEY);
  }

  /**
   * Plays the death sound effect.
   */
  playDeath() {
    this._play(DEATH_SOUND_KEY);
  }

  /**
   * Internal play method with fallback.
   * @param {string} key - Sound key.
   * @private
   */
  _play(key) {
    if (!this.audioUnlocked) {
      console.warn('Audio not unlocked yet.');
      return;
    }
    const sound = this.soundCache[key];
    if (sound) {
      sound.play({ volume: this.volume });
    } else {
      // Fallback: generate a simple tone using Web Audio API
      this._fallbackTone(key);
    }
  }

  /**
   * Generates a simple tone as fallback if sound file is missing.
   * @param {string} key - Sound key to determine tone.
   * @private
   */
  _fallbackTone(key) {
    const AudioContext = window.AudioContext || window.webkitAudioContext;
    if (!AudioContext) return;
    const ctx = new AudioContext();
    const oscillator = ctx.createOscillator();
    const gainNode = ctx.createGain();
    oscillator.connect(gainNode);
    gainNode.connect(ctx.destination);
    oscillator.type = 'sine';
    if (key === EAT_SOUND_KEY) {
      oscillator.frequency.value = 880; // A5
      gainNode.gain.setValueAtTime(0.3, ctx.currentTime);
      gainNode.gain.exponentialRampToValueAtTime(0.01, ctx.currentTime + 0.1);
      oscillator.start();
      oscillator.stop(ctx.currentTime + 0.1);
    } else if (key === DEATH_SOUND_KEY) {
      oscillator.frequency.setValueAtTime(400, ctx.currentTime);
      oscillator.frequency.exponentialRampToValueAtTime(100, ctx.currentTime + 0.5);
      gainNode.gain.setValueAtTime(0.3, ctx.currentTime);
      gainNode.gain.exponentialRampToValueAtTime(0.01, ctx.currentTime + 0.5);
      oscillator.start();
      oscillator.stop(ctx.currentTime + 0.5);
    }
  }

  /**
   * Sets the global volume.
   * @param {number} volume - Volume level (0.0 to 1.0).
   */
  setVolume(volume) {
    this.volume = Math.max(0, Math.min(1, volume));
    this.volumeControl.setVolume(this.volume);
  }

  /**
   * Gets the current volume.
   * @returns {number} Current volume.
   */
  getVolume() {
    return this.volume;
  }
}

export default SoundManager;