export class MenuScene {
  constructor(root, options = {}) {
    this.root = root;
    this.options = options;
    this.container = null;
    this.eventListeners = [];
  }

  async enter() {
    this.container = document.createElement('div');
    this.container.className = 'menu-scene';
    this.container.innerHTML = `
      <h1>Snake Eater Reborn</h1>
      <button id="start-btn">Start Game</button>
      <button id="options-btn">Options</button>
    `;
    // Use textContent for dynamic text to prevent injection
    const title = this.container.querySelector('h1');
    title.textContent = 'Snake Eater Reborn';
    this.root.appendChild(this.container);
    this.attachEvents();
  }

  attachEvents() {
    const startBtn = this.container.querySelector('#start-btn');
    const optionsBtn = this.container.querySelector('#options-btn');
    const startHandler = () => this.options.onStart && this.options.onStart();
    const optionsHandler = () => this.options.onOptions && this.options.onOptions();
    startBtn.addEventListener('click', startHandler);
    optionsBtn.addEventListener('click', optionsHandler);
    this.eventListeners.push({ el: startBtn, type: 'click', handler: startHandler });
    this.eventListeners.push({ el: optionsBtn, type: 'click', handler: optionsHandler });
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