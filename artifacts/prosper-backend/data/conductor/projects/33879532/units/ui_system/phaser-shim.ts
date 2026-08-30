// This shim provides a default export for Phaser's UMD build,
// allowing `import Phaser from 'phaser'` to work with the import map.

declare global {
    interface Window {
        Phaser: typeof import('phaser');
    }
}

/**
 * Exports the global Phaser object as a default export.
 * This allows `import Phaser from 'phaser'` to work with Phaser's UMD build
 * when using browser-native ES modules and an import map.
 */
export default window.Phaser;