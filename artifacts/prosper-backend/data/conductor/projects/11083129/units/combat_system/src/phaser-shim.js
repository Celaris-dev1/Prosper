// Shim to provide default export for Phaser when using ESM imports.
// The UMD build sets window.Phaser; we re-export it as default.
export default window.Phaser;