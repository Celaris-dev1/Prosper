# GENERATED from schema/api.json by tools/gen_clients.js. Do not edit by hand.
extends Node
# Autoload "Realtime": WebSocket client. Connect with the token from Api, then use the generated senders.
# Server messages arrive as the signals below (one per type in the schema).

signal hello_received(data: Dictionary)
signal chat_received(data: Dictionary)
signal presence_received(data: Dictionary)
signal state_received(data: Dictionary)
signal market_received(data: Dictionary)
signal error_received(data: Dictionary)
signal pong_received(data: Dictionary)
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
		"chat":
			chat_received.emit(data)
		"presence":
			presence_received.emit(data)
		"state":
			state_received.emit(data)
		"market":
			market_received.emit(data)
		"error":
			error_received.emit(data)
		"pong":
			pong_received.emit(data)

func send_chat(channel: String, text: String) -> void:
	_send("chat", {"channel": channel, "text": text})

func send_join_room(room: String) -> void:
	_send("join_room", {"room": room})

func send_leave_room() -> void:
	_send("leave_room", {})

func send_input(dx: float, dz: float) -> void:
	_send("input", {"dx": dx, "dz": dz})

func send_ping() -> void:
	_send("ping", {})
