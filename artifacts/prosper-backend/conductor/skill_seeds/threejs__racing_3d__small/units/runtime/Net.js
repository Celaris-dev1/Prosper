// Multiplayer for any template, on the Celaris backend scaffold (ws rooms). Two modes:
//   relay    every client sends its own pose ~10 Hz; the server validates, rate-limits and fans it out (co-op, racing
//            ghosts, platformers, survival). Remote players are interpolated ~100 ms in the past.
//   (arena's server-authoritative `input` rooms stay in the arena template's own net_client.)
// The backend is optional: connect() rejects when it is unreachable and the template falls back to single player.
import * as THREE from 'three';
import { wrapAngle } from './util.js';

export class Net {
  constructor({ room = 'room1', name = '', url = '', sendHz = 10 } = {}) {
    Object.assign(this, { room, name: name || 'guest_' + Math.random().toString(36).slice(2, 7), sendHz });
    this.url = url || ((location.protocol === 'https:' ? 'wss://' : 'ws://') + location.host + '/ws');
    this.ws = null; this.connected = false; this.uid = 0;
    this.peers = new Map();          // id -> { name, buf: [{t,x,y,z,ry,anim}], last }
    this.handlers = new Map();
    this._sent = 0;
  }

  on(type, fn) { this.handlers.set(type, fn); return this; }

  async connect() {
    const base = location.origin;
    const reg = await fetch(base + '/api/auth/register', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username: this.name, password: 'guest-' + Math.random().toString(36).slice(2, 14) }) });
    if (!reg.ok) throw new Error('register ' + reg.status);
    const { token } = await reg.json();
    await new Promise((resolve, reject) => {
      const ws = (this.ws = new WebSocket(this.url));
      const timer = setTimeout(() => reject(new Error('timeout')), 6000);
      ws.onerror = () => { clearTimeout(timer); reject(new Error('socket')); };
      ws.onopen = () => ws.send(JSON.stringify({ type: 'auth', data: { token } }));
      ws.onclose = () => { this.connected = false; this._publish(); };
      ws.onmessage = (m) => {
        let msg; try { msg = JSON.parse(m.data); } catch { return; }
        if (msg.type === 'hello') {          // the server's answer to {type:'auth'}
          this.uid = (msg.data && msg.data.user && msg.data.user.id) || this.uid; this.name = (msg.data.user && msg.data.user.username) || this.name;
          clearTimeout(timer); this.connected = true; ws.send(JSON.stringify({ type: 'join_room', data: { room: this.room } })); resolve();
        }
        else this._on(msg);
      };
    });
    this._publish();
    return this;
  }

  _on(msg) {
    const { type, data } = msg;
    if (type === 'poses') {
      const now = performance.now();
      for (const p of data.players || []) {
        if (p.id === this.uid) continue;
        let peer = this.peers.get(p.id);
        if (!peer) { peer = { id: p.id, name: p.name || 'player', buf: [] }; this.peers.set(p.id, peer); }
        peer.buf.push({ t: now, x: p.x, y: p.y, z: p.z, ry: p.ry, anim: p.anim, extra: p.extra });
        if (peer.buf.length > 20) peer.buf.shift();
      }
      for (const id of [...this.peers.keys()]) if (!(data.players || []).some((p) => p.id === id)) this.peers.delete(id);
      this._publish();
    } else if (type === 'presence' && data.players) {
      this.names = data.players;
    }
    const h = this.handlers.get(type); if (h) h(data);
  }

  // Send our pose (call every frame; it throttles itself).
  sendPose(pos, ry = 0, anim = '', extra = undefined) {
    if (!this.connected || !this.ws || this.ws.readyState !== 1) return;
    const now = performance.now();
    if (now - this._sent < 1000 / this.sendHz) return;
    this._sent = now;
    this.ws.send(JSON.stringify({ type: 'pose', data: { x: +pos.x.toFixed(2), y: +pos.y.toFixed(2), z: +pos.z.toFixed(2), ry: +ry.toFixed(3), anim, extra } }));
  }
  sendEvent(kind, payload) { if (this.connected && this.ws.readyState === 1) this.ws.send(JSON.stringify({ type: 'event', data: { kind, payload } })); }

  // Interpolated state of a peer ~100 ms behind real time.
  sample(peer, delay = 100) {
    const t = performance.now() - delay, b = peer.buf;
    if (!b.length) return null;
    let a = b[0], c = b[b.length - 1];
    for (let i = 0; i < b.length - 1; i++) if (b[i].t <= t && b[i + 1].t >= t) { a = b[i]; c = b[i + 1]; break; }
    const k = c.t === a.t ? 1 : Math.min(1, Math.max(0, (t - a.t) / (c.t - a.t)));
    return { x: a.x + (c.x - a.x) * k, y: a.y + (c.y - a.y) * k, z: a.z + (c.z - a.z) * k, ry: a.ry + wrapAngle(c.ry - a.ry) * k, anim: c.anim, extra: c.extra };
  }

  close() { try { this.ws && this.ws.close(); } catch { /* closed */ } this.peers.clear(); this.connected = false; window.__prosperNet = undefined; }

  _publish() {   // the multiplayer play gate reads this
    window.__prosperNet = { uid: this.uid, connected: this.connected, room: this.room, peers: [...this.peers.keys()], mode: 'relay' };
  }
}

// Ghost avatars for remote players: builds one object per peer with `make(peer)` and keeps it interpolated.
export class RemoteAvatars {
  constructor(scene, make) { this.scene = scene; this.make = make; this.objs = new Map(); }
  update(net) {
    for (const [id, peer] of net.peers) {
      let o = this.objs.get(id);
      if (!o) { o = this.make(peer); this.scene.add(o); this.objs.set(id, o); }
      const s = net.sample(peer);
      if (s) { o.position.set(s.x, s.y, s.z); o.rotation.y = s.ry; o.userData.remoteAnim = s.anim; o.visible = true; }
    }
    for (const [id, o] of this.objs) if (!net.peers.has(id)) { this.scene.remove(o); this.objs.delete(id); }
  }
  clear() { for (const o of this.objs.values()) this.scene.remove(o); this.objs.clear(); }
}
