extends Node

signal trade_initiated(trader: Player, target_id: int)
signal trade_update(trader: Player, items1: Dictionary, items2: Dictionary)
signal trade_closed(trader: Player)

type TradeOffer = {
	player1: Player,
	player2: Player,
	items1: Dictionary,
	items2: Dictionary,
	accepted: bool
}

var active_trades: Dictionary = {}

func initiate_trade(trader: Player, target: Player):
	active_trades[trader.user_id] = {
		player1 = trader,
		player2 = target,
		items1 = {},
		items2 = {},
		accepted = false
	}
	trade_initiated.emit(trader, target.user_id)

func add_trade_item(trader: Player, item_id: String, qty: int):
	var trade = active_trades.get(trader.user_id)
	if trade == null: return
	
	trade.items1[item_id] = trade.items1.get(item_id, 0) + qty
	trade_update.emit(trader, trade.items1, trade.items2)

func finalize_trade(trader: Player):
	var trade = active_trades.get(trader.user_id)
	if trade == null or not trade.accepted: return
	
	active_trades.erase(trader.user_id)
	active_trades.erase(trade.player2.user_id)
	
	trade_closed.emit(trader)
	trade_closed.emit(trade.player2)