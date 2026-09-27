import Phaser from 'phaser';

export type TileColor = 'blue' | 'green' | 'grey' | 'purple' | 'red' | 'yellow';

export interface BoardSystemOptions {
  cols?: number;
  rows?: number;
  colors?: TileColor[];
  tileSize?: number;
  originX?: number;
  originY?: number;
}

export interface Cell {
  x: number;
  y: number;
  color: TileColor | null;
}

export class BoardSystem {
  readonly cols: number;
  readonly rows: number;
  readonly colors: TileColor[];
  readonly tileSize: number;
  readonly originX: number;
  readonly originY: number;

  constructor(options: BoardSystemOptions = {}) {
    this.cols = options.cols ?? 8;
    this.rows = options.rows ?? 8;
    this.colors = options.colors ?? ['blue', 'green', 'grey', 'purple', 'red', 'yellow'];
    this.tileSize = options.tileSize ?? 48;
    this.originX = options.originX ?? 96;
    this.originY = options.originY ?? 40;
  }

  randomColor(): TileColor {
    return Phaser.Utils.Array.GetRandom(this.colors);
  }

  textureFor(color: TileColor): string {
    return 'tile_' + color;
  }

  cellToPixel(x: number, y: number): { x: number; y: number } {
    return {
      x: this.originX + x * this.tileSize + this.tileSize / 2,
      y: this.originY + y * this.tileSize + this.tileSize / 2,
    };
  }

  pixelToCell(px: number, py: number): { x: number; y: number } {
    return {
      x: Math.round((px - this.originX - this.tileSize / 2) / this.tileSize),
      y: Math.round((py - this.originY - this.tileSize / 2) / this.tileSize),
    };
  }

  isAdjacentTo(x1: number, y1: number, x2: number, y2: number): boolean {
    const dx = Math.abs(x1 - x2);
    const dy = Math.abs(y1 - y2);
    return (dx === 1 && dy === 0) || (dx === 0 && dy === 1);
  }

  findMatches(grid: (TileColor | null)[][]): { cells: [number, number][]; color: TileColor; length: number }[] {
    const matches: { cells: [number, number][]; color: TileColor; length: number }[] = [];
    const seen = new Set<string>();
    const rows = grid.length;
    const cols = grid[0]?.length ?? 0;
    const mark = (x: number, y: number): boolean => {
      const k = x + ',' + y;
      if (seen.has(k)) return false;
      seen.add(k);
      return true;
    };
    for (let y = 0; y < rows; y++) {
      let run: [number, number][] = [];
      let runColor: TileColor | null = null;
      for (let x = 0; x < cols; x++) {
        const c = grid[y][x];
        if (c && c === runColor && mark(x, y)) {
          run.push([x, y]);
        } else {
          if (run.length >= 3) matches.push({ cells: [...run], color: runColor!, length: run.length });
          run = [];
          runColor = null;
          if (c && mark(x, y)) {
            runColor = c;
            run = [[x, y]];
          }
        }
      }
      if (run.length >= 3) matches.push({ cells: [...run], color: runColor!, length: run.length });
    }
    seen.clear();
    for (let x = 0; x < cols; x++) {
      let run: [number, number][] = [];
      let runColor: TileColor | null = null;
      for (let y = 0; y < rows; y++) {
        const c = grid[y][x];
        if (c && c === runColor && mark(x, y)) {
          run.push([x, y]);
        } else {
          if (run.length >= 3) matches.push({ cells: [...run], color: runColor!, length: run.length });
          run = [];
          runColor = null;
          if (c && mark(x, y)) {
            runColor = c;
            run = [[x, y]];
          }
        }
      }
      if (run.length >= 3) matches.push({ cells: [...run], color: runColor!, length: run.length });
    }
    return matches;
  }

  hasLegalMove(grid: (TileColor | null)[][]): boolean {
    const rows = grid.length;
    const cols = grid[0]?.length ?? 0;
    for (let y = 0; y < rows; y++) {
      for (let x = 0; x < cols; x++) {
        const c = grid[y][x];
        if (!c) continue;
        for (const [dx, dy] of [[-1, 0], [1, 0], [0, -1], [0, 1]] as const) {
          const nx = x + dx, ny = y + dy;
          if (nx < 0 || nx >= cols || ny < 0 || ny >= rows) continue;
          const nc = grid[ny][nx];
          if (!nc || nc === c) continue;
          const tmp = grid[y][x];
          grid[y][x] = grid[ny][nx];
          grid[ny][nx] = tmp;
          const ok = this.findMatches(grid).length > 0;
          grid[y][x] = tmp;
          grid[ny][nx] = tmp;
          if (ok) return true;
        }
      }
    }
    return false;
  }

  shuffleColors(grid: (TileColor | null)[][]): void {
    const colors: TileColor[] = [];
    for (let y = 0; y < grid.length; y++) {
      for (let x = 0; x < grid[y].length; x++) {
        if (grid[y][x]) colors.push(grid[y][x]!);
      }
    }
    Phaser.Utils.Array.Shuffle(colors);
    let i = 0;
    for (let y = 0; y < grid.length; y++) {
      for (let x = 0; x < grid[y].length; x++) {
        if (grid[y][x] !== null) {
          grid[y][x] = colors[i++] ?? null;
        }
      }
    }
  }

  createFreshGrid(): (TileColor | null)[][] {
    const g: (TileColor | null)[][] = [];
    for (let y = 0; y < this.rows; y++) {
      const row: (TileColor | null)[] = [];
      for (let x = 0; x < this.cols; x++) row.push(this.randomColor());
      g.push(row);
    }
    let tries = 0;
    while (this.findMatches(g).length > 0 && tries < 200) {
      for (let y = 0; y < this.rows; y++)
        for (let x = 0; x < this.cols; x++)
          g[y][x] = this.randomColor();
      tries++;
    }
    return g;
  }

  update(): void {}
}

export default BoardSystem;
