// LAKESIDE ANGLER: fishing as pure logic. Cast with a held power stroke, wait while fish find the bait, tell the
// nibbles from the bite and strike inside the window, then fight: reeling and the fish's runs raise line tension,
// holding the rod against the fish's direction eases it, too much snaps the line and too much slack lets the fish
// throw the hook. Species differ by size, strength, rarity, the distance they like and the hours they feed. A day
// runs from dawn to dusk; the catch is weighed and scored. A bot angler plays it in tests.

export const SPECIES = [
  { id: 'bluegill', name: 'Bluegill', kg: [0.1, 0.5], power: 0.35, speed: 1.0, rarity: 30, near: 4, far: 14, hours: [5, 20], pts: 20, color: '#4a7ab0', belly: '#f2b84a' },
  { id: 'perch', name: 'Yellow Perch', kg: [0.2, 1.0], power: 0.45, speed: 1.1, rarity: 24, near: 6, far: 18, hours: [6, 19], pts: 25, color: '#c8b03a', belly: '#f0e6b0', stripes: true },
  { id: 'trout', name: 'Rainbow Trout', kg: [0.6, 3.0], power: 0.65, speed: 1.5, rarity: 16, near: 10, far: 26, hours: [5, 10, 16, 21], pts: 40, color: '#7a9a6a', belly: '#f4c8d0', band: '#e86a8a' },
  { id: 'bass', name: 'Largemouth Bass', kg: [0.8, 4.5], power: 0.75, speed: 1.2, rarity: 14, near: 8, far: 22, hours: [5, 21], pts: 45, color: '#4a6a32', belly: '#e8e2c0' },
  { id: 'catfish', name: 'Channel Catfish', kg: [1.5, 9], power: 0.9, speed: 0.8, rarity: 8, near: 14, far: 30, hours: [17, 21], pts: 55, color: '#6a6a72', belly: '#d8d4cc' },
  { id: 'pike', name: 'Northern Pike', kg: [2, 11], power: 1.0, speed: 1.8, rarity: 6, near: 16, far: 32, hours: [7, 18], pts: 70, color: '#5a7a3a', belly: '#e6e8c8', spots: true },
  { id: 'koi', name: 'Golden Koi', kg: [1, 6], power: 0.8, speed: 1.3, rarity: 0.8, near: 10, far: 30, hours: [5, 21], pts: 200, color: '#f0a020', belly: '#fff0c0' },
];

export const FISH = {
  maxCast: 30, minCast: 4, reel: 1.5, slackPull: 0.32, lineStrength: 1.0, snapHold: 0.3, slackLimit: 2.2, landAt: 1.6,
  biteWindow: 0.75, waitMean: 5.5, dayStart: 5, dayEnd: 21,
};

export function mulberry(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const feeds = (s, h) => { for (let k = 0; k < s.hours.length; k += 2) if (h >= s.hours[k] && h <= s.hours[k + 1]) return true; return false; };

export class Angler {
  constructor({ dayLength = 240, target = 600, rng = Math.random, o = {} } = {}) {
    this.o = { ...FISH, ...o }; this.rng = rng; this.dayLength = dayLength; this.target = target; this.t = 0;
    this.phase = 'ready'; this.aim = 0; this.power = 0; this.dist = 0; this.events = []; this.catch = []; this.score = 0; this.over = false;
    this.input = { hold: false, strike: false, steer: 0 };
    this.fish = null; this.tension = 0; this.line = 0; this.slack = 0; this.snapT = 0; this.lost = 0; this.snapped = 0;
  }
  /** Hour of the day, from dawn to dusk over the day length. */
  get hour() { return this.o.dayStart + (this.o.dayEnd - this.o.dayStart) * Math.min(1, this.t / this.dayLength); }
  /** Pick the fish that takes the bait at this distance and hour, weighted by rarity. */
  pick(dist) {
    const h = this.hour, pool = SPECIES.filter((s) => feeds(s, h)).map((s) => ({ s, w: s.rarity * (dist >= s.near && dist <= s.far ? 1 : 0.15) }));
    let r = this.rng() * pool.reduce((a, b) => a + b.w, 0);
    for (const p of pool) { r -= p.w; if (r <= 0) return p.s; } return pool[0].s;
  }
  cast(power, aim = this.aim) {
    if (this.phase !== 'ready') return false;
    this.aim = aim; this.dist = this.o.minCast + (this.o.maxCast - this.o.minCast) * Math.max(0, Math.min(1, power));
    this.phase = 'flying'; this.flyT = 0; this.flyDur = 0.5 + this.dist * 0.035; this.events.push(['cast', this.dist]); return true;
  }
  _wait() { this.phase = 'waiting'; this.waitT = -Math.log(1 - this.rng() * 0.95) * this.o.waitMean * (this.dist < 8 ? 1.2 : 1); this.nibbles = Math.floor(this.rng() * 3.5); this.cand = this.pick(this.dist); }
  step(dt) {
    if (this.over) return; this.t += dt; const o = this.o, I = this.input;
    if (this.t >= this.dayLength && this.phase !== 'fight') { this.over = true; this.events.push(['dusk', this.score]); return; }
    if (this.phase === 'flying') { this.flyT += dt; if (this.flyT >= this.flyDur) { this.events.push(['splash', this.dist]); this._wait(); } return; }
    if (this.phase === 'waiting') {
      if (I.strike) { I.strike = false; this.events.push(['spooked']); this._wait(); this.waitT += 2; return; }
      this.waitT -= dt;
      if (this.waitT <= 0) {
        if (this.nibbles > 0) { this.nibbles--; this.waitT = 0.6 + this.rng() * 0.9; this.events.push(['nibble']); }
        else { this.phase = 'bite'; this.biteT = o.biteWindow; this.events.push(['bite', this.cand.id]); }
      }
      return;
    }
    if (this.phase === 'bite') {
      if (I.strike) { I.strike = false; this._hook(); return; }
      this.biteT -= dt; if (this.biteT <= 0) { this.events.push(['missed']); this._wait(); }
      return;
    }
    if (this.phase === 'fight') return this._fight(dt);
    if (this.phase === 'landed') { this.landT -= dt; if (this.landT <= 0) this.phase = 'ready'; }
  }
  /** Reel the bait back in without a fish (to recast somewhere else). */
  reelIn() { if (this.phase === 'waiting' || this.phase === 'bite') { this.phase = 'ready'; this.events.push(['reelin']); } }
  _hook() {
    const s = this.cand, kg = s.kg[0] + (s.kg[1] - s.kg[0]) * Math.pow(this.rng(), 1.8);
    const size = 0.6 + 0.8 * (kg - s.kg[0]) / (s.kg[1] - s.kg[0] || 1);
    this.fish = { s, kg: +kg.toFixed(2), stamina: 1, power: s.power * (0.75 + 0.5 * size), dir: this.rng() < 0.5 ? -1 : 1, runT: 0, burst: 0, x: this.aim, size };
    this.phase = 'fight'; this.line = this.dist; this.tension = 0.3; this.slack = 0; this.snapT = 0; this.events.push(['hooked', s.id, this.fish.kg]);
  }
  _fight(dt) {
    const o = this.o, I = this.input, f = this.fish;
    // the fish: bursts of running and changes of direction, weaker as it tires
    f.runT -= dt; if (f.runT <= 0) { f.burst = this.rng() < 0.45 * (0.4 + f.stamina) ? 1 : 0; f.runT = 0.6 + this.rng() * 1.6 / f.s.speed; if (this.rng() < 0.5) f.dir = -f.dir; if (f.burst) { this.tension += 0.3 * f.power * (0.4 + f.stamina); this.events.push(['run']); } }
    const pull = f.power * (0.35 + 0.65 * f.burst) * (0.25 + 0.75 * f.stamina);
    const mismatch = Math.abs(I.steer + f.dir) / 2;     // holding the rod opposite the fish's run helps most
    const want = (pull * (I.hold ? 1 : 0.35) * (0.55 + 1.0 * mismatch)) * 1.2 / o.lineStrength + (I.hold ? 0.12 : 0);
    this.tension += (want - this.tension) * Math.min(1, dt * 5);
    // line: reeling brings it in unless the fish is running hard; otherwise the fish takes line
    if (I.hold) this.line -= o.reel * dt * Math.max(0.1, 1 - pull * 0.9 * f.burst); else this.line += pull * o.slackPull * dt * (f.burst ? 3 : 1);
    f.x += f.dir * dt * 0.08 * f.s.speed; f.x = Math.max(-0.7, Math.min(0.7, f.x));
    f.stamina = Math.max(0, f.stamina - dt * (0.035 + 0.12 * this.tension * (1 - mismatch * 0.5)) / (0.6 + f.size * 0.5));
    if (this.tension >= 1) { this.snapT += dt; if (this.snapT >= o.snapHold) { this.snapped++; this.events.push(['snap', f.s.id]); this.fish = null; this.phase = 'ready'; return; } } else this.snapT = Math.max(0, this.snapT - dt);
    if (this.tension < 0.1 && f.stamina > 0.05) { this.slack += dt; if (this.slack >= o.slackLimit) { this.lost++; this.events.push(['thrown', f.s.id]); this.fish = null; this.phase = 'ready'; return; } } else this.slack = Math.max(0, this.slack - dt * 2);
    if (this.line > o.maxCast + 12) { this.lost++; this.events.push(['spooled', f.s.id]); this.fish = null; this.phase = 'ready'; return; }
    if (this.line <= o.landAt) {
      const pts = Math.round(f.kg * f.s.pts * (1 + (f.size > 1.2 ? 0.25 : 0)));
      this.catch.push({ id: f.s.id, name: f.s.name, kg: f.kg, pts }); this.score += pts; this.events.push(['landed', f.s.id, f.kg, pts]);
      this.fish = null; this.phase = 'landed'; this.landT = 2.2;
      if (this.score >= this.target && !this.reached) { this.reached = true; this.events.push(['target', this.score]); }
    }
  }
}

/** Bot angler: casts to a middling distance, ignores nibbles, strikes on the bite after a reaction delay, and keeps
 *  tension in a band while steering against the fish. skill 0..1 scales reaction, tension discipline and steering. */
export function botAngler(a, dt, { skill = 1, r = Math.random } = {}) {
  const I = a.input; I.strike = false;
  if (a.phase === 'ready') { a.cast(0.35 + r() * 0.5, (r() - 0.5) * 0.8); return; }
  if (a.phase === 'bite') { a._react = (a._react ?? (0.12 + (1 - skill) * 0.9 * r())) - dt; if (a._react <= 0) { I.strike = true; a._react = undefined; } return; }
  a._react = undefined;
  if (a.phase === 'fight') {
    const hi = 0.95 - 0.25 * skill, lo = 0.25, f = a.fish;
    a._think = (a._think ?? 0) - dt;      // slower anglers react to the tension late
    if (a._think <= 0) { a._think = (1 - skill) * (0.25 + 0.35 * r()); if (a.tension > hi) I.hold = false; else if (a.tension < lo || f.burst === 0) I.hold = true; }
    if (f.dir !== a._seen) { a._seen = f.dir; a._read = r() < 0.35 + 0.65 * skill ? -f.dir : f.dir; a._lag = (1 - skill) * 0.6 * r(); }
    a._lag -= dt; if (a._lag <= 0) I.steer = a._read;
  } else { I.hold = false; I.steer = 0; }
}
