import Phaser from 'phaser';
import { SnakeGame } from 'core_gameplay';
import { Button } from 'ui_system';
import { assets } from 'asset_manifest';
import { theme } from 'design_subagent';

export class MenuScene extends Phaser.Scene {
  constructor() {
    super('MenuScene');
  }

  preload() {
    assets.forEach((asset: { key: string; url: string }) => {
      this.load.image(asset.key, asset.url);
    });
  }

  create() {
    this.add.text(this.scale.width / 2, this.scale.height / 2 - 100, 'Snake Eater Live', {
      fontSize: '48px',
      color: theme.titleColor
    }).setOrigin(0.5);

    const startButton = new Button(this, this.scale.width / 2, this.scale.height / 2 + 50, 'Start', () => {
      this.scene.start('GameScene');
    });
    this.add.existing(startButton);
  }
}

export class GameScene extends Phaser.Scene {
  private snakeGame: SnakeGame;

  constructor() {
    super('GameScene');
  }

  create() {
    this.snakeGame = new SnakeGame(this);
    this.snakeGame.onGameOver = () => {
      this.scene.start('GameOverScene');
    };
    this.input.keyboard.on('keydown', (event: KeyboardEvent) => {
      if (event.key === 'ArrowUp') this.snakeGame.setDirection('up');
      if (event.key === 'ArrowDown') this.snakeGame.setDirection('down');
      if (event.key === 'ArrowLeft') this.snakeGame.setDirection('left');
      if (event.key === 'ArrowRight') this.snakeGame.setDirection('right');
    });
  }

  update(time: number, delta: number) {
    this.snakeGame.update(time, delta);
  }
}

export class GameOverScene extends Phaser.Scene {
  constructor() {
    super('GameOverScene');
  }

  create() {
    this.add.text(this.scale.width / 2, this.scale.height / 2 - 100, 'Game Over', {
      fontSize: '48px',
      color: theme.gameOverColor
    }).setOrigin(0.5);

    const restartButton = new Button(this, this.scale.width / 2, this.scale.height / 2 + 50, 'Restart', () => {
      this.scene.start('GameScene');
    });
    this.add.existing(restartButton);
  }
}