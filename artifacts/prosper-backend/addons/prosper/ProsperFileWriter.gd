@tool
extends Node

func write_patch(patch: Dictionary) -> bool:
	var path: String   = patch.get("file", "")
	var content: String = patch.get("content", "")
	if path.is_empty() or content.is_empty():
		push_error("[Prosper] Invalid patch — missing file or content")
		return false

	if path.begins_with("res://"):
		path = ProjectSettings.globalize_path(path)
	elif not path.begins_with("/"):
		path = ProjectSettings.globalize_path("res://" + path)

	if FileAccess.file_exists(path):
		DirAccess.copy_absolute(path, path + ".prosper_backup")

	var f = FileAccess.open(path, FileAccess.WRITE)
	if not f:
		push_error("[Prosper] Cannot write to: " + path)
		return false
	f.store_string(content)
	f.close()
	print("[Prosper] Patched: " + path)
	return true

func restore_backup(file_path: String) -> bool:
	var global_path = ProjectSettings.globalize_path(file_path) \
		if file_path.begins_with("res://") else file_path
	var backup = global_path + ".prosper_backup"
	if FileAccess.file_exists(backup):
		DirAccess.copy_absolute(backup, global_path)
		print("[Prosper] Restored backup: " + global_path)
		return true
	return false
