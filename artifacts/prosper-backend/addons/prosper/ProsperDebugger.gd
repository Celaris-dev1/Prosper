@tool
extends EditorDebuggerPlugin

signal error_captured(error: Dictionary)

func _setup_session(session: EditorDebuggerSession) -> void:
	if not session.started.is_connected(_on_started.bind(session)):
		session.started.connect(_on_started.bind(session))
	if not session.stopped.is_connected(_on_stopped):
		session.stopped.connect(_on_stopped)
	if not session.breaked.is_connected(_on_breaked.bind(session)):
		session.breaked.connect(_on_breaked.bind(session))

func _has_capture(prefix: String) -> bool:
	return prefix == "prosper"

func _capture(message: String, data: Array, session_id: int) -> bool:
	if message == "prosper:runtime_error":
		var err_data: Dictionary = data[0] if data.size() > 0 else {}
		error_captured.emit({
			"type":        "runtime",
			"message":     err_data.get("message", ""),
			"file":        err_data.get("file", ""),
			"line":        err_data.get("line", 0),
			"stack_trace": err_data.get("stack", []),
			"source":      "game_autoload",
		})
		return true
	return false

func _on_started(session: EditorDebuggerSession) -> void:
	print("[Prosper] Debug session started")

func _on_stopped() -> void:
	print("[Prosper] Debug session stopped")

func _on_breaked(can_debug: bool, session: EditorDebuggerSession) -> void:
	if not can_debug:
		return
	var stack = session.get_stack_dump()
	if stack.is_empty():
		return
	var top = stack[0]
	error_captured.emit({
		"type":        "runtime_break",
		"message":     "Execution paused at %s:%d" % [top.get("file", "?"), top.get("line", 0)],
		"file":        top.get("file", ""),
		"line":        top.get("line", 0),
		"stack_trace": stack,
		"source":      "debugger_break",
	})
