// Push puzzle: every level parses with as many crates as plates (plus pit fillers), the solver solves every level and
// replaying its moves through the real move() solves it too; undo and walls behave.
import { LEVELS, Puzzle } from '../../conductor/skill_seeds/threejs__puzzle_3d__small/units/puzzle/Sokoban.js';

const out = { levels: [], rules: {} };
for (const [n, def] of LEVELS.entries()) {
  const p = new Puzzle(def), t0 = Date.now(), sol = p.solve();
  let replay = false;
  if (sol) { const q = new Puzzle(def); for (const d of sol) q.move(d); replay = q.solved(); }
  out.levels.push({ n, name: def.name, crates: p.boxes.length, plates: p.goals.size, pits: p.pits.size, player: !!p.player, solved: !!sol, len: sol ? sol.length : 0, replay, ms: Date.now() - t0, startSolved: p.solved() });
}
{ const p = new Puzzle(LEVELS[0]); const a = p.move('up'), b = p.move('right'), c = p.solved(), d = p.undo(), e = p.solved(); out.rules = { wallBlocks: a === null, pushed: b === 'push', solvedAfter: c, undo: d, unsolvedAfterUndo: !e, moves: p.moves }; }
{ const p = new Puzzle(LEVELS[0]); p.move('right'); const blocked = p.move('right'); out.rules.crateAgainstWall = blocked === null; }
{ const q = new Puzzle(LEVELS[3]); const r = [q.move('right'), q.move('right'), q.move('right')]; out.rules.pitFilled = r[2] === 'sink' && q.pits.size === 0 && q.move('right') === 'move'; }
console.log(JSON.stringify(out));
