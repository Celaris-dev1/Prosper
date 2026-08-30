// This shim allows `import Phaser from 'phaser'` to work with the UMD build loaded via CDN.
// The CDN version of Phaser exposes `Phaser` globally on `window`.
export default window.Phaser;