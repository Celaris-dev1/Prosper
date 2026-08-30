import Phaser from 'phaser';
import { INITIAL_SCORE, MAX_SCORE, SCORE_INCREMENT } from './constants';
import { SCORE_LEFT_UPDATED, SCORE_RIGHT_UPDATED, SCORE_RESET, BALL_RESET_REQUESTED } from './events';

export class ScoreSystem {
  private leftScore: number;
  private rightScore: number;
  private maxScore: number;
  private eventEmitter: Phaser.Events.EventEmitter;

  constructor(maxScore: number = MAX_SCORE) {
    this.leftScore = INITIAL_SCORE;
    this.rightScore = INITIAL_SCORE;
    this.maxScore = maxScore;
    this.eventEmitter = new Phaser.Events.EventEmitter();
  }

  getLeftScore(): number {
    return this.leftScore;
  }

  getRightScore(): number {
    return this.rightScore;
  }

  getScores(): { left: number; right: number } {
    return { left: this.leftScore, right: this.rightScore };
  }

  incrementLeft(): void {
    if (this.leftScore < this.maxScore) {
      this.leftScore += SCORE_INCREMENT;
      this.eventEmitter.emit(SCORE_LEFT_UPDATED, this.leftScore);
      this.eventEmitter.emit(BALL_RESET_REQUESTED);
    }
  }

  incrementRight(): void {
    if (this.rightScore < this.maxScore) {
      this.rightScore += SCORE_INCREMENT;
      this.eventEmitter.emit(SCORE_RIGHT_UPDATED, this.rightScore);
      this.eventEmitter.emit(BALL_RESET_REQUESTED);
    }
  }

  reset(): void {
    this.leftScore = INITIAL_SCORE;
    this.rightScore = INITIAL_SCORE;
    this.eventEmitter.emit(SCORE_RESET);
  }

  on(event: string, listener: (...args: any[]) => void): void {
    this.eventEmitter.on(event, listener);
  }

  off(event: string, listener: (...args: any[]) => void): void {
    this.eventEmitter.off(event, listener);
  }
}