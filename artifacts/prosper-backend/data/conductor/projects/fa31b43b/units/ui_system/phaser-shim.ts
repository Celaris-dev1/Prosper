// phaser-shim.ts
// This file provides a default export for Phaser, allowing `import Phaser from 'phaser'`
// when Phaser is loaded globally via a <script> tag.

declare global {
    interface Window {
        Phaser: typeof Phaser;
    }
}

/**
 * Exports the globally available Phaser object as a default export.
 * This allows using `import Phaser from 'phaser'` with an import map
 * when Phaser is loaded via a CDN script tag.
 */
export default window.Phaser;