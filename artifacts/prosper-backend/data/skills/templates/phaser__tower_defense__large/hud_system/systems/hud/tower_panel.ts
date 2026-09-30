import Phaser from 'phaser';
import { HudButton } from './buttons';

export interface TowerPanelOptions {
  x: number;
  y: number;
  width: number;
  towerTypes: string[];
  onTowerSelect: (type: string) => void;
  onUpgrade: () => void;
  onSell: () => void;
}

/**
 * Side panel for the selected build spot: shows the tower types that can be
 * built, plus upgrade/sell controls when a tower already occupies the spot.
 * Hidden until a spot is selected.
 */
export class TowerPanel {
  private scene: Phaser.Scene;
  private container: Phaser.GameObjects.Container;
  private titleText: Phaser.GameObjects.Text;
  private infoText: Phaser.GameObjects.Text;
  private buildButtons: HudButton[] = [];
  private upgradeButton: HudButton;
  private sellButton: HudButton;
  private towerTypes: string[];
  private onTowerSelect: (type: string) => void;
  private onUpgrade: () => void;
  private onSell: () => void;

  constructor(scene: Phaser.Scene, opts: TowerPanelOptions) {
    this.scene = scene;
    this.towerTypes = opts.towerTypes;
    this.onTowerSelect = opts.onTowerSelect;
    this.onUpgrade = opts.onUpgrade;
    this.onSell = opts.onSell;

    this.container = scene.add.container(opts.x, opts.y).setScrollFactor(0).setDepth(1000);
    const width = opts.width;

    const bg = scene.add
      .rectangle(0, 0, width, 320, 0x222222, 0.85)
      .setOrigin(0, 0)
      .setStrokeStyle(2, 0x888888);
    this.container.add(bg);

    this.titleText = scene.add
      .text(12, 10, 'Selected Spot', {
        fontFamily: 'Georgia, serif',
        fontSize: '16px',
        color: '#ffffff',
      })
      .setOrigin(0, 0);
    this.container.add(this.titleText);

    this.infoText = scene.add
      .text(12, 34, '', {
        fontFamily: 'Georgia, serif',
        fontSize: '13px',
        color: '#cccccc',
        wordWrap: { width: width - 24 },
      })
      .setOrigin(0, 0);
    this.container.add(this.infoText);

    this.towerTypes.forEach((type, index) => {
      const btn = new HudButton(scene, {
        x: width / 2,
        y: 90 + index * 44,
        width: width - 24,
        height: 36,
        label: `Build ${type}`,
        onClick: () => this.onTowerSelect(type),
      });
      this.buildButtons.push(btn);
      this.container.add([btn.getRect(), btn.getText()]);
    });

    this.upgradeButton = new HudButton(scene, {
      x: width / 2,
      y: 90 + this.towerTypes.length * 44 + 8,
      width: width - 24,
      height: 36,
      label: 'Upgrade',
      onClick: () => this.onUpgrade(),
    });
    this.sellButton = new HudButton(scene, {
      x: width / 2,
      y: 90 + this.towerTypes.length * 44 + 52,
      width: width - 24,
      height: 36,
      label: 'Sell',
      fillColor: 0x663333,
      onClick: () => this.onSell(),
    });
    this.container.add([this.upgradeButton.getRect(), this.upgradeButton.getText()]);
    this.container.add([this.sellButton.getRect(), this.sellButton.getText()]);

    this.container.setVisible(false);
  }

  /** Show the panel in "empty spot" mode: build options enabled. */
  showEmptySpot(spotId: string, costs: Record<string, number | undefined>, gold: number): void {
    this.titleText.setText(`Spot: ${spotId}`);
    this.infoText.setText('Choose a tower to build.');
    this.buildButtons.forEach((btn, i) => {
      const type = this.towerTypes[i];
      const cost = costs[type];
      btn.setLabel(cost === undefined ? `Build ${type} (?)` : `Build ${type} (${cost}g)`);
      btn.setEnabled(cost !== undefined && cost <= gold);
    });
    this.upgradeButton.setVisible(false);
    this.sellButton.setVisible(false);
    this.container.setVisible(true);
  }

  /** Show the panel in "occupied spot" mode: upgrade/sell enabled. */
  showTowerSpot(
    spotId: string,
    towerType: string,
    tier: number | undefined,
    upgradeCost: number | undefined,
    sellRefund: number | undefined,
    gold: number,
    canUpgrade: boolean
  ): void {
    this.titleText.setText(`Spot: ${spotId}`);
    const tierLabel = tier === undefined ? '?' : String(tier);
    this.infoText.setText(`${towerType} — Tier ${tierLabel}`);
    this.buildButtons.forEach((btn) => btn.setVisible(false));
    this.upgradeButton.setLabel(
      upgradeCost === undefined ? 'Upgrade (?)' : `Upgrade (${upgradeCost}g)`
    );
    this.upgradeButton.setEnabled(canUpgrade && upgradeCost !== undefined && upgradeCost <= gold);
    this.upgradeButton.setVisible(true);
    this.sellButton.setLabel(
      sellRefund === undefined ? 'Sell (?)' : `Sell (+${sellRefund}g)`
    );
    this.sellButton.setVisible(true);
    this.container.setVisible(true);
  }

  hide(): void {
    this.container.setVisible(false);
  }

  isVisible(): boolean {
    return this.container.visible;
  }

  destroy(): void {
    this.buildButtons.forEach((btn) => btn.destroy());
    this.upgradeButton.destroy();
    this.sellButton.destroy();
    this.container.destroy();
  }
}