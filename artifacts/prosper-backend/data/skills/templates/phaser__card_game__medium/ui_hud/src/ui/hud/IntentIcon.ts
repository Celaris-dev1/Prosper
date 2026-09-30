import Phaser from 'phaser';

export type IntentKind = 'attack' | 'block' | 'buff' | 'unknown';

const INTENT_TEXTURES: Record<IntentKind, string> = {
  attack: 'intent_attack',
  block: 'intent_block',
  buff: 'intent_buff',
  unknown: 'intent_attack',
};

const INTENT_LABELS: Record<IntentKind, string> = {
  attack: 'ATTACK',
  block: 'DEFEND',
  buff: 'BUFF',
  unknown: '???',
};

/**
 * IntentIcon: enemy telegraph icon with a swap animation whenever the
 * telegraphed intent changes between turns.
 */
export class IntentIcon {
  private scene: Phaser.Scene;
  private icon!: Phaser.GameObjects.Image;
  private label!: Phaser.GameObjects.Text;
  private valueLabel!: Phaser.GameObjects.Text;
  private current: IntentKind = 'unknown';
  private swapTween: Phaser.Tweens.Tween | null = null;

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
  }

  build(x: number, y: number): void {
    this.icon = this.scene.add
      .image(x, y, INTENT_TEXTURES.unknown)
      .setScale(0.6)
      .setDepth(18)
      .setAlpha(0);
    this.label = this.scene.add
      .text(x, y + 30, INTENT_LABELS.unknown, {
        fontFamily: 'Arial Black, Arial, sans-serif',
        fontSize: '13px',
        color: '#ffffff',
        stroke: '#1a0808',
        strokeThickness: 4,
      })
      .setOrigin(0.5)
      .setDepth(19)
      .setAlpha(0);
    this.valueLabel = this.scene.add
      .text(x, y - 30, '', {
        fontFamily: 'Arial Black, Arial, sans-serif',
        fontSize: '16px',
        color: '#ffe47a',
        stroke: '#1a0808',
        strokeThickness: 4,
      })
      .setOrigin(0.5)
      .setDepth(19)
      .setAlpha(0);
  }

  setPosition(x: number, y: number): void {
    this.icon.setPosition(x, y);
    this.label.setPosition(x, y + 30);
    this.valueLabel.setPosition(x, y - 30);
  }

  /**
   * Set the telegraphed intent. If the kind changed, plays a swap animation:
   * old icon shrinks/fades out, new icon grows/fades in.
   */
  setIntent(kind: IntentKind, value?: number): void {
    const safeKind: IntentKind = INTENT_TEXTURES[kind] ? kind : 'unknown';
    const changed = safeKind !== this.current;
    this.current = safeKind;

    const newText = INTENT_LABELS[safeKind] + (typeof value === 'number' && value > 0 ? ` ${Math.floor(value)}` : '');

    if (!changed) {
      // Same intent: just refresh the value text, no swap animation.
      this.valueLabel.setText(newText);
      this.icon.setAlpha(1);
      this.label.setAlpha(1);
      this.valueLabel.setAlpha(1);
      return;
    }

    if (this.swapTween && this.swapTween.isPlaying()) {
      this.swapTween.stop();
    }

    this.icon.setAlpha(0);
    this.label.setText(newText);
    this.label.setAlpha(0);
    this.valueLabel.setText(newText);
    this.valueLabel.setAlpha(0);

    this.swapTween = this.scene.tweens.add({
      targets: [this.icon, this.label, this.valueLabel],
      alpha: { from: 0, to: 1 },
      scale: { from: 0.2, to: 1 },
      duration: 260,
      ease: 'Back.easeOut',
      onStart: () => {
        this.icon.setTexture(INTENT_TEXTURES[safeKind]);
        // Reset icon scale base (icon uses 0.6 base scale; tween multiplies).
        this.icon.setScale(0.6);
      },
    });

    // Keep the icon at its intended visual scale after the tween.
    this.scene.time.delayedCall(280, () => this.icon.setScale(0.6));
  }

  /** Hide the telegraph (e.g. during enemy turn or on death). */
  hide(): void {
    if (this.swapTween && this.swapTween.isPlaying()) {
      this.swapTween.stop();
    }
    this.scene.tweens.add({
      targets: [this.icon, this.label, this.valueLabel],
      alpha: 0,
      duration: 150,
    });
  }
}