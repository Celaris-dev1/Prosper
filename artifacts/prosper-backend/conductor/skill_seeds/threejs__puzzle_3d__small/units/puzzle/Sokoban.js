// CRATE VAULT: the push-puzzle as pure logic. Levels use the usual Sokoban letters plus holes:
//   #  wall     (space) floor     .  goal plate     $  crate     *  crate on a plate     @  you     +  you on a plate
//   ^  a pit: a crate pushed in fills it and the pit becomes floor     -  nothing (outside the vault)
// A level is solved when every plate has a crate on it. Moves can be undone; a breadth-first solver gives hints and
// proves in tests that every level can be solved.

export const LEVELS = [
  { name: 'First Push', rows: [
    '#####',
    '#@$.#',
    '#####'] },
  { name: 'Side by Side', rows: [
    '######',
    '#    #',
    '#@$$.#',
    '#   .#',
    '######'] },
  { name: 'The Nook', rows: [
    '--####',
    '###  #',
    '#. $ #',
    '#.$@ #',
    '######'] },
  { name: 'Mind the Pit', rows: [
    '########',
    '#@ $ ^ #',
    '#  ##  #',
    '#  $  .#',
    '########'] },
  { name: 'Back Door', rows: [
    '#######',
    '#   . #',
    '# #$# #',
    '# $ . #',
    '#@  ###',
    '#####--'] },
  { name: 'Tight Squeeze', rows: [
    '-######',
    '##  . #',
    '# $$# #',
    '#  .  #',
    '# @#  #',
    '#######'] },
  { name: 'Pillar Room', rows: [
    '#######',
    '#.  # #',
    '# $   #',
    '# #$# #',
    '#. @  #',
    '#######'] },
  { name: 'Pits and Plates', rows: [
    '#########',
    '#@ $  ^ #',
    '# ### # #',
    '# $ ^ $ #',
    '# #   # #',
    '#   .   #',
    '#########'] },
  { name: 'Twin Rooms', rows: [
    '#######',
    '#. # .#',
    '# $ $ #',
    '#  @  #',
    '# $ $ #',
    '#. # .#',
    '#######'] },
  { name: 'The Cross', rows: [
    '#########',
    '#   #   #',
    '# $ . $ #',
    '##  *  ##',
    '#   @   #',
    '# $ . . #',
    '#########'] },
  { name: 'Vault Door', rows: [
    '#######',
    '#  .  #',
    '# $$$ #',
    '#.@  .#',
    '#  $  #',
    '#  .  #',
    '#######'] },
  { name: 'Mirror Hall', rows: [
    '########',
    '#      #',
    '# #$$# #',
    '# .@ . #',
    '# #$$# #',
    '# .  . #',
    '########'] },
  { name: 'Warehouse', rows: [
    '#########',
    '#.  #  .#',
    '# $   $ #',
    '## # # ##',
    '#  $@$  #',
    '#.     .#',
    '#########'] },
];

export const DIRS = { up: [0, -1], down: [0, 1], left: [-1, 0], right: [1, 0] };

export class Puzzle {
  constructor(def) {
    this.def = def; this.h = def.rows.length; this.w = Math.max(...def.rows.map((r) => r.length));
    this.walls = new Set(); this.goals = new Set(); this.pits = new Set(); this.floor = new Set(); this.boxes = []; this.player = null; this.history = [];
    this.moves = 0; this.pushes = 0; this.events = [];
    for (let j = 0; j < this.h; j++) for (let i = 0; i < this.w; i++) {
      const c = def.rows[j][i] || '-', k = this.key(i, j);
      if (c === '#') { this.walls.add(k); continue; }
      if (c === '-') continue;
      this.floor.add(k);
      if (c === '.' || c === '*' || c === '+') this.goals.add(k);
      if (c === '$' || c === '*') this.boxes.push({ id: this.boxes.length, i, j });
      if (c === '@' || c === '+') this.player = { i, j, dir: 'down' };
      if (c === '^') this.pits.add(k);
    }
    this.start = this.snapshot();
  }
  key(i, j) { return j * 64 + i; }
  boxAt(i, j) { return this.boxes.find((b) => !b.sunk && b.i === i && b.j === j); }
  open(i, j) { const k = this.key(i, j); return this.floor.has(k) && !this.walls.has(k); }
  snapshot() { return { p: { ...this.player }, b: this.boxes.map((b) => ({ ...b })), pits: [...this.pits], moves: this.moves, pushes: this.pushes }; }
  restore(s) { this.player = { ...s.p }; this.boxes = s.b.map((b) => ({ ...b })); this.pits = new Set(s.pits); this.moves = s.moves; this.pushes = s.pushes; }
  /** Step in a direction. Returns 'move', 'push', 'sink' (a crate filled a pit) or null when blocked. */
  move(dir) {
    const [di, dj] = DIRS[dir], p = this.player, ni = p.i + di, nj = p.j + dj; p.dir = dir;
    if (!this.open(ni, nj) || this.pits.has(this.key(ni, nj))) { this.events.push(['bump']); return null; }
    const box = this.boxAt(ni, nj);
    if (box) {
      const bi = ni + di, bj = nj + dj;
      if (!this.open(bi, bj) || this.boxAt(bi, bj)) { this.events.push(['bump']); return null; }
      this.history.push(this.snapshot());
      box.i = bi; box.j = bj; p.i = ni; p.j = nj; this.moves++; this.pushes++;
      if (this.pits.has(this.key(bi, bj))) { box.sunk = true; this.pits.delete(this.key(bi, bj)); this.events.push(['sink', box.id]); if (this.solved()) this.events.push(['solved']); return 'sink'; }
      this.events.push(['push', box.id, this.goals.has(this.key(bi, bj))]);
      if (this.solved()) this.events.push(['solved']);
      return 'push';
    }
    this.history.push(this.snapshot()); p.i = ni; p.j = nj; this.moves++; this.events.push(['move']); return 'move';
  }
  undo() { const s = this.history.pop(); if (!s) return false; this.restore(s); this.events.push(['undo']); return true; }
  reset() { this.restore(this.start); this.history = []; this.events.push(['reset']); }
  solved() { for (const g of this.goals) { const i = g % 64, j = Math.floor(g / 64); if (!this.boxAt(i, j)) return false; } return true; }
  onGoal(b) { return !b.sunk && this.goals.has(this.key(b.i, b.j)); }

  /** Breadth-first search over pushes from the current position. Returns the move list (directions) or null. */
  solve(limit = 250000) {
    const goals = this.goals, W = 64, dirs = Object.entries(DIRS);
    const isWall = (k) => !this.floor.has(k) || this.walls.has(k);
    // a crate in a corner that is not a plate (and no pit to sink it in) can never move again
    const dead = new Set();
    for (const k of this.floor) { if (goals.has(k) || this.walls.has(k)) continue; const i = k % W, j = Math.floor(k / W); const wl = (a, b) => isWall(this.key(a, b)); if ((wl(i - 1, j) || wl(i + 1, j)) && (wl(i, j - 1) || wl(i, j + 1))) dead.add(k); }
    const start = { p: this.key(this.player.i, this.player.j), b: this.boxes.filter((b) => !b.sunk).map((b) => this.key(b.i, b.j)).sort((a, c) => a - c), pits: [...this.pits].sort((a, c) => a - c) };
    const reach = (p, bset, pits) => { const seen = new Map([[p, null]]), q = [p]; while (q.length) { const c = q.shift(); for (const [, [di, dj]] of dirs) { const n = c + di + dj * W; if (seen.has(n) || isWall(n) || bset.has(n) || pits.has(n)) continue; seen.set(n, c); q.push(n); } } return seen; };
    const norm = (seen) => Math.min(...seen.keys());
    const sig = (s, seen) => norm(seen) + '|' + s.b.join(',') + '|' + s.pits.join(',');
    const solvedS = (s) => [...goals].every((g) => s.b.includes(g));
    const s0seen = reach(start.p, new Set(start.b), new Set(start.pits));
    const visited = new Map([[sig(start, s0seen), null]]), q = [{ s: start, seen: s0seen, path: [] }];
    let n = 0;
    while (q.length) {
      const { s, seen, path } = q.shift(); if (solvedS(s)) return path;
      if (++n > limit) return null;
      const bset = new Set(s.b), pits = new Set(s.pits);
      for (const bk of s.b) for (const [name, [di, dj]] of dirs) {
        const from = bk - di - dj * W, to = bk + di + dj * W;
        if (!seen.has(from) || isWall(to) || bset.has(to)) continue;
        const sinks = pits.has(to); if (!sinks && dead.has(to) && !goals.has(to)) continue;
        const nb = s.b.filter((x) => x !== bk); if (!sinks) nb.push(to); nb.sort((a, c) => a - c);
        const np = sinks ? s.pits.filter((x) => x !== to) : s.pits;
        const ns = { p: bk, b: nb, pits: np }, nseen = reach(bk, new Set(nb), new Set(np)), k = sig(ns, nseen);
        if (visited.has(k)) continue; visited.set(k, 1);
        // walk to the push spot, then push
        const walk = []; for (let c = from; seen.get(c) !== null && c !== undefined; c = seen.get(c)) { const pr = seen.get(c), d = c - pr; walk.unshift(d === 1 ? 'right' : d === -1 ? 'left' : d === W ? 'down' : 'up'); }
        q.push({ s: ns, seen: nseen, path: [...path, ...walk, name] });
      }
    }
    return null;
  }
}
