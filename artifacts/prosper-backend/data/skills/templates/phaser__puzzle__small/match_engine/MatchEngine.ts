import Phaser from 'phaser';
import { BoardSystem, TileColor } from '../board_system/BoardSystem';

export type SpecialType = 'none' | 'blaster_row' | 'blaster_col' | 'color_bomb' | 'line_bomb';

export interface MatchInfo {
  cells: [number, number][];
  color: TileColor;
  length: number;
  special: SpecialType;
}

export interface MatchEngineOptions {
  board: BoardSystem;
}

export class MatchEngine {
  readonly board: BoardSystem;
  private readonly scene: Phaser.Scene;
  score: number;
  combo: number;
  private comboTimer: Phaser.Time.TimerEvent | null;

  constructor(scene: Phaser.Scene, options: MatchEngineOptions) {
    this.scene = scene;
    this.board = options.board;
    this.score = 0;
    this.combo = 0;
    this.comboTimer = null;
  }

  classify(cells: [number, number][], color: TileColor): SpecialType {
    if (cells.length >= 5) return 'line_bomb';
    if (cells.length === 4) return 'blaster_row';
    if (cells.length === 3 && this.isLOrT(cells)) return 'color_bomb';
    return 'none';
  }

  private isLOrT(cells: [number, number][]): boolean {
    const xs = [...new Set(cells.map(c => c[0]))];
    const ys = [...new Set(cells.map(c => c[1]))];
    if (xs.length === 2 && ys.length === 3) {
      const counts = xs.map(x => cells.filter(c => c[0] === x).length);
      return (counts[0] === 2 && counts[1] === 1) || (counts[0] === 1 && counts[1] === 2);
    }
    if (ys.length === 2 && xs.length === 3) {
      const counts = ys.map(y => cells.filter(c => c[1] === y).length);
      return (counts[0] === 2 && counts[1] === 1) || (counts[0] === 1 && counts[1] === 2);
    }
    return false;
  }

  scoreMatch(match: MatchInfo): number {
    let base = match.length * 10;
    if (match.special === 'line_bomb') base = 100;
    else if (match.special === 'color_bomb') base = 80;
    else if (match.special === 'blaster_row') base = 40;
    const multiplier = 1 + this.combo * 0.1;
    return Math.round(base * multiplier);
  }

  bumpCombo(): void {
    if (this.comboTimer) this.comboTimer.remove(false);
    this.combo = Math.min(this.combo + 1, 8);
    this.comboTimer = this.scene.time.delayedCall(1500, () => { this.combo = 0; this.comboTimer = null; });
  }

  resetCombo(): void {
    if (this.comboTimer) { this.comboTimer.remove(false); this.comboTimer = null; }
    this.combo = 0;
  }

  addScore(points: number): void {
    this.score += points;
  }

  getScore(): number {
    return this.score;
  }

  reset(): void {
    this.score = 0;
    this.resetCombo();
  }

  update(): void {}
}

export default MatchEngine;
