/**
 * This shim provides a default export for the Phaser global object.
 * It's necessary because Phaser's `phaser.esm.js` only provides named exports,
 * but many examples and common usage patterns expect a default export
 * when using `import Phaser from 'phaser'`.
 *
 * This file is referenced by the `importmap` in `index.html`.
 */
export default window.Phaser;