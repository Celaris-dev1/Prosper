@tool
extends EditorPlugin
## ProsperLinter — GDScript linter integration for the Godot editor
## On save or on-demand, sends the active script to /inspect/lint
## and annotates the script editor with inline warnings/errors.

const PROSPER_URL := "http://localhost:8000"
var _http: HTTPRequest
var _pending_file: String = ""

func _enter_tree() -> void:
	_http = HTTPRequest.new()
	_http.request_completed.connect(_on_lint_response)
	add_child(_http)
	# Hook into resource saves
	ResourceSaver.singleton.connect("resource_saved", _on_resource_saved)

func _exit_tree() -> void:
	if _http: _http.queue_free()

func _on_resource_saved(resource: Resource) -> void:
	if not resource is GDScript: return
	var path: String = resource.resource_path
	if not path.ends_with(".gd"): return
	_lint_file(path, resource.source_code)

func lint_current_script() -> void:
	var editor := EditorInterface.get_script_editor()
	if not editor: return
	var script := editor.get_current_script()
	if not script: return
	_lint_file(script.resource_path, script.source_code)

func _lint_file(path: String, content: String) -> void:
	_pending_file = path
	var payload := JSON.stringify({
		"files": { path: content }
	})
	var headers := ["Content-Type: application/json"]
	_http.request(PROSPER_URL + "/inspect/lint", headers,
		HTTPClient.METHOD_POST, payload)

func _on_lint_response(_result: int, code: int, _headers: PackedStringArray,
                        body: PackedByteArray) -> void:
	if code != 200: return
	var text := body.get_string_from_utf8()
	var data: Variant = JSON.parse_string(text)
	if not data is Dictionary: return

	var files: Array = data.get("files", [])
	for file_result in files:
		if file_result.get("file","") != _pending_file: continue
		for issue in file_result.get("issues", []):
			var sev: String = issue.get("severity","info")
			var msg: String = "[PROSPER %s] %s (line %d) — %s" % [
				sev.to_upper(), issue.get("rule","?"),
				issue.get("line",0), issue.get("message","")]
			if sev == "error":   push_error(msg)
			elif sev == "warning": push_warning(msg)
			else: print(msg)
