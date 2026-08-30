import Phaser from 'phaser';
import { LevelSection, Tile, TileType } from './LevelData';

export class SectionManager {
  private scene: Phaser.Scene;
  private sections: LevelSection[] = [];
  private platformGroup: Phaser.Physics.Arcade.Group;
  private spikeGroup: Phaser.Physics.Arcade.Group;
  private activeSections: Set<string> = new Set();
  private loadedSections: Set<string> = new Set();

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
    this.platformGroup = this.scene.physics.add.group({ immovable: true });
    this.spikeGroup = this.scene.physics.add.group({ immovable: true });
  }

  public init(sections: LevelSection[]): void {
    this.sections = sections;
  }

  public loadSections(sections: LevelSection[]): void {
    this.sections = sections;
    this.clearAllSections();
    this.loadedSections.clear();
  }

  public update(playerX: number): void {
    const camera = this.scene.cameras.main;
    const viewLeft = camera.scrollX;
    const viewRight = camera.scrollX + camera.width;

    // Check which sections are in view
    for (const section of this.sections) {
      const sectionRight = section.startX + section.width;
      const isInView = section.startX < viewRight && sectionRight > viewLeft;

      if (isInView && !this.loadedSections.has(section.id)) {
        this.loadSection(section);
        this.loadedSections.add(section.id);
      } else if (!isInView && this.loadedSections.has(section.id)) {
        this.unloadSection(section);
        this.loadedSections.delete(section.id);
      }
    }
  }

  private loadSection(section: LevelSection): void {
    for (const tile of section.tiles) {
      this.createTile(tile, section.startX);
    }
    this.activeSections.add(section.id);
  }

  private unloadSection(section: LevelSection): void {
    // In a real implementation, we would pool or destroy the objects
    // For now, we'll just clear the groups and reload when needed
    this.activeSections.delete(section.id);
  }

  private createTile(tile: Tile, sectionStartX: number): void {
    const x = sectionStartX + tile.x;
    const y = tile.y;

    if (tile.type === 'platform') {
      const platform = this.platformGroup.create(x, y, 'tiles');
      platform.setDisplaySize(tile.width || 32, tile.height || 32);
      platform.setOrigin(0, 0);
      (platform.body as Phaser.Physics.Arcade.Body).setSize(tile.width || 32, tile.height || 32);
    } else if (tile.type === 'spike') {
      const spike = this.spikeGroup.create(x, y, 'tiles');
      spike.setDisplaySize(tile.width || 32, tile.height || 32);
      spike.setOrigin(0, 0);
      (spike.body as Phaser.Physics.Arcade.Body).setSize(tile.width || 32, tile.height || 32);
    }
  }

  private clearAllSections(): void {
    this.platformGroup.clear(true, true);
    this.spikeGroup.clear(true, true);
    this.activeSections.clear();
    this.loadedSections.clear();
  }

  public getPlatformGroup(): Phaser.Physics.Arcade.Group {
    return this.platformGroup;
  }

  public getSpikeGroup(): Phaser.Physics.Arcade.Group {
    return this.spikeGroup;
  }
}