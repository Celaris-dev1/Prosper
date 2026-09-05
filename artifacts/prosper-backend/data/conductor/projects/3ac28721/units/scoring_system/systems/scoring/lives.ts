import { ScoreEvents } from './events';

export class LivesManager {
  private lives: number;
  private maxLives: number;
  private events: ScoreEvents;

  constructor(initialLives: number, maxLives: number, events: ScoreEvents) {
    this.lives = initialLives;
    this.maxLives = maxLives;
    this.events = events;
  }

  getLives(): number {
    return this.lives;
  }

  loseLife(): void {
    if (this.lives > 0) {
      this.lives--;
      this.events.emit('livesChanged', { lives: this.lives });
      if (this.lives === 0) {
        this.events.emit('gameOver', {});
      }
    }
  }

  gainLife(): void {
    if (this.lives < this.maxLives) {
      this.lives++;
      this.events.emit('livesChanged', { lives: this.lives });
    }
  }

  reset(): void {
    this.lives = this.maxLives;
    this.events.emit('livesChanged', { lives: this.lives });
  }
}