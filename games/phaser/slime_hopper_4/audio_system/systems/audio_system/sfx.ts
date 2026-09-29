/**
 * SFX definitions and cooldown-based throttling.
 * Gracefully handles missing assets and unsupported browsers.
 */

export type SfxKey =
  | 'jump'
  | 'double_jump'
  | 'land'
  | 'collect'
  | 'gem'
  | 'defeat'
  | 'stomp'
  | 'hit'
  | 'flag'
  | 'spike';

export interface SfxDefinition {
  key: string;
  path: string;
  volume: number;
  cooldownMs: number;
  rate: number;
}

export const SFX_CONFIG: Record<SfxKey, SfxDefinition> = {
  jump: { key: 'sfx_jump', path: 'assets/audio/jump.wav', volume: 0.7, cooldownMs: 100, rate: 1.0 },
  double_jump: { key: 'sfx_double_jump', path: 'assets/audio/double_jump.wav', volume: 0.7, cooldownMs: 120, rate: 1.0 },
  land: { key: 'sfx_land', path: 'assets/audio/land.wav', volume: 0.5, cooldownMs: 80, rate: 1.0 },
  collect: { key: 'sfx_collect', path: 'assets/audio/collect.wav', volume: 0.8, cooldownMs: 50, rate: 1.0 },
  gem: { key: 'sfx_gem', path: 'assets/audio/gem.wav', volume: 0.8, cooldownMs: 50, rate: 1.0 },
  defeat: { key: 'sfx_defeat', path: 'assets/audio/defeat.wav', volume: 0.75, cooldownMs: 150, rate: 1.0 },
  stomp: { key: 'sfx_stomp', path: 'assets/audio/stomp.wav', volume: 0.75, cooldownMs: 150, rate: 1.0 },
  hit: { key: 'sfx_hit', path: 'assets/audio/hit.wav', volume: 0.6, cooldownMs: 300, rate: 1.0 },
  flag: { key: 'sfx_flag', path: 'assets/audio/flag.wav', volume: 0.9, cooldownMs: 500, rate: 1.0 },
  spike: { key: 'sfx_spike', path: 'assets/audio/spike.wav', volume: 0.6, cooldownMs: 300, rate: 1.0 }
};

/**
 * Cooldown tracker for SFX spam throttling.
 * Rate limiting: prevents audio spam by enforcing per-sound cooldowns.
 */
export class SfxCooldownManager {
  private lastPlayed: Map<string, number> = new Map();

  canPlay(key: SfxKey, now: number = Date.now()): boolean {
    const def = SFX_CONFIG[key];
    if (!def) return false;
    const last = this.lastPlayed.get(def.key) ?? 0;
    return now - last >= def.cooldownMs;
  }

  markPlayed(key: SfxKey, now: number = Date.now()): void {
    const def = SFX_CONFIG[key];
    if (!def) return;
    this.lastPlayed.set(def.key, now);
  }

  reset(key?: SfxKey): void {
    if (key) {
      const def = SFX_CONFIG[key];
      if (def) this.lastPlayed.delete(def.key);
    } else {
      this.lastPlayed.clear();
    }
  }

  getRemainingCooldown(key: SfxKey, now: number = Date.now()): number {
    const def = SFX_CONFIG[key];
    if (!def) return 0;
    const last = this.lastPlayed.get(def.key) ?? 0;
    const elapsed = now - last;
    return Math.max(0, def.cooldownMs - elapsed);
  }
}

/**
 * Validate SFX key input to prevent injection via audio keys.
 */
export function isValidSfxKey(key: string): key is SfxKey {
  return key in SFX_CONFIG;
}

export function getSfxDefinition(key: SfxKey): SfxDefinition {
  return SFX_CONFIG[key];
}

export function getAllSfxKeys(): SfxKey[] {
  return Object.keys(SFX_CONFIG) as SfxKey[];
}