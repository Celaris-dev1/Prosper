import Phaser from 'phaser';

export interface PaddleState {
  sprite: Phaser.GameObjects.Rectangle;
  upKey: Phaser.Input.Keyboard.Key;
  downKey: Phaser.Input.Keyboard.Key;
}

export interface BallState {
  sprite: Phaser.GameObjects.Arc;
  velocityX: number;
  velocityY: number;
  speed: number;
}

export interface ScoreState {
  leftScore: number;
  rightScore: number;
  leftText: Phaser.GameObjects.Text;
  rightText: Phaser.GameObjects.Text;
}

export interface GameState {
  ball: BallState;
  leftPaddle: PaddleState;
  rightPaddle: PaddleState;
  score: ScoreState;
  gameOver: boolean;
}