/**
 * Bastion Pass — Audio System
 * music.ts: scene-scoped music playback. Bastion Pass ships no dedicated
 * music tracks in the asset bank, so MusicController composes ambient loops
 * from the available bank keys (low-volume, rate-shifted) per scene, and
 * degrades to silence when the bank lacks them. Handles the browser
 * autoplay policy by resuming the audio context on first user gesture.
 */

import type Phaser from 'phaser';
import { Mixer } from './mixer';

export type MusicScene = 'main_menu' | 'game' | 'victory' | 'game_over';

/** Per-scene ambient recipe: which bank key loops and at what detune/volume. */
interface TrackRecipe {
  key: string;
  detune: number;
  volumeScale: number;
  rate: number;
}

const SCENE_RECIPES: Record<MusicScene, TrackRecipe> = {
  main_menu: { key: 'sfx_select', detune: -1200, volumeScale: 0.25, rate: 0.5 },
  game: { key: 'sfx_click', detune: -700, volumeScale: 0.18, rate: 0.4 },
  victory: { key: 'sfx_confirm', detune: 0, volumeScale: 0.5, rate: 1 },
  game_over: { key: 'sfx_explode', detune: -400, volumeScale: 0.4, rate: 0.6 },
};

export class MusicController {
  private scene: Phaser.Scene | null = null;
  private mixer: Mixer;
  private current: Phaser.Sound.BaseSound | null = null;
  private currentScene: MusicScene | null = null;
  private unlocked = false;

  constructor(mixer: Mixer) {
    if (!mixer) throw new Error('MusicController requires a Mixer');
    this.mixer = mixer;
  }

  attach(scene: Phaser.Scene): void {
    this.scene = scene;
    this.registerUnlock(scene);
  }

  detach(): void {
    this.stop();
    this.scene = null;
  }

  /**
   * Browser autoplay policy: WebAudio contexts start suspended until a user
   * gesture. Hook the first pointerdown/keydown to resume the context.
   */
  private registerUnlock(scene: Phaser.Scene): void {
    if (this.unlocked) return;
    const unlock = () => {
      this.unlocked = true;
      this.resumeContext();
      scene.input.off('pointerdown', unlock);
      scene.input.keyboard?.off('keydown', unlock);
      // Re-trigger the current track so it actually starts post-unlock.
      if (this.currentScene) this.playForScene(this.currentScene, true);
    };
    scene.input.on('pointerdown', unlock);
    scene.input.keyboard?.on('keydown', unlock);
  }

  private resumeContext(): void {
    try {
      const ctx = (this.scene?.sound as unknown as { context?: AudioContext })?.context;
      if (ctx && typeof ctx.resume === 'function' && ctx.state !== 'running') {
        void ctx.resume();
      }
    } catch {
      /* context unavailable — fail silently */
    }
  }

  /** Start (or switch to) the ambient loop for a scene. */
  playForScene(sceneName: MusicScene, force = false): void {
    if (!this.scene) return;
    if (this.currentScene === sceneName && !force) return;
    this.stop();
    this.currentScene = sceneName;
    const recipe = SCENE_RECIPES[sceneName];
    try {
      if (!this.scene.cache.audio.exists(recipe.key)) return;
    } catch {
      return;
    }
    const volume = this.mixer.effective('music') * recipe.volumeScale;
    if (volume <= 0) return;
    const sound = this.scene.sound.add(recipe.key, {
      loop: true,
      volume,
      rate: recipe.rate,
      detune: recipe.detune,
    });
    sound.play();
    this.current = sound;
  }

  stop(): void {
    if (this.current) {
      try {
        this.current.stop();
        this.current.destroy();
      } catch {
        /* already gone */
      }
      this.current = null;
    }
  }

  isPlaying(): boolean {
    return !!(this.current && this.current.isPlaying);
  }

  currentSceneName(): MusicScene | null {
    return this.currentScene;
  }
}

/** Backwards-compatible alias. */
export { MusicController as MusicPlayer };