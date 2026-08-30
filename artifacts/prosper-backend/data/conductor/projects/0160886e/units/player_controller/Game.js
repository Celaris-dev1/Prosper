// Core game logic and shared state.
class Game {
    constructor() {
        this.score = 0;
        this.playerHealth = 100;
        this.currentScene = null;
    }

    setScene(scene) {
        this.currentScene = scene;
    }

    addScore(points) {
        this.score += points;
        if (this.currentScene) {
            this.currentScene.events.emit('score-updated', this.score);
        }
    }

    damagePlayer(amount) {
        this.playerHealth -= amount;
        if (this.playerHealth <= 0) {
            this.playerHealth = 0;
            if (this.currentScene) {
                this.currentScene.events.emit('player-dead');
            }
        }
    }
}

// Singleton instance for the whole game.
window.Game = new Game();