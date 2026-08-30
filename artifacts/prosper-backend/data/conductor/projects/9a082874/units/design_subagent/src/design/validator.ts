import { Theme, THEMES } from './themes';

export interface BalanceConfig {
  baseSpeed: number;
  maxSpeed: number;
  acceleration: number;
  driftMultiplier: number;
  boostMultiplier: number;
  obstacleSlowdown: number;
  boostMeterGainRate: number;
  boostMeterDrainRate: number;
}

export interface TrackLayout {
  id: string;
  segments: Array<{
    type: 'straight' | 'curve' | 'chicane';
    length: number;
    curveRadius?: number;
    obstacles: Array<{ position: number; type: string }>;
  }>;
}

export interface DesignConfig {
  balance: BalanceConfig;
  track: TrackLayout;
  theme: Theme;
}

export const DEFAULT_BALANCE: BalanceConfig = {
  baseSpeed: 300,
  maxSpeed: 600,
  acceleration: 200,
  driftMultiplier: 1.5,
  boostMultiplier: 2.0,
  obstacleSlowdown: 0.5,
  boostMeterGainRate: 0.1,
  boostMeterDrainRate: 0.05,
};

export const DEFAULT_TRACK: TrackLayout = {
  id: 'default',
  segments: [
    { type: 'straight', length: 500, obstacles: [] },
    { type: 'curve', length: 300, curveRadius: 200, obstacles: [{ position: 150, type: 'static' }] },
    { type: 'straight', length: 400, obstacles: [] },
    { type: 'chicane', length: 200, obstacles: [{ position: 100, type: 'moving' }] },
  ],
};

export function validateBalance(config: BalanceConfig): boolean {
  return (
    config.baseSpeed > 0 &&
    config.maxSpeed > config.baseSpeed &&
    config.acceleration > 0 &&
    config.driftMultiplier > 1 &&
    config.boostMultiplier > config.driftMultiplier &&
    config.obstacleSlowdown >= 0 && config.obstacleSlowdown < 1 &&
    config.boostMeterGainRate > 0 &&
    config.boostMeterDrainRate > 0
  );
}

export function validateTrack(layout: TrackLayout): boolean {
  if (!layout.id || layout.segments.length === 0) return false;
  for (const segment of layout.segments) {
    if (segment.length <= 0) return false;
    if (segment.type === 'curve' && (!segment.curveRadius || segment.curveRadius <= 0)) return false;
    for (const obstacle of segment.obstacles) {
      if (obstacle.position < 0 || obstacle.position > segment.length) return false;
    }
  }
  return true;
}

export function validateTheme(theme: Theme): boolean {
  return (
    theme.id &&
    theme.primaryColor >= 0 &&
    theme.secondaryColor >= 0 &&
    theme.backgroundColor >= 0 &&
    theme.trackColor >= 0 &&
    theme.obstacleColor >= 0 &&
    theme.neonGlow >= 0 &&
    theme.particleColor >= 0
  );
}

export function validateDesign(config: DesignConfig): boolean {
  return validateBalance(config.balance) && validateTrack(config.track) && validateTheme(config.theme);
}