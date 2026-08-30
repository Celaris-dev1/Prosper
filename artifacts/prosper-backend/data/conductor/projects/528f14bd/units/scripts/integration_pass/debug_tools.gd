extends Node

## DebugTools - Centralized debugging utilities for integration testing

signal debug_command(command: String, params: Array)
signal debug_message(message: String)
signal debug_error(message: String)

@onready var log_file: FileAccess = null
var _log_to_file: bool = false
var _log_path: String = "user://debug_log.txt"

func _ready() -> void:
	_open_log_file()

func _open_log_file() -> void:
	if _log_to_file:
		log_file = FileAccess.open(_log_path, FileAccess.WRITE)
		if log_file == null:
			printerr("Failed to open debug log file at %s" % _log_path)
			_log_to_file = false

func _exit_tree() -> void:
	if log_file:
		log_file.close()

func log_message(message: String) -> void:
	var timestamp: String = Time.get_ticks_msec().to_string()
	var formatted: String = "[%s] INFO: %s" % [timestamp, message]
	print(formatted)
	debug_message.emit(formatted)
	if log_file:
		log_file.store_line(formatted)

func log_error(message: String) -> void:
	var timestamp: String = Time.get_ticks_msec().to_string()
	var formatted: String = "[%s] ERROR: %s" % [timestamp, message]
	printerr(formatted)
	debug_error.emit(formatted)
	if log_file:
		log_file.store_line(formatted)

func log_warning(message: String) -> void:
	var timestamp: String = Time.get_ticks_msec().to_string()
	var formatted: String = "[%s] WARN: %s" % [timestamp, message]
	print(formatted)
	if log_file:
		log_file.store_line(formatted)

func set_log_to_file(enable: bool, path: String = "user://debug_log.txt") -> void:
	_log_to_file = enable
	_log_path = path
	if enable and not log_file:
		_open_log_file()

func execute_command(command: String, params: Array = []) -> void:
	debug_command.emit(command, params)

func capture_screenshot(name: String = "debug_screenshot") -> void:
	var screenshot: Image = get_viewport().get_texture().get_image()
	var path: String = "user://screenshots/%s_%s.png" % [name, Time.get_ticks_msec()]
	screenshot.save_png(path)
	log_message("Screenshot saved to %s" % path)

func dump_node_tree(root: Node = null) -> String:
	var node: Node = root if root else get_tree().root
	var result: String = ""
	_dump_node_recursive(node, "", result)
	return result

func _dump_node_recursive(node: Node, indent: String, result: String) -> void:
	var in_result: String = result
	in_result += "%s%s (%s)\n" % [indent, node.name, node.get_class()]
	for child in node.get_children():
		_dump_node_recursive(child, indent + "  ", in_result)
	result = in_result