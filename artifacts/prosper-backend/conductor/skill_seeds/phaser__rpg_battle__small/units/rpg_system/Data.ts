// Pure game data: heroes, enemies, skills, encounters and blessings. No Phaser in this module.
export type Stats = { hp: number; mp: number; atk: number; mag: number; def: number; spd: number };
export type SkillId = 'slash' | 'cleave' | 'guard' | 'fire' | 'blizzard' | 'heal' | 'smite' | 'bash' | 'fireball' | 'howl' | 'slam' | 'inferno' | 'drain';
export interface Skill { id: SkillId; name: string; mp: number; target: 'enemy' | 'allEnemies' | 'ally' | 'self'; power: number; stat: 'atk' | 'mag'; effect?: 'burn' | 'heal' | 'guard' | 'drain'; info: string }

export const SKILLS: Record<SkillId, Skill> = {
  slash: { id: 'slash', name: 'Slash', mp: 0, target: 'enemy', power: 1.0, stat: 'atk', info: 'Plain sword strike' },
  cleave: { id: 'cleave', name: 'Cleave', mp: 8, target: 'allEnemies', power: 0.75, stat: 'atk', info: 'Hits every enemy' },
  guard: { id: 'guard', name: 'Guard', mp: 0, target: 'self', power: 0, stat: 'atk', effect: 'guard', info: 'Halve damage until next turn, recover MP' },
  fire: { id: 'fire', name: 'Fire', mp: 10, target: 'enemy', power: 1.7, stat: 'mag', effect: 'burn', info: 'Strong, sets the target ablaze' },
  blizzard: { id: 'blizzard', name: 'Blizzard', mp: 18, target: 'allEnemies', power: 1.05, stat: 'mag', info: 'Frost on every enemy' },
  heal: { id: 'heal', name: 'Heal', mp: 8, target: 'ally', power: 2.0, stat: 'mag', effect: 'heal', info: 'Restore an ally' },
  smite: { id: 'smite', name: 'Smite', mp: 6, target: 'enemy', power: 1.4, stat: 'mag', info: 'Holy damage, ignores half defence' },
  bash: { id: 'bash', name: 'Bash', mp: 0, target: 'enemy', power: 1.0, stat: 'atk', info: '' },
  fireball: { id: 'fireball', name: 'Fireball', mp: 0, target: 'allEnemies', power: 0.8, stat: 'mag', info: '' },
  howl: { id: 'howl', name: 'Howl', mp: 0, target: 'self', power: 0, stat: 'atk', effect: 'guard', info: '' },
  slam: { id: 'slam', name: 'Slam', mp: 0, target: 'enemy', power: 2.2, stat: 'atk', info: '' },
  inferno: { id: 'inferno', name: 'Inferno', mp: 0, target: 'allEnemies', power: 1.3, stat: 'mag', effect: 'burn', info: '' },
  drain: { id: 'drain', name: 'Drain', mp: 0, target: 'enemy', power: 1.1, stat: 'mag', effect: 'drain', info: '' },
};

export interface HeroDef { id: string; name: string; tile: number; base: Stats; skills: [SkillId, SkillId]; grow: Stats }
export const HEROES: HeroDef[] = [
  { id: 'knight', name: 'Knight', tile: 97, base: { hp: 130, mp: 24, atk: 17, mag: 4, def: 9, spd: 5 }, skills: ['slash', 'cleave'], grow: { hp: 16, mp: 3, atk: 3, mag: 1, def: 2, spd: 0 } },
  { id: 'mage', name: 'Mage', tile: 84, base: { hp: 78, mp: 52, atk: 7, mag: 21, def: 4, spd: 8 }, skills: ['fire', 'blizzard'], grow: { hp: 9, mp: 7, atk: 1, mag: 4, def: 1, spd: 1 } },
  { id: 'cleric', name: 'Cleric', tile: 99, base: { hp: 96, mp: 46, atk: 9, mag: 16, def: 6, spd: 6 }, skills: ['heal', 'smite'], grow: { hp: 11, mp: 6, atk: 1, mag: 3, def: 1, spd: 0 } },
];

export interface EnemyDef { id: string; name: string; tile: number; base: Stats; xp: number; skills: SkillId[]; resistPhys?: number; boss?: boolean; scale?: number }
export const ENEMIES: Record<string, EnemyDef> = {
  slime: { id: 'slime', name: 'Slime', tile: 108, base: { hp: 38, mp: 0, atk: 11, mag: 0, def: 2, spd: 3 }, xp: 10, skills: ['bash'] },
  bat: { id: 'bat', name: 'Cave Bat', tile: 120, base: { hp: 30, mp: 0, atk: 12, mag: 0, def: 2, spd: 11 }, xp: 11, skills: ['bash'] },
  spider: { id: 'spider', name: 'Spider', tile: 122, base: { hp: 58, mp: 0, atk: 16, mag: 0, def: 4, spd: 7 }, xp: 18, skills: ['bash', 'drain'] },
  goblin: { id: 'goblin', name: 'Goblin', tile: 112, base: { hp: 70, mp: 0, atk: 19, mag: 0, def: 6, spd: 6 }, xp: 22, skills: ['bash', 'slam'] },
  ghost: { id: 'ghost', name: 'Ghost', tile: 121, base: { hp: 66, mp: 0, atk: 0, mag: 18, def: 4, spd: 7 }, xp: 26, skills: ['drain', 'bash'], resistPhys: 0.5 },
  ogre: { id: 'ogre', name: 'Ogre', tile: 109, base: { hp: 190, mp: 0, atk: 24, mag: 0, def: 9, spd: 3 }, xp: 44, skills: ['bash', 'slam'], scale: 1.25 },
  warlock: { id: 'warlock', name: 'Warlock', tile: 111, base: { hp: 110, mp: 0, atk: 0, mag: 22, def: 5, spd: 8 }, xp: 40, skills: ['fireball', 'drain'] },
  demon: { id: 'demon', name: 'Crimson Demon', tile: 110, base: { hp: 385, mp: 0, atk: 26, mag: 19, def: 10, spd: 7 }, xp: 120, skills: ['bash', 'inferno', 'slam'], boss: true, scale: 1.5 },
};

export const ENCOUNTERS: string[][] = [
  ['slime', 'slime'], ['bat', 'bat', 'slime'], ['spider', 'spider'], ['goblin', 'goblin', 'bat'],
  ['ghost', 'ghost'], ['ogre', 'slime', 'slime'], ['warlock', 'goblin', 'goblin'], ['demon', 'bat', 'bat'],
];

export interface Blessing { id: string; name: string; info: string }
export const BLESSINGS: Blessing[] = [
  { id: 'might', name: 'Might', info: '+3 attack and magic for the party' },
  { id: 'vigor', name: 'Vigor', info: '+20 max HP for the party, healed' },
  { id: 'potions', name: 'Supplies', info: '+2 potions' },
  { id: 'haste', name: 'Haste', info: '+2 speed for the party' },
  { id: 'focus', name: 'Focus', info: '+12 max MP and refill MP' },
  { id: 'plate', name: 'Plate', info: '+3 defence for the party' },
];

export const XP_FOR = (level: number) => 18 + level * 22;                       // xp needed to leave `level`
export const DIFFICULTY: Record<string, { hp: number; atk: number }> = { easy: { hp: 0.8, atk: 0.8 }, normal: { hp: 1, atk: 1 }, hard: { hp: 1.2, atk: 1.12 } };
