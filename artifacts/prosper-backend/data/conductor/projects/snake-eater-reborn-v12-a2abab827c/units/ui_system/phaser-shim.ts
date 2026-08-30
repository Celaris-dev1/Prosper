/**
 * phaser-shim.ts
 *
 * This shim provides a default export for the Phaser global object,
 * allowing `import Phaser from 'phaser'` syntax in a browser-native
 * module environment without a bundler.
 */

// Declare the global Phaser object for TypeScript
declare global {
    interface Window {
        Phaser: typeof import('phaser');
    }
}

// Export the global Phaser object as the default export
export default window.Phaser;