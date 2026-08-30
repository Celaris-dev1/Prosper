// This shim allows `import Phaser from 'phaser'` to work with the UMD build
// loaded from the CDN, as Phaser's UMD build exports to `window.Phaser`.
export default window.Phaser;