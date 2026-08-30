export interface Theme {
  id: string;
  primaryColor: number;
  secondaryColor: number;
  backgroundColor: number;
  trackColor: number;
  obstacleColor: number;
  neonGlow: number;
  particleColor: number;
}

export const DEFAULT_THEME: Theme = {
  id: 'synthwave',
  primaryColor: 0xff00ff,
  secondaryColor: 0x00ffff,
  backgroundColor: 0x0a0a1a,
  trackColor: 0x1a1a2a,
  obstacleColor: 0xff4444,
  neonGlow: 0xff00ff,
  particleColor: 0xffffff,
};

export const THEMES: Record<string, Theme> = {
  synthwave: DEFAULT_THEME,
  cyberpunk: {
    id: 'cyberpunk',
    primaryColor: 0x00ffaa,
    secondaryColor: 0xff00aa,
    backgroundColor: 0x000000,
    trackColor: 0x111111,
    obstacleColor: 0xff0000,
    neonGlow: 0x00ffff,
    particleColor: 0x00ff00,
  },
  retro: {
    id: 'retro',
    primaryColor: 0xff0044,
    secondaryColor: 0x4400ff,
    backgroundColor: 0x220044,
    trackColor: 0x330066,
    obstacleColor: 0xffff00,
    neonGlow: 0xff0088,
    particleColor: 0xff8800,
  },
};

export function getTheme(themeId: string): Theme {
  return THEMES[themeId] || DEFAULT_THEME;
}

export function setTheme(themeId: string, theme: Theme): void {
  if (THEMES[themeId]) {
    throw new Error(`Theme with id ${themeId} already exists`);
  }
  THEMES[themeId] = theme;
}

export function deleteTheme(themeId: string): void {
  if (themeId === DEFAULT_THEME.id) {
    throw new Error('Cannot delete default theme');
  }
  delete THEMES[themeId];
}