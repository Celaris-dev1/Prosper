/**
 * BossPatterns: multi-phase pattern tables for the crypt boss.
 * Each phase has its own weighted pattern; phase transitions are driven by
 * HP thresholds. Recursion is avoided: transitions are computed iteratively.
 */

import {
  IntentPatternEntry,
  PickedIntent,
  BASIC_ATTACK_FALLBACK,
} from './IntentPicker';

export interface BossPhase {
  name: string;
  /** HP fraction (0..1) at which this phase begins. */
  hpThreshold: number;
  pattern: IntentPatternEntry[];
}

export interface BossDefinition {
  id: string;
  name: string;
  maxHp: number;
  phases: BossPhase[];
}

export const BOSS_DEFINITION: BossDefinition = {
  id: 'crypt_lord',
  name: 'The Crypt Lord',
  maxHp: 120,
  phases: [
    {
      name: 'Awakening',
      hpThreshold: 1.0,
      pattern: [
        { kind: 'attack', value: 10, weight: 3, label: 'Grave Slash' },
        { kind: 'block', value: 6, weight: 2, label: 'Bone Wall' },
        { kind: 'debuff', value: 2, weight: 1, label: 'Dread Gaze' },
      ],
    },
    {
      name: 'Fury',
      hpThreshold: 0.6,
      pattern: [
        { kind: 'attack', value: 16, weight: 4, label: 'Cursed Cleave' },
        { kind: 'buff', value: 3, weight: 2, label: 'Blood Rite' },
        { kind: 'attack', value: 8, weight: 2, label: 'Double Strike' },
      ],
    },
    {
      name: 'Last Stand',
      hpThreshold: 0.25,
      pattern: [
        { kind: 'attack', value: 22, weight: 3, label: "Reaper's Toll" },
        { kind: 'heal', value: 12, weight: 2, label: 'Devour Essence' },
        { kind: 'special', value: 5, weight: 1, label: 'Crypt Collapse' },
      ],
    },
  ],
};

export class BossPatterns {
  private warnings: string[] = [];

  getWarnings(): readonly string[] {
    return [...this.warnings];
  }

  /** Validate a boss definition's phases. Returns sanitized phases (may be empty). */
  validateBoss(def: BossDefinition): BossPhase[] {
    this.warnings = [];
    if (!def || !Array.isArray(def.phases) || def.phases.length === 0) {
      this.warnings.push(`Boss '${def?.id ?? 'unknown'}' has no phases; falling back to basic attack.`);
      return [];
    }
    const valid: BossPhase[] = [];
    for (const phase of def.phases) {
      if (!phase || typeof phase.name !== 'string' || !Array.isArray(phase.pattern)) {
        this.warnings.push(`Boss '${def.id}': phase is malformed; skipping.`);
        continue;
      }
      const threshold =
        typeof phase.hpThreshold === 'number' && Number.isFinite(phase.hpThreshold)
          ? Math.min(1, Math.max(0, phase.hpThreshold))
          : 1;
      const pattern = phase.pattern.filter(
        (entry) =>
          entry &&
          typeof entry === 'object' &&
          typeof entry.kind === 'string' &&
          entry.kind.length > 0 &&
          typeof entry.weight === 'number' &&
          Number.isFinite(entry.weight) &&
          entry.weight > 0 &&
          typeof entry.value === 'number' &&
          Number.isFinite(entry.value) &&
          entry.value >= 0
      );
      if (pattern.length === 0) {
        this.warnings.push(`Boss '${def.id}' phase '${phase.name}' has no valid entries; skipping phase.`);
        continue;
      }
      valid.push({ name: phase.name, hpThreshold: threshold, pattern });
    }
    if (valid.length === 0) {
      this.warnings.push(`Boss '${def.id}' has no valid phases; falling back to basic attack.`);
    }
    return valid;
  }

  /**
   * Determine the active phase for a given HP fraction. Iterates phases from
   * highest threshold down; the first phase whose threshold is met wins.
   */
  activePhase(def: BossDefinition, hpFraction: number): BossPhase | null {
    const phases = this.validateBoss(def);
    if (phases.length === 0) return null;
    const frac = Number.isFinite(hpFraction) ? Math.min(1, Math.max(0, hpFraction)) : 1;
    let best: BossPhase | null = null;
    for (const phase of phases) {
      if (frac <= phase.hpThreshold) {
        if (best === null || phase.hpThreshold < best.hpThreshold) {
          best = phase;
        }
      }
    }
    return best;
  }

  /** Pick an intent for the boss at the given HP fraction. */
  pickIntent(def: BossDefinition, hpFraction: number, pick: (pattern: IntentPatternEntry[]) => PickedIntent): PickedIntent {
    const phase = this.activePhase(def, hpFraction);
    if (!phase) {
      return { ...BASIC_ATTACK_FALLBACK };
    }
    return pick(phase.pattern);
  }
}