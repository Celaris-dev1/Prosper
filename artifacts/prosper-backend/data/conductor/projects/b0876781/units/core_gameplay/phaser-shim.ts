/**
 * Shim to provide a default export for Phaser, allowing `import Phaser from 'phaser'`
 * syntax when using Phaser's UMD build loaded via a script tag and an import map.
 * The import map points 'phaser' to this file (compiled to .js).
 */
export default window.Phaser;