import { ApiClient, RealtimeClient } from './api.js';

// Online play against the Celaris backend: a guest account, one websocket, one room.
// The server owns positions; this client sends intent (a world-space move direction) and renders what
// the server says. The page, /api and /ws share an origin (the backend serves the game).
export class NetSession {
  constructor() {
    this.api = new ApiClient(); this.rt = new RealtimeClient();
    this.connected = false; this.uid = 0; this.name = ''; this.room = '';
    this.local = null;              // the server's view of this player
    this.remotes = new Map();       // id -> { name, x, z }
    this.players = [];              // names in the room, including this player
    this._last = { dx: 0, dz: 0, t: 0 };
  }

  async start(room = 'arena1', guest = '') {
    const name = guest || 'guest_' + Math.random().toString(36).slice(2, 8);
    await this.api.postAuthRegister({ username: name, password: 'guest-' + Math.random().toString(36).slice(2, 14) });
    this.rt.on('state', (d) => this._onState(d))
      .on('presence', (d) => { this.players = d.players; this.publish(); })
      .on('close', () => { this.connected = false; this.publish(); });
    const user = await this.rt.connect(this.api.token);
    this.uid = user.id; this.name = user.username; this.room = room; this.connected = true;
    this.rt.joinRoom(room);
    this.publish();
    return this;
  }

  // called every frame with the player's world-space move direction; resends only on change (or every 150 ms)
  sendInput(dx, dz) {
    const now = performance.now();
    if (dx !== this._last.dx || dz !== this._last.dz || now - this._last.t > 150) {
      this.rt.input(+dx.toFixed(3), +dz.toFixed(3)); this._last = { dx, dz, t: now };
    }
  }

  _onState(d) {
    const seen = new Set();
    for (const p of d.players) {
      if (p.id === this.uid) { this.local = p; continue; }
      seen.add(p.id);
      const r = this.remotes.get(p.id) || { name: p.name, x: p.x, z: p.z };
      r.tx = p.x; r.tz = p.z; this.remotes.set(p.id, r);
    }
    for (const id of [...this.remotes.keys()]) if (!seen.has(id)) this.remotes.delete(id);
    this.publish();
  }

  // the play gate reads this (see prosper-probe.js)
  publish() {
    window.__prosperNet = {
      uid: this.uid, name: this.name, connected: this.connected, room: this.room, peers: this.players,
      local: this.local ? { x: this.local.x, z: this.local.z } : null,
      remotes: [...this.remotes.values()].map((r) => ({ name: r.name, x: +(r.tx ?? r.x).toFixed(2), z: +(r.tz ?? r.z).toFixed(2) })),
    };
  }

  close() { this.rt.close(); this.connected = false; this.publish(); }
}
