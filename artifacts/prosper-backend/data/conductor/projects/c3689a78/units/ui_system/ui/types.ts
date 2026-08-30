export interface PlayerState {
  id: string;
  name: string;
  health: number;
  maxHealth: number;
  score: number;
  coins: number;
  isAlive: boolean;
}

export interface GameState {
  players: PlayerState[];
  level: number;
  isPaused: boolean;
  isGameOver: boolean;
  timeRemaining: number;
}

export interface UIComponent {
  render(): HTMLElement;
  update(state: GameState): void;
}