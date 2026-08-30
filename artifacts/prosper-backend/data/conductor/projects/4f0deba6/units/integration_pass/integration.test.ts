import * as assert from 'assert';
import { GameConfig } from './src/config';
import { main } from './src/main';

// Verify that the main entry point exports a function
assert.strictEqual(typeof main, 'function', 'main should be a function');

// Verify that the game configuration is valid
assert.ok(GameConfig, 'GameConfig should be defined');
assert.strictEqual(GameConfig.type, Phaser.AUTO, 'GameConfig.type should be Phaser.AUTO');
assert.strictEqual(GameConfig.width, 800, 'GameConfig.width should be 800');
assert.strictEqual(GameConfig.height, 600, 'GameConfig.height should be 600');
assert.ok(GameConfig.scene, 'GameConfig.scene should be defined');

// Verify that the main function can be called without throwing
assert.doesNotThrow(() => main(), 'main() should not throw');

console.log('Integration test passed.');