/**
 * This shim provides a default export for Phaser, allowing `import Phaser from 'phaser'`
 * to work with the UMD build loaded via CDN, which typically exposes Phaser globally
 * as `window.Phaser` but does not have a default export in its ESM version.
 */
export default window.Phaser;