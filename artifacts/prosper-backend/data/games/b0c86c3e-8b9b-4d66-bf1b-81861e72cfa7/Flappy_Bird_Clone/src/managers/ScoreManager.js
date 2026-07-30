import { Constants } from '../utils/Constants.js';

export class ScoreManager {
    constructor() {
        this.currentScore = 0;
        this.highScore = this.loadHighScore();
        this.listeners = [];
    }

    incrementScore() {
        this.currentScore++;
        this.notifyListeners();
    }

    getCurrentScore() {
        return this.currentScore;
    }

    getHighScore() {
        return this.highScore;
    }

    saveHighScore() {
        if (this.currentScore > this.highScore) {
            this.highScore = this.currentScore;
            localStorage.setItem(Constants.HIGH_SCORE_KEY, this.highScore.toString());
        }
    }

    loadHighScore() {
        const stored = localStorage.getItem(Constants.HIGH_SCORE_KEY);
        return stored ? parseInt(stored, 10) : 0;
    }

    resetScore() {
        this.currentScore = 0;
    }

    onScoreChanged(callback) {
        this.listeners.push(callback);
    }

    notifyListeners() {
        this.listeners.forEach(callback => callback(this.currentScore));
    }

    static getHighScore() {
        const stored = localStorage.getItem(Constants.HIGH_SCORE_KEY);
        return stored ? parseInt(stored, 10) : 0;
    }

    static getCurrentScore() {
        return window.__currentScore || 0;
    }

    static setGlobalScore(score) {
        window.__currentScore = score;
    }

    static resetScore() {
        window.__currentScore = 0;
    }
}