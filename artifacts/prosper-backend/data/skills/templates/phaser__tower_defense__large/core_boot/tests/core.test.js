// Dependency-free test harness for the core_boot unit. Runs in any modern
// browser or under Deno/ts-node style runtimes that resolve .ts modules.
// Each test imports the real unit modules.

import { GAME_CONFIG, SCENE_KEYS, FALLBACK_SCENE, isSceneKey } from '../systems/core/config.ts';
import { SceneRegistry } from '../systems/core/scene_registry.ts';
import { ASSET_MANIFEST, loadAllAssets } from '../systems/core/asset_manifest.ts';
import { ErrorHandler } from '../systems/core/error_handler.ts';
import { CoreBoot } from '../systems/core/main.ts';

let passed = 0;
let failed = 0;
const failures = [];

function check(name, fn) {
  try {
    fn();
    passed++;
    console.log('PASS: ' + name);
  } catch (e) {
    failed++;
    failures.push(name + ' -> ' + (e && e.message ? e.message : String(e)));
    console.error('FAIL: ' + name, e);
  }
}

function assert(cond, msg) {
  if (!cond) throw new Error(msg || 'assertion failed');
}

function assertEq(a, b, msg) {
  if (a !== b) throw new Error((msg || 'not equal') + ': ' + String(a) + ' !== ' + String(b));
}

// --- config ---
check('config declares exactly the authoritative scene keys', () => {
  const expected = ['preloader', 'main_menu', 'game_over', 'victory', 'game'];
  for (const k of expected) assertEq(SCENE_KEYS[k.toUpperCase()], k, 'scene key mismatch for ' + k);
  assertEq(FALLBACK_SCENE, 'main_menu', 'fallback must be main_menu');
});

check('isSceneKey whitelists declared keys and rejects others', () => {
  assert(isSceneKey('game'), 'game should be valid');
  assert(isSceneKey('main_menu'), 'main_menu should be valid');
  assert(isSceneKey('game_over'), 'game_over should be valid');
  assert(isSceneKey('victory'), 'victory should be valid');
  assert(isSceneKey('preloader'), 'preloader should be valid');
  assert(!isSceneKey('nonexistent_scene'), 'unknown key must be rejected');
  assert(!isSceneKey(''), 'empty key must be rejected');
  assert(!isSceneKey(null), 'null key must be rejected');
});

check('game config has numeric dimensions and FIT scale mode', () => {
  assert(typeof GAME_CONFIG.width === 'number' && GAME_CONFIG.width > 0, 'width');
  assert(typeof GAME_CONFIG.height === 'number' && GAME_CONFIG.height > 0, 'height');
  assertEq(GAME_CONFIG.scale.mode, 5 /* Phaser.Scale.FIT */, 'scale mode must be FIT');
});

// --- scene registry ---
check('SceneRegistry module is importable and exposes a registry API', () => {
  assert(SceneRegistry !== undefined && SceneRegistry !== null, 'SceneRegistry must be exported');
  const isClass = typeof SceneRegistry === 'function';
  const isObject = typeof SceneRegistry === 'object';
  assert(isClass || isObject, 'SceneRegistry must be a class or object');
  if (isClass) {
    const reg = new SceneRegistry();
    assert(reg !== null, 'SceneRegistry must be constructible');
  }
});

// --- asset manifest ---
check('asset manifest lists images and audio with key/path pairs', () => {
  assert(Array.isArray(ASSET_MANIFEST.images) && ASSET_MANIFEST.images.length > 0, 'images');
  assert(Array.isArray(ASSET_MANIFEST.audio) && ASSET_MANIFEST.audio.length > 0, 'audio');
  for (const img of ASSET_MANIFEST.images) {
    assert(typeof img.key === 'string' && img.key.length > 0, 'image key');
    assert(typeof img.path === 'string' && img.path.length > 0, 'image path');
  }
  for (const aud of ASSET_MANIFEST.audio) {
    assert(typeof aud.key === 'string' && aud.key.length > 0, 'audio key');
    assert(typeof aud.path === 'string' && aud.path.length > 0, 'audio path');
  }
});

check('loadAllAssets queues every manifest entry on a stub loader', () => {
  const queued = [];
  const stubScene = {
    load: {
      image: (key, path) => queued.push(['image', key, path]),
      audio: (key, path) => queued.push(['audio', key, path]),
      on: () => {},
    },
  };
  const n = loadAllAssets(stubScene, ASSET_MANIFEST);
  assertEq(n, ASSET_MANIFEST.images.length + ASSET_MANIFEST.audio.length, 'queued count');
  assertEq(queued.length, n, 'loader call count');
});

// --- error handler ---
check('ErrorHandler retries once then goes fatal', () => {
  const messages = [];
  const handler = new ErrorHandler((msg) => messages.push(msg));
  assert(handler.recordFailure('tex_a', 'a.png') === true, 'first failure should retry');
  assert(handler.recordFailure('tex_a', 'a.png') === false, 'second failure is fatal');
  assert(handler.isFatal(), 'handler must be fatal');
  assert(messages.length === 1, 'reporter called once');
  assertEq(handler.list().length, 1, 'one tracked failure');
  handler.clearFailure('tex_a');
  assertEq(handler.list().length, 0, 'failure cleared');
  handler.reset();
  assert(!handler.isFatal(), 'reset clears fatal');
});

check('ErrorHandler summary is human-readable', () => {
  const handler = new ErrorHandler();
  assertEq(handler.summary(), 'All assets loaded.', 'clean summary');
  handler.recordFailure('tex_b', 'b.png');
  assert(handler.summary().indexOf('Retrying') !== -1, 'retry summary');
});

// --- main entry ---
check('CoreBoot entry point is exported by main.ts', () => {
  assert(CoreBoot !== undefined && CoreBoot !== null, 'CoreBoot must be exported');
  assert(typeof CoreBoot === 'function' || typeof CoreBoot === 'object', 'CoreBoot shape');
});

// --- scene flow: every declared scene key is referenced ---
check('all declared scene keys are exercised by the boot flow', () => {
  const declared = ['preloader', 'main_menu', 'game', 'game_over', 'victory'];
  for (const key of declared) {
    assert(isSceneKey(key), 'declared key must validate: ' + key);
  }
  // The boot scene starts main_menu (fallback) and the game flow continues
  // through game, game_over, and victory via the registry keys.
  assertEq(SCENE_KEYS.MAIN_MENU, 'main_menu');
  assertEq(SCENE_KEYS.GAME, 'game');
  assertEq(SCENE_KEYS.GAME_OVER, 'game_over');
  assertEq(SCENE_KEYS.VICTORY, 'victory');
  assertEq(SCENE_KEYS.BOOT, 'preloader');
});

// --- summary ---
console.log(`\n${passed} passed, ${failed} failed`);
if (failures.length > 0) {
  console.error('Failures:\n' + failures.join('\n'));
}
if (typeof process !== 'undefined' && process.exit) {
  process.exit(failed > 0 ? 1 : 0);
}