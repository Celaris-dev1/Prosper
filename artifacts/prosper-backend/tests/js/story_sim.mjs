// Headless story check: exhaustively walk every path (the graph is small) and report reachability, dead ends, ending spread and score range.
import { Story, NODES } from '../../conductor/skill_seeds/phaser__narrative_ui__small/units/story_system/Story.ts';

function explore(difficulty) {
  const endings = {}, seen = new Set(), dead = [], scores = []; let paths = 0, maxLen = 0;
  const go = (s, depth) => {
    if (depth > 60) { dead.push('too deep'); return; }
    seen.add(s.nodeId);
    if (s.ended) { paths++; endings[s.nodeId] = (endings[s.nodeId] || 0) + 1; scores.push(s.score()); maxLen = Math.max(maxLen, s.path.length); return; }
    const opts = s.choices().filter((c) => c.ok);
    if (!opts.length) { dead.push(s.nodeId); return; }
    for (const o of opts) { const c = new Story({ difficulty }); c.load(JSON.parse(JSON.stringify(s.save()))); c.choose(o.i); go(c, depth + 1); }
  };
  go(new Story({ difficulty }), 0);
  return { endings, reached: seen.size, total: Object.keys(NODES).length, unreached: Object.keys(NODES).filter((n) => !seen.has(n)), dead, paths, maxLen, best: Math.max(...scores), worst: Math.min(...scores) };
}
function walk(pick, difficulty = 'normal') { const s = new Story({ difficulty }); let n = 0; while (!s.ended && n++ < 80) { const o = s.choices().filter((c) => c.ok); if (!o.length) return null; s.choose(pick(o)); } return s.ended ? s.nodeId : null; }
let seed = 7; const rnd = () => (seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296;
const randomEnds = Array.from({ length: 300 }, () => walk((o) => o[Math.floor(rnd() * o.length)].i));
const out = {
  easy: explore('easy'), normal: explore('normal'), hard: explore('hard'),
  firstChoice: walk((o) => o[0].i), lastChoice: walk((o) => o[o.length - 1].i),
  randomAllEnd: randomEnds.every(Boolean),
  randomTruthShare: +(randomEnds.filter((e) => e === 'end_truth').length / randomEnds.length).toFixed(3),
  saveRoundTrip: (() => { const a = new Story(); a.choose(1); a.choose(0); const b = new Story(); b.load(JSON.parse(JSON.stringify(a.save()))); return b.nodeId === a.nodeId && b.stats.clues === a.stats.clues && b.visited.size === a.visited.size; })(),
  lockedChoiceRefused: (() => { const s = new Story(); s.choose(2); const i = s.choices().findIndex((c) => !c.ok); return i >= 0 && s.choose(i) === false; })(),
};
console.log(JSON.stringify(out));
