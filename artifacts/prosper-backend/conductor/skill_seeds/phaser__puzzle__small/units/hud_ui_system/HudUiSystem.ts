import Phaser from 'phaser';
import { BoardSystem } from '../board_system/BoardSystem';
import { MatchEngine } from '../match_engine/MatchEngine';

export interface HudUiSystemOptions {
  board: BoardSystem;
  matchEngine: MatchEngine;
  width?: number;
  height?: number;
}

export class HudUiSystem {
  readonly scene: Phaser.Scene;
  private readonly board: BoardSystem;
  private readonly matchEngine: MatchEngine;
  private readonly width: number;
  private readonly height: number;

  scoreText: Phaser.GameObjects.Text;
  comboText: Phaser.GameObjects.Text;
  movesText: Phaser.GameObjects.Text;
  targetText: Phaser.GameObjects.Text;
  levelText: Phaser.GameObjects.Text;
  hintTween: Phaser.Tweens.Tween | null;
  private boardX: number;
  private boardW: number;

  constructor(scene: Phaser.Scene, options: HudUiSystemOptions) {
    this.scene = scene;
    this.board = options.board;
    this.matchEngine = options.matchEngine;
    this.width = options.width ?? scene.scale.width;
    this.height = options.height ?? scene.scale.height;
    this.boardX = options.board.originX ?? 96;
    this.boardW = (options.board.cols ?? 8) * (options.board.tileSize ?? 56);
    const style = { fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '22px', color: '#fff9e6', stroke: '#1a1a2e', strokeThickness: 5 };
    const smallStyle = { ...style, fontSize: '16px' };
    this.scoreText = scene.add.text(20, 20, 'SCORE 0', style).setDepth(50);
    this.movesText = scene.add.text(20, 52, 'MOVES 25', smallStyle).setDepth(50);
    this.targetText = scene.add.text(this.boardX + this.boardW + 20, 52, 'TARGET 300', { ...smallStyle, align: 'left' }).setDepth(50);
    this.levelText = scene.add.text(this.boardX + this.boardW + 20, 20, 'LEVEL 1 / 5', { ...style, align: 'left' }).setDepth(50);
    this.comboText = scene.add.text(this.width / 2, this.height * 0.2, '', { fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '48px', color: '#ffe47a', stroke: '#1a1a2e', strokeThickness: 8 }).setOrigin(0.5).setDepth(50);
    this.comboText.setVisible(false);
    this.hintTween = null;
  }

  updateHud(level: number, movesLeft: number, targetScore: number): void {
    this.scoreText.setText('SCORE ' + Math.floor(this.matchEngine.getScore()));
    this.movesText.setText('MOVES ' + movesLeft);
    this.targetText.setText('TARGET ' + targetScore);
    this.levelText.setText('LEVEL ' + level + ' / 5');
  }

  showCombo(combo: number): void {
    if (combo > 1) {
      this.comboText.setText('COMBO x' + combo);
      this.comboText.setAlpha(0.7);
      this.comboText.setVisible(true);
      this.scene.tweens.add({ targets: this.comboText, alpha: 0, y: this.comboText.y - 40, duration: 600, onComplete: () => this.comboText.setVisible(false) });
      sfx(this.scene, 'sfx_match', 0.15);
    }
  }

  showHint(glow: Phaser.GameObjects.GameObject): void {
    glow.setVisible(true);
    if (this.hintTween) this.hintTween.stop();
    this.hintTween = this.scene.tweens.add({ targets: glow, alpha: [0.2, 0.8, 0.2], duration: 600, repeat: -1, yoyo: true });
  }

  hideHint(glow: Phaser.GameObjects.GameObject): void {
    if (this.hintTween) { this.hintTween.stop(); this.hintTween = null; }
    glow.setVisible(false);
  }

  update(): void {}
}

function sfx(scene: Phaser.Scene, key: string, volume = 0.3): void {
  if (scene.cache.audio.exists(key)) scene.sound.play(key, { volume });
}
