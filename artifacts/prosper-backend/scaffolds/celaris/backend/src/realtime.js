// WebSocket layer: authenticated chat plus server-authoritative rooms.
// Clients send intent (input) and the server owns positions; a client can never set its own.
// Auth is the first message ({type:'auth', token}), never a URL query, so tokens stay out of logs.
const { WebSocketServer } = require('ws');
const auth = require('./auth');

const WS_MESSAGES = {
  client: {
    auth: { token: 'string' },
    chat: { channel: 'string?', text: 'string' },
    join_room: { room: 'string' },
    leave_room: {},
    input: { dx: 'number', dz: 'number' },
    ping: {},
  },
  server: {
    hello: { user: 'User' },
    chat: { channel: 'string', from: 'string', text: 'string', time: 'int' },
    presence: { room: 'string', players: 'string[]' },
    state: { room: 'string', tick: 'int', players: 'Player[]' },
    market: { item: 'string' },
    error: { message: 'string' },
    pong: {},
  },
};

const TICK_MS = 50, SPEED = 9, ARENA = 30, ROOM_CAP = 16;
// Same layout as the game's arena, so a client's local prediction and the server agree.
const PILLARS = [[-12, -10], [12, -10], [-12, 10], [12, 10], [0, 0], [0, -20], [0, 20], [-22, 0], [22, 0]];
const PILLAR_R = 2.0, BODY_R = 0.6;
function collide(p) {
  const lim = ARENA - 1.4 - BODY_R;
  p.x = Math.max(-lim, Math.min(lim, p.x)); p.z = Math.max(-lim, Math.min(lim, p.z));
  for (const [cx, cz] of PILLARS) {
    const dx = p.x - cx, dz = p.z - cz, d = Math.hypot(dx, dz), need = PILLAR_R + BODY_R;
    if (d < need && d > 1e-4) { p.x = cx + (dx / d) * need; p.z = cz + (dz / d) * need; }
  }
}
const send = (ws, type, data = {}) => { if (ws.readyState === 1) ws.send(JSON.stringify({ type, data })); };

function attach(server, ctx) {
  const wss = new WebSocketServer({ server, path: '/ws', maxPayload: 4096 });
  const rooms = new Map(); // name -> { tick, players: Map<ws, {x, z, dx, dz}> }

  const names = (room) => [...room.players.keys()].map((w) => w.user.name);
  function leave(ws) {
    const name = ws.room; if (!name) return;
    ws.room = null;
    const room = rooms.get(name); if (!room) return;
    room.players.delete(ws);
    if (!room.players.size) rooms.delete(name);
    else for (const w of room.players.keys()) send(w, 'presence', { room: name, players: names(room) });
  }
  function join(ws, name) {
    if (!/^[a-z0-9_-]{1,24}$/.test(name)) return send(ws, 'error', { message: 'bad room name' });
    if (ws.room === name) return;
    const room = rooms.get(name) || { tick: 0, players: new Map() };
    if (room.players.size >= ROOM_CAP) return send(ws, 'error', { message: 'room is full' });
    leave(ws);
    rooms.set(name, room);
    const angle = (room.players.size / ROOM_CAP) * Math.PI * 2;
    room.players.set(ws, { x: Math.cos(angle) * 8, z: 8 + Math.sin(angle) * 3, dx: 0, dz: 0 });
    ws.room = name;
    for (const w of room.players.keys()) send(w, 'presence', { room: name, players: names(room) });
  }

  const loop = setInterval(() => {
    for (const [name, room] of rooms) {
      room.tick++;
      for (const p of room.players.values()) {
        p.x += p.dx * SPEED * TICK_MS / 1000; p.z += p.dz * SPEED * TICK_MS / 1000;
        collide(p);
      }
      const players = [...room.players].map(([w, p]) => ({ id: w.user.id, name: w.user.name,
        x: +p.x.toFixed(2), z: +p.z.toFixed(2) }));
      for (const w of room.players.keys()) send(w, 'state', { room: name, tick: room.tick, players });
    }
  }, TICK_MS);

  const onMarket = (d) => { for (const w of wss.clients) if (w.user) send(w, 'market', d); };
  ctx.events.on('market', onMarket);

  wss.on('connection', (ws) => {
    ws.user = null; ws.room = null; ws.chatTimes = [];
    const timer = setTimeout(() => { if (!ws.user) ws.close(4001, 'auth timeout'); }, 5000);
    ws.on('message', (raw) => {
      let m; try { m = JSON.parse(raw.toString()); } catch { return send(ws, 'error', { message: 'invalid JSON' }); }
      const d = (m && typeof m.data === 'object' && m.data) || {};
      if (m.type === 'auth') {
        const p = auth.verify(d.token, ctx.secret);
        if (!p) return ws.close(4003, 'bad token');
        ws.user = { id: p.uid, name: p.name };
        return send(ws, 'hello', { user: { id: p.uid, username: p.name, role: p.role } });
      }
      if (!ws.user) return send(ws, 'error', { message: 'send auth first' });
      switch (m.type) {
        case 'ping': return send(ws, 'pong');
        case 'join_room': return join(ws, String(d.room || ''));
        case 'leave_room': return leave(ws);
        case 'input': {
          const room = rooms.get(ws.room); if (!room) return;
          let dx = Number(d.dx) || 0, dz = Number(d.dz) || 0;
          const len = Math.hypot(dx, dz); if (len > 1) { dx /= len; dz /= len; }
          const p = room.players.get(ws); p.dx = dx; p.dz = dz; return;
        }
        case 'chat': {
          const now = Date.now();
          ws.chatTimes = ws.chatTimes.filter((t) => now - t < 3000);
          if (ws.chatTimes.length >= 5) return send(ws, 'error', { message: 'slow down' });
          ws.chatTimes.push(now);
          const text = String(d.text || '').trim().slice(0, 200); if (!text) return;
          const channel = /^[a-z0-9_-]{1,24}$/.test(d.channel || '') ? d.channel : 'global';
          ctx.db.prepare('INSERT INTO chat_log (channel, user_id, text, created_at) VALUES (?, ?, ?, ?)').run(channel, ws.user.id, text, now);
          for (const w of wss.clients) if (w.user) send(w, 'chat', { channel, from: ws.user.name, text, time: now });
          return;
        }
        default: return send(ws, 'error', { message: 'unknown message type' });
      }
    });
    ws.on('close', () => { clearTimeout(timer); leave(ws); });
  });
  wss.on('close', () => { clearInterval(loop); ctx.events.off('market', onMarket); });
  return { wss, rooms };
}

module.exports = { attach, WS_MESSAGES };
