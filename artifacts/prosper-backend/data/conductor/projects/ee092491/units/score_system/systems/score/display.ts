import Phaser from 'phaser';
import { SCORE_LEFT_UPDATED, SCORE_RIGHT_UPDATED, SCORE_RESET } from './events';
import { ScoreSystem } from './index';

export class ScoreDisplay {
  private scene: Phaser.Scene;
  private text: Phaser.GameObjects.Text;
  private scoreSystem: ScoreSystem;

  constructor(scene: Phaser.Scene, scoreSystem: ScoreSystem, x: number, y: number) {
    this.scene = scene;
    this.scoreSystem = scoreSystem;
    this.text = this.scene.add.text(x, y, '', { fontSize: '32px', color: '#ffffff' });
    this.text.setOrigin(0.5);
    this.updateText();
    this.scoreSystem.on(SCORE_LEFT_UPDATED, this.updateText, this);
    this.scoreSystem.on(SCORE_RIGHT_UPDATED, this.updateText, this);
    this.scoreSystem.on(SCORE_RESET, this.updateText, this);
  }

  private updateText(): void {
    const { left, right } = this.scoreSystem.getScores();
    this.text.setText(`${left} - ${right}`);
  }

  destroy(): void {
    this.scoreSystem.off(SCORE_LEFT_UPDATED, this.updateText, this);
    this.scoreSystem.off(SCORE_RIGHT_UPDATED, this.updateText, this);
    this.scoreSystem.off(SCORE_RESET, this.updateText, this);
    this.text.destroy();
  }
}