// Boss fortress level (seed structure format): stone walls, glass throne,
// crown on top. The boss perches on the throne platform at ANCHOR.
export type Mat = 'wood' | 'stone' | 'glass';
export interface BlockDef { x: number; y: number; piece: 'square' | 'plank' | 'plank_large' | 'post'; material: Mat }
export interface EnemyDef { x: number; y: number; variant?: 'green' | 'pink' | 'beige' | 'blue' }
export interface LevelDef { blocks: BlockDef[]; enemies: EnemyDef[] }

export const ANCHOR = { x: 620, y: 234 };
export const BOSS_VARIANT = 'pink';

export function buildBossLevel(): LevelDef {
  const blocks: BlockDef[] = [
    // foundation
    { x: 460, y: 505, piece: 'square', material: 'stone' },
    { x: 540, y: 505, piece: 'square', material: 'stone' },
    { x: 620, y: 505, piece: 'square', material: 'stone' },
    { x: 700, y: 505, piece: 'square', material: 'stone' },
    { x: 780, y: 505, piece: 'square', material: 'stone' },
    // outer + inner wall posts
    { x: 460, y: 445, piece: 'post', material: 'stone' },
    { x: 540, y: 445, piece: 'post', material: 'stone' },
    { x: 700, y: 445, piece: 'post', material: 'stone' },
    { x: 780, y: 445, piece: 'post', material: 'stone' },
    // beams: side wood, central glass throne platform
    { x: 500, y: 392, piece: 'plank', material: 'wood' },
    { x: 620, y: 392, piece: 'plank', material: 'glass' },
    { x: 740, y: 392, piece: 'plank', material: 'wood' },
    // second-storey walls
    { x: 460, y: 385, piece: 'post', material: 'stone' },
    { x: 540, y: 385, piece: 'post', material: 'stone' },
    { x: 700, y: 385, piece: 'post', material: 'stone' },
    { x: 780, y: 385, piece: 'post', material: 'stone' },
    { x: 500, y: 332, piece: 'plank', material: 'wood' },
    { x: 620, y: 332, piece: 'plank', material: 'glass' },
    { x: 740, y: 332, piece: 'plank', material: 'wood' },
    // throne platform + crown
    { x: 540, y: 279, piece: 'square', material: 'glass' },
    { x: 620, y: 279, piece: 'square', material: 'glass' },
    { x: 700, y: 279, piece: 'square', material: 'glass' },
    { x: 540, y: 226, piece: 'post', material: 'glass' },
    { x: 700, y: 226, piece: 'post', material: 'glass' },
    { x: 620, y: 173, piece: 'plank', material: 'glass' },
    { x: 620, y: 120, piece: 'square', material: 'glass' },
  ];
  const enemies: EnemyDef[] = [
    { x: 500, y: 347, variant: 'green' },
    { x: 740, y: 347, variant: 'green' },
    { x: 500, y: 287, variant: 'beige' },
    { x: 740, y: 287, variant: 'beige' },
    { x: 620, y: 287, variant: 'blue' },
    { x: ANCHOR.x, y: ANCHOR.y, variant: BOSS_VARIANT },
  ];
  return { blocks, enemies };
}
