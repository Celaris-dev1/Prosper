// Shared glue between a Phaser seed's GameScene and the add-on host (conductor/addons). Every new Phaser seed carries this file.
// A small seed installs no add-ons (ADDONS is empty); compose adds the common_phaser ones for medium and large.
import type Phaser from 'phaser';
import { AddonHost, AddonRunner } from './addons/host';
import { ADDONS } from './addons/index';

export interface AddonLink { update(time: number, delta: number): void; end(won: boolean, score: number): void }

/** The seed for this run: the daily-challenge seed when that add-on is installed, else a fresh one. */
export const runSeed = (): number => { const d = (window as any).__prosperDaily; return d && typeof d.seed === 'number' ? d.seed : Date.now() & 0xffff; };

/** Call at the end of GameScene.create. `getScore` must work during play. */
export function startAddons(scene: Phaser.Scene, title: string, getScore: () => number): AddonLink {
  const host = new AddonHost(scene, { state: { score: 0 }, width: scene.scale.width, height: scene.scale.height });
  host.provide({ scene, getScore, title });
  const runner = new AddonRunner(host, ADDONS);
  runner.installAll();
  host.emit('start');
  scene.events.once('shutdown', () => runner.destroy());
  return { update: (t, d) => runner.update(t, d), end: (won, score) => host.emit(won ? 'won' : 'lost', score) };
}
