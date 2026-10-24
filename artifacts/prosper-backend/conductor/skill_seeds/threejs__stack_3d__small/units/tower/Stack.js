// TOWER STACK: the stacking game as pure logic. A slab slides back and forth over the top of the tower, alternating
// between the x and z axes; dropping it cuts off whatever hangs over the slab below (the cut piece falls away) and
// the rest becomes the new top. Land within the perfect window and nothing is cut; a run of perfects grows the slab
// back. Miss completely and the game is over. The game draws this state; the tests drop thousands of slabs headless.

export const STACK = { size: 3, height: 0.5, travel: 4.2, speed: 2.6, speedUp: 0.035, maxSpeed: 6.5, perfect: 0.09, grow: 0.12, growAfter: 3 };

export class Stack {
  constructor(opts = {}) { this.o = { ...STACK, ...opts }; this.reset(); }
  reset() {
    const o = this.o;
    // the base: a slab at height 0, centred
    this.layers = [{ x: 0, z: 0, w: o.size, d: o.size, y: 0 }];
    this.cuts = []; this.events = []; this.combo = 0; this.over = false; this.score = 0; this.perfects = 0;
    this.spawn();
  }
  top() { return this.layers[this.layers.length - 1]; }
  /** A new moving slab over the top, coming in along the axis this layer uses. */
  spawn() {
    const t = this.top(), n = this.layers.length, axis = n % 2 ? 'x' : 'z';
    const speed = Math.min(this.o.maxSpeed, this.o.speed + this.o.speedUp * n);
    this.moving = { axis, x: axis === 'x' ? -this.o.travel : t.x, z: axis === 'z' ? -this.o.travel : t.z, w: t.w, d: t.d, y: t.y + this.o.height, dir: 1, speed };
  }
  step(dt) {
    if (this.over || !this.moving) return;
    const m = this.moving, k = m.axis, c = k === 'x' ? this.top().x : this.top().z;
    m[k] += m.dir * m.speed * dt;
    if (m[k] > c + this.o.travel) { m[k] = c + this.o.travel; m.dir = -1; }
    if (m[k] < c - this.o.travel) { m[k] = c - this.o.travel; m.dir = 1; }
  }
  /** Drop the moving slab. Returns 'perfect', 'cut' or 'miss'. */
  drop() {
    if (this.over || !this.moving) return null;
    const m = this.moving, t = this.top(), k = m.axis, size = k === 'x' ? 'w' : 'd';
    const off = m[k] - t[k], overlap = t[size] - Math.abs(off);
    if (overlap <= 0) {                                          // missed the tower: the slab falls whole
      this.cuts.push({ ...m, vy: 0, spin: m.dir }); this.moving = null; this.over = true; this.events.push(['miss']); return 'miss';
    }
    let res;
    if (Math.abs(off) <= this.o.perfect) {
      m[k] = t[k]; this.combo++; this.perfects++; res = 'perfect';
      if (this.combo >= this.o.growAfter) {                       // a run of perfects grows the slab back toward full size
        m.w = Math.min(this.o.size, m.w + (k === 'x' ? this.o.grow : 0)); m.d = Math.min(this.o.size, m.d + (k === 'z' ? this.o.grow : 0));
      }
      this.events.push(['perfect', this.combo]);
    } else {
      this.combo = 0; res = 'cut';
      const keepC = t[k] + off / 2, cutLen = Math.abs(off), cutC = keepC + Math.sign(off) * (overlap / 2 + cutLen / 2);
      const piece = { ...m, [size]: cutLen, [k]: cutC, vy: 0, spin: Math.sign(off) };
      this.cuts.push(piece); m[size] = overlap; m[k] = keepC; this.events.push(['cut', cutLen]);
    }
    this.layers.push({ x: m.x, z: m.z, w: m.w, d: m.d, y: m.y });
    this.score = this.layers.length - 1; this.spawn();
    return res;
  }
  /** Where the slab would need to be dropped for a perfect: used by the bot and by an aim-assist knob. */
  target() { const m = this.moving; if (!m) return null; return m.axis === 'x' ? this.top().x : this.top().z; }
}

/** A player that picks where to press once per slab (within `err` of perfect) and presses as the slab crosses it. */
export function botDrop(s, { err = 0, r = Math.random } = {}) {
  const m = s.moving; if (!m) return false;
  if (s._botLayer !== s.layers.length) { s._botLayer = s.layers.length; s._want = s.target() + (r() - 0.5) * 2 * err; s._prev = m[m.axis]; return false; }
  const p = m[m.axis], prev = s._prev; s._prev = p;
  return (prev - s._want) * (p - s._want) <= 0 && prev !== p;
}
