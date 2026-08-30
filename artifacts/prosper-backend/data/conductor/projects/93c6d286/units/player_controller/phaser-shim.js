// This shim provides a default export for Phaser, allowing `import Phaser from 'phaser'`
// when Phaser is loaded via a global script tag and its ESM version only has named exports.
export default window.Phaser;