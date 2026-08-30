import Phaser from 'phaser';
import { getGameState, movePlayer, collectCoin, logout } from '../api.js';

export default class GameScene extends Phaser.Scene {
  constructor() {
    super('GameScene');
  }

  async create() {
    // UI elements
    this.scoreText = this.add.text(10, 10, 'Score: 0', { fontSize: '20px', fill: '#fff' });
    this.coinsLeftText = this.add.text(10, 40, 'Coins left: 0', { fontSize: '16px', fill: '#fff' });
    this.logoutButton = this.add.text(750, 10, 'Logout', { fontSize: '16px', fill: '#fff', backgroundColor: '#a00', padding: { x: 5, y: 5 } })
      .setInteractive()
      .on('pointerdown', () => this.handleLogout());

    // Keyboard controls
    this.cursors = this.input.keyboard.createCursorKeys();
    this.spaceKey = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.SPACE);

    // Load initial state
    await this.loadGameState();
  }

  async loadGameState() {
    try {
      const state = await getGameState();
      this.renderState(state);
    } catch (error) {
      this.displayError(error.message);
    }
  }

  renderState(state) {
    // Clear existing objects except UI
    this.children.list.forEach(child => {
      if (child !== this.scoreText && child !== this.coinsLeftText && child !== this.logoutButton) {
        child.destroy();
      }
    });

    // Draw player
    this.player = this.add.rectangle(state.player.x * 32, state.player.y * 32, 30, 30, 0x00ff00);
    this.player.setStrokeStyle(2, 0xffffff);

    // Draw coins
    this.coins = [];
    state.coins.forEach(coin => {
      const coinSprite = this.add.circle(coin.x * 32, coin.y * 32, 12, 0xffd700);
      coinSprite.setStrokeStyle(2, 0xffffff);
      coinSprite.setData('id', coin.id);
      this.coins.push(coinSprite);
    });

    // Update text
    this.scoreText.setText(`Score: ${state.score}`);
    this.coinsLeftText.setText(`Coins left: ${state.coins.length}`);
  }

  update(time, delta) {
    if (!this.player) return;

    // Movement: arrow keys
    let direction = null;
    if (Phaser.Input.Keyboard.JustDown(this.cursors.up)) {
      direction = 'up';
    } else if (Phaser.Input.Keyboard.JustDown(this.cursors.down)) {
      direction = 'down';
    } else if (Phaser.Input.Keyboard.JustDown(this.cursors.left)) {
      direction = 'left';
    } else if (Phaser.Input.Keyboard.JustDown(this.cursors.right)) {
      direction = 'right';
    }

    if (direction) {
      this.handleMove(direction);
    }

    // Spacebar to collect adjacent coin
    if (Phaser.Input.Keyboard.JustDown(this.spaceKey)) {
      this.handleCollect();
    }
  }

  async handleMove(direction) {
    try {
      const newState = await movePlayer(direction);
      this.renderState(newState);
    } catch (error) {
      this.displayError(error.message);
      // Optionally reload state
    }
  }

  async handleCollect() {
    // Find coin at same position as player
    const playerX = this.player.x / 32;
    const playerY = this.player.y / 32;
    const coin = this.coins.find(c => c.x / 32 === playerX && c.y / 32 === playerY);
    if (!coin) {
      this.displayError('No coin here');
      return;
    }
    const coinId = coin.getData('id');
    try {
      const newState = await collectCoin(coinId);
      this.renderState(newState);
    } catch (error) {
      this.displayError(error.message);
    }
  }

  async handleLogout() {
    await logout();
    this.scene.start('LoginScene');
  }

  displayError(message) {
    // Show a temporary error message
    this.errorText = this.add.text(400, 300, message, { fontSize: '16px', fill: '#f00', backgroundColor: '#000', padding: { x: 5, y: 5 } })
      .setOrigin(0.5);
    this.time.delayedCall(2000, () => {
      this.errorText.destroy();
    });
  }
}