export const GAME_WIDTH = 800;
export const GAME_HEIGHT = 600;

export const PLAYER_SPEED = 300;
export const PLAYER_HEALTH = 100;
export const PLAYER_LIVES = 3;
export const BULLET_SPEED = 500;
export const ENEMY_BULLET_SPEED = 200;

export const COLORS = {
  primary: '#00FFFF',
  secondary: '#FF6B00',
  background: '#0A0E1A',
  surface: '#12172A',
  text: '#E8F4FD',
  textMuted: '#7B8FA8',
  danger: '#FF2244',
  success: '#00FF88',
  hudBg: '#00000088',
  hudText: '#00FFFF'
};

export const FONT_PRIMARY = "'Press Start 2P', 'Courier New', monospace";
export const FONT_MONO = "'JetBrains Mono', monospace";

export const LEVEL_CONFIG = [
  {
    name: 'Level 1',
    waves: 3,
    enemySpeed: 100,
    enemyHealth: 1,
    enemyType: 'linear',
    spawnInterval: 1000,
    enemyCountPerWave: 5
  },
  {
    name: 'Level 2',
    waves: 4,
    enemySpeed: 150,
    enemyHealth: 2,
    enemyType: 'zigzag',
    spawnInterval: 800,
    enemyCountPerWave: 7
  },
  {
    name: 'Level 3',
    waves: 5,
    enemySpeed: 200,
    enemyHealth: 3,
    enemyType: 'mixed',
    spawnInterval: 600,
    enemyCountPerWave: 8,
    boss: true
  }
];