// Generates the engine clients from schema/api.json:  node tools/gen_clients.js
//   clients/js/api.js       ApiClient + RealtimeClient for three.js / any browser game
//   clients/godot/api.gd    Godot 4 autoload `Api` (HTTP) and clients/godot/realtime.gd autoload `Realtime` (ws)
// A client can only call endpoints and send messages the schema declares.
const fs = require('node:fs');
const path = require('node:path');
const schema = JSON.parse(fs.readFileSync(path.join(__dirname, '../schema/api.json'), 'utf8'));

const snake = (s) => s.replace(/([a-z])([A-Z])/g, '$1_$2').toLowerCase();
const camel = (s) => s.replace(/_([a-z])/g, (_, c) => c.toUpperCase());
function fnName(r) {
  const segs = r.path.split('/').filter((s) => s && s !== 'api' && !s.startsWith(':'));
  return r.method.toLowerCase() + '_' + segs.join('_').replace(/-/g, '_');
}
const params = (r) => (r.path.match(/:(\w+)/g) || []).map((p) => p.slice(1));
const banner = '// GENERATED from schema/api.json by tools/gen_clients.js. Do not edit by hand.\n';
const gdBanner = '# GENERATED from schema/api.json by tools/gen_clients.js. Do not edit by hand.\n';

// ---------- JavaScript ----------
let js = banner + `const enc = encodeURIComponent;

export class ApiError extends Error {
  constructor(status, message) { super(message); this.status = status; }
}

export class ApiClient {
  constructor(base = (typeof location !== 'undefined' ? location.origin : 'http://localhost:3000')) {
    this.base = base.replace(/\\/$/, '');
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
`;
for (const r of schema.http) {
  const ps = params(r);
  const args = [...ps, ...(r.body ? ['body'] : []), ...(r.query ? ['query'] : [])];
  const url = '`' + r.path.replace(/:(\w+)/g, '${enc($1)}') + '`';
  const opts = [r.body ? 'body' : null, r.query ? 'query' : null].filter(Boolean).join(', ');
  const after = r.path.endsWith('/register') || r.path.endsWith('/login') ? '\n    this.token = out.token;' : '';
  js += `  /** ${r.doc} */\n  async ${camel(fnName(r))}(${args.join(', ')}) {\n    const out = await this._call('${r.method}', ${url}${opts ? `, { ${opts} }` : ''});${after}\n    return out;\n  }\n`;
}
js += `}\n
export class RealtimeClient {
  constructor(base = (typeof location !== 'undefined' ? location.origin : 'http://localhost:3000')) {
    this.url = base.replace(/^http/, 'ws').replace(/\\/$/, '') + '/ws';
    this.handlers = {}; this.ws = null; this.user = null; this.uid = 1; this.peers = [];
  }
  /** Subscribe to a server message: ${Object.keys(schema.ws.server).join(', ')} */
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
`;
for (const [type, spec] of Object.entries(schema.ws.client)) {
  if (type === 'auth') continue;
  const keys = Object.keys(spec);
  js += `  ${camel(type)}(${keys.join(', ')}) { this._send('${type}', { ${keys.join(', ')} }); }\n`;
}
js += `}\n`;
fs.writeFileSync(path.join(__dirname, '../clients/js/api.js'), js);

// ---------- Godot 4 ----------
let gd = gdBanner + `extends Node
# Autoload "Api": HTTP client for the backend. Every call returns {ok: bool, status: int, data: Variant}.
# One HTTPRequest per call, freed afterwards, so concurrent calls never share a request.

var token: String = ""
var base_url: String = ""


func _ready() -> void:
	if base_url == "":
		base_url = _default_base()


# In a web export the page, /api and /ws share an origin. In the editor fall back to localhost.
func _default_base() -> String:
	if OS.has_feature("web"):
		var origin: Variant = JavaScriptBridge.eval("window.location.origin")
		if origin is String and origin != "":
			return origin
	return "http://localhost:3000"


func _call(method: String, path: String, body: Dictionary = {}, query: Dictionary = {}) -> Dictionary:
	if base_url == "":
		base_url = _default_base()
	var http := HTTPRequest.new()
	add_child(http)
	var headers := PackedStringArray(["Content-Type: application/json"])
	if token != "":
		headers.append("Authorization: Bearer " + token)
	var url: String = base_url + path
	if not query.is_empty():
		var parts: PackedStringArray = []
		for k in query:
			parts.append(String(k).uri_encode() + "=" + String(str(query[k])).uri_encode())
		url += "?" + "&".join(parts)
	var verb: int = HTTPClient.METHOD_POST if method == "POST" else HTTPClient.METHOD_GET
	var err: int = http.request(url, headers, verb, JSON.stringify(body) if method == "POST" else "")
	if err != OK:
		http.queue_free()
		return {"ok": false, "status": 0, "data": {"error": {"message": "request failed to start (%d)" % err}}}
	var res: Array = await http.request_completed
	http.queue_free()
	var parsed: Variant = JSON.parse_string((res[3] as PackedByteArray).get_string_from_utf8())
	var status: int = res[1]
	return {"ok": status >= 200 and status < 300 and res[0] == HTTPRequest.RESULT_SUCCESS, "status": status,
		"data": parsed if parsed != null else {}}

`;
for (const r of schema.http) {
  const ps = params(r);
  const args = [...ps.map((p) => `${p}: Variant`), ...(r.body ? ['body: Dictionary'] : []), ...(r.query ? ['query: Dictionary'] : [])];
  const path = r.path.replace(/:(\w+)/g, (_, p) => `" + str(${p}) + "`);
  const call = `_call("${r.method}", "${path}"${r.body ? ', body' : ''}${r.query ? (r.body ? ', query' : ', {}, query') : ''})`.replace('"" + ', '').replace(/ \+ ""\)/, ')');
  const remember = r.path.endsWith('/register') || r.path.endsWith('/login')
    ? `\n\tvar out: Dictionary = await ${call}\n\tif out.ok and out.data is Dictionary and out.data.has("token"):\n\t\ttoken = out.data["token"]\n\treturn out\n`
    : `\n\treturn await ${call}\n`;
  gd += `\n## ${r.doc}\nfunc ${fnName(r)}(${args.join(', ')}) -> Dictionary:${remember}`;
}
fs.writeFileSync(path.join(__dirname, '../clients/godot/api.gd'), gd);

let rt = gdBanner + `extends Node
# Autoload "Realtime": WebSocket client. Connect with the token from Api, then use the generated senders.
# Server messages arrive as the signals below (one per type in the schema).

${Object.entries(schema.ws.server).map(([t, s]) => `signal ${t}_received(data: Dictionary)`).join('\n')}
signal closed(code: int)

var ws: WebSocketPeer = WebSocketPeer.new()
var connected: bool = false
var authed: bool = false
var user: Dictionary = {}
var uid: int = 1
var peers: Array = []
var _token: String = ""
var _was_open: bool = false


func connect_to(base_url: String, token: String) -> int:
	_token = token
	authed = false
	ws = WebSocketPeer.new()
	var url: String = base_url.replace("http://", "ws://").replace("https://", "wss://").trim_suffix("/") + "/ws"
	return ws.connect_to_url(url)


func close_connection() -> void:
	ws.close()


func _process(_delta: float) -> void:
	ws.poll()
	var state: int = ws.get_ready_state()
	if state == WebSocketPeer.STATE_OPEN:
		if not _was_open:
			_was_open = true
			connected = true
			_send("auth", {"token": _token})
		while ws.get_available_packet_count() > 0:
			_on_packet(ws.get_packet().get_string_from_utf8())
	elif state == WebSocketPeer.STATE_CLOSED and _was_open:
		_was_open = false
		connected = false
		authed = false
		closed.emit(ws.get_close_code())


func _send(type: String, data: Dictionary = {}) -> void:
	if ws.get_ready_state() == WebSocketPeer.STATE_OPEN:
		ws.send_text(JSON.stringify({"type": type, "data": data}))


func _on_packet(text: String) -> void:
	var m: Variant = JSON.parse_string(text)
	if not (m is Dictionary) or not m.has("type"):
		return
	var data: Dictionary = m.get("data", {}) if m.get("data", {}) is Dictionary else {}
	match String(m["type"]):
		"hello":
			authed = true
			user = data.get("user", {})
			uid = int(user.get("id", 1))
			hello_received.emit(data)
${Object.keys(schema.ws.server).filter((t) => t !== 'hello').map((t) => `\t\t"${t}":\n\t\t\t${t}_received.emit(data)`).join('\n')}
`;
for (const [type, spec] of Object.entries(schema.ws.client)) {
  if (type === 'auth') continue;
  const keys = Object.keys(spec);
  const sig = keys.map((k) => `${snake(k)}: ${spec[k].startsWith('number') ? 'float' : 'String'}`).join(', ');
  rt += `\nfunc send_${type}(${sig}) -> void:\n\t_send("${type}", {${keys.map((k) => `"${k}": ${snake(k)}`).join(', ')}})\n`;
}
fs.writeFileSync(path.join(__dirname, '../clients/godot/realtime.gd'), rt);
console.log('generated clients/js/api.js, clients/godot/api.gd, clients/godot/realtime.gd');
