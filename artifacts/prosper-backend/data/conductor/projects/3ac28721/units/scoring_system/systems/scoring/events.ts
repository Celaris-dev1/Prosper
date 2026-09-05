export type ScoreEvent = 'scoreChanged' | 'livesChanged' | 'gameOver';
export type ScoreListener = (data: any) => void;

export class ScoreEvents {
  private listeners: Map<ScoreEvent, ScoreListener[]> = new Map();

  on(event: ScoreEvent, listener: ScoreListener): void {
    if (!this.listeners.has(event)) {
      this.listeners.set(event, []);
    }
    this.listeners.get(event)!.push(listener);
  }

  off(event: ScoreEvent, listener: ScoreListener): void {
    const arr = this.listeners.get(event);
    if (arr) {
      const idx = arr.indexOf(listener);
      if (idx !== -1) arr.splice(idx, 1);
    }
  }

  emit(event: ScoreEvent, data?: any): void {
    const arr = this.listeners.get(event);
    if (arr) {
      arr.slice().forEach(l => l(data));
    }
  }
}