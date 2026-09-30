import { REQUIRED_TEXTURE_KEYS, REQUIRED_AUDIO_KEYS, isCatalogKey } from './catalog';

export interface ValidationIssue {
  key: string;
  reason: string;
  fatal: boolean;
}

export interface ValidationReport {
  ok: boolean;
  issues: ValidationIssue[];
  missingTextures: string[];
  missingAudio: string[];
}

export interface TextureChecker {
  exists(key: string): boolean;
}

/**
 * TextureValidator — verifies every manifest/catalog entry resolves to a
 * loaded texture or decoded audio buffer. Missing entries are FATAL and are
 * reported so the core error handler can surface them (never a silent crash).
 */
export class TextureValidator {
  private textures: TextureChecker;
  private audio: TextureChecker;

  constructor(textures: TextureChecker, audio: TextureChecker) {
    this.textures = textures;
    this.audio = audio;
  }

  /** Validate all required textures and audio keys. */
  validate(): ValidationReport {
    const issues: ValidationIssue[] = [];
    const missingTextures: string[] = [];
    const missingAudio: string[] = [];

    for (const key of REQUIRED_TEXTURE_KEYS) {
      if (!this.textures.exists(key)) {
        missingTextures.push(key);
        issues.push({ key, reason: `required texture '${key}' not loaded`, fatal: true });
      }
    }
    for (const key of REQUIRED_AUDIO_KEYS) {
      if (!this.audio.exists(key)) {
        missingAudio.push(key);
        issues.push({ key, reason: `required audio '${key}' not decoded`, fatal: false });
      }
    }

    return {
      ok: missingTextures.length === 0,
      issues,
      missingTextures,
      missingAudio,
    };
  }

  /**
   * Validate a single requested key. Returns the key if usable, otherwise a
   * catalog fallback if one is loaded; throws when neither exists so the core
   * error handler catches it.
   */
  requireTexture(key: string, fallback?: string): string {
    if (!isCatalogKey(key)) {
      throw new Error(`[texture_validator] unknown texture key '${key}' (not in catalog)`);
    }
    if (this.textures.exists(key)) return key;
    if (fallback && isCatalogKey(fallback) && this.textures.exists(fallback)) {
      return fallback;
    }
    throw new Error(`[texture_validator] texture '${key}' missing and no fallback loaded`);
  }

  /** Non-throwing existence check for optional art. */
  hasTexture(key: string): boolean {
    return this.textures.exists(key);
  }
}