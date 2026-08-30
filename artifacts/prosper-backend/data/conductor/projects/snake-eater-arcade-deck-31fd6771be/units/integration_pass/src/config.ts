import Phaser from 'phaser';

/**
 * Central game configuration.
 * Reads environment variables for any external service endpoints.
 */
export const GameConfig: Phaser.Types.Core.GameConfig = {
  type: Phaser.AUTO,
  width: 800,
  height: 600,
  backgroundColor: '#000000',
  parent: 'game-container',
  scale: {
    mode: Phaser.Scale.FIT,
    autoCenter: Phaser.Scale.CENTER_BOTH
  },
  physics: {
    default: 'arcade',
    arcade: {
      gravity: { x: 0, y: 0 },
      debug: process.env.NODE_ENV === 'development'
    }
  },
  render: {
    pixelArt: true,
    antialias: false
  },
  // Environment-driven settings
  apiEndpoint: process.env.API_ENDPOINT || '',
  leaderboardEndpoint: process.env.LEADERBOARD_ENDPOINT || '',
  analyticsEnabled: process.env.ANALYTICS_ENABLED === 'true'
};