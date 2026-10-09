import Phaser from 'phaser';

// Procedural art for the racing track. Everything here is drawn with the Canvas
// API at load time (no image files), so the look is pure presentation: it never
// changes collision, checkpoints or lap logic, which all live in TrackSystem.

export type Pt = { x: number; y: number };

/** Small seeded PRNG (mulberry32) so every build of a track looks the same. */
export function rng(seed: number): () => number {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function makeCanvas(scene: Phaser.Scene, key: string, w: number, h: number) {
  if (scene.textures.exists(key)) scene.textures.remove(key);
  const tex = scene.textures.createCanvas(key, Math.max(1, Math.round(w)), Math.max(1, Math.round(h)));
  if (!tex) throw new Error('canvas texture failed: ' + key);
  const ctx = tex.getContext();
  return { tex, ctx, canvas: tex.getCanvas() };
}

function smooth(tex: Phaser.Textures.CanvasTexture): void {
  try { (tex as any).setFilter(Phaser.Textures.FilterMode.LINEAR); } catch { /* keep default filter */ }
}

/** Calls fn at the 9 wrap offsets so a tile drawn near an edge continues on the far side. */
function wrapped(size: number, x: number, y: number, fn: (x: number, y: number) => void): void {
  for (const ox of [-size, 0, size]) for (const oy of [-size, 0, size]) fn(x + ox, y + oy);
}

function radial(ctx: CanvasRenderingContext2D, x: number, y: number, r: number, inner: string, outer: string): void {
  const g = ctx.createRadialGradient(x, y, 0, x, y, r);
  g.addColorStop(0, inner);
  g.addColorStop(1, outer);
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.arc(x, y, r, 0, Math.PI * 2);
  ctx.fill();
}

// ---------- tileable surfaces ----------

function genGrass(scene: Phaser.Scene): void {
  const S = 256, r = rng(11);
  const { ctx, tex } = makeCanvas(scene, 'tr_grass_tile', S, S);
  ctx.fillStyle = '#4f9440';
  ctx.fillRect(0, 0, S, S);
  for (let i = 0; i < 46; i++) {
    const x = r() * S, y = r() * S, rad = 16 + r() * 44;
    const light = r() < 0.45;
    wrapped(S, x, y, (X, Y) => radial(ctx, X, Y, rad, light ? `rgba(160,210,100,${0.10 + r() * 0.08})` : `rgba(24,70,20,${0.12 + r() * 0.1})`, 'rgba(0,0,0,0)'));
  }
  const blades = ['#3a7a2a', '#5aa03c', '#6fb44b', '#2c6322', '#86c862', '#4a8f34'];
  for (let i = 0; i < 1500; i++) {
    const x = r() * S, y = r() * S, len = 5 + r() * 10, lean = (r() - 0.5) * 7;
    ctx.strokeStyle = blades[i % blades.length];
    ctx.lineWidth = 1 + r() * 0.8;
    wrapped(S, x, y, (X, Y) => {
      ctx.beginPath();
      ctx.moveTo(X, Y);
      ctx.quadraticCurveTo(X + lean * 0.3, Y - len * 0.6, X + lean, Y - len);
      ctx.stroke();
    });
  }
  for (let i = 0; i < 260; i++) {
    const x = r() * S, y = r() * S;
    ctx.fillStyle = r() < 0.5 ? 'rgba(20,50,15,0.5)' : 'rgba(180,230,120,0.35)';
    wrapped(S, x, y, (X, Y) => ctx.fillRect(X, Y, 1.5, 1.5));
  }
  for (let i = 0; i < 38; i++) {
    const x = r() * S, y = r() * S;
    const c = ['#fff6c8', '#ffffff', '#ffd6e6', '#ffe066'][i % 4];
    wrapped(S, x, y, (X, Y) => { ctx.fillStyle = c; ctx.beginPath(); ctx.arc(X, Y, 1.6, 0, Math.PI * 2); ctx.fill(); });
  }
  tex.refresh();
  smooth(tex);
}

function genAsphalt(scene: Phaser.Scene): void {
  const S = 256, r = rng(23);
  const { ctx, tex } = makeCanvas(scene, 'tr_asphalt_tile', S, S);
  ctx.fillStyle = '#4b4f58';
  ctx.fillRect(0, 0, S, S);
  for (let i = 0; i < 30; i++) {
    const x = r() * S, y = r() * S, rad = 20 + r() * 50;
    wrapped(S, x, y, (X, Y) => radial(ctx, X, Y, rad, r() < 0.5 ? 'rgba(255,255,255,0.05)' : 'rgba(0,0,0,0.10)', 'rgba(0,0,0,0)'));
  }
  for (let i = 0; i < 3400; i++) {
    const x = r() * S, y = r() * S, a = 0.05 + r() * 0.16;
    ctx.fillStyle = r() < 0.55 ? `rgba(255,255,255,${a})` : `rgba(0,0,0,${a + 0.08})`;
    const sz = r() < 0.9 ? 1 : 2;
    wrapped(S, x, y, (X, Y) => ctx.fillRect(X, Y, sz, sz));
  }
  // faint aggregate streaks
  for (let i = 0; i < 40; i++) {
    const x = r() * S, y = r() * S, len = 6 + r() * 14;
    ctx.strokeStyle = `rgba(255,255,255,${0.04 + r() * 0.05})`;
    ctx.lineWidth = 1;
    wrapped(S, x, y, (X, Y) => { ctx.beginPath(); ctx.moveTo(X, Y); ctx.lineTo(X + len, Y + (r() - 0.5)); ctx.stroke(); });
  }
  tex.refresh();
  smooth(tex);
}

// ---------- props and overlays (drawn once, placed as images) ----------

function shadowEllipse(ctx: CanvasRenderingContext2D, x: number, y: number, rx: number, ry: number, a = 0.33): void {
  ctx.fillStyle = `rgba(0,0,0,${a})`;
  ctx.beginPath();
  ctx.ellipse(x, y, rx, ry, 0, 0, Math.PI * 2);
  ctx.fill();
}

function genTree(scene: Phaser.Scene, key: string, pal: string[], seed: number): void {
  const S = 112, c = S / 2, r = rng(seed);
  const { ctx, tex } = makeCanvas(scene, key, S, S);
  shadowEllipse(ctx, c + 9, c + 11, 42, 34, 0.35);
  // dark underside ring, then lighter crown blobs
  const blobs: { x: number; y: number; rad: number }[] = [{ x: c, y: c, rad: 34 }];
  for (let i = 0; i < 7; i++) {
    const a = (i / 7) * Math.PI * 2 + r() * 0.6;
    const d = 16 + r() * 10;
    blobs.push({ x: c + Math.cos(a) * d, y: c + Math.sin(a) * d, rad: 17 + r() * 8 });
  }
  for (const b of blobs) radial(ctx, b.x, b.y, b.rad + 2, pal[0], 'rgba(0,0,0,0)');
  for (const b of blobs) {
    const g = ctx.createRadialGradient(b.x - b.rad * 0.35, b.y - b.rad * 0.4, b.rad * 0.1, b.x, b.y, b.rad);
    g.addColorStop(0, pal[2]);
    g.addColorStop(0.65, pal[1]);
    g.addColorStop(1, pal[0]);
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(b.x, b.y, b.rad, 0, Math.PI * 2);
    ctx.fill();
  }
  for (let i = 0; i < 9; i++) {
    const b = blobs[1 + (i % 7)];
    ctx.fillStyle = `rgba(230,255,190,${0.25 + r() * 0.2})`;
    ctx.beginPath();
    ctx.arc(b.x - b.rad * 0.35 + r() * 4, b.y - b.rad * 0.4 + r() * 4, 2.2 + r() * 2, 0, Math.PI * 2);
    ctx.fill();
  }
  tex.refresh();
}

function genBush(scene: Phaser.Scene): void {
  const S = 72, c = S / 2, r = rng(41);
  const { ctx, tex } = makeCanvas(scene, 'tr_bush', S, S);
  shadowEllipse(ctx, c + 5, c + 6, 27, 22, 0.3);
  const pal = ['#2d6b26', '#4c9a3a', '#7cc257'];
  const blobs = [{ x: c, y: c, rad: 22 }, { x: c - 12, y: c + 4, rad: 14 }, { x: c + 11, y: c + 2, rad: 15 }, { x: c + 2, y: c - 10, rad: 13 }];
  for (const b of blobs) {
    const g = ctx.createRadialGradient(b.x - b.rad * 0.3, b.y - b.rad * 0.35, 1, b.x, b.y, b.rad);
    g.addColorStop(0, pal[2]);
    g.addColorStop(0.6, pal[1]);
    g.addColorStop(1, pal[0]);
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(b.x, b.y, b.rad, 0, Math.PI * 2);
    ctx.fill();
  }
  for (let i = 0; i < 6; i++) {
    ctx.fillStyle = `rgba(20,50,15,${0.35 + r() * 0.2})`;
    ctx.beginPath();
    ctx.arc(c - 18 + r() * 36, c - 14 + r() * 32, 1.5 + r() * 1.5, 0, Math.PI * 2);
    ctx.fill();
  }
  tex.refresh();
}

function genRock(scene: Phaser.Scene): void {
  const S = 72, c = S / 2, r = rng(53);
  const { ctx, tex } = makeCanvas(scene, 'tr_rock', S, S);
  shadowEllipse(ctx, c + 5, c + 7, 26, 18, 0.38);
  const pts: Pt[] = [];
  for (let i = 0; i < 9; i++) {
    const a = (i / 9) * Math.PI * 2;
    const rad = 18 + r() * 7;
    pts.push({ x: c + Math.cos(a) * rad, y: c + Math.sin(a) * rad * 0.8 });
  }
  ctx.beginPath();
  pts.forEach((p, i) => (i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y)));
  ctx.closePath();
  const g = ctx.createLinearGradient(c - 18, c - 16, c + 18, c + 16);
  g.addColorStop(0, '#b9bfc6');
  g.addColorStop(0.5, '#848b93');
  g.addColorStop(1, '#4e545c');
  ctx.fillStyle = g;
  ctx.fill();
  ctx.strokeStyle = '#3a3f45';
  ctx.lineWidth = 2;
  ctx.stroke();
  ctx.fillStyle = 'rgba(255,255,255,0.35)';
  ctx.beginPath();
  ctx.ellipse(c - 5, c - 6, 6, 3, -0.5, 0, Math.PI * 2);
  ctx.fill();
  tex.refresh();
}

function drawTyre(ctx: CanvasRenderingContext2D, x: number, y: number, rad: number): void {
  shadowEllipse(ctx, x + 3, y + 4, rad, rad, 0.35);
  ctx.fillStyle = '#17181b';
  ctx.beginPath();
  ctx.arc(x, y, rad, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = '#2f3237';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.arc(x, y, rad * 0.78, 0, Math.PI * 2);
  ctx.stroke();
  ctx.fillStyle = '#5b5f66';
  ctx.beginPath();
  ctx.arc(x, y, rad * 0.42, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = '#2a2d31';
  ctx.beginPath();
  ctx.arc(x, y, rad * 0.2, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = 'rgba(255,255,255,0.12)';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.arc(x, y, rad * 0.95, Math.PI * 1.1, Math.PI * 1.6);
  ctx.stroke();
}

function genTyreStack(scene: Phaser.Scene): void {
  const { ctx, tex } = makeCanvas(scene, 'tr_tyres', 84, 64);
  drawTyre(ctx, 26, 26, 17);
  drawTyre(ctx, 58, 30, 17);
  drawTyre(ctx, 40, 46, 17);
  tex.refresh();
}

/** Tyre wall segment (same footprint as the original barrier sprite, 210x62). */
function genTyreWall(scene: Phaser.Scene): void {
  const { ctx, tex } = makeCanvas(scene, 'tr_wall', 210, 62);
  for (let i = 0; i < 5; i++) {
    drawTyre(ctx, 24 + i * 40, 31 + (i % 2 ? 2 : -1), 22);
  }
  tex.refresh();
}

function genSmoke(scene: Phaser.Scene): void {
  const { ctx, tex } = makeCanvas(scene, 'tr_smoke', 64, 64);
  radial(ctx, 32, 32, 31, 'rgba(255,255,255,0.9)', 'rgba(255,255,255,0)');
  tex.refresh();
  smooth(tex);
}

function genSkid(scene: Phaser.Scene): void {
  const { ctx, tex } = makeCanvas(scene, 'tr_skid', 30, 14);
  ctx.fillStyle = 'rgba(10,10,12,0.8)';
  ctx.beginPath();
  ctx.ellipse(15, 7, 13, 4.6, 0, 0, Math.PI * 2);
  ctx.fill();
  tex.refresh();
}

function genBoostPad(scene: Phaser.Scene): void {
  const S = 64, c = S / 2;
  const { ctx, tex } = makeCanvas(scene, 'tr_boost', S, S);
  ctx.shadowColor = '#7cfc00';
  ctx.shadowBlur = 14;
  ctx.fillStyle = 'rgba(20,60,20,0.85)';
  ctx.beginPath();
  ctx.moveTo(8, 16);
  ctx.arcTo(8, 8, 16, 8, 8);
  ctx.lineTo(S - 16, 8);
  ctx.arcTo(S - 8, 8, S - 8, 16, 8);
  ctx.lineTo(S - 8, S - 16);
  ctx.arcTo(S - 8, S - 8, S - 16, S - 8, 8);
  ctx.lineTo(16, S - 8);
  ctx.arcTo(8, S - 8, 8, S - 16, 8);
  ctx.closePath();
  ctx.fill();
  ctx.shadowBlur = 0;
  ctx.lineWidth = 6;
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';
  for (const off of [6, -6]) {
    ctx.strokeStyle = off > 0 ? '#c8ff5a' : '#7cfc00';
    ctx.beginPath();
    ctx.moveTo(c - 13, c + 4 + off);
    ctx.lineTo(c, c - 9 + off);
    ctx.lineTo(c + 13, c + 4 + off);
    ctx.stroke();
  }
  tex.refresh();
  smooth(tex);
}

function genDot(scene: Phaser.Scene): void {
  const { ctx, tex } = makeCanvas(scene, 'tr_dot', 16, 16);
  ctx.fillStyle = '#ffffff';
  ctx.beginPath();
  ctx.arc(8, 8, 7, 0, Math.PI * 2);
  ctx.fill();
  tex.refresh();
}

/** Finish line: checker band across a horizontal road tile (rotated when the line is vertical). */
function genFinish(scene: Phaser.Scene): void {
  const S = 128;
  const { ctx, tex } = makeCanvas(scene, 'tr_finish', S, S);
  const sq = 16;
  for (let row = 0; row < S / sq; row++) {
    for (let col = 0; col < 2; col++) {
      ctx.fillStyle = (row + col) % 2 ? '#f2f2f2' : '#15161a';
      ctx.fillRect(48 + col * sq, row * sq, sq, sq);
    }
  }
  ctx.fillStyle = 'rgba(255,220,60,0.9)';
  ctx.fillRect(46, 0, 2, S);
  ctx.fillRect(80, 0, 2, S);
  tex.refresh();
}

/** Overhead start gantry: steel bar across the road with hazard ends and lights. */
function genGantry(scene: Phaser.Scene): void {
  const W = 40, H = 150;
  const { ctx, tex } = makeCanvas(scene, 'tr_gantry', W, H);
  shadowEllipse(ctx, W / 2 + 4, H / 2 + 5, 14, 70, 0.32);
  const g = ctx.createLinearGradient(12, 0, 28, 0);
  g.addColorStop(0, '#3d4450');
  g.addColorStop(0.5, '#6d7784');
  g.addColorStop(1, '#2f3640');
  ctx.fillStyle = g;
  ctx.fillRect(12, 4, 16, H - 8);
  ctx.strokeStyle = '#1b1f26';
  ctx.lineWidth = 2;
  ctx.strokeRect(12, 4, 16, H - 8);
  for (let y = 4; y < H - 4; y += 12) {
    ctx.fillStyle = (y / 12) % 2 ? 'rgba(255,205,40,0.9)' : 'rgba(20,20,20,0.9)';
    ctx.fillRect(12, y, 16, 6);
  }
  for (const y of [14, H - 14]) {
    ctx.fillStyle = y < H / 2 ? '#ff3b30' : '#7cfc00';
    ctx.beginPath();
    ctx.arc(20, y, 3.2, 0, Math.PI * 2);
    ctx.fill();
  }
  tex.refresh();
}

/** Generates every shared texture once per scene (idempotent; safe to call from each track). */
export function ensureArt(scene: Phaser.Scene): void {
  if (scene.textures.exists('tr_boost')) return;
  genGrass(scene);
  genAsphalt(scene);
  genTree(scene, 'tr_tree_0', ['#1f5a22', '#3f8a35', '#7cc35a'], 61);
  genTree(scene, 'tr_tree_1', ['#2a5f1c', '#5b9a2c', '#9bd45a'], 67);
  genTree(scene, 'tr_tree_2', ['#25502e', '#3c7450', '#6aa878'], 71);
  genBush(scene);
  genRock(scene);
  genTyreStack(scene);
  genTyreWall(scene);
  genSmoke(scene);
  genSkid(scene);
  genBoostPad(scene);
  genDot(scene);
  genFinish(scene);
  genGantry(scene);
}

// ---------- world layout ----------

export interface WorldSpec {
  key: string;
  cols: number;
  rows: number;
  tile: number;
  roadAt: (tx: number, ty: number) => boolean;
  loop: Pt[];
  seed: number;
}

/** Stand footprint: three grass tiles in row ty with road directly below them. */
export function findStand(spec: WorldSpec): { tx: number; ty: number } | null {
  const grass = (x: number, y: number) => x >= 0 && y >= 0 && x < spec.cols && y < spec.rows && !spec.roadAt(x, y);
  for (let ty = 0; ty < spec.rows - 1; ty++) {
    for (let tx = 0; tx + 2 < spec.cols; tx++) {
      if (grass(tx, ty) && grass(tx + 1, ty) && grass(tx + 2, ty) && spec.roadAt(tx, ty + 1) && spec.roadAt(tx + 1, ty + 1) && spec.roadAt(tx + 2, ty + 1)) {
        return { tx, ty };
      }
    }
  }
  return null;
}

function drawStand(ctx: CanvasRenderingContext2D, tile: number, tx: number, ty: number): void {
  const x = tx * tile + 10, y = ty * tile + 14, w = tile * 3 - 20, h = tile - 26;
  shadowEllipse(ctx, x + w / 2 + 6, y + h / 2 + 8, w / 2, h / 2 + 2, 0.3);
  // tiered seating, back row darkest
  const rows = 5;
  for (let i = 0; i < rows; i++) {
    const ry = y + (i * h) / rows;
    ctx.fillStyle = i % 2 ? '#7a828c' : '#919aa5';
    ctx.fillRect(x, ry, w, h / rows);
    for (let sx = x + 4; sx < x + w - 4; sx += 9) {
      const pal = ['#d64545', '#2f6fd6', '#f2c230', '#ffffff', '#3b9d5a', '#e07b2a'];
      ctx.fillStyle = pal[(sx * 7 + i * 3) % pal.length];
      ctx.globalAlpha = 0.85;
      ctx.fillRect(sx, ry + 3, 5, h / rows - 6);
      ctx.globalAlpha = 1;
    }
  }
  // roof: a darker canopy over the back half
  ctx.fillStyle = '#2b3139';
  ctx.fillRect(x - 3, y - 6, w + 6, 10);
  ctx.fillStyle = '#c63d3d';
  ctx.fillRect(x - 3, y - 6, w + 6, 3);
  ctx.strokeStyle = '#1d2228';
  ctx.lineWidth = 2;
  ctx.strokeRect(x, y, w, h);
}

/** Paints the whole circuit (grass, kerbs, asphalt, markings) into one canvas texture. */
export function paintWorld(scene: Phaser.Scene, spec: WorldSpec): Phaser.Textures.CanvasTexture {
  const W = spec.cols * spec.tile, H = spec.rows * spec.tile, T = spec.tile;
  const r = rng(spec.seed);
  const { ctx, tex } = makeCanvas(scene, spec.key, W, H);
  const grassTex = scene.textures.get('tr_grass_tile').getSourceImage() as HTMLImageElement | HTMLCanvasElement;
  const asphTex = scene.textures.get('tr_asphalt_tile').getSourceImage() as HTMLImageElement | HTMLCanvasElement;

  // 1. grass base with per-tile tonal variation
  ctx.fillStyle = ctx.createPattern(grassTex, 'repeat') || '#4f9440';
  ctx.fillRect(0, 0, W, H);
  for (let ty = 0; ty < spec.rows; ty++) {
    for (let tx = 0; tx < spec.cols; tx++) {
      if (spec.roadAt(tx, ty)) continue;
      const cx = tx * T + T / 2 + (r() - 0.5) * 40, cy = ty * T + T / 2 + (r() - 0.5) * 40;
      radial(ctx, cx, cy, T * (0.55 + r() * 0.35), r() < 0.5 ? `rgba(20,60,15,${0.05 + r() * 0.06})` : `rgba(200,240,140,${0.04 + r() * 0.05})`, 'rgba(0,0,0,0)');
    }
  }

  const loop = spec.loop;
  const path = (width: number, style: string | CanvasPattern, dash: number[] = []) => {
    if (loop.length < 2) return;
    ctx.save();
    ctx.beginPath();
    ctx.moveTo(loop[0].x, loop[0].y);
    for (let i = 1; i < loop.length; i++) ctx.lineTo(loop[i].x, loop[i].y);
    ctx.lineWidth = width;
    ctx.lineJoin = 'round';
    ctx.lineCap = dash.length ? 'butt' : 'round';
    ctx.strokeStyle = style;
    ctx.setLineDash(dash);
    ctx.stroke();
    ctx.restore();
  };

  // 2. drop shadow of the road onto the grass
  path(T + 26, 'rgba(0,0,0,0.22)');
  // 3. kerbs: white ring with red dashes, then asphalt covers the middle
  path(T + 18, '#f4f4f4');
  path(T + 18, '#d8262e', [12, 12]);
  path(T, ctx.createPattern(asphTex, 'repeat') || '#4b4f58');

  // 4. white edge lines: a thin white ring just inside each kerb
  path(T - 14, '#ffffff');
  path(T - 22, ctx.createPattern(asphTex, 'repeat') || '#4b4f58');
  // centre dashes
  path(3, 'rgba(255,255,255,0.85)', [34, 26]);

  // 5. road tiles the loop missed (defensive: keeps every road tile painted)
  const onLoop = new Set<string>();
  for (const p of loop) onLoop.add(`${Math.floor(p.x / T)},${Math.floor(p.y / T)}`);
  for (let ty = 0; ty < spec.rows; ty++) {
    for (let tx = 0; tx < spec.cols; tx++) {
      if (!spec.roadAt(tx, ty) || onLoop.has(`${tx},${ty}`)) continue;
      ctx.fillStyle = ctx.createPattern(asphTex, 'repeat') || '#4b4f58';
      ctx.fillRect(tx * T, ty * T, T, T);
    }
  }

  // 6. tyre marks where the loop turns (braking and drift lines)
  for (let i = 1; i < loop.length - 2; i++) {
    const a = loop[i - 1], b = loop[i], c = loop[i + 1];
    const d1x = b.x - a.x, d1y = b.y - a.y, d2x = c.x - b.x, d2y = c.y - b.y;
    const l1 = Math.hypot(d1x, d1y) || 1, l2 = Math.hypot(d2x, d2y) || 1;
    const turn = (d1x * d2x + d1y * d2y) / (l1 * l2);
    if (turn > 0.85 || r() > 0.7) continue;
    const ux = d2x / l2, uy = d2y / l2;
    for (const side of [-1, 1]) {
      const px = -uy * side * 22, py = ux * side * 22;
      ctx.strokeStyle = `rgba(10,10,12,${0.16 + r() * 0.1})`;
      ctx.lineWidth = 4 + r() * 2;
      ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.moveTo(b.x + px - ux * 26, b.y + py - uy * 26);
      ctx.lineTo(b.x + px + ux * 4, b.y + py + uy * 4);
      ctx.stroke();
    }
  }

  // 7. grandstand (drawn into the ground so cars drive under it on the outside)
  const stand = findStand(spec);
  if (stand) drawStand(ctx, T, stand.tx, stand.ty);

  tex.refresh();
  smooth(tex);
  return tex;
}

/** Returns the set of tile keys occupied by the grandstand footprint. */
export function standTiles(spec: WorldSpec): Set<string> {
  const out = new Set<string>();
  const s = findStand(spec);
  if (s) for (let i = 0; i < 3; i++) out.add(`${s.tx + i},${s.ty}`);
  return out;
}

/** Downscaled minimap picture of the painted world. */
export function paintMinimap(scene: Phaser.Scene, key: string, world: Phaser.Textures.CanvasTexture, W: number, H: number, w: number, h: number): Phaser.Textures.CanvasTexture {
  const { ctx, tex } = makeCanvas(scene, key, w, h);
  const src = world.getSourceImage() as HTMLCanvasElement;
  ctx.fillStyle = '#2c5a22';
  ctx.fillRect(0, 0, w, h);
  ctx.imageSmoothingEnabled = true;
  ctx.drawImage(src, 0, 0, W, H, 0, 0, w, h);
  tex.refresh();
  return tex;
}

/** Places the off-track decoration (trees, bushes, rocks, tyre stacks) on grass tiles. */
export function placeProps(scene: Phaser.Scene, spec: WorldSpec, blocked: Set<string>, depth: number): Phaser.GameObjects.Image[] {
  const r = rng(spec.seed ^ 0x9e3779b9);
  const out: Phaser.GameObjects.Image[] = [];
  const T = spec.tile;
  const grass = (x: number, y: number) => x >= 0 && y >= 0 && x < spec.cols && y < spec.rows && !spec.roadAt(x, y);
  const roadNear = (x: number, y: number, n: number) => {
    for (let dy = -n; dy <= n; dy++) for (let dx = -n; dx <= n; dx++) {
      if (dx === 0 && dy === 0) continue;
      if (spec.roadAt(x + dx, y + dy)) return true;
    }
    return false;
  };
  for (let ty = 0; ty < spec.rows; ty++) {
    for (let tx = 0; tx < spec.cols; tx++) {
      if (!grass(tx, ty) || blocked.has(`${tx},${ty}`)) continue;
      // Tiles touching the road in a straight line carry the tyre walls already.
      const edge = spec.roadAt(tx - 1, ty) || spec.roadAt(tx + 1, ty) || spec.roadAt(tx, ty - 1) || spec.roadAt(tx, ty + 1);
      if (edge) continue;
      const jx = (r() - 0.5) * T * 0.5, jy = (r() - 0.5) * T * 0.5;
      const x = tx * T + T / 2 + jx, y = ty * T + T / 2 + jy;
      const nearDiag = roadNear(tx, ty, 1);
      const far = roadNear(tx, ty, 2);
      let key: string | null = null, scale = 1;
      const roll = r();
      if (nearDiag) {
        if (roll < 0.16) { key = 'tr_bush'; scale = 0.85; }
        else if (roll < 0.22) { key = 'tr_rock'; scale = 0.8; }
      } else if (far && roll < 0.34) {
        key = ['tr_tree_0', 'tr_tree_1', 'tr_tree_2'][Math.floor(r() * 3)];
        scale = 0.62 + r() * 0.18;
      } else if (roll < 0.2) {
        key = 'tr_bush'; scale = 0.9 + r() * 0.3;
      } else if (roll < 0.23) {
        key = 'tr_rock'; scale = 0.8 + r() * 0.4;
      }
      if (!key) continue;
      const img = scene.add.image(x, y, key).setScale(scale).setDepth(depth);
      img.setRotation(r() * Math.PI * 2 * (key.startsWith('tr_tree') ? 0.1 : 1));
      out.push(img);
    }
  }
  // Tyre stacks sitting at a few corners of the kerb.
  for (let ty = 0; ty < spec.rows; ty++) {
    for (let tx = 0; tx < spec.cols; tx++) {
      if (!grass(tx, ty) || blocked.has(`${tx},${ty}`) || !roadNear(tx, ty, 1)) continue;
      if (r() > 0.05) continue;
      const img = scene.add.image(tx * T + T / 2, ty * T + T / 2 + 22, 'tr_tyres').setDepth(depth + 0.5).setScale(0.9);
      out.push(img);
    }
  }
  return out;
}
