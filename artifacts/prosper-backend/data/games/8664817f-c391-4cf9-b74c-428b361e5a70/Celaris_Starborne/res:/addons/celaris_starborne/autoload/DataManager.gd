extends Node

const SAVE_FILE_PATH = "user://celaris_save_data.json"

func save_data(player: Player):
	var data = {
		level = 1,
		xp = 0,
		inventory = {},
		quests = []
	}
	
	var file = FileAccess.open(SAVE_FILE_PATH, FileAccess.WRITE)
	if file:
		file.store_string(JSON.stringify(data))
		file.close()
		print("Saved data for %s" % player.name)
	else:
		warn("Save failed")

func load_data(player: Player):
	var file = FileAccess.open(SAVE_FILE_PATH, FileAccess.READ)
	if file:
		var json_str = file.get_as_text()
		file.close()
		
		var parser = JSON.new()
		var err = parser.parse(json_str)
		if err == OK:
			var data = parser.data
			apply_data_to_player(player, data)
			print("Loaded data for %s" % player.name)
		else:
			save_data(player)
	else:
		save_data(player)

func apply_data_to_player(player: Player, data: Dictionary):
	player.set_attribute("Level", data.get("level", 1))
	player.set_attribute("XP", data.get("xp", 0))
	player.set_attribute("Inventory", data.get("inventory", {}))