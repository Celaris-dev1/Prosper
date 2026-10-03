// GENERATED from schema/api.json by tools/gen_clients.js. Do not edit by hand.
const enc = encodeURIComponent;

export class ApiError extends Error {
  constructor(status, message) { super(message); this.status = status; }
}

export class ApiClient {
  constructor(base = (typeof location !== 'undefined' ? location.origin : 'http://localhost:3000')) {
    this.base = base.replace(/\/$/, '');
    this.token = null;
  }
  async _call(method, path, { body, query } = {}) {
    const qs = query && Object.keys(query).length ? '?' + new URLSearchParams(query).toString() : '';
    const res = await fetch(this.base + path + qs, {
      method,
      headers: { 'Content-Type': 'application/json', ...(this.token ? { Authorization: 'Bearer ' + this.token } : {}) },
      body: body ? JSON.stringify(body) : undefined,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new ApiError(res.status, (data.error && data.error.message) || res.statusText);
    return data;
  }
  /** Create an account and receive a token. */
  async postAuthRegister(body) {
    const out = await this._call('POST', `/api/auth/register`, { body });
    this.token = out.token;
    return out;
  }
  /** Exchange credentials for a token. */
  async postAuthLogin(body) {
    const out = await this._call('POST', `/api/auth/login`, { body });
    this.token = out.token;
    return out;
  }
  /** The signed-in player: profile, wallet, inventory and guild. */
  async getMe() {
    const out = await this._call('GET', `/api/me`);
    return out;
  }
  /** Open orders for an item, best price first. */
  async getMarketOrders(query) {
    const out = await this._call('GET', `/api/market/orders`, { query });
    return out;
  }
  /** Your own orders, newest first. */
  async getMarketMine() {
    const out = await this._call('GET', `/api/market/mine`);
    return out;
  }
  /** Place a limit order. Buys escrow credits, sells escrow items; it matches immediately when it crosses. */
  async postMarketOrders(body) {
    const out = await this._call('POST', `/api/market/orders`, { body });
    return out;
  }
  /** Cancel an open order and get the escrow back. */
  async postMarketOrdersCancel(id) {
    const out = await this._call('POST', `/api/market/orders/${enc(id)}/cancel`);
    return out;
  }
  /** Last price, 24h volume, best bid and ask. */
  async getMarketStats(query) {
    const out = await this._call('GET', `/api/market/stats`, { query });
    return out;
  }
  /** Recent trades for an item. */
  async getMarketHistory(query) {
    const out = await this._call('GET', `/api/market/history`, { query });
    return out;
  }
  /** Submit a score. Only a personal best is kept. Scores are capped server-side. */
  async postLeaderboard(board, body) {
    const out = await this._call('POST', `/api/leaderboard/${enc(board)}`, { body });
    return out;
  }
  /** Top 50 scores on a board. */
  async getLeaderboard(board) {
    const out = await this._call('GET', `/api/leaderboard/${enc(board)}`);
    return out;
  }
  /** All guilds with member counts. */
  async getGuilds() {
    const out = await this._call('GET', `/api/guilds`);
    return out;
  }
  /** Found a guild and become its owner. */
  async postGuilds(body) {
    const out = await this._call('POST', `/api/guilds`, { body });
    return out;
  }
  /** Join a guild. */
  async postGuildsJoin(id) {
    const out = await this._call('POST', `/api/guilds/${enc(id)}/join`);
    return out;
  }
  /** Leave your guild. An owner passes ownership to the longest-standing member, or the guild is deleted when empty. */
  async postGuildsLeave() {
    const out = await this._call('POST', `/api/guilds/leave`);
    return out;
  }
  /** Liveness probe. */
  async getHealth() {
    const out = await this._call('GET', `/api/health`);
    return out;
  }
}

export class RealtimeClient {
  constructor(base = (typeof location !== 'undefined' ? location.origin : 'http://localhost:3000')) {
    this.url = base.replace(/^http/, 'ws').replace(/\/$/, '') + '/ws';
    this.handlers = {}; this.ws = null; this.user = null; this.uid = 1; this.peers = [];
  }
  /** Subscribe to a server message: hello, chat, presence, state, market, error, pong */
  on(type, fn) { (this.handlers[type] ||= []).push(fn); return this; }
  connect(token) {
    return new Promise((resolve, reject) => {
      this.ws = new WebSocket(this.url);
      this.ws.onopen = () => this._send('auth', { token });
      this.ws.onerror = () => reject(new Error('websocket error'));
      this.ws.onclose = (e) => { (this.handlers.close || []).forEach((f) => f(e)); reject(new Error('closed ' + e.code)); };
      this.ws.onmessage = (m) => {
        const { type, data } = JSON.parse(m.data);
        if (type === 'hello') { this.user = data.user; this.uid = data.user.id; resolve(data.user); }
        (this.handlers[type] || []).forEach((f) => f(data));
      };
    });
  }
  _send(type, data = {}) { if (this.ws && this.ws.readyState === 1) this.ws.send(JSON.stringify({ type, data })); }
  close() { if (this.ws) this.ws.close(); }
  chat(channel, text) { this._send('chat', { channel, text }); }
  joinRoom(room) { this._send('join_room', { room }); }
  leaveRoom() { this._send('leave_room', {  }); }
  input(dx, dz) { this._send('input', { dx, dz }); }
  ping() { this._send('ping', {  }); }
}
