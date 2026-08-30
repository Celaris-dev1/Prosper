// phaser-shim.ts
// This shim provides a default export for Phaser, allowing `import Phaser from 'phaser'`
// to work with the UMD build loaded via <script src> which exposes Phaser globally.
// This is necessary because Phaser's UMD build (phaser.min.js) does not provide
// a default export for ES Modules directly, and the prompt specifies this approach
// for bare specifier imports without a bundler.
export default window.Phaser;