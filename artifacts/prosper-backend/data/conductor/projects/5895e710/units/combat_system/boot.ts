import { Game } from './scenes/GameScene';

document.addEventListener('DOMContentLoaded', () => {
    const game = new Game();
    game.boot();
});