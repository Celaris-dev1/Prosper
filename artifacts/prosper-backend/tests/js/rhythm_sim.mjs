// Rhythm: every song and difficulty charted from the generated music, bots of different skill playing them through
// the judge, plus the timing windows, holds and breaks, combo multiplier, health and fail, and the grade.
import { SONGS, LANES, WINDOWS, makeSong, makeChart, Judge, playThrough, mulberry } from '../../conductor/skill_seeds/threejs__rhythm_3d__small/units/rhythm/Rhythm.js';

const out = { charts: [], plays: [], rules: {} };
for (const def of SONGS) {
  const song = makeSong(def);
  for (const diff of ['easy', 'normal', 'hard']) {
    const notes = makeChart(song, diff), onMusic = notes.every((n) => song.steps.some((s) => Math.abs(s.t - n.t) < 1e-6 && (s.lead !== null || s.kick || s.snare || s.hat)));
    let minGap = 99; const last = {}; for (const n of notes) { if (last[n.lane] !== undefined) minGap = Math.min(minGap, n.t - last[n.lane]); last[n.lane] = n.t + n.len; }
    out.charts.push({ song: def.id, diff, n: notes.length, holds: notes.filter((x) => x.len > 0).length, lanes: [0, 1, 2, 3].map((l) => notes.filter((x) => x.lane === l).length), onMusic, minGap: +minGap.toFixed(3), length: +song.length.toFixed(1), nps: +(notes.length / song.length).toFixed(2) });
    if (diff === 'normal' || diff === 'hard') for (const [bot, skill] of [['pro', 1], ['good', 0.7], ['weak', 0.3]]) {
      const j = playThrough(notes, { skill, r: mulberry(def.seed * 7 + skill * 100) });
      out.plays.push({ song: def.id, diff, bot, grade: j.grade, acc: +j.accuracy.toFixed(3), maxCombo: j.maxCombo, failed: j.failed, score: j.score, counts: j.counts });
    }
  }
}
const R = out.rules, N = [{ t: 1, lane: 0, len: 0 }, { t: 2, lane: 1, len: 0 }, { t: 3, lane: 2, len: 1 }, { t: 5, lane: 3, len: 0 }];
{ const j = new Judge(N); R.windows = [j.press(0, 1.03), j.press(1, 2.07), j.press(2, 2.88), j.press(3, 4.7)]; }
{ const j = new Judge(N); j.press(2, 3.0); j.update(3.5); j.release(2, 3.5); R.breakHold = [j.counts.break, j.combo]; }
{ const j = new Judge(N); j.press(2, 3.0); j.update(4.1); R.fullHold = j.events.some((e) => e.kind === 'hold') && j.held[2] === null; }
{ const j = new Judge(N); j.update(6); R.allMiss = [j.counts.miss, j.combo, +j.health.toFixed(2)]; }
{ const many = [...Array(60)].map((_, i) => ({ t: i * 0.5 + 1, lane: i % 4, len: 0 })); const j = new Judge(many); for (const n of many) j.press(n.lane, n.t); R.multiplier = [j.mult, j.maxCombo, j.grade]; const k = new Judge(many); k.update(40); R.fail = [k.failed, k.grade]; const nf = new Judge(many, { noFail: true }); nf.update(40); R.noFail = nf.failed; }
{ const a = makeSong(SONGS[0]), b = makeSong(SONGS[0]); R.deterministic = JSON.stringify(makeChart(a)) === JSON.stringify(makeChart(b)); R.sections = [...new Set(a.steps.map((s) => s.sec))]; R.bpm = SONGS.map((s) => s.bpm); }
console.log(JSON.stringify(out));
