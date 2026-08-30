/**
 * This shim provides a default export for Phaser, allowing `import Phaser from 'phaser'`
 * to work with the UMD build loaded from the CDN, which exposes Phaser globally on `window.Phaser`.
 * This is necessary because the Phaser ESM build (phaser.esm.js) only has named exports,
 * and we are loading the UMD build (phaser.min.js) from the CDN.
 */
export default window.Phaser;