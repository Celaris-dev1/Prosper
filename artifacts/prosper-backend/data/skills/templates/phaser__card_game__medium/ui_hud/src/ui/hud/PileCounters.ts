import Phaser from 'phaser';

/**
 * PileCounters: draw and discard pile counters rendered with the real
 * 'card_back' texture. Counters update on every mutation via setCounts().
 */
export class PileCounters {
  private scene: Phaser.Scene;

  private drawImage!: Phaser.GameObjects.Image;
  private drawCount!: Phaser.GameObjects.Text;
  private drawLabel!: Phaser.GameObjects.Text;
  private discardImage!: Phaser.GameObjects.Image;
  private discardCount!: Phaser.GameObjects.Text;
  private discardLabel!: Phaser.GameObjects.Text;

  private lastDraw = -1;
  private lastDiscard = -1;

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
  }

  build(width: number, height: number): void {
    const pileY = height - 60;
    const style: Phaser.Types.GameObjects.Text.TextStyle = {
      fontFamily: 'Arial Black, Arial, sans-serif',
      fontSize: '18px',
      color: '#ffe47a',
      stroke: '#1a1208',
      strokeThickness: 4,
    };

    // Draw pile: bottom-left
    this.drawImage = this.scene.add
      .image(50, pileY, 'card_back')
      .setScale(0.8)
      .setDepth(20)
      .setInteractive({ useHandCursor: true });
    this.drawCount = this.scene.add
      .text(50, pileY - 4, '0', style)
      .setOrigin(0.5)
      .setDepth(21);
    this.drawLabel = this.scene.add
      .text(50, pileY + 34, 'DRAW', {
        fontFamily: 'Arial, sans-serif',
        fontSize: '11px',
        color: '#c9d6e8',
        stroke: '#1a1208',
        strokeThickness: 3,
      })
      .setOrigin(0.5)
      .setDepth(21);

    // Discard pile: bottom-right
    const dx = width - 50;
    this.discardImage = this.scene.add
      .image(dx, pileY, 'card_back')
      .setScale(0.8)
      .setFlipX(true)
      .setDepth(20)
      .setInteractive({ useHandCursor: true });
    this.discardCount = this.scene.add
      .text(dx, pileY - 4, '0', style)
      .setOrigin(0.5)
      .setDepth(21);
    this.discardLabel = this.scene.add
      .text(dx, pileY + 34, 'DISCARD', {
        fontFamily: 'Arial, sans-serif',
        fontSize: '11px',
        color: '#c9d6e8',
        stroke: '#1a1208',
        strokeThickness: 3,
      })
      .setOrigin(0.5)
      .setDepth(21);
  }

  /** Update both counters; animates only the pile that actually changed. */
  setCounts(draw: number, discard: number): void {
    const d = Math.max(0, Math.floor(draw));
    const dis = Math.max(0, Math.floor(discard));

    if (d !== this.lastDraw) {
      this.drawCount.setText(String(d));
      this.pulse(this.drawImage, this.drawCount);
      this.lastDraw = d;
    }
    if (dis !== this.lastDiscard) {
      this.discardCount.setText(String(dis));
      this.pulse(this.discardImage, this.discardCount);
      this.lastDiscard = dis;
    }
  }

  private pulse(img: Phaser.GameObjects.Image, txt: Phaser.GameObjects.Text): void {
    this.scene.tweens.killTweensOf(img);
    this.scene.tweens.killTweensOf(txt);
    this.scene.tweens.add({
      targets: img,
      scale: { from: 0.95, to: 0.8 },
      duration: 180,
      ease: 'Back.easeOut',
    });
    this.scene.tweens.add({
      targets: txt,
      scale: { from: 1.3, to: 1 },
      duration: 180,
      ease: 'Back.easeOut',
    });
  }

  /** Optional hover inspection callbacks wired by the battle scene. */
  onDrawHover(callback: (pointerOver: boolean) => void): void {
    this.drawImage.on('pointerover', () => callback(true));
    this.drawImage.on('pointerout', () => callback(false));
  }

  onDiscardHover(callback: (pointerOver: boolean) => void): void {
    this.discardImage.on('pointerover', () => callback(true));
    this.discardImage.on('pointerout', () => callback(false));
  }
}