/**
 * phaser-shim.ts
 *
 * This shim provides a default export for the Phaser global object.
 * Phaser's ESM build (phaser.esm.js) only provides named exports.
 * However, the project requirements specify `import Phaser from 'phaser'`,
 * which implies a default export.
 *
 * This file allows `import Phaser from 'phaser'` to work by mapping
 * the bare specifier 'phaser' in the import map to this file,
 * which then exports the globally available `window.Phaser` object.
 */
declare global {
    interface Window {
        Phaser: typeof Phaser;
    }
}

// Export the global Phaser object as the default export.
export default window.Phaser;