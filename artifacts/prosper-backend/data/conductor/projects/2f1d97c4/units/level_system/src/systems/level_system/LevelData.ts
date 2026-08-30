export type TileType = 'platform' | 'spike' | 'empty';
export type EnemyType = 'slime' | 'bat' | 'squirrel';

export interface Tile {
  x: number;
  y: number;
  type: TileType;
  width?: number;
  height?: number;
}

export interface EnemySpawn {
  x: number;
  y: number;
  type: EnemyType;
  range?: number; // Patrol range for enemies
}

export interface LevelSection {
  id: string;
  startX: number;
  width: number;
  tiles: Tile[];
  enemySpawns: EnemySpawn[];
  acornSpawns: { x: number; y: number }[];
}

export interface Level {
  id: number;
  name: string;
  sections: LevelSection[];
  checksum: string;
}

export interface ChecksumData {
  levelNumber: number;
  sections: LevelSection[];
}

export class LevelData {
  private levels: Level[] = [
    {
      id: 1,
      name: 'Forest Beginning',
      sections: [
        {
          id: 'section1',
          startX: 0,
          width: 800,
          tiles: [
            { x: 0, y: 500, type: 'platform', width: 800, height: 50 },
            { x: 200, y: 400, type: 'platform', width: 100, height: 20 },
            { x: 400, y: 350, type: 'platform', width: 100, height: 20 }
          ],
          enemySpawns: [
            { x: 300, y: 450, type: 'slime', range: 100 }
          ],
          acornSpawns: [
            { x: 250, y: 380 },
            { x: 450, y: 330 }
          ]
        },
        {
          id: 'section2',
          startX: 800,
          width: 800,
          tiles: [
            { x: 800, y: 500, type: 'platform', width: 800, height: 50 },
            { x: 1000, y: 400, type: 'platform', width: 100, height: 20 },
            { x: 1200, y: 300, type: 'platform', width: 100, height: 20 },
            { x: 1400, y: 450, type: 'spike' }
          ],
          enemySpawns: [
            { x: 1100, y: 450, type: 'bat', range: 150 }
          ],
          acornSpawns: [
            { x: 1050, y: 380 },
            { x: 1250, y: 280 }
          ]
        }
      ],
      checksum: 'a1b2c3d4' // Example checksum
    },
    {
      id: 2,
      name: 'Deep Forest',
      sections: [
        {
          id: 'section1',
          startX: 0,
          width: 1000,
          tiles: [
            { x: 0, y: 500, type: 'platform', width: 1000, height: 50 },
            { x: 200, y: 400, type: 'platform', width: 100, height: 20 },
            { x: 500, y: 350, type: 'platform', width: 100, height: 20 }
          ],
          enemySpawns: [
            { x: 300, y: 450, type: 'squirrel', range: 200 }
          ],
          acornSpawns: [
            { x: 250, y: 380 },
            { x: 550, y: 330 }
          ]
        }
      ],
      checksum: 'e5f6g7h8'
    },
    {
      id: 3,
      name: 'Canopy Climb',
      sections: [
        {
          id: 'section1',
          startX: 0,
          width: 1200,
          tiles: [
            { x: 0, y: 500, type: 'platform', width: 1200, height: 50 },
            { x: 300, y: 400, type: 'platform', width: 100, height: 20 },
            { x: 600, y: 300, type: 'platform', width: 100, height: 20 },
            { x: 900, y: 200, type: 'platform', width: 100, height: 20 }
          ],
          enemySpawns: [
            { x: 400, y: 450, type: 'bat', range: 300 },
            { x: 700, y: 350, type: 'slime', range: 100 }
          ],
          acornSpawns: [
            { x: 350, y: 380 },
            { x: 650, y: 280 },
            { x: 950, y: 180 }
          ]
        }
      ],
      checksum: 'i9j0k1l2'
    }
  ];

  public getLevel(levelNumber: number): Level | undefined {
    return this.levels.find(level => level.id === levelNumber);
  }

  public validateChecksum(data: ChecksumData): boolean {
    const level = this.getLevel(data.levelNumber);
    if (!level) return false;

    // Simple checksum validation (in production, use a proper hash function)
    const calculatedChecksum = this.calculateSimpleChecksum(data.sections);
    return calculatedChecksum === level.checksum;
  }

  private calculateSimpleChecksum(sections: LevelSection[]): string {
    let checksum = '';
    sections.forEach(section => {
      checksum += section.id + section.startX + section.width;
      section.tiles.forEach(tile => {
        checksum += tile.x + tile.y + tile.type;
      });
      section.enemySpawns.forEach(spawn => {
        checksum += spawn.x + spawn.y + spawn.type;
      });
      section.acornSpawns.forEach(acorn => {
        checksum += acorn.x + acorn.y;
      });
    });
    // Simple hash for demonstration
    return checksum.split('').reduce((a, b) => {
      a = ((a << 5) - a) + b.charCodeAt(0);
      return a & a;
    }, 0).toString(16).substring(0, 8);
  }
}