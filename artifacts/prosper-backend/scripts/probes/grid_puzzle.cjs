// Generic match-3 grid reader: finds the board from sprite positions alone
// (no texture-name or layout assumptions), and a legal swap on it.
// readGrid(page) -> { scene, cols, rows, cells: {"c,r": key}, pos: {"c,r": [px,py]} } | { error }
async function readGrid(page) {
  return page.evaluate(() => {
    const g = window.game || (window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES[0]);
    if (!g) return { error: 'no game' };
    const canvas = g.canvas.getBoundingClientRect();
    const sx = canvas.width / g.scale.width, sy = canvas.height / g.scale.height;
    let best = null;
    for (const sc of g.scene.getScenes(true)) {
      if (!sc.children) continue;
      const cam = sc.cameras && sc.cameras.main;
      const spr = sc.children.list.filter(o => o.active && o.visible && o.texture && o.texture.key !== '__DEFAULT'
        && o.texture.key !== '__MISSING' && o.displayWidth >= 8 && o.displayWidth <= 160 && o.alpha > 0.5
        && Math.abs(o.displayWidth - o.displayHeight) < Math.max(o.displayWidth, o.displayHeight) * 0.35);
      // group by display size (tiles share a size), then find a lattice
      const bySize = {};
      for (const o of spr) { const k = Math.round(o.displayWidth / 4); (bySize[k] = bySize[k] || []).push(o); }
      for (const grp of Object.values(bySize)) {
        if (grp.length < 25) continue;
        const xs = [...new Set(grp.map(o => Math.round(o.x)))].sort((a, b) => a - b);
        const ys = [...new Set(grp.map(o => Math.round(o.y)))].sort((a, b) => a - b);
        const step = arr => { const d = []; for (let i = 1; i < arr.length; i++) if (arr[i] - arr[i - 1] > 4) d.push(arr[i] - arr[i - 1]); d.sort((a, b) => a - b); return d[Math.floor(d.length / 2)] || 0; };
        const dx = step(xs), dy = step(ys);
        if (!dx || !dy) continue;
        const x0 = xs[0], y0 = ys[0];
        const cells = {}, pos = {};
        let onLattice = 0;
        for (const o of grp) {
          const c = Math.round((o.x - x0) / dx), r = Math.round((o.y - y0) / dy);
          if (Math.abs(o.x - (x0 + c * dx)) > dx * 0.2 || Math.abs(o.y - (y0 + r * dy)) > dy * 0.2) continue;
          onLattice++;
          cells[c + ',' + r] = o.texture.key + (o.frame && o.frame.name !== '__BASE' ? '#' + o.frame.name : '');
          const vx = o.x - (cam ? cam.scrollX : 0), vy = o.y - (cam ? cam.scrollY : 0);
          pos[c + ',' + r] = [canvas.left + vx * sx, canvas.top + vy * sy];
        }
        const cols = Math.max(...Object.keys(cells).map(k => +k.split(',')[0])) + 1;
        const rows = Math.max(...Object.keys(cells).map(k => +k.split(',')[1])) + 1;
        const kinds = new Set(Object.values(cells)).size;
        if (onLattice >= 25 && kinds >= 3 && kinds <= 12 && (!best || onLattice > best.n))
          best = { n: onLattice, scene: sc.sys.settings.key, cols, rows, cells, pos, kinds };
      }
    }
    if (!best) return { error: 'no tile lattice (>=25 same-size sprites on an even grid)' };
    const texts = [];
    for (const sc of g.scene.getScenes(true)) for (const o of (sc.children ? sc.children.list : []))
      if (typeof o.text === 'string' && /\d/.test(o.text) && o.visible) texts.push(o.text);
    best.texts = texts;
    return best;
  });
}

function findSwap(grid) {
  const { cols, rows, cells } = grid;
  const get = (m, c, r) => m[c + ',' + r];
  const matches = m => {
    for (let r = 0; r < rows; r++) for (let c = 0; c < cols - 2; c++) { const k = get(m, c, r); if (k && k === get(m, c + 1, r) && k === get(m, c + 2, r)) return true; }
    for (let c = 0; c < cols; c++) for (let r = 0; r < rows - 2; r++) { const k = get(m, c, r); if (k && k === get(m, c, r + 1) && k === get(m, c, r + 2)) return true; }
    return false;
  };
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) for (const [dc, dr] of [[1, 0], [0, 1]]) {
    const a = c + ',' + r, b = (c + dc) + ',' + (r + dr);
    if (!cells[a] || !cells[b] || cells[a] === cells[b]) continue;
    const m = { ...cells }; m[a] = cells[b]; m[b] = cells[a];
    if (matches(m)) return [a, b];
  }
  return null;
}

// score = the largest number in any text that looks like a score, else the sum of all numbers
function scoreOf(texts) {
  const s = texts.find(t => /score|pts|points/i.test(t));
  const nums = t => (t.match(/\d+/g) || []).map(Number);
  if (s) return Math.max(...nums(s));
  return texts.reduce((a, t) => a + nums(t).reduce((x, y) => x + y, 0), 0);
}


// Family probe (grid_puzzle): a legal swap made with real input must change
// the board and raise the score. A match-3 that renders its board, reacts to
// clicks and passes every liveness layer can still never match or score.
async function probe(page, { log, sleep }) {
  let g = null;
  for (let i = 0; i < 8; i++) { g = await readGrid(page); if (!g.error) break; await sleep(500); }
  if (!g || g.error) return { ok: false, detail: `no tile board found (${g && g.error})` };
  let sw = null;
  for (let i = 0; i < 6 && !(sw = findSwap(g)); i++) { await sleep(700); g = await readGrid(page); if (g.error) break; }
  if (!sw) return { ok: false, detail: `a ${g.cols}x${g.rows} board with ${g.kinds} tile kinds has no legal swap` };
  log(`grid ${g.cols}x${g.rows} kinds=${g.kinds} swap ${sw[0]} <-> ${sw[1]}`);
  const before = JSON.stringify(g.cells), s0 = scoreOf(g.texts);
  const settle = async () => {
    for (let t = 0; t < 12; t++) {
      await sleep(300);
      const h = await readGrid(page);
      if (h.error) continue;
      const diff = Object.keys(g.cells).filter(k => g.cells[k] !== h.cells[k]).length;
      if (diff >= 2 && scoreOf(h.texts) > s0) return { diff, score: scoreOf(h.texts) };
    }
    return null;
  };
  const [a, b] = sw.map(k => g.pos[k]);
  // click-click first, then drag (games use one or the other)
  await page.mouse.click(a[0], a[1]); await sleep(150); await page.mouse.click(b[0], b[1]);
  let r = await settle(), how = 'click';
  if (!r) {
    g = await readGrid(page);
    const sw2 = !g.error && findSwap(g);
    if (sw2) {
      const [c, d] = sw2.map(k => g.pos[k]);
      await page.mouse.move(c[0], c[1]); await page.mouse.down();
      await page.mouse.move((c[0] + d[0]) / 2, (c[1] + d[1]) / 2, { steps: 4 });
      await page.mouse.move(d[0], d[1], { steps: 4 }); await page.mouse.up();
      r = await settle(); how = 'drag';
    }
  }
  if (!r) return { ok: false, detail: `a legal swap (by click and by drag) changed nothing: no match cleared and the score stayed ${s0}` };
  return { ok: true, detail: `${how} swap matched: ${r.diff} cells changed, score ${s0} -> ${r.score}` };
}

module.exports = { probe, readGrid, findSwap, scoreOf };
