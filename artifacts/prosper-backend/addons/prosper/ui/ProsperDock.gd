@tool
extends Control

var plugin_ref  # EditorPlugin reference

@onready var status_label: Label       = $VBox/StatusBar/StatusLabel
@onready var auto_fix_btn: Button      = $VBox/StatusBar/AutoFixBtn
@onready var error_list: ItemList      = $VBox/ErrorList
@onready var diff_panel: VBoxContainer = $VBox/DiffPanel
@onready var diff_text: RichTextLabel  = $VBox/DiffPanel/DiffText
@onready var accept_btn: Button        = $VBox/DiffPanel/Buttons/AcceptBtn
@onready var reject_btn: Button        = $VBox/DiffPanel/Buttons/RejectBtn
@onready var feature_input: LineEdit   = $VBox/FeatureRow/FeatureInput
@onready var send_btn: Button          = $VBox/FeatureRow/SendBtn
@onready var log_panel: RichTextLabel  = $VBox/LogPanel

var _pending_patches: Array = []

func _ready() -> void:
	diff_panel.hide()
	if auto_fix_btn:
		auto_fix_btn.toggled.connect(_on_auto_fix_toggled)
	if accept_btn:
		accept_btn.pressed.connect(_on_accept)
	if reject_btn:
		reject_btn.pressed.connect(_on_reject)
	if send_btn:
		send_btn.pressed.connect(_on_send_feature)
	if feature_input:
		feature_input.text_submitted.connect(func(_t): _on_send_feature())

func set_status(text: String) -> void:
	if status_label:
		status_label.text = text

func add_error_entry(error: Dictionary) -> void:
	if not error_list:
		return
	var sev  = "❌" if error.get("severity", 1) == 1 else "⚠️"
	var file = error.get("file", "").get_file()
	var line = error.get("line", 0)
	var msg  = error.get("message", "")
	error_list.add_item("%s %s:%d — %s" % [sev, file, line, msg])

func show_patch_proposal(patches: Array, explanation: String) -> void:
	_pending_patches = patches
	if diff_text:
		var text = "[b]Prosper Proposal:[/b] %s\n\n" % explanation
		for p in patches:
			text += "[color=cyan]📄 %s[/color]\n%s\n\n" % [p.get("file","?"), p.get("content","")[:600]]
		diff_text.text = text
	diff_panel.show()

func show_applied_patches(patches: Array, explanation: String) -> void:
	add_log("✅ Auto-fixed: %s (%d file(s))" % [explanation[:80], patches.size()])

func show_exhaustion_report(remaining: Array) -> void:
	add_log("⚠️ Auto-fix exhausted. Remaining:\n" + "\n".join(remaining[:5]))

func add_log(text: String) -> void:
	if log_panel:
		log_panel.text += text + "\n"

func add_suggestion(text: String, file: String) -> void:
	add_log("💡 Suggestion for %s: %s" % [file.get_file(), text[:120]])

func show_balance_report(report: Dictionary) -> void:
	var flags = report.get("flags", [])
	add_log("⚖️ Balance: %s" % (", ".join(flags) if flags else "No issues found"))

func _on_auto_fix_toggled(on: bool) -> void:
	if plugin_ref:
		plugin_ref.toggle_auto_fix()
	auto_fix_btn.text = "Auto-Fix: ON" if on else "Auto-Fix: OFF"

func _on_accept() -> void:
	if plugin_ref and _pending_patches.size() > 0:
		plugin_ref._apply_patches(_pending_patches)
		add_log("✅ Patch accepted and applied")
	_pending_patches = []
	diff_panel.hide()

func _on_reject() -> void:
	add_log("❌ Patch rejected")
	_pending_patches = []
	diff_panel.hide()
	if plugin_ref:
		plugin_ref.reset_iteration_counter()

func _on_send_feature() -> void:
	if not feature_input or feature_input.text.strip_edges().is_empty():
		return
	if plugin_ref:
		plugin_ref.request_feature(feature_input.text.strip_edges())
	add_log("📤 Sent: " + feature_input.text)
	feature_input.text = ""


# ═══════════════════════════════════════════════════════════════════════════════
# Prosper v5.4 — Bidirectional Command Dispatch Layer
# ═══════════════════════════════════════════════════════════════════════════════
# The backend sends {"type": "command", "command": "...", "params": {...}, "cmd_id": "..."}
# over the WebSocket. This layer dispatches to 12 editor commands and replies
# with {"type": "command_result", "cmd_id": "...", "success": bool, "response": {...}}.
# ───────────────────────────────────────────────────────────────────────────────

func _handle_backend_command(msg: Dictionary) -> void:
	var cmd_id: String  = msg.get("cmd_id", "")
	var command: String = msg.get("command", "")
	var params: Dictionary = msg.get("params", {})

	var success := false
	var response: Dictionary = {}

	match command:
		"open_scene":
			success = _cmd_open_scene(params, response)
		"select_node":
			success = _cmd_select_node(params, response)
		"set_property":
			success = _cmd_set_property(params, response)
		"play":
			success = _cmd_play(params, response)
		"stop":
			success = _cmd_stop(params, response)
		"focus_node":
			success = _cmd_focus_node(params, response)
		"reload_scene":
			success = _cmd_reload_scene(params, response)
		"run_script":
			success = _cmd_run_script(params, response)
		"screenshot":
			success = await _cmd_screenshot(params, response)
		"press_action":
			success = _cmd_press_action(params, response)
		"release_action":
			success = _cmd_release_action(params, response)
		"wait_frames":
			success = await _cmd_wait_frames(params, response)
		"assert_node_property":
			success = _cmd_assert_node_property(params, response)
		_:
			response["error"] = "Unknown command: " + command

	_send_command_result(cmd_id, command, success, response)


func _send_command_result(cmd_id: String, command: String, success: bool, response: Dictionary) -> void:
	if plugin_ref and plugin_ref.has_method("_ws_send"):
		plugin_ref._ws_send({
			"type":     "command_result",
			"cmd_id":   cmd_id,
			"command":  command,
			"success":  success,
			"response": response,
		})
	else:
		push_warning("[ProsperDock] Cannot send command result — plugin_ref missing _ws_send")


# ── 12 Command Implementations ────────────────────────────────────────────────

func _cmd_open_scene(params: Dictionary, response: Dictionary) -> bool:
	var path: String = params.get("path", "")
	if path.is_empty():
		response["error"] = "Missing 'path' param"
		return false
	var editor := EditorInterface.get_singleton()
	if not editor:
		response["error"] = "EditorInterface not available"
		return false
	editor.open_scene_from_path(path)
	response["opened"] = path
	add_log("📂 Opened scene: " + path.get_file())
	return true


func _cmd_select_node(params: Dictionary, response: Dictionary) -> bool:
	var node_path: String = params.get("path", "")
	var editor := EditorInterface.get_singleton()
	if not editor:
		response["error"] = "EditorInterface not available"
		return false
	var scene_root := editor.get_edited_scene_root()
	if not scene_root:
		response["error"] = "No scene open"
		return false
	var node := scene_root.get_node_or_null(node_path)
	if not node:
		response["error"] = "Node not found: " + node_path
		return false
	editor.get_selection().clear()
	editor.get_selection().add_node(node)
	response["selected"] = node_path
	response["type"]     = node.get_class()
	return true


func _cmd_set_property(params: Dictionary, response: Dictionary) -> bool:
	var node_path: String     = params.get("path", "")
	var property: String      = params.get("property", "")
	var value                 = params.get("value")
	var editor := EditorInterface.get_singleton()
	if not editor:
		response["error"] = "EditorInterface not available"
		return false
	var scene_root := editor.get_edited_scene_root()
	if not scene_root:
		response["error"] = "No scene open"
		return false
	var node := scene_root.get_node_or_null(node_path)
	if not node:
		response["error"] = "Node not found: " + node_path
		return false
	if not (property in node):
		response["error"] = "Property not found: " + property
		return false
	node.set(property, value)
	response["set"]   = property
	response["value"] = str(value)
	return true


func _cmd_play(params: Dictionary, response: Dictionary) -> bool:
	EditorInterface.get_singleton().play_main_scene()
	response["playing"] = true
	add_log("▶️  Scene started")
	return true


func _cmd_stop(params: Dictionary, response: Dictionary) -> bool:
	EditorInterface.get_singleton().stop_playing_scene()
	response["stopped"] = true
	add_log("⏹️  Scene stopped")
	return true


func _cmd_focus_node(params: Dictionary, response: Dictionary) -> bool:
	var node_path: String = params.get("path", "")
	var ok := _cmd_select_node(params, response)
	if ok:
		# Trigger Inspector focus by scrolling to node in Scene dock
		var editor := EditorInterface.get_singleton()
		if editor:
			editor.get_inspector().refresh()
	return ok


func _cmd_reload_scene(params: Dictionary, response: Dictionary) -> bool:
	var editor := EditorInterface.get_singleton()
	if not editor:
		response["error"] = "EditorInterface not available"
		return false
	var path := editor.get_edited_scene_root().scene_file_path if editor.get_edited_scene_root() else ""
	if path.is_empty():
		response["error"] = "No scene file path (unsaved scene)"
		return false
	editor.reload_scene_from_path(path)
	response["reloaded"] = path
	return true


func _cmd_run_script(params: Dictionary, response: Dictionary) -> bool:
	var script_src: String = params.get("script", "")
	if script_src.is_empty():
		response["error"] = "Missing 'script' param"
		return false
	var scr := GDScript.new()
	scr.source_code = script_src
	var err := scr.reload()
	if err != OK:
		response["error"] = "Script compile error: " + str(err)
		return false
	var obj := RefCounted.new()
	obj.set_script(scr)
	if obj.has_method("run"):
		obj.run()
	response["executed"] = true
	return true


func _cmd_screenshot(params: Dictionary, response: Dictionary) -> bool:
	# Capture the editor viewport as PNG, return base64
	var editor := EditorInterface.get_singleton()
	if not editor:
		response["error"] = "EditorInterface not available"
		return false
	var vp := editor.get_editor_viewport_3d(0)
	if not vp:
		vp = editor.get_editor_main_screen()
	if not vp:
		response["error"] = "No viewport available"
		return false
	await RenderingServer.frame_post_draw
	var img := vp.get_texture().get_image()
	if not img:
		response["error"] = "Could not capture viewport"
		return false
	var png_bytes := img.save_png_to_buffer()
	response["image_base64"] = Marshalls.raw_to_base64(png_bytes)
	response["width"]        = img.get_width()
	response["height"]       = img.get_height()
	return true


func _cmd_press_action(params: Dictionary, response: Dictionary) -> bool:
	var action: String = params.get("action", "")
	if action.is_empty():
		response["error"] = "Missing 'action' param"
		return false
	var ev := InputEventAction.new()
	ev.action   = action
	ev.pressed  = true
	ev.strength = 1.0
	Input.parse_input_event(ev)
	response["pressed"] = action
	return true


func _cmd_release_action(params: Dictionary, response: Dictionary) -> bool:
	var action: String = params.get("action", "")
	var ev := InputEventAction.new()
	ev.action  = action
	ev.pressed = false
	Input.parse_input_event(ev)
	response["released"] = action
	return true


func _cmd_wait_frames(params: Dictionary, response: Dictionary) -> bool:
	var frames: int = params.get("frames", 10)
	for _i in range(frames):
		await Engine.get_main_loop().process_frame
	response["waited_frames"] = frames
	return true


func _cmd_assert_node_property(params: Dictionary, response: Dictionary) -> bool:
	var node_path: String = params.get("path", "")
	var property: String  = params.get("property", "")
	var expected          = params.get("expected")
	var editor := EditorInterface.get_singleton()
	if not editor:
		response["error"] = "EditorInterface not available"
		return false
	var scene_root := editor.get_edited_scene_root()
	if not scene_root:
		response["error"] = "No scene open"
		return false
	var node := scene_root.get_node_or_null(node_path)
	if not node:
		response["error"] = "Node not found: " + node_path
		return false
	var actual = node.get(property)
	response["actual"]   = str(actual)
	response["expected"] = str(expected)
	var ok: bool = str(actual) == str(expected)
	if not ok:
		response["error"] = "Assert failed: %s.%s = %s, expected %s" % [node_path, property, actual, expected]
	return ok
