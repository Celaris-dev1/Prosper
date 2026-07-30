@tool
extends EditorPlugin
## ProsperProfiler — in-editor CPU frame-time profiler
## Hooks into EditorDebugger to capture per-frame script time and
## sends aggregate samples to /perf/godot endpoint every 5 seconds.

const PROSPER_URL := "http://localhost:8000"
var _http: HTTPRequest
var _timer: Timer
var _samples: Array[float] = []
var _frame_count: int = 0

func _enter_tree() -> void:
	_http = HTTPRequest.new(); add_child(_http)
	_timer = Timer.new()
	_timer.wait_time = 5.0
	_timer.autostart = true
	_timer.timeout.connect(_flush)
	add_child(_timer)

func _exit_tree() -> void:
	if _http:  _http.queue_free()
	if _timer: _timer.queue_free()

func _process(delta: float) -> void:
	# Collect frame-time samples while editor is playing
	if not EditorInterface.is_playing_scene(): return
	_samples.append(delta * 1000.0)   # ms
	_frame_count += 1

func _flush() -> void:
	if _samples.is_empty(): return
	var avg_ms: float = _samples.reduce(func(a,b): return a+b, 0.0) / _samples.size()
	var min_ms: float = _samples.min()
	var max_ms: float = _samples.max()
	var avg_fps: float = 1000.0 / max(avg_ms, 0.001)

	var payload := JSON.stringify({
		"event":     "profiler_sample",
		"avg_fps":   snappedf(avg_fps, 0.1),
		"avg_ms":    snappedf(avg_ms,  0.01),
		"min_ms":    snappedf(min_ms,  0.01),
		"max_ms":    snappedf(max_ms,  0.01),
		"frames":    _frame_count,
		"timestamp": Time.get_unix_time_from_system(),
	})

	_samples.clear(); _frame_count = 0
	var headers := ["Content-Type: application/json"]
	_http.request(PROSPER_URL + "/perf/sample", headers,
		HTTPClient.METHOD_POST, payload)
