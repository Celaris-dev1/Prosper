// This shim provides a default export for Phaser,
// as phaser.esm.js only provides named exports,
// but the project requires `import Phaser from 'phaser'`.
export default window.Phaser;