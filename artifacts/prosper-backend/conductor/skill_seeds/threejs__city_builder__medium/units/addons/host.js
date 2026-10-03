// Add-on host for three.js builds: copied verbatim into a build as addons/host.js (conductor/addons/runtime3d/host.js).
//
// Add-ons are finished modules the pipeline drops into a template to scale it up (day-night, random events, trade ships, ...).
// They never import the game's own classes: the glue hands them what they need through provide(...) (capabilities) and tells
// them what happens through emit(...) (events). The vocabulary per family is in conductor/addons/<family>/CAPS.md.
// Same contract as the Phaser host (runtime/host.ts), so a glue author knows one shape for both engines.

export class AddonHost {
  constructor(ctx = {}) { this.ctx = ctx; this.caps = {}; this.bus = new Map(); }
  /** Glue: register what add-ons may use, e.g. provide({ scene, city }). */
  provide(caps) { for (const k of Object.keys(caps)) if (caps[k] !== undefined && caps[k] !== null) this.caps[k] = caps[k]; }
  has(cap) { return this.caps[cap] !== undefined; }
  get(cap) { return this.caps[cap]; }
  /** Add-ons: host.cap('city') throws a readable error when the glue did not provide it. */
  cap(cap) { if (this.caps[cap] === undefined) throw new Error(`capability '${cap}' was not provided by the glue`); return this.caps[cap]; }
  on(event, fn) { (this.bus.get(event) || this.bus.set(event, new Set()).get(event)).add(fn); }
  off(event, fn) { const s = this.bus.get(event); if (s) s.delete(fn); }
  once(event, fn) { const w = (...a) => { this.off(event, w); fn(...a); }; this.on(event, w); }
  emit(event, ...args) { for (const fn of [...(this.bus.get(event) || [])]) { try { fn(...args); } catch (e) { console.error('[addons] listener for', event, 'failed', e); } } }
}

/** Installs the chosen add-ons, ticks them, and collects their live numbers for the play gate. */
export class AddonRunner {
  constructor(host) { this.host = host; this.items = []; this.reports = []; }
  installAll(list) {
    for (const [mod, opts] of list) {
      const rep = { id: mod.id, installed: false, missing: [] };
      this.reports.push(rep);
      rep.missing = (mod.needs || []).filter((n) => !this.host.has(n));
      if (rep.missing.length) { rep.error = 'missing capabilities: ' + rep.missing.join(', '); console.error('[addons]', mod.id, rep.error); continue; }
      try { const inst = mod.install(this.host, opts || {}) || {}; this.items.push({ id: mod.id, inst }); rep.installed = true; }
      catch (e) { rep.error = String(e && e.message || e); console.error('[addons] install failed', mod.id, e); }
    }
    return this.reports;
  }
  update(dt) { for (const { id, inst } of this.items) { if (!inst.update) continue; try { inst.update(dt); } catch (e) { console.error('[addons] update failed', id, e); inst.update = null; } } }
  /** One flat object for window.__prosperState: { addons: { id: { installed, ...live numbers } } }. */
  report() {
    const out = {};
    for (const r of this.reports) { const it = this.items.find((i) => i.id === r.id); out[r.id] = { installed: r.installed, ...(r.error ? { error: r.error } : {}), ...((it && it.inst.report && it.inst.report()) || {}) }; }
    return out;
  }
  async selfTestAll() {
    const out = [];
    for (const it of this.items) { if (!it.inst.selfTest) { out.push({ id: it.id, ok: true, detail: 'no self test' }); continue; } try { out.push({ id: it.id, ...(await it.inst.selfTest()) }); } catch (e) { out.push({ id: it.id, ok: false, detail: String(e && e.message || e) }); } }
    return out;
  }
  destroy() { for (const { inst } of this.items) { try { inst.destroy && inst.destroy(); } catch { /* ignore */ } } this.items = []; }
}
