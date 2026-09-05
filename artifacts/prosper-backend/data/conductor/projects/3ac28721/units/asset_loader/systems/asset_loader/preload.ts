import Phaser from 'phaser';
import { AssetLoader } from './loader';
import { AssetManifest, DEFAULT_MANIFEST } from './config';

export async function preloadAssets(
  scene: Phaser.Scene,
  manifest: AssetManifest = DEFAULT_MANIFEST
): Promise<void> {
  const loader = new AssetLoader(scene, manifest);
  await loader.loadAll();
}