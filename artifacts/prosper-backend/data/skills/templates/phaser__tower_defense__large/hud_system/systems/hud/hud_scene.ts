import Phaser from 'phaser';
import { GoldDisplay } from './gold_display';
import { LivesDisplay } from './lives_display';
import { WaveDisplay } from './wave_display';
import { TowerPanel } from './tower_panel';
import { HudButton, createDebouncedClick } from './buttons';

/** Read-only snapshot of the game state the HUD validates against each frame. */
export interface HudStateSource {
  getGold(): number | undefined;
  getLives(): number | undefined;
  getCurrentWave(): number | undefined;
  getTotalWaves(): number | undefined;
  isWaveActive(): boolean;
  canCallWave(): boolean;
  isPaused(): boolean;
  getSelectedSpotId(): string | null;
  getSelectedSpotTowerType(): string | null;
  getSelectedTowerTier(): number | undefined;
  getTowerCost(type: string): number | undefined;
  getUpgradeCost(): number | undefined;
  getSellRefund(): number | undefined;
}

export interface HudCallbacks {
  onCallWave(): void;
  onPauseToggle(): void;
  onTowerSelect(type: string): void;
  onUpgrade(): void;
  onSell(): void;
}

export const HUD_TOWER_TYPES = ['gun', 'cannon', 'frost'];

/**
 * Gameplay HUD overlay. Fixed to the camera (scrollFactor 0) so it never moves
 * with the world. Validates every read against the state source each frame;
 * invalid reads render a placeholder instead of NaN.
 */
export class HudScene extends Phaser.Scene {  preload() {
    this.load.image(
      'enemy_boss',
      'asset_manifest/assets/downloaded/enemy_boss/towerDefense_tile271.png'
    );
    this.load.image(
      'enemy_brown',
      'asset_manifest/assets/downloaded/enemy_brown/towerDefense_tile247.png'
    );
    this.load.image(
      'enemy_green',
      'asset_manifest/assets/downloaded/enemy_green/towerDefense_tile245.png'
    );
    this.load.image(
      'enemy_grey',
      'asset_manifest/assets/downloaded/enemy_grey/towerDefense_tile248.png'
    );
    this.load.image(
      'enemy_red',
      'asset_manifest/assets/downloaded/enemy_red/towerDefense_tile246.png'
    );
    this.load.image(
      'enemy_tank_green',
      'asset_manifest/assets/downloaded/enemy_tank_green/towerDefense_tile268.png'
    );
    this.load.image(
      'enemy_tank_sand',
      'asset_manifest/assets/downloaded/enemy_tank_sand/towerDefense_tile269.png'
    );
    this.load.image(
      'explosion_1',
      'asset_manifest/assets/downloaded/explosion_1/towerDefense_tile019.png'
    );
  }

  create() {
    const width = this.scale.width;

    this.goldDisplay = new GoldDisplay(this, 16, 12);
    this.livesDisplay = new LivesDisplay(this, 16, 40);
    this.waveDisplay = new WaveDisplay(this, width - 16, 12);

    this.callWaveButton = new HudButton(this, {
      x: width - 90,
      y: 64,
      width: 140,
      height: 40,
      label: 'Call Wave',
      onClick: createDebouncedClick(() => this.callbacks?.onCallWave()),
    });
    this.pauseButton = new HudButton(this, {
      x: width - 90,
      y: 116,
      width: 140,
      height: 40,
      label: 'Pause',
      onClick: createDebouncedClick(() => this.callbacks?.onPauseToggle()),
    });

    this.pausedBanner = this.add
      .text(width / 2, this.scale.height / 2, 'PAUSED', {
        fontFamily: 'Georgia, serif',
        fontSize: '48px',
        color: '#ffffff',
        backgroundColor: '#000000aa',
        padding: { x: 24, y: 12 },
      })
      .setOrigin(0.5)
      .setScrollFactor(0)
      .setDepth(1100)
      .setVisible(false);

    this.towerPanel = new TowerPanel(this, {
      x: width - 200,
      y: 160,
      width: 184,
      towerTypes: HUD_TOWER_TYPES,
      onTowerSelect: (type) => this.callbacks?.onTowerSelect(type),
      onUpgrade: () => this.callbacks?.onUpgrade(),
      onSell: () => this.callbacks?.onSell(),
    });
  }

  update(_time: number, _delta: number) {
    const s = this.stateSource;
    if (!s) return;

    const gold = s.getGold();
    this.goldDisplay.setGold(gold);
    this.livesDisplay.setLives(s.getLives());
    this.waveDisplay.setWave(s.getCurrentWave(), s.getTotalWaves());

    this.callWaveButton.setEnabled(s.canCallWave());
    this.callWaveButton.setLabel(s.isWaveActive() ? 'Wave Active' : 'Call Wave');
    this.pauseButton.setLabel(s.isPaused() ? 'Resume' : 'Pause');
    this.pausedBanner.setVisible(s.isPaused());

    const spotId = s.getSelectedSpotId();
    if (spotId === null) {
      this.towerPanel.hide();
      return;
    }
    const towerType = s.getSelectedSpotTowerType();
    if (towerType === null) {
      const costs: Record<string, number | undefined> = {};
      for (const type of HUD_TOWER_TYPES) costs[type] = s.getTowerCost(type);
      this.towerPanel.showEmptySpot(spotId, costs, gold ?? 0);
    } else {
      this.towerPanel.showTowerSpot(
        spotId,
        towerType,
        s.getSelectedTowerTier(),
        s.getUpgradeCost(),
        s.getSellRefund(),
        gold ?? 0,
        s.getUpgradeCost() !== undefined
      );
    }
  }

  private stateSource: HudStateSource | null = null;
  private callbacks: HudCallbacks | null = null;
  private goldDisplay!: GoldDisplay;
  private livesDisplay!: LivesDisplay;
  private waveDisplay!: WaveDisplay;
  private towerPanel!: TowerPanel;
  private callWaveButton!: HudButton;
  private pauseButton!: HudButton;
  private pausedBanner!: Phaser.GameObjects.Text;

  constructor() {
    // Registered under the declared scene key 'game' per the scene manifest.
    super({ key: 'game' });
  }

  

  /** Wire the HUD to a live game state and callback set. */
  bind(stateSource: HudStateSource, callbacks: HudCallbacks): void {
    this.stateSource = stateSource;
    this.callbacks = callbacks;
  }

  

  
}