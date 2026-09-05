import {
  validateHazardDefinition,
  checkCollision,
  applyDamage,
  DAMAGE_VALUES,
  HAZARD_WHITELIST
} from '../systems/combat/combat';

describe('Combat System', () => {
  test('validateHazardDefinition accepts valid hazard', () => {
    const def = { type: 'spike', x: 10, y: 20, width: 30, height: 40 };
    expect(validateHazardDefinition(def)).toBe(true);
  });

  test('validateHazardDefinition rejects unknown type', () => {
    const def = { type: 'bomb', x: 10, y: 20, width: 30, height: 40 };
    expect(validateHazardDefinition(def)).toBe(false);
  });

  test('validateHazardDefinition rejects non-positive dimensions', () => {
    const def = { type: 'spike', x: 10, y: 20, width: 0, height: 40 };
    expect(validateHazardDefinition(def)).toBe(false);
  });

  test('checkCollision detects overlapping rectangles', () => {
    const a = { x: 0, y: 0, width: 10, height: 10 };
    const b = { x: 5, y: 5, width: 10, height: 10 };
    expect(checkCollision(a, b)).toBe(true);
  });

  test('checkCollision returns false for non-overlapping rectangles', () => {
    const a = { x: 0, y: 0, width: 10, height: 10 };
    const b = { x: 20, y: 20, width: 10, height: 10 };
    expect(checkCollision(a, b)).toBe(false);
  });

  test('applyDamage returns damage when not invulnerable', () => {
    const player = {} as any;
    expect(applyDamage(player, 2, false)).toBe(2);
  });

  test('applyDamage returns 0 and logs when invulnerable', () => {
    const player = {} as any;
    const spy = jest.spyOn(console, 'warn').mockImplementation(() => {});
    expect(applyDamage(player, 2, true)).toBe(0);
    expect(spy).toHaveBeenCalled();
    spy.mockRestore();
  });

  test('DAMAGE_VALUES and HAZARD_WHITELIST are consistent', () => {
    for (const type of HAZARD_WHITELIST) {
      expect(DAMAGE_VALUES[type]).toBeDefined();
    }
  });
});