export class GameHud {
  constructor(root, options = {}) {
    this.root = root;
    this.options = options;
    this.container = null;
    this.scoreElement = null;
    this.levelElement = null;
    this.timerElement = null;
    this.eventListeners = [];
  }

  async enter() {
    this.container = document.createElement('div');
    this.container.className = 'game-hud';
    this.container.innerHTML = `
      <div class="hud-score">Score: <span id="score-value">0</span></div>
      <div class="hud-level">Level: <span id="level-value">1</span></div>
      <div class="hud-timer">Time: <span id="timer-value">0:00</span></div>
    `;
    this.scoreElement = this.container.querySelector('#score-value');
    this.levelElement = this.container.querySelector('#level-value');
    this.timerElement = this.container.querySelector('#timer-value');
    this.root.appendChild(this.container);
  }

  updateScore(score) {
    if (this.scoreElement) {
      this.scoreElement.textContent = score;
    }
  }

  updateLevel(level) {
    if (this.levelElement) {
      this.levelElement.textContent = level;
    }
  }

  updateTimer(time) {
    if (this.timerElement) {
      this.timerElement.textContent = time;
    }
  }

  async exit() {
    this.destroy();
  }

  destroy() {
    if (this.container && this.container.parentNode) {
      this.container.parentNode.removeChild(this.container);
    }
    this.container = null;
    this.scoreElement = null;
    this.levelElement = null;
    this.timerElement = null;
  }

  resize(width, height) {
    // Adjust HUD positioning if needed
  }
}