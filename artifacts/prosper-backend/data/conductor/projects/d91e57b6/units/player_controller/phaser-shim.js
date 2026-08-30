// This shim provides a default export for Phaser, as phaser.esm.js only has named exports.
// It allows `import Phaser from 'phaser'` syntax to work with the CDN version.
export default window.Phaser;