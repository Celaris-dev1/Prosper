// Prosper-generated shim: jsdelivr's +esm Phaser build ships named
// exports only, but units import the default. Bridge the two:
import * as PhaserNamed from 'https://cdn.jsdelivr.net/npm/phaser@3.60.0/+esm';
const Phaser = PhaserNamed.Game !== undefined ? PhaserNamed
  : (typeof window !== 'undefined' ? window.Phaser : PhaserNamed);
export default Phaser;
