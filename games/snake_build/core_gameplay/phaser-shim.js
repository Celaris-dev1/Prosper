// Phaser 3.60's ESM build only exposes named exports; this shim re-exports the
// global loaded via the CDN <script> tag so `import Phaser from 'phaser'` works
// without a bundler.
export default window.Phaser;