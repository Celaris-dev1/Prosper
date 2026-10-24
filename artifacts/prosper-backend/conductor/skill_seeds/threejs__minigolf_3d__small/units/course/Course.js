// Draws one hole from the kit: fairway tiles turned to their walls, the windmill and castle pieces, the cup flag,
// and a scenery ring around the course. dispose() clears it before the next hole.
import * as THREE from 'three';
import { T } from './Holes.js';
import { PHYS } from '../physics/Ball.js';

export const FLOOR = 0.063 * T;         // the top of a kit floor tile

export class Course {
  constructor(game, hole) {
    this.game = game; this.hole = hole; this.group = new THREE.Group(); this.group.name = 'course'; this.blades = [];
    const A = game.assets;
    for (const c of hole.cells) {
      const tile = A.model(c.tile, { scale: T, shadows: true });
      tile.position.set(c.cx, 0, c.cz); tile.rotation.y = c.rot * Math.PI / 2; this.group.add(tile);
      if (c.piece) {
        const p = A.model(c.piece, { scale: T, shadows: true }); p.position.set(c.cx, 0, c.cz); p.rotation.y = c.rot * Math.PI / 2; this.group.add(p);
        const b = p.getObjectByName('blades'); if (b) this.blades.push({ node: b, phase: c.x * 0.13 });
      }
      // a support skirt under the course so it reads as a raised green, not a decal
      const skirt = new THREE.Mesh(new THREE.BoxGeometry(T, 0.5, T), this.skirtMat || (this.skirtMat = new THREE.MeshStandardMaterial({ color: 0x8a5a3c, roughness: 0.9 })));
      skirt.position.set(c.cx, -0.24, c.cz); skirt.receiveShadow = true; this.group.add(skirt);
    }
    this.flag = A.model('flag-red', { scale: T, shadows: true }); this.flag.position.set(hole.cup.x, FLOOR, hole.cup.z); this.group.add(this.flag);
    game.scene.add(this.group);
  }
  update(dt, t, ball) {
    for (const b of this.blades) { const turn = t / PHYS.bladePeriod + b.phase; b.node.rotation.z = -Math.PI * 2 * (turn - 0.0375); }
    // the pin lifts out of the cup as the ball gets close, like a caddie pulling it
    const d = Math.hypot(ball.x - this.hole.cup.x, ball.z - this.hole.cup.z), lift = Math.max(0, Math.min(1, (T * 2.2 - d) / T));
    this.flag.position.y = FLOOR + lift * 1.8; this.flag.rotation.y += dt * lift * 2;
  }
  dispose() { this.game.scene.remove(this.group); }
}

/** Static scenery around the play area: a lawn, trees and rocks in a ring, a big windmill on the skyline. */
export function scenery(game, seed = 7) {
  const g = new THREE.Group(); g.name = 'scenery';
  const lawn = new THREE.Mesh(new THREE.CircleGeometry(160, 48), new THREE.MeshStandardMaterial({ color: 0x5f9a4a, roughness: 1 }));
  lawn.rotation.x = -Math.PI / 2; lawn.position.y = -0.5; lawn.receiveShadow = true; g.add(lawn);
  let s = seed; const r = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  const kinds = [['tree', 7, 10], ['tree-tall', 9, 13], ['rock-a', 1, 2], ['rock-b', 1.2, 2.4]];
  for (let i = 0; i < 70; i++) {
    const a = r() * Math.PI * 2, d = 26 + r() * 60, [m, h0, h1] = kinds[Math.floor(r() * kinds.length)];
    const o = game.assets.model(m, { height: h0 + r() * (h1 - h0) }); o.position.set(Math.cos(a) * d, -0.5, Math.sin(a) * d); o.rotation.y = r() * 6.28; g.add(o);
  }
  const mill = game.assets.model('structure-windmill', { height: 22 }); mill.position.set(-38, -0.5, -46); mill.rotation.y = 0.6; g.add(mill);
  game.scene.add(g);
  return g;
}
