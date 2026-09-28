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


// Family probe (grid_puzzle): legal swaps made with real input must keep
// changing the board and raising the score, also after fast play. A match-3
// that renders its board and reacts to clicks can still never match, or lock
// its input after a few cascades (a1bceab2: froze once swaps came 1.2s apart).
async function probe(page, { log, sleep }) {
  let g = null;
  for (let i = 0; i < 8; i++) { g = await readGrid(page); if (!g.error) break; await sleep(500); }
  if (!g || g.error) return { ok: false, detail: `no tile board found (${g && g.error})` };
  log(`grid ${g.cols}x${g.rows} kinds=${g.kinds}`);
  const s0 = scoreOf(g.texts);
  // a point off the board, to drop a half-made click selection
  const xs = Object.values(g.pos).map(p => p[0]), ys = Object.values(g.pos).map(p => p[1]);
  const off = [Math.max(4, Math.min(...xs) - 60), Math.max(4, Math.min(...ys) - 40)];
  const responds = async (b0, sc0) => {
    for (let t = 0; t < 12; t++) {
      await sleep(300);
      const h = await readGrid(page);
      if (h.error) return true;                                  // board left: level/game end
      if (JSON.stringify(h.cells) !== b0 && scoreOf(h.texts) !== sc0) return true;
    }
    return false;
  };
  // one legal swap by click-click, else (after clearing any selection) by drag
  const trySwap = async () => {
    for (let attempt = 0; attempt < 3; attempt++) {
      const h = await readGrid(page);
      if (h.error) return 'left';
      const sw = findSwap(h);
      if (!sw) { await sleep(1200); continue; }                  // reshuffle / refill pending
      const b0 = JSON.stringify(h.cells), sc0 = scoreOf(h.texts);
      const [a, b] = sw.map(k => h.pos[k]);
      await page.mouse.click(a[0], a[1]); await sleep(150); await page.mouse.click(b[0], b[1]);
      if (await responds(b0, sc0)) return 'click';
      await page.mouse.click(off[0], off[1]); await sleep(200);
      const h2 = await readGrid(page);
      if (h2.error) return 'left';
      const sw2 = findSwap(h2);
      if (sw2) {
        const [c, d] = sw2.map(k => h2.pos[k]);
        await page.mouse.move(c[0], c[1]); await page.mouse.down();
        await page.mouse.move((c[0] + d[0]) / 2, (c[1] + d[1]) / 2, { steps: 4 });
        await page.mouse.move(d[0], d[1], { steps: 4 }); await page.mouse.up();
        if (await responds(JSON.stringify(h2.cells), scoreOf(h2.texts))) return 'drag';
      }
      await sleep(4000);                                          // level banner / transition
    }
    return null;
  };
  const first = await trySwap();
  if (!first) return { ok: false, detail: `a legal swap (by click and by drag) changed nothing: no match cleared and the score stayed ${s0}` };
  let done = 1;
  for (let i = 0; i < 11 && first !== 'left'; i++) {
    const r = await trySwap();
    if (r === 'left') break;
    if (!r) return { ok: false, detail: `the board stopped responding after ${done} scoring swap(s): legal swaps by click and by drag, retried over ~20s, changed neither the board nor the score` };
    done++;
  }
  // players click during cascades: play fast, then the board must still answer
  for (let i = 0; i < 10; i++) {
    const h = await readGrid(page);
    if (h.error) break;
    const sw = findSwap(h);
    if (sw) { const [c, d] = sw.map(k => h.pos[k]); await page.mouse.click(c[0], c[1]); await sleep(100); await page.mouse.click(d[0], d[1]); }
    await sleep(1100);
  }
  await sleep(3000);
  await page.mouse.click(off[0], off[1]); await sleep(300);
  const after = await trySwap();
  if (!after) return { ok: false, detail: `after 10 quick swaps (1.2s apart, as a player clicks during cascades) the board no longer answers legal swaps by click or drag: an input lock is never released` };
  return { ok: true, detail: `legal swaps keep scoring (${first}): ${done} careful, 10 fast, and it still answers after` };
}

module.exports = { probe, readGrid, findSwap, scoreOf };
