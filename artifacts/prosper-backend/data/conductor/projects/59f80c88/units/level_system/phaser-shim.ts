/**
 * This shim provides a default export for Phaser, allowing `import Phaser from 'phaser'`
 * to work in a browser environment with an import map, where Phaser is loaded via a
 * traditional script tag and exposes itself globally as `window.Phaser`.
 */
declare global {
  interface Window {
    Phaser: typeof import('phaser');
  }
}

export default window.Phaser;