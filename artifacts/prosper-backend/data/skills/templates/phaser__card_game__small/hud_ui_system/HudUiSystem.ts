import Phaser from 'phaser';
import { Card } from '../card_system/CardSystem';
import { Enemy, IntentType } from '../battle_system/BattleSystem';

const TXT = {
  family: 'Arial Black, Arial, sans-serif',
  hud: 18,
  small: 13,
  title: 34,
  big: 48,
};

function labelForCard(card: Card): string {
  const type = card.def.type;
  const v = card.def.value;
  if (type === 'attack' || type === 'heavy_attack') return `ATK ${v}`;
  if (type === 'heal') return `HEAL ${v}`;
  if (type === 'block') return `BLK ${v}`;
  return '';
}

function costLabel(card: Card): string {
  return `EP${card.def.cost}`;
}

export class HudUiSystem {
  readonly scene: Phaser.Scene;

  private hpText!: Phaser.GameObjects.Text;
  private blockText!: Phaser.GameObjects.Text;
  private energyText!: Phaser.GameObjects.Text;
  private fightText!: Phaser.GameObjects.Text;
  private turnText!: Phaser.GameObjects.Text;
  private titleText!: Phaser.GameObjects.Text;
  private subtitleText!: Phaser.GameObjects.Text;
  private endTurnBtn!: Phaser.GameObjects.Text;
  private endTurnRect!: Phaser.GameObjects.Rectangle;
  private enemySprite!: Phaser.GameObjects.Image;
  private enemyHpText!: Phaser.GameObjects.Text;
  private enemyHpBar!: Phaser.GameObjects.Image;
  private intentIcon!: Phaser.GameObjects.Image;
  private intentLabel!: Phaser.GameObjects.Text;
  private drawPileImage!: Phaser.GameObjects.Image;
  private drawPileCount!: Phaser.GameObjects.Text;
  private discardPileImage!: Phaser.GameObjects.Image;
  private discardPileCount!: Phaser.GameObjects.Text;
  private cardSlots: Phaser.GameObjects.Rectangle[] = [];
  private handCards: Phaser.GameObjects.Image[] = [];
  private handLabels: Phaser.GameObjects.Text[] = [];
  private handCostTexts: Phaser.GameObjects.Text[] = [];
  private handEffectStrips: Phaser.GameObjects.Rectangle[] = [];
  private rewardButtons: Phaser.GameObjects.Image[] = [];
  private rewardLabels: Phaser.GameObjects.Text[] = [];
  private damageNumbers: Phaser.GameObjects.Text[] = [];
  private phaseBanner!: Phaser.GameObjects.Text;
  private bg!: Phaser.GameObjects.Rectangle;

  private clickCallback: ((index: number) => void) | null = null;
  private endTurnCallback: (() => void) | null = null;
  private rewardCallback: ((index: number) => void) | null = null;

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
  }

  build(width: number, height: number): void {
    const { width: w, height: h } = this.scene.scale;

    // Dark green felt table: solid color rect (avoids tileSprite edge artifacts)
    this.bg = this.scene.add.rectangle(0, 0, w, h, 0x2a4a2a).setOrigin(0, 0).setDepth(-10);

    const barStyle = { fontFamily: TXT.family, fontSize: `${TXT.hud}px`, color: '#e8d8c4', stroke: '#1a2a1a', strokeThickness: 5 };

    this.hpText = this.scene.add.text(16, 12, '', barStyle).setDepth(30);
    this.blockText = this.scene.add.text(16, 38, '', { ...barStyle, fontSize: `${TXT.small}px`, strokeThickness: 3 }).setDepth(30);
    this.energyText = this.scene.add.text(16, 60, '', { ...barStyle, fontSize: `${TXT.hud}px`, color: '#7fd8ff', strokeThickness: 5 }).setDepth(30);
    this.fightText = this.scene.add.text(w - 16, 12, '', { ...barStyle, color: '#c9d6e8' }).setOrigin(1, 0).setDepth(30);
    this.turnText = this.scene.add.text(w - 16, 38, '', { ...barStyle, fontSize: `${TXT.small}px`, color: '#a8b8c8', strokeThickness: 3 }).setOrigin(1, 0).setDepth(30);

    this.phaseBanner = this.scene.add.text(w / 2, h * 0.20, '', {
      fontFamily: TXT.family, fontSize: `${TXT.big}px`, color: '#ffe47a', stroke: '#1a2a1a', strokeThickness: 10,
    }).setOrigin(0.5).setDepth(50).setAlpha(0);

    // Enemy in upper area: intent icon + label above, then enemy sprite, then HP bar below
    const enemyCenterX = w / 2;
    const enemyCenterY = h * 0.42;

    // Intent: small icon (~40px) + text, centered above the enemy, never overlapping
    const intentSize = 40;
    const intentGap = 8;
    const enemyHalfH = 32 * 3.2; // enemy die visual half-height
    const intentTopY = enemyCenterY - enemyHalfH - intentSize - intentGap;
    const iconCenterY = intentTopY + intentSize / 2;
    const labelY = iconCenterY + intentSize / 2 + intentGap;
    this.intentIcon = this.scene.add.image(enemyCenterX, iconCenterY, 'intent_attack')
      .setDepth(15).setScale(intentSize / 64);
    this.intentLabel = this.scene.add.text(enemyCenterX, labelY, '', {
      fontFamily: 'Arial, sans-serif', fontSize: '13px', color: '#ffffff', stroke: '#1a2a1a', strokeThickness: 4,
    }).setOrigin(0.5, 0).setDepth(20);

    this.enemySprite = this.scene.add.image(enemyCenterX, enemyCenterY, 'enemy_die').setDepth(15).setScale(3.2);
    // Enemy HP bar: pack image (player_health chip) scaled/tinted as the bar + "HP/max" under enemy
    const hpBarY = enemyCenterY + enemyHalfH + 30;
    this.enemyHpBar = this.scene.add.image(enemyCenterX, hpBarY, 'player_health').setDepth(16).setScale(3.0, 0.5);
    this.enemyHpText = this.scene.add.text(enemyCenterX, hpBarY + 22, '', {
      fontFamily: TXT.family, fontSize: `${TXT.hud}px`, color: '#ff8a8a', stroke: '#1a2a1a', strokeThickness: 5,
    }).setOrigin(0.5).setDepth(30);

    // End turn button: wide enough for "END TURN (E)" on one line, right of hand
    const btnW = 160;
    const btnH = 50;
    const btnX = 840;
    const btnY = h - 30;
    this.endTurnRect = this.scene.add.rectangle(btnX, btnY, btnW, btnH, 0x7cfc00).setDepth(40).setStrokeStyle(3, 0xffffff);
    this.endTurnBtn = this.scene.add.text(btnX, btnY, 'END TURN (E)', {
      fontFamily: 'Arial, sans-serif', fontSize: '14px', color: '#0b0820', stroke: '#ffffff', strokeThickness: 2,
      wordWrap: { width: btnW - 16, useAdvancedWrap: false },
    }).setOrigin(0.5).setDepth(41);

    this.endTurnRect.setInteractive({ pixelPerfect: false, useBounds: true })
      .on('pointerdown', () => this.endTurnCallback && this.endTurnCallback());
    this.endTurnBtn.setInteractive({ pixelPerfect: false, useBounds: true })
      .on('pointerdown', () => this.endTurnCallback && this.endTurnCallback());

    // Draw pile (bottom-left) and discard pile (bottom-right, right of END TURN button)
    const pileY = h - 30;
    const pileScale = 0.5;
    this.drawPileImage = this.scene.add.image(40, pileY, 'card_back').setDepth(20).setScale(pileScale);
    this.drawPileCount = this.scene.add.text(40, pileY, '0', {
      fontFamily: 'Arial, sans-serif', fontSize: '14px', color: '#c9d6e8', stroke: '#1a2a1a', strokeThickness: 3,
    }).setOrigin(0.5).setDepth(21);
    const discardX = 940;
    this.discardPileImage = this.scene.add.image(discardX, pileY, 'card_back').setDepth(20).setScale(pileScale).setFlipX(true);
    this.discardPileCount = this.scene.add.text(discardX, pileY, '0', {
      fontFamily: 'Arial, sans-serif', fontSize: '14px', color: '#c9d6e8', stroke: '#1a2a1a', strokeThickness: 3,
    }).setOrigin(0.5).setDepth(21);

    this.makeCardSlots();
    this.hideRewards();
  }

  private makeCardSlots(): void {
    const { width: w } = this.scene.scale;
    const y = 470;
    const cardW = 64;
    const cardH = 64;
    const slotScale = 1.9;
    const gap = 14;
    const totalWidth = 5 * cardW * slotScale + 4 * gap;
    let startX = w / 2 - totalWidth / 2;
    for (let i = 0; i < 5; i++) {
      const slot = this.scene.add
        .rectangle(startX + i * (cardW * slotScale + gap), y, cardW * slotScale, cardH * slotScale, 0x3a3a4a, 0.35)
        .setStrokeStyle(3, 0x7fd8ff).setDepth(5);
      this.cardSlots.push(slot);
    }
  }

  onCardClick(cb: (index: number) => void): void { this.clickCallback = cb; }
  onEndTurn(cb: () => void): void { this.endTurnCallback = cb; }
  onReward(cb: (index: number) => void): void { this.rewardCallback = cb; }

  updateStats(hp: number, maxHp: number, block: number, energy: number, maxEnergy: number, fight: number, totalFights: number, turn: number): void {
    this.hpText.setText(`HP ${hp}/${maxHp}`);
    this.hpText.setTint(hp > maxHp * 0.3 ? 0xffffff : 0xff8a8a);
    this.blockText.setText(`BLOCK +${block}`);
    this.energyText.setText(`EP ${energy}/${maxEnergy}`);
    this.fightText.setText(`FIGHT ${fight}/${totalFights}`);
    this.turnText.setText(`TURN ${turn}`);
  }

  showHand(cards: Card[]): void {
    this.clearHand();
    this.drawPileImage.setVisible(true);
    this.drawPileCount.setVisible(true);
    this.discardPileImage.setVisible(true);
    this.discardPileCount.setVisible(true);
    const slotScale = 1.9;
    cards.forEach((card, i) => {
      const slot = this.cardSlots[i];
      if (!slot) return;
      const cardW = 64;
      const scaledCardW = cardW * slotScale;
      const halfW = scaledCardW / 2;
      const img = this.scene.add.image(slot.x, slot.y, card.def.texture).setDepth(10).setScale(slotScale);
      img.setInteractive({ pixelPerfect: false, useBounds: true });
      img.on('pointerdown', () => {
        this.animateCardPlay(img, slot.x, slot.y);
        this.clickCallback && this.clickCallback(i);
      });
      this.handCards.push(img);

      // Effect text on dark strip at bottom of card
      const effect = labelForCard(card);
      const stripHeight = 18;
      const stripY = slot.y + halfW - stripHeight / 2 - 2;
      const strip = this.scene.add.rectangle(slot.x, stripY, scaledCardW, stripHeight, 0x000000, 0.7)
        .setDepth(11);
      const effectText = this.scene.add.text(slot.x, stripY, effect, {
        fontFamily: 'Arial, sans-serif', fontSize: '11px', color: '#ffffff', stroke: '#1a2a1a', strokeThickness: 2,
      }).setOrigin(0.5).setDepth(12);
      this.handEffectStrips.push(strip);
      this.handLabels.push(effectText);

      // Cost chip at top-left corner of card
      const cost = costLabel(card);
      const costX = slot.x - halfW + 14;
      const costY = slot.y - halfW + 14;
      const costText = this.scene.add.text(costX, costY, cost, {
        fontFamily: 'Arial, sans-serif', fontSize: '10px', color: '#ffe47a', stroke: '#1a2a1a', strokeThickness: 2,
      }).setOrigin(0.5).setDepth(12);
      this.handCostTexts.push(costText);
    });
  }

  private animateCardPlay(img: Phaser.GameObjects.Image, fromX: number, fromY: number): void {
    this.scene.tweens.add({
      targets: img, x: this.scene.scale.width / 2, y: this.scene.scale.height * 0.38,
      scale: 2.4, duration: 220, ease: 'Quad.out',
    });
  }

  clearHand(): void {
    this.handCards.forEach(c => { try { c.destroy(); } catch {} });
    this.handCards = [];
    this.handLabels.forEach(c => { try { c.destroy(); } catch {} });
    this.handLabels = [];
    this.handCostTexts.forEach(c => { try { c.destroy(); } catch {} });
    this.handCostTexts = [];
    this.handEffectStrips.forEach(c => { try { c.destroy(); } catch {} });
    this.handEffectStrips = [];
  }

  showEnemy(enemy: Enemy): void {
    this.enemySprite.setTexture(enemy.texture);
    this.enemySprite.setDepth(15);
    this.enemySprite.clearTint();
    this.enemySprite.setScale(enemy.isBoss ? 3.2 : 2.4);
  }

  hideEnemy(): void {
    this.enemySprite.setVisible(false);
  }

  showEnemyHp(enemy: Enemy): void {
    const pct = Math.max(0, enemy.health / enemy.maxHealth);
    let color = '#ff8a8a';
    if (enemy.health > enemy.maxHealth * 0.5) color = '#c9d6e8';
    else if (enemy.health > enemy.maxHealth * 0.25) color = '#ffe47a';
    this.enemyHpBar.setScale(3.0 * pct, 0.5);
    this.enemyHpText.setText(`${Math.ceil(enemy.health)} / ${enemy.maxHealth}`);
    this.enemyHpText.setColor(color);
  }

  showIntent(intent: IntentType, value: number): void {
    const iconMap: Record<IntentType, string> = {
      attack: 'intent_attack', block: 'intent_block', buff: 'intent_buff',
      heal: 'intent_block',
    };
    this.intentIcon.setTexture(iconMap[intent]);
    this.intentIcon.setTintFill(intent === 'attack' ? 0xc62828 : intent === 'block' ? 0x2e7d32 : intent === 'heal' ? 0x4caf50 : 0x4a6fa0);
    let label = '';
    if (intent === 'attack') label = `ATK ${value}`;
    else if (intent === 'block') label = `BLOCK ${value}`;
    else if (intent === 'heal') label = `HEAL ${value}`;
    else if (intent === 'buff') label = `BUFF +${value}`;
    this.intentLabel.setText(label);
  }

  showDamage(x: number, y: number, amount: number, isCritical = false): void {
    const color = isCritical ? '#ff5555' : '#ffe47a';
    const text = this.scene.add.text(x, y, `-${amount}`, {
      fontFamily: TXT.family, fontSize: '22px', color, stroke: '#0b0820', strokeThickness: 4,
    }).setOrigin(0.5).setDepth(35);
    this.damageNumbers.push(text);
    this.scene.tweens.add({
      targets: text, y: y - 48, alpha: 0, duration: 700, ease: 'Quad.out',
      onComplete: () => { try { text.destroy(); } catch {} },
    });
  }

  showPlayerDamage(x: number, y: number, amount: number): void {
    const text = this.scene.add.text(x, y, `-${amount}`, {
      fontFamily: TXT.family, fontSize: '20px', color: '#ff8a8a', stroke: '#0b0820', strokeThickness: 4,
    }).setOrigin(0.5).setDepth(35);
    this.damageNumbers.push(text);
    this.scene.cameras.main.shake(120, 0.005);
    this.scene.tweens.add({
      targets: text, y: y - 36, alpha: 0, duration: 600, ease: 'Quad.out',
      onComplete: () => { try { text.destroy(); } catch {} },
    });
  }

  showPhaseBanner(text: string, color = '#ffe47a'): void {
    this.phaseBanner.setText(text).setColor(color).setAlpha(0).setDepth(50);
    this.scene.tweens.add({
      targets: this.phaseBanner, alpha: [0, 1, 1, 0],
      y: this.scene.scale.height * 0.20,
      yoyo: true, hold: 700, duration: 300, ease: 'Quad.out',
    });
  }

  hidePhaseBanner(): void { this.phaseBanner.setAlpha(0); }

  setEndTurnActive(active: boolean): void {
    this.endTurnRect.setFillStyle(active ? 0x7cfc00 : 0x555555);
    this.endTurnBtn.setColor(active ? '#0b0820' : '#888888');
  }

  showRewards(cards: { card: { texture: string; suit: string }; label: string }[]): void {
    this.hideHand();
    this.hideEndTurn();
    const { width: w, height: h } = this.scene.scale;
    cards.forEach((choice, i) => {
      const x = w * 0.2 + i * w * 0.3;
      const btn = this.scene.add.image(x, h * 0.65, choice.card.texture).setScale(1.9).setDepth(30);
      btn.setInteractive({ pixelPerfect: false, useBounds: true });
      btn.on('pointerdown', () => this.rewardCallback && this.rewardCallback(i));
      this.rewardButtons.push(btn);
      const label = this.scene.add.text(x, h * 0.78, choice.label, {
        fontFamily: 'Arial, sans-serif', fontSize: '15px', color: '#ffffff', stroke: '#0b0820', strokeThickness: 4,
      }).setOrigin(0.5).setDepth(30);
      this.rewardLabels.push(label);
    });
  }

  hideRewards(): void {
    this.rewardButtons.forEach(b => { try { b.destroy(); } catch {} });
    this.rewardLabels.forEach(l => { try { l.destroy(); } catch {} });
    this.rewardButtons = [];
    this.rewardLabels = [];
  }

  hideHand(): void { this.clearHand(); this.drawPileImage.setVisible(false); this.drawPileCount.setVisible(false); this.discardPileImage.setVisible(false); this.discardPileCount.setVisible(false); }
  hideEndTurn(): void { this.endTurnRect.setVisible(false); this.endTurnBtn.setVisible(false); }
  showEndTurn(): void { this.endTurnRect.setVisible(true); this.endTurnBtn.setVisible(true); }

  hideEnemyDisplay(): void { this.enemySprite.setVisible(false); this.enemyHpBar.setVisible(false); this.enemyHpText.setText(''); this.intentIcon.setVisible(false); this.intentLabel.setVisible(false); }
  showEnemyDisplay(): void { this.enemySprite.setVisible(true); this.enemyHpBar.setVisible(true); this.enemyHpText.setVisible(true); this.intentIcon.setVisible(true); this.intentLabel.setVisible(true); }

  updatePiles(drawCount: number, discardCount: number): void {
    this.drawPileCount.setText(String(drawCount));
    this.discardPileCount.setText(String(discardCount));
  }

  fadeOut(duration: number, cb: () => void): void {
    this.scene.cameras.main.fadeOut(duration, 0, 0, 0);
    this.scene.cameras.main.once('camerafadeoutcomplete', cb);
  }

  destroy(): void {
    for (const c of [...this.handCards, ...this.rewardButtons, ...this.damageNumbers, ...this.handLabels, ...this.handCostTexts, ...this.handEffectStrips]) {
      try { c.destroy(); } catch {}
    }
    try { this.bg.destroy(); } catch {}
    try { this.enemySprite.destroy(); } catch {}
    try { this.enemyHpBar.destroy(); } catch {}
    try { this.enemyHpText.destroy(); } catch {}
    try { this.intentIcon.destroy(); } catch {}
    try { this.intentLabel.destroy(); } catch {}
    try { this.endTurnRect.destroy(); } catch {}
    try { this.endTurnBtn.destroy(); } catch {}
    try { this.drawPileImage.destroy(); } catch {}
    try { this.drawPileCount.destroy(); } catch {}
    try { this.discardPileImage.destroy(); } catch {}
    try { this.discardPileCount.destroy(); } catch {}
  }
}
