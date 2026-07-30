extends Node

class_name GameManager

var save_manager: SaveManager
var data_manager: DataManager
var combat_manager: CombatManager
var quest_manager: QuestManager
var npc_manager: NPCManager
var inventory_manager: InventoryManager
var party_manager: PartyManager
var trade_manager: TradeManager

func _ready():
	save_manager = SaveManager.new()
	data_manager = DataManager.new()
	combat_manager = CombatManager.new()
	quest_manager = QuestManager.new()
	npc_manager = NPCManager.new()
	inventory_manager = InventoryManager.new()
	party_manager = PartyManager.new()
	trade_manager = TradeManager.new()
	
	_initialize_managers()

func _initialize_managers():
	if save_manager:
		save_manager.initialize()
	if data_manager:
		data_manager.initialize()
	if combat_manager:
		combat_manager.initialize()
	if quest_manager:
		quest_manager.initialize()
	if npc_manager:
		npc_manager.initialize()
	if inventory_manager:
		inventory_manager.initialize()
	if party_manager:
		party_manager.initialize()
	if trade_manager:
		trade_manager.initialize()

func _process(delta):
	_update_game_state(delta)

func _update_game_state(delta):
	if combat_manager:
		combat_manager.update(delta)
	if quest_manager:
		quest_manager.update(delta)
	if npc_manager:
		npc_manager.update(delta)