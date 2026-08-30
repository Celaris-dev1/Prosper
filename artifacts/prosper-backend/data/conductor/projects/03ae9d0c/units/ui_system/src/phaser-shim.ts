// Shim to provide a default export for Phaser when using ES modules.
// Phaser's ESM build only has named exports; this re-exports the global.
export default (window as any).Phaser;