import { ScoreEvents } from './events';

export interface ScoreUI {
  updateScore(score: number): void;
  updateLives(lives: number): void;
  showGameOver(): void;
}

export class ScoreUIUpdater {
  private ui: ScoreUI;
  private events: ScoreEvents;

  constructor(ui: ScoreUI, events: ScoreEvents) {
    this.ui = ui;
    this.events = events;
    this.events.on('scoreChanged', (data) => this.ui.updateScore(data.score));
    this.events.on('livesChanged', (data) => this.ui.updateLives(data.lives));
    this.events.on('gameOver', () => this.ui.showGameOver());
  }
}