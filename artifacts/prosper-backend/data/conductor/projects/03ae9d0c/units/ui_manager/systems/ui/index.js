import { MenuScene } from './menuScene.js';
import { GameHud } from './gameHud.js';
import { GameOverScene } from './gameOverScene.js';

export class UIManager {
  constructor(rootElement, options = {}) {
    this.root = rootElement;
    this.options = options;
    this.scenes = {};
    this.currentScene = null;
    this.isSwitching = false;
    this.resizeHandler = this.handleResize.bind(this);
    this.init();
  }

  init() {
    // Register default scenes
    this.registerScene('menu', new MenuScene(this.root, this.options));
    this.registerScene('game', new GameHud(this.root, this.options));
    this.registerScene('gameover', new GameOverScene(this.root, this.options));
    window.addEventListener('resize', this.resizeHandler);
  }

  registerScene(name, scene) {
    this.scenes[name] = scene;
  }

  async switchScene(name) {
    if (this.isSwitching) return;
    if (!this.scenes[name]) {
      console.error(`Scene "${name}" not found`);
      return;
    }
    this.isSwitching = true;
    try {
      if (this.currentScene) {
        await this.currentScene.exit();
        this.currentScene.destroy();
      }
      this.currentScene = this.scenes[name];
      await this.currentScene.enter();
    } catch (err) {
      console.error('Scene switch error:', err);
    } finally {
      this.isSwitching = false;
    }
  }

  handleResize() {
    if (this.currentScene && typeof this.currentScene.resize === 'function') {
      this.currentScene.resize(window.innerWidth, window.innerHeight);
    }
  }

  destroy() {
    window.removeEventListener('resize', this.resizeHandler);
    if (this.currentScene) {
      this.currentScene.destroy();
    }
    this.scenes = {};
    this.currentScene = null;
  }
}