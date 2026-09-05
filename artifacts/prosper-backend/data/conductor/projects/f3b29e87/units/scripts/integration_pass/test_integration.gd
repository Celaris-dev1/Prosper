extends SceneTree

# Integration test: verifies autoload and main scene wiring.

func _init():
	# Test Global autoload.
	var global_script = load("res://scripts/integration_pass/global.gd")
	assert(global_script != null, "Global autoload script not found")
	var global = global_script.new()
	add_child(global)
	global.score = 10
	assert(global.score == 10, "Global score assignment failed")
	global.add_score(5)
	assert(global.score == 15, "Global add_score failed")
	
	# Test main scene script.
	var main_script = load("res://scripts/integration_pass/main.gd")
	assert(main_script != null, "Main script not found")
	var main = main_script.new()
	add_child(main)
	# The main script should have added children (gameplay, UI, etc.).
	assert(main.get_child_count() > 0, "Main scene did not initialize children")
	
	print("Integration tests passed.")
	quit()