import Phaser from 'phaser';

// Event emitter for score/lives changes
export class Events {
  private listeners: { [event: string]: Function[] } = {};

  on(event: string, callback: Function): void {
    if (!this.listeners[event]) this.listeners[event] = [];
    this.listeners[event].push(callback);
  }

  emit(event: string, ...args: any[]): void {
    if (this.listeners[event]) {
      this.listeners[event].forEach(cb => cb(...args));
    }
  }
}

// Score manager with validation, cap, debounce, auth, and rate limiting
export class ScoreManager {
  private score: number = 0;
  private maxScore: number = 999999;
  private lastCoinTime: number = 0;
  private lastSendTime: number = 0;
  private readonly sendCooldown: number = 1000; // ms
  private readonly coinDebounce: number = 100; // ms
  private events: Events;

  constructor(events: Events) {
    this.events = events;
  }

  addScore(points: number): void {
    if (!Number.isInteger(points) || points < 0) {
      console.warn('Invalid score increment:', points);
      return;
    }
    // Debounce rapid coin collection
    const now = Date.now();
    if (now - this.lastCoinTime < this.coinDebounce) {
      return;
    }
    this.lastCoinTime = now;

    this.score = Math.min(this.score + points, this.maxScore);
    this.events.emit('scoreChanged', this.score);
  }

  getScore(): number {
    return this.score;
  }

  // Send score to server with auth token and rate limiting
  async sendScoreToServer(): Promise<void> {
    const now = Date.now();
    if (now - this.lastSendTime < this.sendCooldown) {
      console.warn('Rate limit: score send throttled');
      return;
    }
    this.lastSendTime = now;

    const token = localStorage.getItem('auth_token');
    if (!token) {
      console.warn('No auth token, score not sent');
      return;
    }

    try {
      const response = await fetch(`${window.API_BASE_URL}/api/scores`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({ score: this.score })
      });
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
    } catch (error) {
      console.error('Failed to send score:', error);
    }
  }
}

// Lives management
export class Lives {
  private lives: number;
  private maxLives: number;
  private events: Events;

  constructor(initialLives: number, events: Events) {
    this.lives = initialLives;
    this.maxLives = initialLives;
    this.events = events;
  }

  decrement(): void {
    if (this.lives > 0) {
      this.lives--;
      this.events.emit('livesChanged', this.lives);
      if (this.lives === 0) {
        this.events.emit('gameover');
      }
    }
  }

  getLives(): number {
    return this.lives;
  }

  reset(): void {
    this.lives = this.maxLives;
    this.events.emit('livesChanged', this.lives);
  }
}

// UI updates for HUD
export class UI {
  private scene: Phaser.Scene;
  private scoreText: Phaser.GameObjects.Text;
  private livesText: Phaser.GameObjects.Text;
  private gameOverText: Phaser.GameObjects.Text;
  private scoreManager: ScoreManager;
  private lives: Lives;

  constructor(scene: Phaser.Scene, scoreManager: ScoreManager, lives: Lives, events: Events) {
    this.scene = scene;
    this.scoreManager = scoreManager;
    this.lives = lives;

    this.scoreText = scene.add.text(16, 16, 'Score: 0', { fontSize: '20px', color: '#fff' });
    this.livesText = scene.add.text(16, 48, 'Lives: 3', { fontSize: '20px', color: '#fff' });
    this.gameOverText = scene.add.text(400, 300, 'GAME OVER', { fontSize: '48px', color: '#ff0000' });
    this.gameOverText.setOrigin(0.5);
    this.gameOverText.setVisible(false);

    events.on('scoreChanged', (score: number) => {
      this.scoreText.setText(`Score: ${score}`);
    });
    events.on('livesChanged', (lives: number) => {
      this.livesText.setText(`Lives: ${lives}`);
    });
  }

  update(): void {
    // Called every frame; could animate HUD if needed
  }

  showGameOver(): void {
    this.gameOverText.setVisible(true);
  }
}