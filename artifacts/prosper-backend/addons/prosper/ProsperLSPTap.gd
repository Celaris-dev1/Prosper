@tool
extends Node

signal diagnostic_received(diag: Dictionary)

const LSP_HOST = "127.0.0.1"
const LSP_PORT = 6005

var _tcp: StreamPeerTCP
var _buf: PackedByteArray = PackedByteArray()
var _connected: bool = false
var _initialized: bool = false
var _request_id: int = 1
var _retry_timer: float = 0.0

func _ready() -> void:
	_connect_lsp()

func _process(delta: float) -> void:
	if not _connected:
		_retry_timer += delta
		if _retry_timer >= 4.0:
			_retry_timer = 0.0
			_connect_lsp()
		return

	_tcp.poll()
	if _tcp.get_status() != StreamPeerTCP.STATUS_CONNECTED:
		_connected = false
		_initialized = false
		return

	if not _initialized:
		_send_initialize()
		_initialized = true

	var available = _tcp.get_available_bytes()
	if available > 0:
		var chunk = _tcp.get_data(available)
		if chunk[0] == OK:
			_buf.append_array(chunk[1])
			_process_buffer()

func _connect_lsp() -> void:
	_tcp = StreamPeerTCP.new()
	var err = _tcp.connect_to_host(LSP_HOST, LSP_PORT)
	if err == OK:
		_connected = true
		_initialized = false

func _send_initialize() -> void:
	var root = ProjectSettings.globalize_path("res://")
	_send_lsp({
		"jsonrpc": "2.0", "id": _request_id, "method": "initialize",
		"params": {
			"processId": OS.get_process_id(),
			"rootUri": "file://" + root,
			"capabilities": {"textDocument": {"publishDiagnostics": {"relatedInformation": true}}},
		}
	})
	_request_id += 1

func _send_lsp(msg: Dictionary) -> void:
	var body = JSON.stringify(msg)
	var header = "Content-Length: %d\r\n\r\n" % body.length()
	_tcp.put_data((header + body).to_utf8_buffer())

func _process_buffer() -> void:
	var buf_str = _buf.get_string_from_utf8()
	while "\r\n\r\n" in buf_str:
		var parts = buf_str.split("\r\n\r\n", false, 1)
		if parts.size() < 2:
			break
		var length = 0
		for line in parts[0].split("\r\n"):
			if line.begins_with("Content-Length:"):
				length = int(line.split(":")[1].strip_edges())
		if length == 0 or parts[1].length() < length:
			break
		_parse_lsp_message(parts[1].substr(0, length))
		buf_str = parts[1].substr(length)
	_buf = buf_str.to_utf8_buffer()

func _parse_lsp_message(json_str: String) -> void:
	var msg = JSON.parse_string(json_str)
	if not msg is Dictionary:
		return
	if msg.get("method") == "textDocument/publishDiagnostics":
		var params = msg.get("params", {})
		var file_uri: String = params.get("uri", "")
		var file_path = file_uri.replace("file://", "")
		for diag in params.get("diagnostics", []):
			var sev: int = diag.get("severity", 3)
			if sev <= 2:
				var rng = diag.get("range", {})
				var start = rng.get("start", {})
				diagnostic_received.emit({
					"file":     file_path,
					"line":     start.get("line", 0) + 1,
					"col":      start.get("character", 0),
					"message":  diag.get("message", ""),
					"severity": sev,
					"source":   diag.get("source", "gdscript"),
					"code":     diag.get("code", ""),
				})
