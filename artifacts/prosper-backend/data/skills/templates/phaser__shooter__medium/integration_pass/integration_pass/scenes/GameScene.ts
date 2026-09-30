import Phaser from 'phaser';
import { createSystems, Systems, SIBLING_SCENES } from '../systems';
import * as glue from '../glue';
import { AddonHost, AddonRunner } from '../addons/host';
import { ADDONS } from '../addons/index';

const OVERLAYS: string[] = ['h_u_d_scene'];
const CLOCK_SYSTEMS: string[] = ['arenaBuilder', 'screenShake', 'pickupManager', 'playerHealth'];

/** What glue.ts receives: the scene, every built manager, and the exits. */
export interface GameContext {
  scene: Phaser.Scene;
  sys: Systems;
  state: Record<string, any>;
  width: number;
  height: number;
  siblingScenes: Record<string, string>;
  gameOver: (data?: { score?: number; won?: boolean; message?: string }) => void;
  toMenu: () => void;
  /** Add-on host: provide(caps) / emit(event) for the installed add-ons (addons/index.ts). */
  host: AddonHost;
}

export class GameScene extends Phaser.Scene {
  private ctx!: GameContext;
  private ready = false;
  private ended = false;
  private addons?: AddonRunner;

  constructor() {
    super('game');
  }

  preload() {}

  create() {
    this.ready = false;
    this.ended = false;
    const sys = createSystems(this);
    this.ctx = {
      scene: this,
      sys,
      state: { score: 0 },
      width: this.scale.width,
      height: this.scale.height,
      siblingScenes: SIBLING_SCENES,
      gameOver: (data = {}) => this.finish('game_over', data),
      toMenu: () => this.finish('main_menu', {}),
      host: undefined as any,
    };
    this.ctx.host = new AddonHost(this, this.ctx);
    this.addons = new AddonRunner(this.ctx.host, ADDONS);
    for (const k of OVERLAYS) {
      try { this.scene.launch(k); } catch (e) { console.warn('[game] overlay', k, e); }
    }
    this.events.once('shutdown', () => this.teardown());
    // Launched overlays create() on a later frame; glue.setup may talk to
    // them (a80199bd: HudOverlay.updateHud before its texts existed).
    const overlaysReady = Promise.all(OVERLAYS.map(k => new Promise<void>(res => {
      const s: any = this.scene.get(k);
      if (!s || s.sys.settings.status >= Phaser.Scenes.RUNNING) return res();
      s.events.once('create', () => res());
      setTimeout(res, 1000);
    })));
    overlaysReady
      .then(() => glue.setup(this.ctx))
      .then(() => { this.addons!.installAll(); this.ready = true; })
      .catch((e: any) => { console.error('[game] glue.setup failed', e); this.ready = true; });
  }

  update(time: number, delta: number) {
    if (!this.ready || this.ended) return;
    for (const n of CLOCK_SYSTEMS) {
      const s = (this.ctx.sys as any)[n];
      if (s && typeof s.update === 'function') {
        try { s.update(time, delta); } catch (e) { console.error('[game] system update failed', n, e); }
      }
    }
    glue.tick(this.ctx, time, delta);
    this.addons!.update(time, delta);
  }

  private finish(target: string, data: any) {
    if (this.ended) return;
    this.ended = true;
    this.time.delayedCall(0, () => this.scene.start(target, { score: this.ctx.state.score, ...data }));
  }

  private teardown() {
    for (const k of OVERLAYS) { try { this.scene.stop(k); } catch (e) {} }
    try { this.addons && this.addons.destroy(); } catch (e) {}
    for (const s of Object.values(this.ctx?.sys || {}) as any[]) {
      try { s && typeof s.destroy === 'function' && s.destroy(); } catch (e) {}
    }
  }
}
