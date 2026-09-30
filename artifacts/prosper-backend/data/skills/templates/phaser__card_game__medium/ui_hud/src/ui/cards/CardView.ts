import Phaser from 'phaser';

export interface CardViewData {
  id: string;
  name: string;
  type: 'attack' | 'block' | 'heal' | 'heavy_attack';
  cost: number;
  value: number;
}

const TYPE_COLORS: Record<string, number> = {
  attack: 0xd86a6a,
  heavy_attack: 0xb04040,
  block: 0x6a8ad8,
  heal: 0x6ad89a,
};

function effectLabel(card: CardViewData): string {
  switch (card.type) {
    case 'attack':
    case 'heavy_attack':
      return `ATK ${card.value}`;
    case 'block':
      return `BLK ${card.value}`;
    case 'heal':
      return `HEAL ${card.value}`;
    default:
      return '';
  }
}

/**
 * CardView: a single interactive hand card. Grays out when unaffordable,
 * rejects clicks outside the player turn, supports click-to-play and drag.
 */
export class CardView {
  readonly data: CardViewData;
  private scene: Phaser.Scene;

  readonly root: Phaser.GameObjects.Container;
  private face: Phaser.GameObjects.Image;
  private titleText: Phaser.GameObjects.Text;
  private effectText: Phaser.GameObjects.Text;
  private costText: Phaser.GameObjects.Text;

  private affordable = true;
  private playable = true;
  private dragging = false;
  private dragStartX = 0;
  private dragStartY = 0;

  private playCallback: ((card: CardView) => void) | null = null;

  constructor(scene: Phaser.Scene, data: CardViewData) {
    this.scene = scene;
    this.data = data;

    this.root = scene.add.container(0, 0);

    // Card face uses the real card_back texture, tinted by card type.
    this.face = scene.add
      .image(0, 0, 'card_back')
      .setScale(1.6)
      .setInteractive({ useHandCursor: true });
    this.face.setTint(TYPE_COLORS[data.type] ?? 0xaaaaaa);
    this.root.add(this.face);

    this.titleText = scene.add
      .text(0, -34, data.name, {
        fontFamily: 'Arial Black, Arial, sans-serif',
        fontSize: '12px',
        color: '#ffffff',
        stroke: '#1a1208',
        strokeThickness: 3,
        align: 'center',
        wordWrap: { width: 88 },
      })
      .setOrigin(0.5);
    this.effectText = scene.add
      .text(0, 4, effectLabel(data), {
        fontFamily: 'Arial Black, Arial, sans-serif',
        fontSize: '14px',
        color: '#ffe47a',
        stroke: '#1a1208',
        strokeThickness: 3,
      })
      .setOrigin(0.5);
    this.costText = scene.add
      .text(0, 38, `EP${data.cost}`, {
        fontFamily: 'Arial Black, Arial, sans-serif',
        fontSize: '12px',
        color: '#7fd8ff',
        stroke: '#1a1208',
        strokeThickness: 3,
      })
      .setOrigin(0.5);

    this.root.add([this.titleText, this.effectText, this.costText]);
    this.root.setDepth(40);

    this.face.on('pointerdown', this.handlePointerDown, this);
    this.face.on('pointerup', this.handlePointerUp, this);
    this.face.on('pointerout', this.handlePointerOut, this);
  }

  onPlay(callback: (card: CardView) => void): void {
    this.playCallback = callback;
  }

  /** Whether the card can currently be played (affordable AND player turn). */
  setAvailability(energy: number, isPlayerTurn: boolean): void {
    this.affordable = energy >= this.data.cost;
    this.playable = isPlayerTurn;
    const enabled = this.affordable && this.playable;
    this.face.setTint(
      enabled
        ? TYPE_COLORS[this.data.type] ?? 0xaaaaaa
        : 0x444444,
    );
    this.titleText.setAlpha(enabled ? 1 : 0.5);
    this.effectText.setAlpha(enabled ? 1 : 0.5);
    this.costText.setColor(this.affordable ? '#7fd8ff' : '#ff7777');
    this.face.input!.cursor = enabled ? 'pointer' : 'default';
  }

  private handlePointerDown(): void {
    if (!this.affordable || !this.playable) {
      // Rejected: unaffordable or not the player's turn — shake feedback.
      this.scene.tweens.add({
        targets: this.root,
        x: { from: this.root.x - 5, to: this.root.x + 5 },
        duration: 40,
        yoyo: true,
        repeat: 2,
      });
      return;
    }
    this.dragging = true;
    this.dragStartX = this.root.x;
    this.dragStartY = this.root.y;
    this.scene.children.bringToTop(this.root);
    this.scene.tweens.add({
      targets: this.root,
      scale: 1.1,
      y: this.root.y - 14,
      duration: 100,
    });
  }

  private handlePointerUp(): void {
    if (!this.dragging) return;
    this.dragging = false;
    const droppedOnBoard = this.root.y < this.dragStartY - 40;
    this.scene.tweens.add({
      targets: this.root,
      scale: 1,
      duration: 100,
    });
    if (droppedOnBoard && this.affordable && this.playable && this.playCallback) {
      this.playCallback(this);
    } else {
      // Snap back to hand slot.
      this.scene.tweens.add({
        targets: this.root,
        x: this.dragStartX,
        y: this.dragStartY,
        duration: 150,
        ease: 'Cubic.easeOut',
      });
    }
  }

  private handlePointerOut(): void {
    if (!this.dragging) return;
    this.dragging = false;
    this.scene.tweens.add({
      targets: this.root,
      scale: 1,
      x: this.dragStartX,
      y: this.dragStartY,
      duration: 150,
      ease: 'Cubic.easeOut',
    });
  }

  /** Called every frame by the hand layout while this card is held. */
  updateDrag(pointer: Phaser.Input.Pointer): void {
    if (this.dragging) {
      this.root.x = pointer.x;
      this.root.y = pointer.y;
    }
  }

  isDragging(): boolean {
    return this.dragging;
  }

  /** Click-to-play entry point (used by keyboard/quick-click flows). */
  tryPlay(): boolean {
    if (!this.affordable || !this.playable) return false;
    if (this.playCallback) this.playCallback(this);
    return true;
  }

  destroy(): void {
    this.root.destroy();
  }

  /**
   * Reflow a list of card views into the hand area, compressing spacing
   * when the hand overflows the available width (hand overflow reflow).
   */
  static layoutHand(
    cards: CardView[],
    centerX: number,
    baseY: number,
    maxWidth: number,
  ): void {
    const n = cards.length;
    if (n === 0) return;
    const cardWidth = 64 * 1.6; // face texture width * scale
    const gap = Math.min(
      cardWidth * 0.9,
      maxWidth / Math.max(1, n),
    );
    const totalWidth = gap * (n - 1) + cardWidth;
    const startX = centerX - totalWidth / 2 + cardWidth / 2;

    cards.forEach((card, i) => {
      if (card.isDragging()) return; // don't fight the player's drag
      const x = startX + i * gap;
      const lift = i - (n - 1) / 2;
      card.root.setDepth(40 + i);
      card.scene.tweens.add({
        targets: card.root,
        x,
        y: baseY + Math.abs(lift) * 2,
        duration: 200,
        ease: 'Cubic.easeOut',
      });
    });
  }
}