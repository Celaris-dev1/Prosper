import { formatNumber, HUD_COLORS, HUD_DEPTH, HUD_LAYOUT } from './constants';

export interface ScoreTextLike {
  setDepth(depth: number): this;
  setText(text: string): this;
  setX(x: number): this;
  setY(y: number): this;
}

export class ScoreDisplay {
  private text: ScoreTextLike;
  private score: number;

  constructor(text: ScoreTextLike) {
    this.text = text;
    this.score = 0;
    this.text.setDepth(HUD_DEPTH.text);
    this.text.setX(HUD_LAYOUT.scoreX);
    this.text.setY(HUD_LAYOUT.scoreY);
    this.render();
  }

  add(points: number): void {
    if (points > 0) {
      this.score += points;
    }
    this.render();
  }

  set(points: number): void {
    this.score = points >= 0 ? Math.floor(points) : 0;
    this.render();
  }

  get(): number {
    return this.score;
  }

  reset(): void {
    this.score = 0;
    this.render();
  }

  private render(): void {
    this.text.setText('SCORE: ' + formatNumber(this.score));
  }
}

export function createScoreTextStyle(): Record<string, unknown> {
  return {
    fontFamily: 'monospace',
    fontSize: '20px',
    color: HUD_COLORS.score,
  };
}