import { COIN_VALUE } from './constants';

export class ScoreStore {
  private static instance: ScoreStore;
  private score: number = 0;
  private listeners: Array<(score: number) => void> = [];

  private constructor() {}

  static getInstance(): ScoreStore {
    if (!ScoreStore.instance) {
      ScoreStore.instance = new ScoreStore();
    }
    return ScoreStore.instance;
  }

  addCoins(amount: number): void {
    this.score += amount * COIN_VALUE;
    this.notify();
  }

  getScore(): number {
    return this.score;
  }

  reset(): void {
    this.score = 0;
    this.notify();
  }

  subscribe(listener: (score: number) => void): () => void {
    this.listeners.push(listener);
    return () => {
      this.listeners = this.listeners.filter(l => l !== listener);
    };
  }

  private notify(): void {
    this.listeners.forEach(listener => listener(this.score));
  }
}