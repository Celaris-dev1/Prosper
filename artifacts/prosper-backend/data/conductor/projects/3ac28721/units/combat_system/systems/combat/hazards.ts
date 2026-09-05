import { HazardType, HAZARD_TYPES, DAMAGE_VALUES } from './constants';

export interface HazardDefinition {
  type: HazardType;
  x: number;
  y: number;
  width: number;
  height: number;
  damage?: number;
}

const WHITELIST: ReadonlySet<HazardType> = new Set(HAZARD_TYPES);

export function validateHazardDefinition(def: HazardDefinition): boolean {
  if (!def || typeof def !== 'object') return false;
  if (!WHITELIST.has(def.type)) return false;
  if (typeof def.x !== 'number' || typeof def.y !== 'number') return false;
  if (typeof def.width !== 'number' || typeof def.height !== 'number') return false;
  if (def.damage !== undefined && (typeof def.damage !== 'number' || def.damage < 0)) return false;
  return true;
}

export function createHazard(def: HazardDefinition): HazardDefinition {
  if (!validateHazardDefinition(def)) {
    throw new Error(`Invalid hazard definition: ${JSON.stringify(def)}`);
  }
  return {
    ...def,
    damage: def.damage ?? DAMAGE_VALUES[def.type],
  };
}