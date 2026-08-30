import Phaser from 'phaser';
import { login } from '../api.js';

export default class LoginScene extends Phaser.Scene {
  constructor() {
    super('LoginScene');
  }

  create() {
    this.add.text(400, 150, 'Coin Collector Login', { fontSize: '32px', fill: '#fff' }).setOrigin(0.5);

    // Username input
    this.add.text(300, 250, 'Username:', { fontSize: '20px', fill: '#fff' });
    this.usernameInput = this.add.text(420, 250, '', { fontSize: '20px', fill: '#fff', backgroundColor: '#444', padding: { x: 5, y: 5 } });
    this.usernameInput.setInteractive();
    this.usernameInput.on('pointerdown', () => this.setActiveInput('username'));

    // Password input
    this.add.text(300, 320, 'Password:', { fontSize: '20px', fill: '#fff' });
    this.passwordInput = this.add.text(420, 320, '', { fontSize: '20px', fill: '#fff', backgroundColor: '#444', padding: { x: 5, y: 5 } });
    this.passwordInput.setInteractive();
    this.passwordInput.on('pointerdown', () => this.setActiveInput('password'));

    // Login button
    const loginButton = this.add.text(400, 420, 'Login', { fontSize: '24px', fill: '#fff', backgroundColor: '#2a6' })
      .setOrigin(0.5)
      .setPadding(10)
      .setInteractive();
    loginButton.on('pointerdown', () => this.handleLogin());

    // Error message
    this.errorText = this.add.text(400, 500, '', { fontSize: '16px', fill: '#f00' }).setOrigin(0.5);

    // Keyboard input handling
    this.activeInput = null;
    this.keyboard = this.input.keyboard;
    this.keyboard.on('keydown', this.handleKeyDown, this);
  }

  setActiveInput(field) {
    this.activeInput = field;
    // Visual feedback
    this.usernameInput.setBackgroundColor('#555');
    this.passwordInput.setBackgroundColor('#555');
    if (field === 'username') this.usernameInput.setBackgroundColor('#666');
    if (field === 'password') this.passwordInput.setBackgroundColor('#666');
  }

  handleKeyDown(event) {
    if (!this.activeInput) return;

    if (event.keyCode === 8) { // backspace
      // Remove last character
      const current = this.activeInput === 'username' ? this.usernameInput.text : this.passwordInput.text;
      const newText = current.slice(0, -1);
      if (this.activeInput === 'username') this.usernameInput.setText(newText);
      else this.passwordInput.setText(newText);
    } else if (event.keyCode === 13) { // enter
      this.handleLogin();
    } else if (event.key.length === 1) {
      // Append character (sanitize: only allow printable ASCII)
      const char = event.key;
      if (char.charCodeAt(0) >= 32 && char.charCodeAt(0) <= 126) {
        const current = this.activeInput === 'username' ? this.usernameInput.text : this.passwordInput.text;
        const newText = current + char;
        if (this.activeInput === 'username') this.usernameInput.setText(newText);
        else this.passwordInput.setText(newText);
      }
    }
  }

  async handleLogin() {
    const username = this.usernameInput.text.trim();
    const password = this.passwordInput.text;
    if (!username || !password) {
      this.errorText.setText('Please enter username and password');
      return;
    }

    this.errorText.setText('');
    try {
      await login(username, password);
      // Navigate to game scene
      this.scene.start('GameScene');
    } catch (error) {
      this.errorText.setText(error.message);
    }
  }
}