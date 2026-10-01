// The world is data first: a seeded layout of trees, rocks and decor around a camp, plus the day/night clock.
// World.js (below) turns the data into meshes; the pure functions here are what the tests exercise.
import * as THREE from 'three';
import { rng } from '../runtime/index.js';

export const SIZE = 64;                                  // the world is SIZE x SIZE units, camp at the centre
export const CELL = 2;                                   // build grid
export const CAMP = { x: SIZE / 2, z: SIZE / 2 };

export function makeLayout(seed = 1, { trees = 70, rocks = 36, decor = 160 } = {}) {
  const R = rng(seed * 7919 + 11), out = { trees: [], rocks: [], decor: [], seed };
  const free = (x, z, min) => Math.hypot(x - CAMP.x, z - CAMP.z) > min && x > 3 && z > 3 && x < SIZE - 3 && z < SIZE - 3;
  const spread = (n, min, apart, list, extra) => {
    for (let tries = 0; list.length < n && tries < n * 40; tries++) {
      const x = R() * SIZE, z = R() * SIZE;
      if (!free(x, z, min)) continue;
      if ([...out.trees, ...out.rocks].some((o) => Math.hypot(o.x - x, o.z - z) < apart)) continue;
      list.push({ x, z, ...extra(), id: out.trees.length + out.rocks.length });
    }
  };
  spread(trees, 7, 2.4, out.trees, () => ({ kind: R() > 0.5 ? 'tree' : 'tree-tall', hp: 3, ry: R() * 6.28 }));
  spread(rocks, 8, 2.6, out.rocks, () => ({ kind: ['rock-a', 'rock-b', 'rock-c'][Math.floor(R() * 3)], hp: 4, ry: R() * 6.28 }));
  for (let i = 0; i < decor; i++) { const x = R() * SIZE, z = R() * SIZE; if (Math.hypot(x - CAMP.x, z - CAMP.z) > 3) out.decor.push({ x, y: 0, z, ry: R() * 6.28 }); }
  return out;
}

// Day/night: a repeating cycle of `day` seconds of light then `night` seconds of dark, starting at dawn.
// t=0 is dawn of day 1. Returns { night: 0-based index of the current/next night, dark: 0..1 darkness, isNight, phase seconds }.
export function clockAt(t, day = 100, night = 60) {
  const cycle = day + night, n = Math.floor(t / cycle), p = t - n * cycle, isNight = p >= day;
  const dusk = 10, dawn = 8;                                       // soft edges so the light eases in and out
  let dark = 0;
  if (p >= day - dusk && p < day) dark = (p - (day - dusk)) / dusk * 0.6;
  else if (isNight) dark = p >= cycle - dawn ? 1 - 0.4 * (p - (cycle - dawn)) / dawn : 0.6 + 0.4 * Math.min(1, (p - day) / 6);
  return { night: n, isNight, dark: Math.min(1, dark), phase: p, cycle };
}

export class World {
  constructor(game, layout) {
    this.game = game; this.layout = layout;
    this.group = new THREE.Group(); this.group.name = 'world'; game.scene.add(this.group);
    const ground = new THREE.Mesh(new THREE.PlaneGeometry(SIZE * 3, SIZE * 3), new THREE.MeshStandardMaterial({ color: 0x5f8f4a, roughness: 1 }));
    ground.rotation.x = -Math.PI / 2; ground.position.set(SIZE / 2, 0, SIZE / 2); ground.receiveShadow = true; this.group.add(ground);
    const A = game.assets; this.nodes = [];
    this.group.add(A.batch('grass-large', layout.decor, { scale: 4, shadows: false }));
    for (const n of [...layout.trees, ...layout.rocks]) {
      const big = n.kind.startsWith('tree'), m = A.model(n.kind, { scale: big ? 4 : 3.2 }); m.position.set(n.x, 0, n.z); m.rotation.y = n.ry; this.group.add(m);
      this.nodes.push({ ...n, obj: m, hp: n.hp, max: n.hp, alive: true, shake: 0, wood: big, yield: big ? 2 : 2 });
    }
    // border of rocks so the edge reads as a place rather than the end of the world
    const edge = []; for (let i = 0; i < SIZE; i += 3) for (const [x, z] of [[i, 0], [i, SIZE], [0, i], [SIZE, i]]) edge.push({ x, y: 0, z, ry: i });
    this.group.add(A.batch('rock-b', edge, { scale: 5 }));
    this.tent = A.model('tent', { scale: 7 }); this.tent.position.set(CAMP.x, 0, CAMP.z - 2); this.group.add(this.tent);
  }
  nearest(x, z, range) { let best = null, bd = range; for (const n of this.nodes) { if (!n.alive) continue; const d = Math.hypot(n.x - x, n.z - z); if (d < bd) { bd = d; best = n; } } return best; }
  blocked(x, z, r = 0.45) { for (const n of this.nodes) if (n.alive && Math.hypot(n.x - x, n.z - z) < r + (n.wood ? 0.45 : 0.7)) return n; return null; }
  hit(node) { node.hp--; node.shake = 0.25; if (node.hp <= 0) { node.alive = false; node.obj.visible = false; return true; } return false; }
  update(dt) { for (const n of this.nodes) if (n.shake > 0) { n.shake -= dt; n.obj.rotation.z = Math.sin(n.shake * 50) * 0.08 * (n.shake / 0.25 + 0.2); if (n.shake <= 0) n.obj.rotation.z = 0; } }
  dispose() { this.game.scene.remove(this.group); }
}
