extends Node
# Online play against the Celaris backend: a guest account, one websocket, one room. The server owns
# positions: this client sends its move direction and renders what the server says. Other players are
# ghost mechs with name tags. ?online=1[&guest=NAME][&room=ROOM] joins a room straight away.

const DEFAULT_ROOM: String = "arena1"

var connected: bool = false
var uid: int = 0
var my_name: String = ""
var room: String = ""
var players: Array = []
var has_local: bool = false
var local_pos: Vector3 = Vector3.ZERO
var remotes: Dictionary = {}
var ghosts: Dictionary = {}
var _hello: bool = false
var _own_start: bool = false
var _last_dx: float = 0.0
var _last_dz: float = 0.0
var _last_t: int = 0
var _clock: float = 0.0


func _ready() -> void:
	Events.online_requested.connect(_on_online_requested)
	Events.offline_requested.connect(_leave)
	Realtime.hello_received.connect(_on_hello)
	Realtime.state_received.connect(_on_state)
	Realtime.presence_received.connect(_on_presence)
	Realtime.closed.connect(_on_closed)
	_auto_online.call_deferred()


func _query(key: String) -> String:
	if not OS.has_feature("web"):
		return ""
	var v: Variant = JavaScriptBridge.eval("new URLSearchParams(location.search).get('%s') || ''" % key)
	return String(v) if v != null else ""


func _auto_online() -> void:
	if _query("online") != "":
		_go(_query("guest"), _query("room"))


func _on_online_requested() -> void:
	_go("", "")


func _go(guest: String, want_room: String) -> void:
	if Events.running:
		return
	var uname: String = guest if guest != "" else "guest_%d" % (randi() % 1000000)
	var r: Dictionary = await Api.post_auth_register({"username": uname, "password": "guest-%d%d" % [randi(), randi()]})
	if not r.ok:
		Events.online_failed.emit(str((r.data as Dictionary).get("error", {}).get("message", "sign-up failed")))
		return
	my_name = uname
	_hello = false
	Realtime.connect_to(Api.base_url, Api.token)
	var t0: int = Time.get_ticks_msec()
	while not _hello and Time.get_ticks_msec() - t0 < 8000:
		await get_tree().process_frame
	if not _hello:
		Events.online_failed.emit("could not reach the server")
		return
	uid = Realtime.uid
	room = want_room if want_room != "" else DEFAULT_ROOM
	Realtime.send_join_room(room)
	connected = true
	_own_start = true
	Events.start_requested.emit()
	_own_start = false


func _leave() -> void:
	if connected:
		Realtime.close_connection()
	connected = false
	has_local = false
	remotes.clear()
	for g in ghosts.values():
		((g as Dictionary)["node"] as Node).queue_free()
	ghosts.clear()
	get_tree().root.set_meta("prosper_net", null)


func _on_hello(_d: Dictionary) -> void:
	_hello = true


func _on_presence(d: Dictionary) -> void:
	players = d.get("players", [])


func _on_closed(_code: int) -> void:
	connected = false


func _on_state(d: Dictionary) -> void:
	var seen: Array = []
	for p in d.get("players", []):
		var id: int = int(p["id"])
		if id == uid:
			local_pos = Vector3(float(p["x"]), 0.0, float(p["z"]))
			has_local = true
			continue
		seen.append(id)
		var r: Dictionary = remotes.get(id, {"name": String(p["name"]), "x": float(p["x"]), "z": float(p["z"])})
		r["tx"] = float(p["x"])
		r["tz"] = float(p["z"])
		remotes[id] = r
	for id in remotes.keys():
		if not seen.has(id):
			remotes.erase(id)


func _physics_process(delta: float) -> void:
	_clock += delta
	if not connected:
		return
	var player: Node = get_tree().get_first_node_in_group("player")
	if player is ArenaPlayer:
		var p: ArenaPlayer = player as ArenaPlayer
		if p.active:
			_send_input(p.intent.x, p.intent.z)
			if has_local:
				var diff: Vector3 = local_pos - Vector3(p.position.x, 0.0, p.position.z)
				if diff.length() > 2.5:
					p.position.x = local_pos.x
					p.position.z = local_pos.z
				else:
					p.position.x += diff.x * minf(1.0, delta * 6.0)
					p.position.z += diff.z * minf(1.0, delta * 6.0)
	_update_ghosts(delta)
	_publish()


func _send_input(dx: float, dz: float) -> void:
	var now: int = Time.get_ticks_msec()
	if dx != _last_dx or dz != _last_dz or now - _last_t > 150:
		Realtime.send_input(snappedf(dx, 0.001), snappedf(dz, 0.001))
		_last_dx = dx
		_last_dz = dz
		_last_t = now


func _make_ghost(r: Dictionary) -> Dictionary:
	var body := CharacterBody3D.new()
	body.name = "remote_%s" % r["name"]
	var m: Dictionary = Mech.build(Color(1.0, 0.18, 0.6))
	body.add_child(m["rig"] as Node3D)
	var tag := Label3D.new()
	tag.text = String(r["name"]).substr(0, 14)
	tag.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	tag.font_size = 48
	tag.pixel_size = 0.012
	tag.modulate = Color(1, 1, 1)
	tag.outline_modulate = Color(1.0, 0.18, 0.6)
	tag.outline_size = 14
	tag.position = Vector3(0, 3.6, 0)
	body.add_child(tag)
	add_child(body)
	body.global_position = Vector3(float(r["x"]), 0.0, float(r["z"]))
	return {"node": body, "mech": m, "walk": 0.0}


func _update_ghosts(delta: float) -> void:
	for id in remotes.keys():
		var r: Dictionary = remotes[id]
		if not ghosts.has(id):
			ghosts[id] = _make_ghost(r)
		var g: Dictionary = ghosts[id]
		var n: Node3D = g["node"] as Node3D
		var dx: float = float(r["tx"]) - n.global_position.x
		var dz: float = float(r["tz"]) - n.global_position.z
		var d: float = sqrt(dx * dx + dz * dz)
		n.global_position.x += dx * minf(1.0, delta * 10.0)
		n.global_position.z += dz * minf(1.0, delta * 10.0)
		if d > 0.05:
			n.rotation.y = lerp_angle(n.rotation.y, atan2(dx, dz), minf(1.0, delta * 12.0))
		g["walk"] = float(g["walk"]) + delta * (11.0 if d > 0.05 else 2.0)
		Mech.animate(g["mech"] as Dictionary, delta, d > 0.05, _clock, float(g["walk"]))
		n.visible = Events.running
	for id in ghosts.keys():
		if not remotes.has(id):
			((ghosts[id] as Dictionary)["node"] as Node).queue_free()
			ghosts.erase(id)


func _publish() -> void:
	var list: Array = []
	for id in remotes.keys():
		var r: Dictionary = remotes[id]
		list.append({"name": r["name"], "x": snappedf(float(r["tx"]), 0.01), "z": snappedf(float(r["tz"]), 0.01)})
	get_tree().root.set_meta("prosper_net", {
		"uid": uid, "name": my_name, "connected": connected and Realtime.authed, "room": room, "peers": players,
		"local": {"x": snappedf(local_pos.x, 0.01), "z": snappedf(local_pos.z, 0.01)} if has_local else null,
		"remotes": list})
