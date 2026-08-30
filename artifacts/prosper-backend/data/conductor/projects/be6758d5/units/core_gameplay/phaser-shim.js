// This shim allows 'import Phaser from 'phaser'' to work with the global Phaser object
// loaded from the CDN, as Phaser's non-ESM build exposes it on window.
export default window.Phaser;