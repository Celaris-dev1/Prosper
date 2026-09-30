import Phaser from 'phaser';
import { AudioManager } from '../audio/AudioManager';
import { ScreenShake } from './ScreenShake';
import { DamagePopups } from './DamagePopups';

export type FeedbackEvent =
  | 'attack'
  | 'block'
  | 'heal'
  | 'card_play'
  | 'draw'
  | 'enemy_hit'
  | 'select'
  | 'end_turn'
  | 'win'
  | 'lose';

export interface FeedbackPayload {
  x?: number;
  y?: number;
  amount?: number;
  /** Target of a hit flash: 'enemy' | 'player' | null */
  target?: 'enemy' | 'player' | null;
  /** Optional intensity multiplier for shake (1 = normal). */
  intensity?: number;
}

/**
 * FeedbackBus: single entry point the battle scene uses for juice.
 * Routes each gameplay event to sound + shake + flash + popups, honoring
 * reduced-motion (disables shake/flash) and audio lock (skips sound).
 */
export class FeedbackBus {
  private scene: Phaser.Scene;
  private audio: AudioManager;
  private shake: ScreenShake;
  private popups: DamagePopups;
  private reducedMotion: boolean;
  private flashRect: Phaser.GameObjects.Rectangle | null = null;

  constructor(
    scene: Phaser.Scene,
    audio: AudioManager,
    reducedMotion = false,
  ) {
    this.scene = scene;
    this.audio = audio;
    this.shake = new ScreenShake(scene, reducedMotion);
    this.popups = new DamagePopups(scene);
    this.reducedMotion = reducedMotion;
  }

  setReducedMotion(reduced: boolean): void {
    this.reducedMotion = reduced;
    this.shake.setReducedMotion(reduced);
  }

  isReducedMotion(): boolean { return this.reducedMotion; }

  /** Emit a feedback event with optional payload (positions, amounts). */
  emit(event: FeedbackEvent, payload: FeedbackPayload = {}): void {
    const { x, y, amount, target, intensity } = payload;

    switch (event) {
      case 'attack':
        this.audio.playAttack();
        if (target === 'enemy') this.hitFlash(0xff3333);
        this.shake.kick((intensity ?? 1) * 0.6);
        if (amount && amount > 0 && x !== undefined && y !== undefined) {
          this.popups.showDamage(x, y, amount);
        }
        break;
      case 'enemy_hit':
        this.audio.playEnemyHit();
        this.hitFlash(0xff2222);
        this.shake.kick(intensity ?? 1);
        if (amount && amount > 0 && x !== undefined && y !== undefined) {
          this.popups.showDamage(x, y, amount, 0xff6666);
        }
        break;
      case 'block':
        this.audio.playBlock();
        if (amount && amount > 0 && x !== undefined && y !== undefined) {
          this.popups.showBlock(x, y, amount);
        }
        break;
      case 'heal':
        this.audio.playHeal();
        if (amount && amount > 0 && x !== undefined && y !== undefined) {
          this.popups.showHeal(x, y, amount);
        }
        break;
      case 'card_play':
        this.audio.playCardPlay();
        break;
      case 'draw':
        this.audio.playDraw();
        break;
      case 'select':
        this.audio.playSelect();
        break;
      case 'end_turn':
        this.audio.playEndTurn();
        break;
      case 'win':
        this.audio.playWin();
        break;
      case 'lose':
        this.audio.playLose();
        break;
    }
  }

  /**
   * Full-screen color flash. Skipped entirely in reduced-motion mode.
   */
  private hitFlash(color: number): void {
    if (this.reducedMotion) return;
    const cam = this.scene.cameras.main;
    if (!this.flashRect) {
      this.flashRect = this.scene.add.rectangle(
        cam.width / 2, cam.height / 2, cam.width, cam.height, color, 0,
      ).setDepth(1000).setScrollFactor(0);
    }
    const rect = this.flashRect;
    rect.setFillStyle(color, 0.35);
    this.scene.tweens.add({
      targets: rect,
      alpha: { from: 1, to: 0 },
      duration: 180,
      ease: 'Quad.out',
      onComplete: () => { rect.setFillStyle(color, 0); },
    });
  }

  /** Direct access for scenes that want popup/shake primitives. */
  getPopups(): DamagePopups { return this.popups; }
  getShake(): ScreenShake { return this.shake; }
  getAudio(): AudioManager { return this.audio; }

  destroy(): void {
    this.popups.destroy();
    this.flashRect?.destroy();
    this.flashRect = null;
  }
}