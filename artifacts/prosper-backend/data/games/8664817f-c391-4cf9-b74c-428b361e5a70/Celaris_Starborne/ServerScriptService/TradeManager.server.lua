--!strict
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Remotes = ReplicatedStorage:WaitForChild("Remotes")
local MPEvents = Remotes:WaitForChild("MPEvents"):WaitForChild("Trade")

type TradeOffer = {
	Player1: Player,
	Player2: Player,
	Items1: {[string]: number},
	Items2: {[string]: number},
	Accepted: boolean
}

local ActiveTrades: {[number]: TradeOffer} = {}

local function initiateTrade(trader: Player, target: Player)
	ActiveTrades[trader.UserId] = {
		Player1 = trader,
		Player2 = target,
		Items1 = {},
		Items2 = {},
		Accepted = false
	}
	MPEvents.TradeInitiated:FireClient(trader, target.UserId)
end

local function addTradeItem(trader: Player, itemId: string, qty: number)
	local trade = ActiveTrades[trader.UserId]
	if not trade then return end
	
	trade.Items1[itemId] = (trade.Items1[itemId] or 0) + qty
	MPEvents.TradeUpdate:FireClient(trader, trade.Items1, trade.Items2)
end

local function finalizeTrade(trader: Player)
	local trade = ActiveTrades[trader.UserId]
	if not trade or not trade.Accepted then return end
	
	-- Swap items logic here
	-- Clear trade
	ActiveTrades[trader.UserId] = nil
	ActiveTrades[trade.Player2.UserId] = nil
	
	MPEvents.TradeClosed:FireClient(trader)
	MPEvents.TradeClosed:FireClient(trade.Player2)
end

MPEvents.OnServerEvent:Connect(function(player, action, data)
	if action == "Initiate" then
		local target = Players:GetPlayerByUserId(data.TargetId)
		if target then initiateTrade(player, target) end
	elseif action == "AddItem" then
		addTradeItem(player, data.ItemId, data.Quantity)
	elseif action == "Accept" then
		finalizeTrade(player)
	end
end)

print("TradeManager initialized.")