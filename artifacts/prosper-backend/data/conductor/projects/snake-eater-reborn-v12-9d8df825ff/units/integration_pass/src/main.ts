import { createGame } from './integration';

// Entry point for the game
const game = createGame();

// Optional: expose for debugging
(window as any).game = game;