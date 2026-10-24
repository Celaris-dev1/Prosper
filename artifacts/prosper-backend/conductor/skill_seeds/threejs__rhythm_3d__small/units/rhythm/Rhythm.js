// NEON PULSE: a rhythm game as pure logic. A seeded synthwave song (four-on-the-floor kick, snare on two and four,
// offbeat hats, a pulsing octave bass over a minor chord loop, and a lead melody phrased AABA) laid out on a 16th
// grid; a chart derived from that same song so every note sits on something you can hear (lead notes ride the lanes
// by pitch, long lead notes become holds, drum hits fill the bars without a melody), thinned or thickened by
// difficulty; a judge with perfect/great/good windows, combo multiplier, holds that break if released early, a
// health gauge and a letter grade; and a bot that plays a chart with skill-scaled timing error.

export const LANES = 4;
export const WINDOWS = { perfect: 0.045, great: 0.09, good: 0.135 };
export const SONGS = [
  { id: 'midnight', name: 'Midnight Drive', bpm: 108, seed: 11, root: 45, prog: [0, 8, 3, 10] },
  { id: 'pulse', name: 'Neon Pulse', bpm: 124, seed: 23, root: 43, prog: [0, 5, 8, 7] },
  { id: 'overdrive', name: 'Overdrive', bpm: 146, seed: 37, root: 47, prog: [0, 10, 8, 7] },
];
const MINOR = [0, 2, 3, 5, 7, 8, 10];

export function mulberry(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const gauss = (r) => Math.sqrt(-2 * Math.log(1 - r() * 0.999999)) * Math.cos(6.2832 * r());

/** The song: sections of 8 bars (intro, verse, chorus, bridge, chorus, outro), every 16th step with what plays on it. */
export function makeSong(def = SONGS[1], { bars = 44 } = {}) {
  const r = mulberry(def.seed), spb = 60 / def.bpm / 4, steps = [];
  const sectionOf = (bar) => ['intro', 'verse', 'chorus', 'bridge', 'chorus', 'outro'][Math.min(5, Math.floor(bar / 8))];
  // a two-bar lead phrase per chord pair, then AABA over eight bars
  const phrase = () => { const out = []; let deg = 4 + Math.floor(r() * 3); for (let s = 0; s < 32;) { const len = [2, 2, 2, 4, 4, 6][Math.floor(r() * 6)]; if (r() < 0.18) { s += 2; continue; } deg = Math.max(0, Math.min(11, deg + [-2, -1, -1, 0, 1, 1, 2, 3][Math.floor(r() * 8)])); out.push({ s, deg, len: Math.min(len, 32 - s) }); s += len; } return out; };
  const A = phrase(), B = phrase();
  const degToMidi = (deg, base) => base + Math.floor(deg / 7) * 12 + MINOR[deg % 7];
  for (let bar = 0; bar < bars; bar++) {
    const sec = sectionOf(bar), chord = def.prog[Math.floor(bar / 2) % def.prog.length], ph = [A, A, B, A][Math.floor((bar % 8) / 2)], half = bar % 2;
    for (let i = 0; i < 16; i++) {
      const st = { t: (bar * 16 + i) * spb, bar, step: i, sec, kick: false, snare: false, hat: false, bass: null, lead: null, leadLen: 0, chord };
      const drums = sec !== 'intro' || bar % 8 >= 4;
      st.kick = i % 4 === 0 && (sec !== 'bridge' || i === 0) && sec !== 'outro' || (sec === 'outro' && i === 0 && bar % 2 === 0);
      st.snare = drums && (i === 4 || i === 12) && sec !== 'intro';
      st.hat = drums && i % 4 === 2;
      if (sec !== 'intro' || bar % 8 >= 2) st.bass = i % 2 === 0 ? def.root + chord + (i % 4 === 2 ? 12 : 0) : null;
      if (sec === 'chorus' || (sec === 'bridge' && bar % 2 === 0) || (sec === 'verse' && bar % 8 >= 4)) { const n = ph.find((x) => x.s === half * 16 + i); if (n) { st.lead = degToMidi(n.deg, def.root + 24); st.leadLen = n.len; } }
      steps.push(st);
    }
  }
  return { def, bpm: def.bpm, spb, steps, length: bars * 16 * spb };
}

/** The chart: notes { t, lane, len (seconds, 0 = tap) } from the song, sorted by time. */
export function makeChart(song, difficulty = 'normal') {
  const D = { easy: { grid: 4, holds: false, chords: false, drums: 8 }, normal: { grid: 2, holds: true, chords: false, drums: 4 }, hard: { grid: 1, holds: true, chords: true, drums: 2 } }[difficulty] || {};
  const notes = [], last = Array(LANES).fill(-1), spb = song.spb;
  // lanes follow the melody's pitch: the distinct pitches it uses, low to high, shared out over the lanes
  const uniq = [...new Set(song.steps.filter((s) => s.lead !== null && s.step % D.grid === 0).map((s) => s.lead))].sort((a, b) => a - b);
  const laneOf = (m) => { const k = uniq.indexOf(m); return k < 0 ? 0 : Math.min(LANES - 1, Math.floor(k * LANES / uniq.length)); };
  const put = (t, lane, len, idx) => { if (idx - last[lane] < Math.max(2, D.grid)) return false; for (const n of notes) if (Math.abs(n.t - t) < 1e-6 && n.lane === lane) return false; notes.push({ t, lane, len }); last[lane] = idx + Math.round(len / spb); return true; };
  song.steps.forEach((s, idx) => {
    const onGrid = s.step % D.grid === 0;
    if (s.lead !== null && onGrid) { const len = D.holds && s.leadLen >= 4 ? s.leadLen * spb * 0.9 : 0; put(s.t, laneOf(s.lead), len, idx); if (D.chords && s.kick && s.step % 8 === 0) put(s.t, (laneOf(s.lead) + 2) % LANES, 0, idx); return; }
    if (s.lead === null && !song.steps.slice(idx - (idx % 16), idx - (idx % 16) + 16).some((x) => x.lead !== null)) {
      if (s.kick && s.step % D.drums === 0 && s.step % 8 === 0) put(s.t, [0, 3, 1, 2][(s.bar * 2 + s.step / 8) % 4], 0, idx);
      else if (s.snare && D.drums <= 4) put(s.t, s.bar % 2 ? 2 : 1, 0, idx);
      else if (s.hat && D.drums <= 2) put(s.t, (s.step / 2 + s.bar) % 2 ? 1 : 2, 0, idx);
    }
  });
  return notes.sort((a, b) => a.t - b.t || a.lane - b.lane);
}

/** The judge: feed it presses and releases with song times; it marks notes, keeps combo, score, health and grade. */
export class Judge {
  constructor(notes, { noFail = false } = {}) {
    this.notes = notes.map((n, i) => ({ ...n, i, state: 'pending' })); this.next = Array(LANES).fill(0); this.held = Array(LANES).fill(null);
    this.score = 0; this.combo = 0; this.maxCombo = 0; this.health = 0.6; this.noFail = noFail; this.failed = false;
    this.counts = { perfect: 0, great: 0, good: 0, miss: 0, break: 0 }; this.events = [];
  }
  get mult() { return Math.min(4, 1 + Math.floor(this.combo / 20)); }
  _hit(n, kind, t) {
    n.state = n.len > 0 ? 'holding' : kind; n.judge = kind; this.counts[kind]++; this.combo++; this.maxCombo = Math.max(this.maxCombo, this.combo);
    this.score += { perfect: 300, great: 200, good: 100 }[kind] * this.mult; this.health = Math.min(1, this.health + { perfect: 0.025, great: 0.018, good: 0.006 }[kind]);
    this.events.push({ kind, lane: n.lane, t, err: t - n.t, i: n.i }); if (n.len > 0) this.held[n.lane] = n;
  }
  _miss(n, t, kind = 'miss') { n.state = kind; this.counts[kind]++; this.combo = 0; this.health -= kind === 'break' ? 0.04 : 0.07; this.events.push({ kind, lane: n.lane, t, i: n.i }); if (this.health <= 0 && !this.noFail) this.failed = true; this.health = Math.max(0, this.health); }
  /** A lane key went down at song time t: judges the nearest pending note in that lane within the good window. */
  press(lane, t) {
    let best = null; for (const n of this.notes) { if (n.lane !== lane || n.state !== 'pending') continue; const d = Math.abs(t - n.t); if (d <= WINDOWS.good && (!best || d < Math.abs(t - best.t))) best = n; if (n.t > t + WINDOWS.good) break; }
    if (!best) return null; const d = Math.abs(t - best.t), kind = d <= WINDOWS.perfect ? 'perfect' : d <= WINDOWS.great ? 'great' : 'good'; this._hit(best, kind, t); return kind;
  }
  release(lane, t) { const n = this.held[lane]; if (!n) return; this.held[lane] = null; if (t < n.t + n.len - WINDOWS.great) this._miss(n, t, 'break'); else { n.state = n.judge; this.score += 50 * this.mult; this.events.push({ kind: 'hold', lane, t, i: n.i }); } }
  /** Advance to song time t: pending notes past the window are misses; holds that reach their tail complete. */
  update(t) {
    for (const n of this.notes) { if (n.t > t) break; if (n.state === 'pending' && t > n.t + WINDOWS.good) this._miss(n, t); }
    for (let l = 0; l < LANES; l++) { const n = this.held[l]; if (n && t >= n.t + n.len) { this.held[l] = null; n.state = n.judge; this.score += 50 * this.mult; this.events.push({ kind: 'hold', lane: l, t, i: n.i }); } }
  }
  get judged() { const c = this.counts; return c.perfect + c.great + c.good + c.miss; }
  get accuracy() { const c = this.counts, n = this.judged; return n ? (c.perfect + c.great * 0.7 + c.good * 0.4) / n : 1; }
  get grade() { const a = this.accuracy; return this.failed ? 'F' : a >= 0.95 ? 'S' : a >= 0.88 ? 'A' : a >= 0.78 ? 'B' : a >= 0.65 ? 'C' : 'D'; }
}

/** A bot plays a chart: presses with gaussian timing error, sometimes misses outright, holds to the tail. */
export function botPlan(notes, { skill = 0.8, r = Math.random } = {}) {
  const sigma = 0.012 + (1 - skill) * 0.07, slip = (1 - skill) * 0.12, acts = [];
  for (const n of notes) { if (r() < slip) continue; const t = n.t + gauss(r) * sigma; acts.push({ t, lane: n.lane, down: true }); acts.push({ t: n.len > 0 ? n.t + n.len + 0.01 - (r() < slip ? n.len * 0.6 : 0) : t + 0.06, lane: n.lane, down: false }); }
  return acts.sort((a, b) => a.t - b.t);
}
/** Run a whole chart through the judge with a bot's actions. */
export function playThrough(notes, opts = {}) {
  const j = new Judge(notes, opts), acts = botPlan(notes, opts); let k = 0; const end = (notes.length ? notes[notes.length - 1].t + notes[notes.length - 1].len : 0) + 1;
  for (let t = 0; t <= end && !j.failed; t += 1 / 120) { while (k < acts.length && acts[k].t <= t) { const a = acts[k++]; a.down ? j.press(a.lane, a.t) : j.release(a.lane, a.t); } j.update(t); }
  return j;
}
