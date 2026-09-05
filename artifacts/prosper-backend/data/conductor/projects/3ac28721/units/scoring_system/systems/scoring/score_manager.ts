import { ScoreEvents } from './events';

const MAX_SCORE = 999999; // cap to prevent overflow
const DEBOUNCE_MS = 100; // debounce rapid coin collection

export class ScoreManager {
  private score: number = 0;
  private events: ScoreEvents;
  private lastCoinTime: number = 0;

  constructor(events: ScoreEvents) {
    this.events = events;
  }

  getScore(): number {
    return this.score;
  }

  addScore(increment: number, timestamp: number = Date.now()): boolean {
    // Validate non-negative integer
    if (!Number.isInteger(increment) || increment < 0) {
      console.warn('Invalid score increment:', increment);
      return false;
    }
    // Debounce rapid coin collection (e.g., same coin picked twice)
    if (timestamp - this.lastCoinTime < DEBOUNCE_MS) {
      return false;
    }
    this.lastCoinTime = timestamp;
    const newScore = this.score + increment;
    if (newScore > MAX_SCORE) {
      this.score = MAX_SCORE;
    } else {
      this.score = newScore;
    }
    this.events.emit('scoreChanged', { score: this.score });
    return true;
  }

  reset(): void {
    this.score = 0;
    this.lastCoinTime = 0;
    this.events.emit('scoreChanged', { score: this.score });
  }
}