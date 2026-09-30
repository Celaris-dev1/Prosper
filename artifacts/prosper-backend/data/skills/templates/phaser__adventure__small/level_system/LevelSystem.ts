import Phaser from 'phaser';

export interface EnemySpawn {
  x: number;
  y: number;
  kind: string;
}

export interface Collectible {
  x: number;
  y: number;
  type: 'key' | 'chest' | 'potion' | 'coin' | 'stairs' | 'door';
}

export interface RoomData {
  width: number;
  height: number;
  floor: boolean[][];
  wall: boolean[][];
  enemySpawns: EnemySpawn[];
  collectibles: Collectible[];
  playerStart: { x: number; y: number };
  offsetX?: number;
  offsetY?: number;
}

const TILE_SIZE = 60;

const VIEW_W = 960;
const VIEW_H = 540;
const TILES_W = 15;
const TILES_H = 9;

const FLOOR_1: string[] = [
  '###############',
  '#....1.k..2..4#',
  '#..C#######..C#',
  '#..#.....#..#.#',
  '#..c.+.#....#.#',
  '#..#C..#..2..##',
  '#..#######..C.#',
  '#....3..s.....#',
  '###############',
];

const FLOOR_2: string[] = [
  '###############',
  '#...2.3.......#',
  '#..C####C#..#.#',
  '#..#k...#...#.#',
  '#..#..+.#...#.#',
  '#..#C..c#..4.C#',
  '#..####C#..#.#',
  '#C..1..5s....C#',
  '###############',
];

const FLOOR_3: string[] = [
  '###############',
  '#...b....C....#',
  '#..#####C#..#.#',
  '#..#....C#..#.#',
  '#..#...P#..2C##',
  '#..#....#..C#.#',
  '#..#####C#.#.#',
  '#C..........C#',
  '###############',
];

function parseRoom(layout: string[]): RoomData {
  const height = layout.length;
  const width = Math.max(...layout.map(l => l.length));
  const floor: boolean[][] = [];
  const wall: boolean[][] = [];
  const enemySpawns: EnemySpawn[] = [];
  const collectibles: Collectible[] = [];
  let playerStart = { x: TILE_SIZE * 7, y: TILE_SIZE * 5 };

  for (let y = 0; y < height; y++) {
    const floorRow: boolean[] = [];
    const wallRow: boolean[] = [];
    for (let x = 0; x < width; x++) {
      const ch = layout[y]?.[x] ?? ' ';
      const isWall = ch === '#';
      floorRow.push(!isWall);
      wallRow.push(isWall);

      const rx = x * TILE_SIZE + TILE_SIZE / 2;
      const ry = y * TILE_SIZE + TILE_SIZE / 2;

      switch (ch) {
        case '1': case '2':
          enemySpawns.push({ x: rx, y: ry, kind: 'slime' });
          break;
        case '3': case '4':
          enemySpawns.push({ x: rx, y: ry, kind: 'bat' });
          break;
        case '5': case '6':
          enemySpawns.push({ x: rx, y: ry, kind: 'spider' });
          break;
        case 'b':
          enemySpawns.push({ x: rx, y: ry, kind: 'boss' });
          break;
        case 'k':
          collectibles.push({ x: rx, y: ry, type: 'key' });
          break;
        case 'c':
          collectibles.push({ x: rx, y: ry, type: 'chest' });
          break;
        case 's':
          collectibles.push({ x: rx, y: ry, type: 'stairs' });
          break;
        case '+':
          collectibles.push({ x: rx, y: ry, type: 'door' });
          break;
        case 'C':
          collectibles.push({ x: rx, y: ry, type: 'coin' });
          break;
        case 'P':
          playerStart = { x: rx, y: ry };
          break;
      }
    }
    floor.push(floorRow);
    wall.push(wallRow);
  }

  // If no player start found, use center
  if (!playerStart) playerStart = { x: width * TILE_SIZE / 2, y: height * TILE_SIZE / 2 };

  // Center the room in the 960x540 view
  const roomW = width * TILE_SIZE;
  const roomH = height * TILE_SIZE;
  const offsetX = Math.max(0, Math.floor((VIEW_W - roomW) / 2));
  const offsetY = Math.max(0, Math.floor((VIEW_H - roomH) / 2));

  // Adjust positions by offset
  const adjustedSpawns = enemySpawns.map(s => ({ ...s, x: s.x + offsetX, y: s.y + offsetY }));
  const adjustedCollectibles = collectibles.map(c => ({ ...c, x: c.x + offsetX, y: c.y + offsetY }));
  const adjustedPlayerStart = { x: playerStart.x + offsetX, y: playerStart.y + offsetY };

  return { width, height, floor, wall, enemySpawns: adjustedSpawns, collectibles: adjustedCollectibles, playerStart: adjustedPlayerStart, offsetX, offsetY };
}

export const ROOMS: RoomData[] = [
  parseRoom(FLOOR_1),
  parseRoom(FLOOR_2),
  parseRoom(FLOOR_3),
];

export class LevelSystem {
  readonly scene: Phaser.Scene;
  readonly tileSize: number;
  readonly wallGroup: Phaser.Physics.Arcade.StaticGroup;
  readonly floorTileSprites: Phaser.GameObjects.Sprite[] = [];
  private currentRoomIndex: number = 0;
  private wallSprites: Phaser.Physics.Arcade.Sprite[] = [];

  constructor(scene: Phaser.Scene, tileSize: number = TILE_SIZE) {
    this.scene = scene;
    this.tileSize = tileSize;

    const room = ROOMS[0];
    const ox = room.offsetX ?? 0;
    const oy = room.offsetY ?? 0;
    const w = room.width * tileSize;
    const h = room.height * tileSize;

     // Wall physics group
    this.wallGroup = scene.physics.add.staticGroup();

    // Set world bounds to cover the room area (so player can move within room)
    scene.physics.world.setBounds(0, 0, VIEW_W, VIEW_H);
    scene.cameras.main.setBounds(0, 0, VIEW_W, VIEW_H);

    this.loadRoom(0);
  }

  get currentRoom(): RoomData {
    return ROOMS[this.currentRoomIndex];
  }

  getRoomIndex(): number {
    return this.currentRoomIndex;
  }

  getFloorCount(): number {
    return ROOMS.length;
  }

  isLastFloor(): boolean {
    return this.currentRoomIndex === ROOMS.length - 1;
  }

  private clearWalls(): void {
    this.wallGroup.clear(true, true);
    for (const s of this.wallSprites) {
      s.destroy();
    }
    this.wallSprites = [];
  }

  private clearFloorTiles(): void {
    for (const t of this.floorTileSprites) {
      t.destroy();
    }
    this.floorTileSprites = [];
  }

  loadRoom(roomIndex: number): void {
    this.currentRoomIndex = roomIndex;
    const room = ROOMS[roomIndex];
    this.clearWalls();
    this.clearFloorTiles();

    const offsetX = room.offsetX ?? 0;
    const offsetY = room.offsetY ?? 0;

    // Fill entire canvas with floor tiles (no bare background)
    const cols = Math.ceil(VIEW_W / this.tileSize);
    const rows = Math.ceil(VIEW_H / this.tileSize);
    for (let y = 0; y < rows; y++) {
      for (let x = 0; x < cols; x++) {
        const px = x * this.tileSize;
        const py = y * this.tileSize;
        const tile = this.scene.add.sprite(px, py, 'floor_floor').setOrigin(0).setDepth(0);
        tile.setScale(this.tileSize / 16);
        this.floorTileSprites.push(tile);
      }
    }

    // Lay varied floor tiles inside the room on walkable cells (depth 0, sprinkles for variety)
    for (let y = 0; y < room.height; y++) {
      for (let x = 0; x < room.width; x++) {
        if (room.wall[y][x]) continue;
        const px = offsetX + x * this.tileSize;
        const py = offsetY + y * this.tileSize;
        const r = Math.random();
        let key = 'floor_floor';
        if (r < 0.15) key = 'floor_floor_02';
        else if (r < 0.30) key = 'floor_floor_03';
        const tile = this.scene.add.sprite(px, py, key).setOrigin(0).setDepth(0);
        tile.setScale(this.tileSize / 16);
        this.floorTileSprites.push(tile);
      }
    }

    // Place wall tiles on top of floor (depth 1)
    for (let y = 0; y < room.height; y++) {
      for (let x = 0; x < room.width; x++) {
        if (room.wall[y][x]) {
          const px = offsetX + x * this.tileSize;
          const py = offsetY + y * this.tileSize;
          const wall = this.wallGroup.create(px, py, 'wall_tile');
          wall.setScale(this.tileSize / 16);
          wall.setOrigin(0);
          const ws = this.scene.add.sprite(px, py, 'wall_tile').setOrigin(0).setDepth(1);
          ws.setScale(this.tileSize / 16);
          this.wallSprites.push(ws);
        }
      }
    }
    this.wallGroup.refresh();
  }

  advanceToNextFloor(): boolean {
    if (this.currentRoomIndex < ROOMS.length - 1) {
      this.loadRoom(this.currentRoomIndex + 1);
      return true;
    }
    return false;
  }

  getCurrentRoom(): RoomData {
    return ROOMS[this.currentRoomIndex];
  }

  destroy(): void {
    this.wallGroup.destroy(true);
    this.clearFloorTiles();
    for (const s of this.wallSprites) {
      s.destroy();
    }
  }
}
