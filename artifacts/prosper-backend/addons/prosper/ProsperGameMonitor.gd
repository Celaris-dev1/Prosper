# Autoload: ProsperMonitor
# Injected into every Prosper-generated Godot project.
# Catches runtime errors and pushes them to EditorDebuggerPlugin via remote debug.
extends Node

func _ready() -> void:
	if not OS.is_debug_build():
		return
	print("[ProsperMonitor] Runtime error monitor active")

func report_error(message: String, file: String = "", line: int = 0) -> void:
	if not OS.is_debug_build():
		return
	var stack = get_stack()
	var error_data = {
		"message": message,
		"file":    file,
		"line":    line,
		"stack":   stack,
		"time":    Time.get_unix_time_from_system(),
	}
	EngineDebugger.send_message("prosper:runtime_error", [error_data])

func report_warning(message: String) -> void:
	if OS.is_debug_build():
		push_warning("[ProsperMonitor] " + message)
