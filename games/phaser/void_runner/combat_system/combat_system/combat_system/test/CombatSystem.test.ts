import { CombatSystem, CombatSystemOptions } from '../CombatSystem';
import { ServerValidator } from '../ServerValidator';

/**
 * Lightweight test harness runnable in a browser console or any runner.
 * Uses a minimal fake of the Phaser surface CombatSystem touches.
 */
function fakeScene(): any {
  const groups: any[] = [];
  const overlaps: any[] = [];
  const scene: any = {
    time: { now: 0 },
    physics: {
      world: { bounds: { width: 800, height: 600 } },
      add: {
        group: (cfg: any) => {
          const children: any[] = [];
          return {
            children: { iterate: (fn: any) => children.forEach(fn) },
            add: (o: any) => children.push(o),
            clear: (_a: any, _d: any) => { children.length = 0; },
            _children: children,
          };
        },
        image: (x: number, y: number, key: string) => ({
          x, y, active: true, visible: true, width: 9, height: 54,
          texture: { key },
          data: new Map<string, any>(),
          setData(k: string, v: any) { this.data.set(k, v); return this; },
          getData(k: string) { return this.data.get(k); },
          setVelocity() { return this; },
          setCollideWorldBounds() { return this; },
          setActive() { return this; },
          setVisible() { return this; },
          setDepth() { return this; },
          body: { allowGravity: false, setSize: () => undefined, velocity: { x: 0, y: -560 } },
          destroy() { this.active = false; },
        }),
        overlap: (...args: any[]) => overlaps.push(args),
      },
    },
    add: {
      image: () => ({
        setDepth() { return this; },
        destroy() { undefined; },
      }),
    },
    tweens: { add: (cfg: any) => { if (cfg.onComplete) cfg.onComplete(); } },
    events: { emit: () => undefined },
  };
  void groups;
  return scene;
}

function assert(cond: boolean, msg: string): void {
  if (!cond) throw new Error('FAIL: ' + msg);
}

export function runCombatSystemTests(): void {
  // Damage: shield absorbs first, then health.
  const scene = fakeScene();
  const opts: CombatSystemOptions = { maxHealth: 3, maxShield: 100 };
  const cs = new CombatSystem(scene, opts);
  assert(cs.health === 3 && cs.shield === 100, 'initial health/shield');
  const dead1 = cs.takeDamage(30);
  assert(!dead1 && cs.shield === 70 && cs.health === 3, 'shield absorbs damage');
  const dead2 = cs.takeDamage(120);
  assert(!dead2 && cs.shield === 0 && cs.health === 2, 'overflow spills into health');
  const dead3 = cs.takeDamage(5);
  assert(!dead3 && cs.health === 1, 'health reduced');
  const dead4 = cs.takeDamage(10);
  assert(dead4 && cs.health === 0, 'player dies at zero health');

  // Restore clamps at max.
  cs.restoreHealth(99);
  assert(cs.health === 3, 'health clamped to max');
  cs.restoreShield(999);
  assert(cs.shield === 100, 'shield clamped to max');

  // Reset restores full state.
  cs.reset();
  assert(cs.health === 3 && cs.shield === 100 && cs.score === 0, 'reset restores state');

  // Firing cooldown: second immediate shot is rejected.
  const cs2 = new CombatSystem(fakeScene(), { playerFireInterval: 180 });
  const player = { x: 400, y: 500, displayHeight: 75 };
  const shot1 = cs2.firePlayer(player);
  assert(shot1 !== null, 'first shot fires');
  const shot2 = cs2.firePlayer(player);
  assert(shot2 === null, 'cooldown blocks rapid fire');
  scene.time.now = 200;
  const shot3 = cs2.firePlayer(player);
  assert(shot3 !== null, 'shot fires after cooldown');

  // Out-of-bounds cleanup removes far projectiles.
  const cs3 = new CombatSystem(fakeScene(), {});
  const far = cs3.playerProjectiles.add({ active: true, y: -200, x: 10, destroy() { this.active = false; } } as any);
  void far;
  cs3.update(0, 16);
  assert(!(far as any).active, 'out-of-bounds projectile destroyed');

  // ServerValidator sanitizes payloads (malformed keys dropped, coords clamped).
  const sv = new ServerValidator('http://localhost:8000');
  const clean = (sv as any).sanitize({ role: 'player', x: 1e12, y: -10, 'bad key!': 'x' });
  assert(clean.x === 100000, 'coordinate clamped');
  assert(!('bad key!' in clean), 'malformed key dropped');
  assert(clean.role === 'player', 'valid string kept');

  console.log('All CombatSystem tests passed.');
}

// Auto-run when executed directly in a browser/module context.
if (typeof window !== 'undefined') {
  (window as any).runCombatSystemTests = runCombatSystemTests;
}