// Pointy-top hex grid in axial coordinates (q, r). Pure maths, no three.js: the world layout, neighbours and the cell under a point.
// The Kenney hexagon-kit tiles are 1 wide (flat to flat) and 1.1547 deep (point to point), so a cell is SIZE wide and rows are 0.866*SIZE apart.
export const DIRS = [[1, 0], [1, -1], [0, -1], [-1, 0], [-1, 1], [0, 1]];
export const ROW = Math.sqrt(3) / 2;
export const key = (q, r) => q + ',' + r;
export const toWorld = (q, r, size = 1) => ({ x: size * (q + r / 2), z: size * ROW * r });
export const neighbours = (q, r) => DIRS.map(([dq, dr]) => [q + dq, r + dr]);
export const distance = (aq, ar, bq, br) => (Math.abs(aq - bq) + Math.abs(aq + ar - bq - br) + Math.abs(ar - br)) / 2;
export function fromWorld(x, z, size = 1) {
  const r = z / (size * ROW), q = x / size - r / 2;
  let rq = Math.round(q), rr = Math.round(r); const rs = Math.round(-q - r);
  const dq = Math.abs(rq - q), dr = Math.abs(rr - r), ds = Math.abs(rs + q + r);
  if (dq > dr && dq > ds) rq = -rr - rs; else if (dr > ds) rr = -rq - rs;
  return [rq, rr];
}
export function* disc(radius) { for (let q = -radius; q <= radius; q++) for (let r = Math.max(-radius, -q - radius); r <= Math.min(radius, -q + radius); r++) yield [q, r]; }
