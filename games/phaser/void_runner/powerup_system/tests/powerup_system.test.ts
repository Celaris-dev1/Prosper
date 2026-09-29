import { describe, expect, it } from 'vitest';
import {
  DROP_GATE_RATE,
  DROP_RATES,
  DURATIONS,
  POWERUP_TYPES,
  isPowerupType,
} from '../systems/powerup_system/constants';
import { rollDrop, type Rng } from '../systems/powerup_system/drops';
import { PlayerEffects } from '../systems/powerup_system/effects';
import { PowerupSystem } from '../systems/powerup_system/index';

function seededRng(values: number[]): Rng {
  let i = 0;
  return () => {
    const v = values[Math.min(i, values.length - 1)];
    i++;
    return v;
  };
}

describe('constants', () => {
  it('defines rates within [0,1] and positive durations for timed effects', () => {
    for (const type of POWERUP_TYPES) {
      expect(DROP_RATES[type]).toBeGreaterThanOrEqual(0);
      expect(DROP_RATES[type]).toBeLessThanOrEqual(1);
    }
    expect(DROP_GATE_RATE).toBeGreaterThan(0);
    expect(DROP_GATE_RATE).toBeLessThanOrEqual(1);
    expect(DURATIONS.shield).toBeGreaterThan(0);
    expect(DURATIONS.double_shot).toBeGreaterThan(0);
    expect(DURATIONS.star).toBe(0);
  });

  it('validates powerup types', () => {
    expect(isPowerupType('shield')).toBe(true);
    expect(isPowerupType('bogus')).toBe(false);
    expect(isPowerupType(42)).toBe(false);
  });
});

describe('rollDrop', () => {
  it('returns null when the gate roll fails', () => {
    expect(rollDrop(seededRng([0.99]))).toBeNull();
  });

  it('returns a valid type when the gate passes', () => {
    const type = rollDrop(seededRng([0.1, 0.0]));
    expect(type).not.toBeNull();
    expect(POWERUP_TYPES).toContain(type!);
  });

  it('returns null for a non-function rng', () => {
    expect(rollDrop(undefined as unknown as Rng)).toBeNull();
  });

  it('falls through to null when the type roll exceeds all rates', () => {
    expect(rollDrop(seededRng([0.0, 0.999999]))).toBeNull();
  });
});

describe('PlayerEffects', () => {
  it('activates shield and double_shot with durations', () => {
    const fx = new PlayerEffects();
    expect(fx.apply('shield', 1000)).toBe(true);
    expect(fx.apply('double_shot', 1000)).toBe(true);
    expect(fx.hasShield()).toBe(true);
    expect(fx.hasDoubleShot()).toBe(true);
    expect(fx.remaining('shield', 1000)).toBe(DURATIONS.shield);
  });

  it('prevents duplicate stacking: re-apply refreshes, does not stack', () => {
    const fx = new PlayerEffects();
    fx.apply('shield', 1000);
    const changed = fx.apply('shield', 2000);
    expect(changed).toBe(false); // already active — no new stack
    expect(fx.remaining('shield', 2000)).toBe(DURATIONS.shield); // refreshed, not doubled
  });

  it('expires timers and reports expired effects once', () => {
    const fx = new PlayerEffects();
    fx.apply('shield', 0);
    fx.apply('double_shot', 0);
    expect(fx.update(DURATIONS.shield)).toEqual(['shield']);
    expect(fx.hasShield()).toBe(false);
    expect(fx.update(DURATIONS.double_shot)).toEqual(['double_shot']);
    expect(fx.update(DURATIONS.double_shot + 1)).toEqual([]);
  });

  it('ignores instant pickups and invalid types', () => {
    const fx = new PlayerEffects();
    expect(fx.apply('star', 0)).toBe(false);
    expect(fx.apply('nope' as any, 0)).toBe(false);
  });

  it('reset clears everything', () => {
    const fx = new PlayerEffects();
    fx.apply('shield', 0);
    fx.reset();
    expect(fx.hasShield()).toBe(false);
    expect(fx.remaining('shield', 0)).toBe(0);
  });
});

describe('PowerupSystem', () => {
  function makeFakeScene(now = 5000) {
    const emitted: any[] = [];
    const overlaps: any[] = [];
    const drops: any[] = [];
    const scene: any = {
      time: { now },
      events: { emit: (evt: string, payload?: any) => emitted.push({ evt, payload }) },
      physics: {
        add: {
          group: () => ({
            create: (x: number, y: number, key: string) => {
              const drop: any = {
                x, y, active: true, texture: key,
                data: new Map<string, any>(),
                getData(k: string) { return this.data.get(k); },
                setData(k: string, v: any) { this.data.set(k, v); return this; },
                setVelocityY() { return this; },
                setAngularVelocity() { return this; },
                setCollideWorldBounds() { return this; },
                setDepth() { return this; },
                destroy() { this.active = false; drops.splice(drops.indexOf(this), 1); },
                body: { allowGravity: false },
              };
              drops.push(drop);
              return drop;
            },
            getChildren: () => drops,
            clear: () => { drops.length = 0; },
          }),
          overlap: (a: any, b: any, cb: any) => overlaps.push(cb),
        },
      },
      scale: { width: 800, height: 600 },
      rnd: { frac: () => 0.5 },
      sound: { play: () => undefined },
      cache: { audio: { exists: () => false } },
    };
    return { scene, emitted, overlaps, drops };
  }

  it('drops a powerup from a destroyed enemy when the rng allows it', () => {
    const { scene, drops } = makeFakeScene();
    const sys = new PowerupSystem(scene, { rng: seededRng([0.0, 0.0]) });
    const type = sys.onEnemyDestroyed({ x: 100, y: 200 });
    expect(type).toBe('shield');
    expect(drops).toHaveLength(1);
    expect(drops[0].getData('powerupType')).toBe('shield');
  });

  it('does not drop when the gate roll fails or enemy is invalid', () => {
    const { scene } = makeFakeScene();
    const sys = new PowerupSystem(scene, { rng: seededRng([0.9]) });
    expect(sys.onEnemyDestroyed({ x: 1, y: 1 })).toBeNull();
    expect(sys.onEnemyDestroyed(null)).toBeNull();
    expect(sys.onEnemyDestroyed({ x: NaN, y: 1 })).toBeNull();
  });

  it('collect applies the effect, emits events, and destroys the drop', () => {
    const { scene, emitted, drops } = makeFakeScene();
    const sys = new PowerupSystem(scene, { rng: seededRng([0.0, 0.05]) });
    sys.onEnemyDestroyed({ x: 10, y: 10 });
    const drop = drops[0];
    expect(sys.collect(drop)).toBe('double_shot');
    expect(sys.hasDoubleShot()).toBe(true);
    expect(drops).toHaveLength(0);
    const picked = emitted.find((e) => e.evt === 'powerup:picked');
    expect(picked).toBeTruthy();
  });

  it('collect ignores invalid or already-collected drops (overlap dedup)', () => {
    const { scene } = makeFakeScene();
    const sys = new PowerupSystem(scene);
    expect(sys.collect(null)).toBeNull();
    const fake: any = { active: true, getData: () => 'bogus', destroy: () => undefined };
    expect(sys.collect(fake)).toBeNull();
  });

  it('update expires active effects and emits expiry events', () => {
    const { scene, emitted } = makeFakeScene(0);
    const sys = new PowerupSystem(scene, { rng: seededRng([0.0, 0.0]) });
    sys.onEnemyDestroyed({ x: 5, y: 5 });
    scene.time.now = 0;
    sys.collect(sys.drops.getChildren()[0]);
    expect(sys.hasShield()).toBe(true);
    scene.time.now = DURATIONS.shield + 1;
    sys.update();
    expect(sys.hasShield()).toBe(false);
    expect(emitted.some((e) => e.evt === 'powerup:expired' && e.payload === 'shield')).toBe(true);
  });

  it('setPlayer wires the overlap handler exactly once', () => {
    const { scene, overlaps } = makeFakeScene();
    const sys = new PowerupSystem(scene);
    sys.setPlayer({ x: 0, y: 0 });
    sys.setPlayer({ x: 1, y: 1 });
    expect(overlaps).toHaveLength(1);
  });

  it('reset clears effects and drops', () => {
    const { scene, drops } = makeFakeScene();
    const sys = new PowerupSystem(scene, { rng: seededRng([0.0, 0.0]) });
    sys.onEnemyDestroyed({ x: 1, y: 1 });
    sys.reset();
    expect(sys.hasShield()).toBe(false);
    expect(drops).toHaveLength(0);
  });
});