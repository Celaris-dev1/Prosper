import './phaser-shim.js'; // Ensure Phaser is on the window
import { Game } from './Game.js';

const game = new Game();
document.body.appendChild(game.view.dom);