/**
 * Bastion Pass — Audio System
 * mute_toggle.ts: master mute toggle coordinating the mixer with the live
 * sfx/music controllers so a mute instantly silences playing sounds and
 * future ones, and unmuting restores prior volumes.
 */

import { Mixer } from './mixer';
import type { SfxController } from './sfx';
import type { MusicController } from './music';

export class MuteToggle {
  private mixer: Mixer;
  private sfx: SfxController;
  private music: MusicController;

  constructor(mixer: Mixer, sfx: SfxController, music: MusicController) {
    if (!mixer) throw new Error('MuteToggle requires a Mixer');
    if (!sfx) throw new Error('MuteToggle requires a SfxController');
    if (!music) throw new Error('MuteToggle requires a MusicController');
    this.mixer = mixer;
    this.sfx = sfx;
    this.music = music;
  }

  /** Flip the master mute; returns the new muted state. */
  toggle(): boolean {
    const muted = this.mixer.toggleMute();
    this.apply();
    return muted;
  }

  setMuted(muted: boolean): void {
    this.mixer.setMuted(muted);
    this.apply();
  }

  isMuted(): boolean {
    return this.mixer.isMuted();
  }

  /** Push the mute state to live controllers (stop music while muted). */
  private apply(): void {
    if (this.mixer.isMuted()) {
      this.music.stop();
    } else if (this.music.currentSceneName()) {
      this.music.playForScene(this.music.currentSceneName() as never, true);
    }
  }
}