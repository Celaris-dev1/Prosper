export class GameOverScene {
  constructor(root, options = {}) {
    this.root = root;
    this.options = options;
    this.container = null;
    this.eventListeners = [];
  }

  async enter() {
    this.container = document.createElement('div');
    this.container.className = 'game-over-scene';
    this.container.innerHTML = `
      <h2>Game Over</h2>
      <p id="final-score">Score: 0</p>
      <button id="restart-btn">Restart</button>
      <button id="menu-btn">Main Menu</button>
    `;
    // Use textContent for dynamic text
    const finalScore = this.container.querySelector('#final-score');
    finalScore.textContent = `Score: ${this.options.finalScore || 0}`;
    this.root.appendChild(this.container);
    this.attachEvents();
  }

  attachEvents() {
    const restartBtn = this.container.querySelector('#restart-btn');
    const menuBtn = this.container.querySelector('#menu-btn');
    const restartHandler = () => this.options.onRestart && this.options.onRestart();
    const menuHandler = () => this.options.onMenu && this.options.onMenu();
    restartBtn.addEventListener('click', restartHandler);
    menuBtn.addEventListener('click', menuHandler);
    this.eventListeners.push({ el: restartBtn, type: 'click', handler: restartHandler });
    this.eventListeners.push({ el: menuBtn, type: 'click', handler: menuHandler });
  }

  async exit() {
    this.destroy();
  }

  destroy() {
    this.eventListeners.forEach(({ el, type, handler }) => {
      el.removeEventListener(type, handler);
    });
    this.eventListeners = [];
    if (this.container && this.container.parentNode) {
      this.container.parentNode.removeChild(this.container);
    }
    this.container = null;
  }

  resize(width, height) {
    // Adjust layout if needed
  }
}