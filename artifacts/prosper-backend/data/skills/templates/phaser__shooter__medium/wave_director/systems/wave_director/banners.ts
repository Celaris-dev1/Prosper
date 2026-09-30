import Phaser from 'phaser';
import { BANNER_SECONDS, INTERMISSION_SECONDS, clampFinite } from './constants';
import { WAVE_EVENTS } from './events';

export interface BannerOptions {
  scene: Phaser.Scene;
  depth?: number;
}

/**
 * Renders wave banners and intermission countdown text.
 * Uses real text objects (no placeholder shapes) and cleans up after itself.
 */
export class WaveBanners {
  private scene: Phaser.Scene;
  private depth: number;
  private bannerText: Phaser.GameObjects.Text | null = null;
  private countdownText: Phaser.GameObjects.Text | null = null;
  private bannerTween: Phaser.Tweens.Tween | null = null;

  constructor(options: BannerOptions) {
    this.scene = options.scene;
    this.depth = clampFinite(options.depth ?? 100, 0, 10000, 100);
  }

  /** Show a big centered "WAVE n" banner that fades out. */
  showWaveBanner(waveIndex: number): void {
    this.destroyBanner();
    const cx = Number(this.scene.scale.width) / 2;
    const cy = Number(this.scene.scale.height) / 2;
    this.bannerText = this.scene.add
      .text(cx, cy, `WAVE ${waveIndex}`, {
        fontFamily: 'Arial, sans-serif',
        fontSize: '64px',
        color: '#ffd54a',
        stroke: '#3a1c00',
        strokeThickness: 8,
      })
      .setOrigin(0.5)
      .setDepth(this.depth)
      .setAlpha(0)
      .setScrollFactor(0);

    this.bannerTween = this.scene.tweens.add({
      targets: this.bannerText,
      alpha: { from: 0, to: 1 },
      duration: 250,
      yoyo: true,
      hold: BANNER_SECONDS * 1000,
      onComplete: () => {
        this.destroyBanner();
      },
    });
  }

  /** Show/update the intermission countdown ("Next wave in Ns"). */
  showCountdown(secondsRemaining: number): void {
    const secs = Math.max(0, Math.floor(clampFinite(secondsRemaining, 0, INTERMISSION_SECONDS, 0)));
    const cx = Number(this.scene.scale.width) / 2;
    const y = Number(this.scene.scale.height) * 0.35;
    if (!this.countdownText) {
      this.countdownText = this.scene.add
        .text(cx, y, '', {
          fontFamily: 'Arial, sans-serif',
          fontSize: '28px',
          color: '#9adcf5',
        })
        .setOrigin(0.5)
        .setDepth(this.depth)
        .setScrollFactor(0);
    }
    this.countdownText.setText(`Next wave in ${secs}s`);
    this.countdownText.setVisible(true);
  }

  hideCountdown(): void {
    this.countdownText?.setVisible(false);
  }

  /** Show the final victory banner. */
  showVictory(): void {
    this.destroyBanner();
    this.hideCountdown();
    const cx = Number(this.scene.scale.width) / 2;
    const cy = Number(this.scene.scale.height) / 2;
    this.bannerText = this.scene.add
      .text(cx, cy, 'HIVE BROKEN!\nVICTORY', {
        fontFamily: 'Arial, sans-serif',
        fontSize: '56px',
        color: '#7dff8a',
        stroke: '#00330d',
        strokeThickness: 8,
        align: 'center',
      })
      .setOrigin(0.5)
      .setDepth(this.depth)
      .setScrollFactor(0);
    this.scene.events.emit(WAVE_EVENTS.Victory);
  }

  /** Show the defeat banner. */
  showDefeat(): void {
    this.destroyBanner();
    this.hideCountdown();
    const cx = Number(this.scene.scale.width) / 2;
    const cy = Number(this.scene.scale.height) / 2;
    this.bannerText = this.scene.add
      .text(cx, cy, 'TANK DESTROYED', {
        fontFamily: 'Arial, sans-serif',
        fontSize: '52px',
        color: '#ff5a5a',
        stroke: '#330000',
        strokeThickness: 8,
      })
      .setOrigin(0.5)
      .setDepth(this.depth)
      .setScrollFactor(0);
    this.scene.events.emit(WAVE_EVENTS.Defeat);
  }

  private destroyBanner(): void {
    if (this.bannerTween) {
      this.bannerTween.stop();
      this.bannerTween = null;
    }
    if (this.bannerText) {
      this.bannerText.destroy();
      this.bannerText = null;
    }
  }

  destroy(): void {
    this.destroyBanner();
    if (this.countdownText) {
      this.countdownText.destroy();
      this.countdownText = null;
    }
  }
}