// Tower-level templates for the extra_levels scaler (seed structure format).
// Rows copy the seed's own towers verbatim: (offset from base, piece) pairs
// taken from its 1-, 2- and 3-platform towers. Nothing spawns overlapped.
export type Mat = 'wood' | 'stone' | 'glass';
export type Piece = 'square' | 'plank' | 'plank_large' | 'post';
export type Variant = 'green' | 'pink' | 'beige' | 'blue';
export interface BlockDef { x: number; y: number; piece: Piece; material: Mat; }
export interface EnemyDef { x: number; y: number; variant?: Variant; }
export interface LevelDef { blocks: BlockDef[]; enemies: EnemyDef[] }

const HALF = 80;
const BASE_Y = 505;

// [yOffset, kind] — the seed's row rhythm (posts hug each plank, platforms
// cap each storey). A bay takes the first `rows` entries. Valid heights end
// on a platform (6, 9) or posts standing on a platform (10); a bay must never
// end on an unsupported plank (it catapults when the stack settles).
const ROWS: Array<[number, 'sq3' | 'posts' | 'plank' | 'sq2']> = [
  [0, 'sq3'], [-60, 'posts'], [-113, 'plank'], [-120, 'posts'], [-173, 'plank'],
  [-226, 'sq2'], [-279, 'posts'], [-332, 'plank'], [-385, 'sq2'],
  [-438, 'posts'], [-491, 'plank'],
];

function bay(blocks: BlockDef[], cx: number, mat: Mat, cap: Mat, rows: number): void {
  const n = Math.max(1, Math.min(ROWS.length - 1, Math.floor(rows)));
  for (let i = 0; i < n; i++) {
    const [off, kind] = ROWS[i];
    const y = BASE_Y + off;
    const m = i >= n - 3 ? cap : mat;
    if (kind === 'sq3') {
      blocks.push(
        { x: cx - HALF, y, piece: 'square', material: m },
        { x: cx, y, piece: 'square', material: m },
        { x: cx + HALF, y, piece: 'square', material: m },
      );
    } else if (kind === 'sq2') {
      blocks.push(
        { x: cx - HALF, y, piece: 'square', material: m },
        { x: cx + HALF, y, piece: 'square', material: m },
      );
    } else if (kind === 'posts') {
      blocks.push(
        { x: cx - HALF, y, piece: 'post', material: m },
        { x: cx + HALF, y, piece: 'post', material: m },
      );
    } else {
      blocks.push({ x: cx, y, piece: 'plank', material: m });
    }
  }
}

// Enemy perched on a row surface (plank or platform), like the seed.
function perch(enemies: EnemyDef[], cx: number, surfaceY: number, v: Variant): void {
  enemies.push({ x: cx, y: surfaceY - 45, variant: v });
}

function twin(cx1: number, cx2: number, m1: Mat, m2: Mat, cap: Mat, r: number): LevelDef {
  const blocks: BlockDef[] = [];
  const enemies: EnemyDef[] = [];
  bay(blocks, cx1, m1, cap, r);
  bay(blocks, cx2, m2, cap, r);
  perch(enemies, cx1, BASE_Y - 113, 'green');
  perch(enemies, cx2, BASE_Y - 113, 'pink');
  perch(enemies, cx1, BASE_Y + ROWS[Math.min(r, ROWS.length) - 1][0], 'beige');
  return { blocks, enemies };
}

// L6 Twin Peaks: two stone towers, wood caps, plus a ground target.
function l6(): LevelDef {
  const lv = twin(470, 710, 'stone', 'stone', 'wood', 6);
  lv.enemies.push({ x: 590, y: 478, variant: 'blue' });
  return lv;
}

// L7 Glass Spire: tall glass-capped spire plus a low wooden side tower.
function l7(): LevelDef {
  const blocks: BlockDef[] = [];
  const enemies: EnemyDef[] = [];
  bay(blocks, 620, 'stone', 'glass', 9);
  bay(blocks, 830, 'wood', 'wood', 6);
  perch(enemies, 620, BASE_Y - 113, 'green');
  perch(enemies, 620, BASE_Y - 332, 'pink');
  perch(enemies, 620, BASE_Y - 385, 'beige');
  perch(enemies, 830, BASE_Y - 113, 'blue');
  return { blocks, enemies };
}

// L8 Stone Keep: twin two-platform stone fortress with glass crowns.
function l8(): LevelDef {
  const lv = twin(470, 710, 'stone', 'stone', 'glass', 9);
  perch(lv.enemies, 710, BASE_Y - 385, 'pink');
  perch(lv.enemies, 470, BASE_Y - 332, 'blue');
  return lv;
}

// L9 Triple Threat: three mixed single-platform towers.
function l9(): LevelDef {
  const blocks: BlockDef[] = [];
  const enemies: EnemyDef[] = [];
  bay(blocks, 420, 'stone', 'wood', 6);
  bay(blocks, 600, 'wood', 'glass', 6);
  bay(blocks, 780, 'stone', 'glass', 6);
  perch(enemies, 420, BASE_Y - 113, 'green');
  perch(enemies, 600, BASE_Y - 113, 'pink');
  perch(enemies, 780, BASE_Y - 113, 'beige');
  perch(enemies, 600, BASE_Y - 226, 'blue');
  enemies.push({ x: 510, y: 478, variant: 'green' });
  return { blocks, enemies };
}

// L10 Sky Palace: tallest spire plus a glass side tower.
function l10(): LevelDef {
  const blocks: BlockDef[] = [];
  const enemies: EnemyDef[] = [];
  bay(blocks, 540, 'stone', 'glass', 10);
  bay(blocks, 780, 'wood', 'glass', 9);
  perch(enemies, 540, BASE_Y - 113, 'green');
  perch(enemies, 540, BASE_Y - 173, 'pink');
  perch(enemies, 540, BASE_Y - 332, 'blue');
  perch(enemies, 540, BASE_Y - 385, 'beige');
  perch(enemies, 780, BASE_Y - 113, 'green');
  perch(enemies, 780, BASE_Y - 332, 'pink');
  return { blocks, enemies };
}

// L11 The Citadel: three two-platform stone bays, six targets.
function l11(): LevelDef {
  const blocks: BlockDef[] = [];
  const enemies: EnemyDef[] = [];
  const vs: Variant[] = ['green', 'pink', 'beige', 'blue', 'green', 'pink'];
  let k = 0;
  for (const cx of [420, 600, 780]) {
    bay(blocks, cx, 'stone', 'wood', 9);
    perch(enemies, cx, BASE_Y - 113, vs[k++ % vs.length]);
    perch(enemies, cx, BASE_Y - 385, vs[k++ % vs.length]);
  }
  return { blocks, enemies };
}

// L12 King's Perch: tallest keep flanked by wooden outposts.
function l12(): LevelDef {
  const blocks: BlockDef[] = [];
  const enemies: EnemyDef[] = [];
  bay(blocks, 600, 'stone', 'glass', 10);
  bay(blocks, 400, 'wood', 'wood', 6);
  bay(blocks, 800, 'wood', 'wood', 6);
  perch(enemies, 400, BASE_Y - 113, 'beige');
  perch(enemies, 800, BASE_Y - 113, 'blue');
  perch(enemies, 600, BASE_Y - 113, 'green');
  perch(enemies, 600, BASE_Y - 173, 'pink');
  perch(enemies, 600, BASE_Y - 332, 'blue');
  perch(enemies, 600, BASE_Y - 385, 'green');
  enemies.push({ x: 690, y: 478, variant: 'pink' });
  return { blocks, enemies };
}

const BUILDERS = [l6, l7, l8, l9, l10, l11, l12];

export function buildExtraLevels(count: number): LevelDef[] {
  const n = Math.max(0, Math.min(BUILDERS.length, Math.floor(count)));
  const out: LevelDef[] = [];
  for (let i = 0; i < n; i++) {
    try { out.push(BUILDERS[i]()); } catch { /* skip broken template */ }
  }
  return out;
}
