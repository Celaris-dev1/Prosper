export type AssetType = 'image' | 'audio';

export interface ManifestEntry {
  key: string;
  path: string;
  type: AssetType;
  width?: number;
  height?: number;
}

const IMG = 'asset_manifest/assets/downloaded';

export const ASSET_MANIFEST: ManifestEntry[] = [
  { key: 'card_back', path: `${IMG}/card_back/card_back.png`, type: 'image', width: 64, height: 64 },
  { key: 'card_club_10', path: `${IMG}/card_club_10/card_clubs_10.png`, type: 'image', width: 64, height: 64 },
  { key: 'card_club_5', path: `${IMG}/card_club_5/card_clubs_05.png`, type: 'image', width: 64, height: 64 },
  { key: 'card_club_a', path: `${IMG}/card_club_a/card_clubs_A.png`, type: 'image', width: 64, height: 64 },
  { key: 'card_club_k', path: `${IMG}/card_club_k/card_clubs_K.png`, type: 'image', width: 64, height: 64 },
  { key: 'card_diamond_10', path: `${IMG}/card_diamond_10/card_diamonds_10.png`, type: 'image', width: 64, height: 64 },
  { key: 'card_diamond_5', path: `${IMG}/card_diamond_5/card_diamonds_05.png`, type: 'image', width: 64, height: 64 },
  { key: 'card_diamond_a', path: `${IMG}/card_diamond_a/card_diamonds_A.png`, type: 'image', width: 64, height: 64 },
  { key: 'card_diamond_k', path: `${IMG}/card_diamond_k/card_diamonds_K.png`, type: 'image', width: 64, height: 64 },
  { key: 'card_empty', path: `${IMG}/card_empty/card_empty.png`, type: 'image', width: 64, height: 64 },
  { key: 'card_heart_10', path: `${IMG}/card_heart_10/card_hearts_10.png`, type: 'image', width: 64, height: 64 },
  { key: 'card_heart_5', path: `${IMG}/card_heart_5/card_hearts_05.png`, type: 'image', width: 64, height: 64 },
  { key: 'card_heart_a', path: `${IMG}/card_heart_a/card_hearts_A.png`, type: 'image', width: 64, height: 64 },
  { key: 'card_heart_k', path: `${IMG}/card_heart_k/card_hearts_K.png`, type: 'image', width: 64, height: 64 },
  { key: 'card_joker', path: `${IMG}/card_joker/card_joker_black.png`, type: 'image', width: 64, height: 64 },
  { key: 'card_spade_10', path: `${IMG}/card_spade_10/card_spades_10.png`, type: 'image', width: 64, height: 64 },
  { key: 'card_spade_5', path: `${IMG}/card_spade_5/card_spades_05.png`, type: 'image', width: 64, height: 64 },
  { key: 'card_spade_a', path: `${IMG}/card_spade_a/card_spades_A.png`, type: 'image', width: 64, height: 64 },
  { key: 'card_spade_k', path: `${IMG}/card_spade_k/card_spades_K.png`, type: 'image', width: 64, height: 64 },
  { key: 'background', path: `${IMG}/background/cardBack_red1.png`, type: 'image', width: 140, height: 190 },
  { key: 'card_slot', path: `${IMG}/card_slot/cardBack_blue1.png`, type: 'image', width: 140, height: 190 },
  { key: 'enemy_die', path: `${IMG}/enemy_die/dieRed1.png`, type: 'image', width: 64, height: 64 },
  { key: 'enemy_die_boss', path: `${IMG}/enemy_die_boss/dieRed_border6.png`, type: 'image', width: 68, height: 68 },
  { key: 'intent_attack', path: `${IMG}/intent_attack/dieWhite1.png`, type: 'image', width: 64, height: 64 },
  { key: 'intent_block', path: `${IMG}/intent_block/dieWhite_border1.png`, type: 'image', width: 68, height: 68 },
  { key: 'intent_buff', path: `${IMG}/intent_buff/dieWhite_border3.png`, type: 'image', width: 68, height: 68 },
  { key: 'player_energy', path: `${IMG}/player_energy/chipBlue.png`, type: 'image', width: 64, height: 64 },
  { key: 'player_health', path: `${IMG}/player_health/chipRedWhite.png`, type: 'image', width: 64, height: 64 },
  { key: 'reward_card_1', path: `${IMG}/reward_card_1/cardBack_green1.png`, type: 'image', width: 140, height: 190 },
  { key: 'reward_card_2', path: `${IMG}/reward_card_2/cardBack_red2.png`, type: 'image', width: 140, height: 190 },
  { key: 'reward_card_3', path: `${IMG}/reward_card_3/cardBack_blue2.png`, type: 'image', width: 140, height: 190 },
  { key: 'hint_background_crypt', path: `${IMG}/hint_background_crypt/dannorder-crypt_of_dracula-cc0_0.png`, type: 'image' },
  { key: 'hint_energy_icon', path: `${IMG}/hint_energy_icon/icon_repeat_outline.png`, type: 'image' },
  { key: 'sfx_attack', path: `${IMG}/sfx_attack/dieThrow1.ogg`, type: 'audio' },
  { key: 'sfx_block', path: `${IMG}/sfx_block/chipsCollide1.ogg`, type: 'audio' },
  { key: 'sfx_card_play', path: `${IMG}/sfx_card_play/cardSlide1.ogg`, type: 'audio' },
  { key: 'sfx_draw', path: `${IMG}/sfx_draw/cardSlide2.ogg`, type: 'audio' },
  { key: 'sfx_enemy_hit', path: `${IMG}/sfx_enemy_hit/chipsCollide2.ogg`, type: 'audio' },
  { key: 'sfx_heal', path: `${IMG}/sfx_heal/cardPlace1.ogg`, type: 'audio' },
  { key: 'sfx_select', path: `${IMG}/sfx_select/dieShuffle1.ogg`, type: 'audio' },
  { key: 'sfx_end_turn', path: `${IMG}/sfx_end_turn/confirmation_001.ogg`, type: 'audio' },
  { key: 'sfx_lose', path: `${IMG}/sfx_lose/error_008.ogg`, type: 'audio' },
  { key: 'sfx_win', path: `${IMG}/sfx_win/confirmation_004.ogg`, type: 'audio' },
];

const KEY_PATTERN = /^[a-z0-9_]+$/;

export interface ManifestValidation {
  valid: boolean;
  errors: string[];
  duplicates: string[];
}

/** Detects key collisions, invalid key names, and missing paths up front. */
export function validateManifest(manifest: ManifestEntry[] = ASSET_MANIFEST): ManifestValidation {
  const errors: string[] = [];
  const duplicates: string[] = [];
  const seen = new Set<string>();
  for (const entry of manifest) {
    if (!KEY_PATTERN.test(entry.key)) {
      errors.push(`invalid key format: "${entry.key}"`);
    }
    if (seen.has(entry.key)) {
      duplicates.push(entry.key);
    }
    seen.add(entry.key);
    if (typeof entry.path !== 'string' || entry.path.length === 0) {
      errors.push(`missing path for key "${entry.key}"`);
    }
    if (entry.type !== 'image' && entry.type !== 'audio') {
      errors.push(`unknown type "${entry.type}" for key "${entry.key}"`);
    }
  }
  return { valid: errors.length === 0 && duplicates.length === 0, errors, duplicates };
}

export function getManifest(): ManifestEntry[] {
  return ASSET_MANIFEST.slice();
}

export function findEntry(key: string): ManifestEntry | undefined {
  return ASSET_MANIFEST.find((e) => e.key === key);
}