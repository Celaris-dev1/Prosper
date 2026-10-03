// Pure track maths (no DOM, no rendering): the closed spline, its frames, and every query racing logic needs.
// Track (Track.js) adds the meshes; tests and headless simulations use this class on its own.
import * as THREE from 'three';

export const TRACKS = {
  // control points in metres on the XZ plane; the spline closes on itself
  oval:    [[0, -90], [70, -80], [110, -20], [100, 60], [30, 100], [-50, 95], [-105, 40], [-100, -40], [-50, -85]],
  twisty:  [[0, -100], [60, -90], [95, -40], [60, 10], [95, 60], [40, 105], [-20, 80], [-45, 30], [-100, 50], [-110, -20], [-60, -70]],
  figure:  [[0, -80], [70, -60], [95, 0], [60, 55], [0, 70], [-60, 55], [-95, 0], [-70, -60]],
};

export class TrackPath {
  constructor({ name = 'oval', width = 14 } = {}) {
    this.width = width; this.half = width / 2;
    this.name = TRACKS[name] ? name : 'oval';
    this.curve = new THREE.CatmullRomCurve3(TRACKS[this.name].map(([x, z]) => new THREE.Vector3(x, 0, z)), true, 'catmullrom', 0.5);
    this.length = this.curve.getLength();
    const N = Math.max(240, Math.round(this.length / 2.2));
    this.pts = this.curve.getSpacedPoints(N).slice(0, N);      // evenly spaced; the closing point equals the first
    this.tan = this.pts.map((p, i) => this.pts[(i + 1) % N].clone().sub(this.pts[(i - 1 + N) % N]).setY(0).normalize());
    this.nrm = this.tan.map((t) => new THREE.Vector3(-t.z, 0, t.x));    // left-hand normal
    this.N = N; this.step = this.length / N;
    this.checkpoints = [0, 0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875].map((f) => Math.floor(f * N));
    this.padIndices = [0.18, 0.55, 0.83].map((f) => Math.floor(f * N));
    this.boostPads = this.padIndices.map((i) => ({ i, pos: this.pts[i].clone() }));
    this.start = this.gridSlot(0);
  }

  // ── queries ─────────────────────────────────────────────────────────────
  // nearest spline index to (x, z) with signed lateral offset (+ = left of travel direction) and distance
  nearest(x, z, hint = -1) {
    const N = this.N; let best = -1, bd = Infinity;
    const scan = (i) => { const p = this.pts[i], d = (p.x - x) ** 2 + (p.z - z) ** 2; if (d < bd) { bd = d; best = i; } };
    if (hint >= 0) for (let k = -14; k <= 14; k++) scan((hint + k + N * 4) % N); else for (let i = 0; i < N; i++) scan(i);
    if (hint >= 0 && bd > 60 * 60) { bd = Infinity; for (let i = 0; i < N; i++) scan(i); }
    const p = this.pts[best], n = this.nrm[best];
    const lat = (x - p.x) * n.x + (z - p.z) * n.z;
    return { i: best, lat, dist: Math.sqrt(bd), p, t: this.tan[best], n };
  }
  ahead(i, metres) { return this.pts[(i + Math.round(metres / this.step) + this.N * 4) % this.N]; }
  curvature(i, metres = 18) {
    const a = this.tan[i], b = this.tan[(i + Math.round(metres / this.step)) % this.N];
    return Math.acos(Math.min(1, Math.max(-1, a.dot(b)))) / metres;
  }
  gridSlot(n) {
    const row = Math.floor(n / 2), side = n % 2 === 0 ? -1 : 1;
    const i = (this.N - 3 - row * 3) % this.N, p = this.pts[i], t = this.tan[i], nn = this.nrm[i];
    return { pos: new THREE.Vector3(p.x + nn.x * side * 2.6, 0, p.z + nn.z * side * 2.6), heading: Math.atan2(t.x, t.z), index: i };
  }
}
