/**
 * This shim provides a default export for Phaser, allowing `import Phaser from 'phaser'`
 * syntax to work with Phaser's UMD build loaded via a CDN script tag, which exposes
 * Phaser globally as `window.Phaser`.
 *
 * Phaser's ESM build (phaser.esm.js) only has named exports, so directly importing
 * `phaser.esm.js` would require `import * as Phaser from 'phaser'`.
 * This shim simplifies the import statement for consistency.
 */
export default window.Phaser;