extends SceneTree

func _init():
	# Test that all dependency scripts can be loaded
	var scripts = [
		"res://core_gameplay/game_manager.gd",
		"res://ui_system/hud.gd",
		"res://asset_manifest/asset_loader.gd",
		"res://design_subagent/level_generator.gd"
	]
	for path in scripts:
		var script = load(path)
		if script == null:
			push_error("Failed to load: " + path)
			quit(1)
	print("All dependencies loaded successfully")
	quit(0)