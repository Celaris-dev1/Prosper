import Phaser from 'phaser';
import UIManager from './UIManager';

export default class UIScene extends Phaser.Scene {
  private uiManager!: UIManager;
  private coreScene!: Phaser.Scene;

  constructor() {
    super('UIScene');
  }

  create() {
    // Get reference to core gameplay scene (assumed to be registered)
    this.coreScene = this.scene.get('GameScene');

    // Initialize UI manager
    this.uiManager = new UIManager(this);

    // Listen to core scene events
    this.coreScene.events.on('score-updated', this.handleScoreUpdate, this);
    this.coreScene.events.on('game-over', this.handleGameOver, this);

    // Show main menu initially
    this.uiManager.showMenu();
  }

  private handleScoreUpdate(score: number) {
    this.uiManager.updateScore(score);
  }

  private handleGameOver(finalScore: number) {
    this.uiManager.showGameOver(finalScore);
  }

  // Called from UI buttons
  public startGame() {
    this.uiManager.showHUD();
    this.scene.start('GameScene');
  }

  public restartGame() {
    this.scene.start('GameScene');
    this.uiManager.showHUD();
  }

  public goToMenu() {
    this.scene.stop('GameScene');
    this.uiManager.showMenu();
  }
}