import Phaser from 'phaser';
import { gameConfig } from './config';

// Entry point for the Fruit Catch v2 game.
// Initializes the Phaser game with the shared configuration.
const game = new Phaser.Game(gameConfig);

export default game;