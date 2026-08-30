// Phaser is loaded globally via the CDN <script> tag in index.html.
// This shim exposes it as a default export so `import Phaser from 'phaser'`
// resolves without a bundler.
export default window.Phaser;