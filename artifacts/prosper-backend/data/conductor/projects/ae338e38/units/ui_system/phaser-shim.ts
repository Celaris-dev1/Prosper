/**
 * Shim to allow `import Phaser from 'phaser'` when Phaser is loaded via a CDN script
 * and exposes itself globally as `window.Phaser`. This is necessary because
 * `phaser.esm.js` (if used directly in an import map) only provides named exports.
 */
export default window.Phaser;