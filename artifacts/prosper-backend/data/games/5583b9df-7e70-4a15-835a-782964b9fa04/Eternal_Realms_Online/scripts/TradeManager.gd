extends Node

class_name TradeManager

signal on_start_trade(player1: Player, player2: Player)
signal on_offer_item(trade_id: String, item_id: String)
signal on_accept_trade(trade_id: String)

func initialize():
	print("TradeManager initialized")

func update(delta):
	pass

func handle_start_trade(player1: Player, player2: Player):
	if player1 == null or player2 == null:
		return
	
	var trade_id = str(player1.get_instance_id()) + "_" + str(player2.get_instance_id())
	var trade_data = {
		"Player1": player1.get_instance_id(),
		"Player2": player2.get_instance_id(),
		"Items": {}
	}
	DataManager.set_trade_data(trade_id, trade_data)
	
	on_start_trade.emit(player1, player2)

func handle_offer_item(trade_id: String, item_id: String):
	if trade_id.is_empty() or item_id.is_empty():
		return
	
	var trade_data = DataManager.get_trade_data(trade_id)
	if trade_data:
		trade_data.Items[item_id] = true
		DataManager.set_trade_data(trade_id, trade_data)
	
	on_offer_item.emit(trade_id, item_id)

func handle_accept_trade(trade_id: String):
	if trade_id.is_empty():
		return
	
	var trade_data = DataManager.get_trade_data(trade_id)
	if trade_data:
		DataManager.set_trade_data(trade_id, null)
	
	on_accept_trade.emit(trade_id)