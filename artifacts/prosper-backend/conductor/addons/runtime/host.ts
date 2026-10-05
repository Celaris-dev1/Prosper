// Add-on host: copied verbatim into every Phaser build as
// integration_pass/addons/host.ts (conductor/addons/runtime/host.ts).
//
// Add-ons are proven modules the pipeline drops into a build to scale it up
// (bosses, powerups, extra levels/waves/fights). They never import the game's
// own classes: the glue hands them what they need through `provide(...)`
// (capabilities) and tells them what happens through `emit(...)` (events).
// The vocabulary per family is in conductor/addons/<family>/CAPS.md.
import Phaser from 'phaser';

export type Listener = (...args: any[]) => void;

export interface AddonReport {
  id: string;
  installed: boolean;
  missing: string[];
  error?: string;
  info?: Record<string, any>;
}

export interface AddonInstance {
  update?(time: number, delta: number): void;
  destroy?(): void;
  /** Live numbers for the play gate (e.g. { bossSpawned: true, bossHp: 12 }). */
  report?(): Record<string, any>;
  /** Exercise the add-on for real in the running game; resolve ok only if it worked. */
  selfTest?(): Promise<{ ok: boolean; detail: string }>;
}

export interface AddonModule {
  id: string;
  /** Capabilities that must be provided before install (see CAPS.md). */
  needs: string[];
  install(host: AddonHost, opts: Record<string, any>): AddonInstance | void;
}

export class AddonHost {
  readonly scene: Phaser.Scene;
  readonly ctx: any;
  private caps: Record<string, any> = {};
  private bus = new Phaser.Events.EventEmitter();

  constructor(scene: Phaser.Scene, ctx: any) {
    this.scene = scene;
    this.ctx = ctx;
    // The pipeline owns these four, so the glue never has to name them (9 swarm builds were rejected
    // for a glue that omitted scene/width/height/state although GameScene already holds all of them).
    this.caps.scene = scene;
    this.caps.width = ctx.width;
    this.caps.height = ctx.height;
    this.caps.state = ctx.state;
  }

  get state(): Record<string, any> { return this.ctx.state; }
  get width(): number { return this.ctx.width; }
  get height(): number { return this.ctx.height; }

  /** Glue: register what add-ons may use, e.g. provide({ player, solids }). */
  provide(caps: Record<string, any>): void {
    for (const k of Object.keys(caps)) if (caps[k] !== undefined && caps[k] !== null) this.caps[k] = caps[k];
  }

  has(cap: string): boolean { return this.caps[cap] !== undefined; }

  get<T = any>(cap: string): T {
    return this.caps[cap] as T;
  }

  /** Add-ons: `host.cap('player')` — throws a readable error when missing. */
  cap<T = any>(cap: string): T {
    if (this.caps[cap] === undefined) throw new Error(`capability '${cap}' was not provided by the glue`);
    return this.caps[cap] as T;
  }

  on(event: string, fn: Listener): void { this.bus.on(event, fn); }
  off(event: string, fn: Listener): void { this.bus.off(event, fn); }
  once(event: string, fn: Listener): void { this.bus.once(event, fn); }
  emit(event: string, ...args: any[]): void {
    try { this.bus.emit(event, ...args); } catch (e) { console.error('[addons] listener for', event, 'failed', e); }
  }

  /** Score goes through the glue's own counter when it provides one. */
  addScore(n: number): void {
    const f = this.caps.addScore;
    if (typeof f === 'function') f(n);
    else this.ctx.state.score = (this.ctx.state.score || 0) + n;
  }

  destroy(): void { this.bus.removeAllListeners(); this.caps = {}; }
}

interface Entry { mod: AddonModule; opts: Record<string, any>; inst?: AddonInstance | void; report: AddonReport }

/** Installs after glue.setup, ticks after glue.tick, and exposes
 *  window.__prosperAddons for the play gate. */
export class AddonRunner {
  private entries: Entry[];
  constructor(private host: AddonHost, list: Array<[AddonModule, Record<string, any>]>) {
    this.entries = list.map(([mod, opts]) => ({ mod, opts, report: { id: mod.id, installed: false, missing: [] } }));
    const w = window as any;
    w.__prosperAddons = {
      ids: this.entries.map(e => e.mod.id),
      reports: () => this.reports(),
      selfTest: (id: string) => this.selfTest(id),
      host,
    };
  }

  installAll(): void {
    for (const e of this.entries) {
      e.report.missing = (e.mod.needs || []).filter(c => !this.host.has(c));
      if (e.report.missing.length) {
        console.error(`[addons] ${e.mod.id} not installed: missing ${e.report.missing.join(', ')}`);
        continue;
      }
      try {
        e.inst = e.mod.install(this.host, e.opts);
        e.report.installed = true;
      } catch (err: any) {
        e.report.error = String(err && err.stack || err);
        console.error(`[addons] ${e.mod.id} install failed`, err);
      }
    }
  }

  update(time: number, delta: number): void {
    for (const e of this.entries) {
      if (!e.report.installed || !e.inst || !e.inst.update) continue;
      try { e.inst.update(time, delta); } catch (err: any) {
        if (!e.report.error) console.error(`[addons] ${e.mod.id} update failed`, err);
        e.report.error = String(err && err.stack || err);
      }
    }
  }

  reports(): AddonReport[] {
    return this.entries.map(e => {
      let info: Record<string, any> | undefined;
      try { info = e.inst && e.inst.report ? e.inst.report() : undefined; } catch (err) { info = { reportError: String(err) }; }
      return { ...e.report, info };
    });
  }

  async selfTest(id: string): Promise<{ ok: boolean; detail: string }> {
    const e = this.entries.find(x => x.mod.id === id);
    if (!e) return { ok: false, detail: 'no such add-on' };
    if (!e.report.installed) return { ok: false, detail: e.report.missing.length ? `missing ${e.report.missing.join(', ')}` : `install failed: ${e.report.error}` };
    if (!e.inst || !e.inst.selfTest) return { ok: true, detail: 'no self-test' };
    try { return await e.inst.selfTest(); } catch (err: any) { return { ok: false, detail: 'self-test threw: ' + String(err && err.message || err) }; }
  }

  destroy(): void {
    for (const e of this.entries) { try { e.inst && e.inst.destroy && e.inst.destroy(); } catch (err) {} }
    this.host.destroy();
  }
}
