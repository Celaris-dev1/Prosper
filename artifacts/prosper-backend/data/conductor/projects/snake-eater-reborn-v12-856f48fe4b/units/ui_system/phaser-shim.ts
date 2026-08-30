/**
 * This shim provides a default export for Phaser, allowing `import Phaser from 'phaser'`
 * to work when Phaser is loaded globally via a CDN script tag (which populates `window.Phaser`).
 * This is necessary for browser-native module loading without a bundler, as Phaser's UMD build
 * does not provide a default export for ES modules directly.
 */
export default window.Phaser;