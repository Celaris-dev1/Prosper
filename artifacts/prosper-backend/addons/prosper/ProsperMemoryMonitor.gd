@tool
extends EditorPlugin
## ProsperMemoryMonitor — in-editor memory inspector
## Polls OS.get_static_memory_usage() every 2s and sends to Prosper backend.
## Displayed in the Prosper dock alongside error feed.

const PROSPER_URL := "http://localhost:8000"
var _timer: Timer
var _http: HTTPRequest
var _last_static: int = 0

func _enter_tree() -> void:
	_timer = Timer.new()
	_timer.wait_time = 2.0
	_timer.autostart = true
	_timer.timeout.connect(_poll)
	add_child(_timer)
	_http = HTTPRequest.new()
	add_child(_http)

func _exit_tree() -> void:
	if _timer: _timer.queue_free()
	if _http:  _http.queue_free()

func _poll() -> void:
	var static_mem: int = OS.get_static_memory_usage()
	var peak_mem:   int = OS.get_static_memory_peak_usage()

	# Only send if memory changed by more than 512 KB
	if abs(static_mem - _last_static) < 524288:
		return
	_last_static = static_mem

	var payload := JSON.stringify({
		"event":      "memory_sample",
		"static_mb":  snappedf(static_mem  / 1_048_576.0, 0.01),
		"peak_mb":    snappedf(peak_mem    / 1_048_576.0, 0.01),
		"timestamp":  Time.get_unix_time_from_system(),
		"scene":      _current_scene_name(),
	})

	var headers := ["Content-Type: application/json"]
	_http.request(PROSPER_URL + "/godot/memory", headers,
		HTTPClient.METHOD_POST, payload)

func _current_scene_name() -> String:
	var edited := EditorInterface.get_edited_scene_root()
	if edited: return edited.scene_file_path
	return ""
