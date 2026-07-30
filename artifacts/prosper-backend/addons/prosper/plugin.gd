@tool
extends EditorPlugin

const DOCK_SCENE  = preload("res://addons/prosper/ui/ProsperDock.tscn")
const DEBUGGER_SRC = preload("res://addons/prosper/ProsperDebugger.gd")
const LSP_TAP_SRC  = preload("res://addons/prosper/ProsperLSPTap.gd")
const WRITER_SRC   = preload("res://addons/prosper/ProsperFileWriter.gd")

var dock: Control
var debugger_plugin: EditorDebuggerPlugin
var lsp_tap: Node
var file_writer: Node

var _ws: WebSocketPeer
var _session_id: String = ""
var _auto_fix: bool = true
var _iteration: int = 0
var _max_iterations: int = 10
var _connected: bool = false
var _reconnect_timer: float = 0.0


func _enter_tree() -> void:
	if not ProjectSettings.has_setting("prosper/api_url"):
		ProjectSettings.set_setting("prosper/api_url", "http://localhost:8000")
		ProjectSettings.set_initial_value("prosper/api_url", "http://localhost:8000")
	if not ProjectSettings.has_setting("prosper/auto_fix"):
		ProjectSettings.set_setting("prosper/auto_fix", true)
	if not ProjectSettings.has_setting("prosper/max_iterations"):
		ProjectSettings.set_setting("prosper/max_iterations", 10)
	if not ProjectSettings.has_setting("prosper/secret"):
		ProjectSettings.set_setting("prosper/secret", "")

	_auto_fix      = ProjectSettings.get_setting("prosper/auto_fix", true)
	_max_iterations = ProjectSettings.get_setting("prosper/max_iterations", 10)

	dock = DOCK_SCENE.instantiate()
	dock.plugin_ref = self
	add_control_to_dock(DOCK_SLOT_RIGHT_BL, dock)

	debugger_plugin = DEBUGGER_SRC.new()
	debugger_plugin.error_captured.connect(_on_runtime_error)
	add_debugger_plugin(debugger_plugin)

	lsp_tap = LSP_TAP_SRC.new()
	lsp_tap.diagnostic_received.connect(_on_lsp_diagnostic)
	add_child(lsp_tap)

	file_writer = WRITER_SRC.new()
	add_child(file_writer)

	_session_id = "%s_%d" % [
		ProjectSettings.get_setting("application/config/name", "unknown"),
		Time.get_unix_time_from_system()
	]
	_connect_ws()
	print("[Prosper] Plugin loaded — session: ", _session_id)


func _exit_tree() -> void:
	remove_control_from_docks(dock)
	dock.free()
	remove_debugger_plugin(debugger_plugin)
	if is_instance_valid(lsp_tap):
		lsp_tap.queue_free()
	if is_instance_valid(file_writer):
		file_writer.queue_free()
	if _ws:
		_ws.close()


func _process(delta: float) -> void:
	if not _ws:
		return

	if not _connected:
		_reconnect_timer += delta
		if _reconnect_timer >= 5.0:
			_reconnect_timer = 0.0
			_connect_ws()
		return

	_ws.poll()
	var state = _ws.get_ready_state()
	if state == WebSocketPeer.STATE_CLOSED:
		_connected = false
		dock.set_status("disconnected — retrying…")
		return

	while _ws.get_available_packet_count() > 0:
		var pkt = _ws.get_packet()
		var msg = JSON.parse_string(pkt.get_string_from_utf8())
		if msg is Dictionary:
			_handle_prosper_message(msg)


func _connect_ws() -> void:
	var api_url: String = ProjectSettings.get_setting("prosper/api_url", "http://localhost:8000")
	var ws_url = api_url.replace("http://", "ws://").replace("https://", "wss://")
	ws_url += "/godot/live"

	_ws = WebSocketPeer.new()
	var secret: String = ProjectSettings.get_setting("prosper/secret", "")
	var headers: PackedStringArray = []
	if not secret.is_empty():
		headers.append("X-Prosper-Secret: " + secret)

	var err = _ws.connect_to_url(ws_url, TLSOptions.client_unsafe(), headers)
	if err == OK:
		_connected = true
		dock.set_status("connected ✅")
		_send({"type": "ping"})
	else:
		_connected = false
		dock.set_status("connection failed — check API URL in Project Settings")


func _send(payload: Dictionary) -> void:
	if not _ws or _ws.get_ready_state() != WebSocketPeer.STATE_OPEN:
		return
	payload["session_id"] = _session_id
	payload["project"]    = ProjectSettings.get_setting("application/config/name", "unknown")
	_ws.send_text(JSON.stringify(payload))


# ── Error ingestion ──────────────────────────────────────────────────────────

func _on_lsp_diagnostic(diag: Dictionary) -> void:
	if diag.get("severity", 3) > 1:
		return
	dock.add_error_entry(diag)
	_send({
		"type":         "lsp_error",
		"file":         diag.get("file", ""),
		"line":         diag.get("line", 0),
		"col":          diag.get("col", 0),
		"message":      diag.get("message", ""),
		"file_content": _read_file(diag.get("file", "")),
		"game_spec":    _load_game_spec(),
	})
	if _auto_fix and _iteration < _max_iterations:
		_iteration += 1
		dock.set_status("🔧 fixing (iteration %d/%d)…" % [_iteration, _max_iterations])


func _on_runtime_error(error: Dictionary) -> void:
	dock.add_error_entry(error)
	_send({
		"type":         "runtime_error",
		"message":      error.get("message", ""),
		"file":         error.get("file", ""),
		"line":         error.get("line", 0),
		"stack_trace":  error.get("stack_trace", []),
		"file_content": _read_file(error.get("file", "")),
		"game_spec":    _load_game_spec(),
	})


func _handle_prosper_message(msg: Dictionary) -> void:
	match msg.get("type", ""):
		"fix_proposal":
			var patches: Array = msg.get("patches", [])
			if _auto_fix:
				_apply_patches(patches)
				dock.show_applied_patches(patches, msg.get("explanation", ""))
			else:
				dock.show_patch_proposal(patches, msg.get("explanation", ""))
		"fix_applied":
			_iteration = 0
			dock.set_status("clean ✅ — fixed in %d iteration(s)" % msg.get("iterations", 0))
		"loop_exhausted":
			_iteration = 0
			dock.set_status("⚠️ max iterations — manual fix needed")
			dock.show_exhaustion_report(msg.get("remaining_errors", []))
		"pong":
			dock.set_status("connected ✅")
		"error":
			dock.add_log("Prosper error: " + msg.get("message", ""))


func _apply_patches(patches: Array) -> void:
	for patch in patches:
		file_writer.write_patch(patch)
	EditorInterface.get_resource_filesystem().scan()


# ── Public API for dock ───────────────────────────────────────────────────────

func request_feature(instruction: String) -> void:
	_send({
		"type":        "feature_request",
		"instruction": instruction,
		"open_files":  _get_open_file_contexts(),
		"game_spec":   _load_game_spec(),
	})

func toggle_auto_fix() -> void:
	_auto_fix = not _auto_fix
	ProjectSettings.set_setting("prosper/auto_fix", _auto_fix)

func get_auto_fix() -> bool:
	return _auto_fix

func reset_iteration_counter() -> void:
	_iteration = 0


# ── Helpers ──────────────────────────────────────────────────────────────────

func _load_game_spec() -> Dictionary:
	var path = "res://prosper_game_spec.json"
	if not FileAccess.file_exists(path):
		return {}
	var f = FileAccess.open(path, FileAccess.READ)
	if not f:
		return {}
	var parsed = JSON.parse_string(f.get_as_text())
	return parsed if parsed is Dictionary else {}

func _read_file(path: String) -> String:
	if path.is_empty() or not FileAccess.file_exists(path):
		return ""
	var f = FileAccess.open(path, FileAccess.READ)
	if not f:
		return ""
	return f.get_as_text()

func _get_open_file_contexts() -> Array:
	var result := []
	var se = EditorInterface.get_script_editor()
	for script in se.get_open_scripts():
		result.append({
			"path":    script.resource_path,
			"content": script.source_code,
		})
	return result
