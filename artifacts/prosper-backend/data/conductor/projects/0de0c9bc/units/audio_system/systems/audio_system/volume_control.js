/**
 * Manages volume settings, persisting to localStorage.
 */
class VolumeControl {
  constructor() {
    this.storageKey = 'snake_eater_volume';
    this.volume = this._loadVolume();
  }

  /**
   * Loads volume from localStorage.
   * @returns {number} Volume (0.0 to 1.0).
   * @private
   */
  _loadVolume() {
    try {
      const stored = localStorage.getItem(this.storageKey);
      if (stored !== null) {
        const parsed = parseFloat(stored);
        if (!isNaN(parsed) && parsed >= 0 && parsed <= 1) {
          return parsed;
        }
      }
    } catch (e) {
      console.warn('Could not read volume from localStorage:', e);
    }
    return 0.7; // default
  }

  /**
   * Saves volume to localStorage.
   * @param {number} volume - Volume (0.0 to 1.0).
   * @private
   */
  _saveVolume(volume) {
    try {
      localStorage.setItem(this.storageKey, volume.toString());
    } catch (e) {
      console.warn('Could not save volume to localStorage:', e);
    }
  }

  /**
   * Sets the volume.
   * @param {number} volume - Volume (0.0 to 1.0).
   */
  setVolume(volume) {
    const clamped = Math.max(0, Math.min(1, volume));
    this.volume = clamped;
    this._saveVolume(clamped);
  }

  /**
   * Gets the current volume.
   * @returns {number} Volume (0.0 to 1.0).
   */
  getVolume() {
    return this.volume;
  }
}

export default VolumeControl;