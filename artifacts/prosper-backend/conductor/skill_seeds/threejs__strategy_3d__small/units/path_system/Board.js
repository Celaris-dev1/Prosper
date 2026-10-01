// The board: instanced ground/path/scenery, the walkable polyline for enemies, cell queries and the hover cursor.
import * as THREE from 'three';
import { CELL, layout } from './Maps.js';

export const GROUND_Y = 0.4;                                       // top of the grass tiles (0.2 tall x CELL scale)
export const HOVER_Y = 1.5;                                        // height enemies fly at

export class PathWalker {
  constructor(points) {                                            // points: [{x, z}] in world units
    this.points = points; this.cum = [0];
    for (let i = 1; i < points.length; i++) this.cum.push(this.cum[i - 1] + Math.hypot(points[i].x - points[i - 1].x, points[i].z - points[i - 1].z));
    this.length = this.cum[this.cum.length - 1];
  }
  at(dist, out = new THREE.Vector3()) {
    const d = Math.max(0, Math.min(this.length, dist));
    let i = 1; while (i < this.cum.length - 1 && this.cum[i] < d) i++;
    const a = this.points[i - 1], b = this.points[i], t = (d - this.cum[i - 1]) / Math.max(1e-6, this.cum[i] - this.cum[i - 1]);
    return out.set(a.x + (b.x - a.x) * t, HOVER_Y, a.z + (b.z - a.z) * t);
  }
}

export class Board {
  constructor(game, map) {
    this.game = game; this.map = map; this.L = layout(map);
    this.group = new THREE.Group(); this.group.name = 'board'; game.scene.add(this.group);
    this.occupied = new Map();                                     // 'gx,gy' -> tower
    const A = game.assets, grass = [], dirt = [];
    for (let y = 0; y < map.h; y++) for (let x = 0; x < map.w; x++) {
      const k = x + ',' + y, p = { x: (x + 0.5) * CELL, y: 0, z: (y + 0.5) * CELL };
      (this.L.onPath.has(k) ? dirt : grass).push(p);
    }
    this.group.add(A.batch('tile', grass, { scale: CELL, shadows: false }), A.batch('tile-dirt', dirt, { scale: CELL, shadows: false }));
    const byKind = {};
    for (const s of this.L.scenery) (byKind[s.kind] ||= []).push({ x: (s.gx + 0.5) * CELL + (s.small ? (((s.gx * 7 + s.gy * 3) % 5) - 2) * 0.15 : 0), y: GROUND_Y, z: (s.gy + 0.5) * CELL, ry: ((s.gx * 31 + s.gy * 17) % 4) * Math.PI / 2 });
    for (const [kind, list] of Object.entries(byKind)) this.group.add(A.batch(kind, list, { scale: CELL }));
    // spawn and base
    const first = this.L.path[0], last = this.L.path[this.L.path.length - 1];
    this.spawn = this.centre(first[0], first[1]); this.base = this.centre(last[0], last[1]);
    const sp = A.model('spawn-round', { scale: CELL }); sp.position.set(this.spawn.x, 0.2 + 0.1, this.spawn.z); this.group.add(sp);
    const bs = A.model('tile-crystal', { scale: CELL }); bs.position.set(this.base.x, 0.2, this.base.z); this.group.add(bs); this.baseObj = bs; bs.userData.body = true; bs.name = 'base-crystal';   // the thing the player defends counts as a body for the play gate
    this.walker = new PathWalker(this.L.path.map(([x, y]) => ({ x: (x + 0.5) * CELL, z: (y + 0.5) * CELL })));
    // hover cursor and range ring
    this.cursor = A.model('selection-b', { scale: CELL * 0.98 }); this.cursor.visible = false; this.group.add(this.cursor);
    this.cursorMat = []; this.cursor.traverse((o) => { if (o.isMesh) { o.material = o.material.clone(); o.material.transparent = true; o.material.opacity = 0.75; this.cursorMat.push(o.material); } });
    this.ring = new THREE.Mesh(new THREE.RingGeometry(0.97, 1, 64), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.55, side: THREE.DoubleSide, depthWrite: false }));
    this.ring.rotation.x = -Math.PI / 2; this.ring.visible = false; this.group.add(this.ring);
    this.size = { x: map.w * CELL, z: map.h * CELL };
  }
  centre(gx, gy, out = new THREE.Vector3()) { return out.set((gx + 0.5) * CELL, GROUND_Y, (gy + 0.5) * CELL); }
  cellAt(x, z) { return [Math.floor(x / CELL), Math.floor(z / CELL)]; }
  inside(gx, gy) { return gx >= 0 && gy >= 0 && gx < this.map.w && gy < this.map.h; }
  buildable(gx, gy) { const k = gx + ',' + gy; return this.inside(gx, gy) && !this.L.onPath.has(k) && !this.L.blocked.has(k) && !this.occupied.has(k); }
  at(gx, gy) { return this.occupied.get(gx + ',' + gy) || null; }
  showCursor(gx, gy, ok) {
    if (!this.inside(gx, gy)) { this.cursor.visible = false; return; }
    this.cursor.visible = true; this.centre(gx, gy, this.cursor.position);
    for (const m of this.cursorMat) m.color.set(ok ? 0x66ff88 : 0xff5566);
  }
  showRange(pos, r) { this.ring.visible = r > 0; if (r > 0) { this.ring.position.set(pos.x, GROUND_Y + 0.08, pos.z); this.ring.scale.set(r, r, r); } }
  dispose() { this.game.scene.remove(this.group); }
}
