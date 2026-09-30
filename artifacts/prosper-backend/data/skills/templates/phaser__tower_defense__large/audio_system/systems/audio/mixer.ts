/**
 * Bastion Pass — Audio System
 * mixer.ts: channel volumes (master / sfx / music) with clamping and a
 * master mute toggle that silences everything at once.
 */

export const MIN_VOLUME = 0;
export const MAX_VOLUME = 1;

export type ChannelName = 'master' | 'sfx' | 'music';

/** Initial/override levels for the mixer channels. */
export interface MixerLevels {
  master: number;
  sfx: number;
  music: number;
}

export function clampVolume(value: number): number {
  if (typeof value !== 'number' || !Number.isFinite(value)) return MIN_VOLUME;
  return Math.min(MAX_VOLUME, Math.max(MIN_VOLUME, value));
}

export interface MixerSnapshot extends MixerLevels {
  muted: boolean;
}

export class Mixer {
  private volumes: Record<ChannelName, number> = { master: 1, sfx: 0.8, music: 0.5 };
  private muted = false;

  constructor(initial?: Partial<MixerLevels>) {
    if (initial) {
      if (typeof initial.master === 'number') this.volumes.master = clampVolume(initial.master);
      if (typeof initial.sfx === 'number') this.volumes.sfx = clampVolume(initial.sfx);
      if (typeof initial.music === 'number') this.volumes.music = clampVolume(initial.music);
    }
  }

  setVolume(channel: ChannelName, value: number): void {
    this.volumes[channel] = clampVolume(value);
  }

  getVolume(channel: ChannelName): number {
    return this.volumes[channel];
  }

  /** Effective volume for a channel: 0 when muted. */
  effective(channel: Exclude<ChannelName, 'master'>): number {
    if (this.muted) return 0;
    return clampVolume(this.volumes.master * this.volumes[channel]);
  }

  toggleMute(): boolean {
    this.muted = !this.muted;
    return this.muted;
  }

  setMuted(muted: boolean): void {
    this.muted = !!muted;
  }

  isMuted(): boolean {
    return this.muted;
  }

  snapshot(): MixerSnapshot {
    return {
      master: this.volumes.master,
      sfx: this.volumes.sfx,
      music: this.volumes.music,
      muted: this.muted,
    };
  }

  /** Restore from a snapshot (e.g. persisted settings). Values are clamped. */
  restore(snapshot: Partial<MixerSnapshot>): void {
    if (typeof snapshot.master === 'number') this.setVolume('master', snapshot.master);
    if (typeof snapshot.sfx === 'number') this.setVolume('sfx', snapshot.sfx);
    if (typeof snapshot.music === 'number') this.setVolume('music', snapshot.music);
    if (typeof snapshot.muted === 'boolean') this.setMuted(snapshot.muted);
  }
}