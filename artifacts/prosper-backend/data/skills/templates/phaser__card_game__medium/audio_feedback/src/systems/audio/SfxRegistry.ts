/**
 * SfxRegistry — canonical map of SFX keys to asset manifest entries.
 * Missing audio keys are skipped silently at play time (graceful degradation).
 */
import { ASSET_MANIFEST, ManifestEntry } from '../../../../scene_boot/src/assets/AssetManifest';

export interface SfxEntry {
  /** Phaser audio cache key */
  key: string;
  /** default playback volume 0..1 */
  volume: number;
  /** minimum ms between repeats of this key (overlap throttle) */
  throttleMs: number;
}

const DEFAULTS = { volume: 0.3, throttleMs: 60 };

function fromManifest(entityId: string, overrides: Partial<SfxEntry> = {}): SfxEntry {
  const entry: ManifestEntry | undefined = ASSET_MANIFEST[entityId];
  return {
    key: entry ? entry.key : entityId,
    volume: overrides.volume ?? DEFAULTS.volume,
    throttleMs: overrides.throttleMs ?? DEFAULTS.throttleMs,
  };
}

/** Logical SFX names used across the game. */
export type SfxName =
  | 'attack'
  | 'block'
  | 'heal'
  | 'card_play'
  | 'draw'
  | 'enemy_hit'
  | 'select'
  | 'end_turn'
  | 'win'
  | 'lose';

export const SFX_REGISTRY: Record<SfxName, SfxEntry> = {
  attack:     fromManifest('sfx_attack',     { volume: 0.35, throttleMs: 80 }),
  block:      fromManifest('sfx_block',       { volume: 0.3 }),
  heal:       fromManifest('sfx_heal',        { volume: 0.3 }),
  card_play:  fromManifest('sfx_card_play',  { volume: 0.35 }),
  draw:       fromManifest('sfx_draw',       { volume: 0.25, throttleMs: 40 }),
  enemy_hit:  fromManifest('sfx_enemy_hit',  { volume: 0.35, throttleMs: 80 }),
  select:     fromManifest('sfx_select',     { volume: 0.3 }),
  end_turn:   fromManifest('sfx_end_turn',   { volume: 0.35 }),
  win:        fromManifest('sfx_win',        { volume: 0.5, throttleMs: 500 }),
  lose:       fromManifest('sfx_lose',       { volume: 0.5, throttleMs: 500 }),
};

/** Look up an entry; returns undefined for unknown names (caller skips silently). */
export function getSfxEntry(name: string): SfxEntry | undefined {
  return (SFX_REGISTRY as Record<string, SfxEntry>)[name];
}

/** All Phaser audio cache keys this unit may play. Useful for preload verification. */
export function getSfxKeys(): string[] {
  return Object.values(SFX_REGISTRY).map((entry) => entry.key);
}