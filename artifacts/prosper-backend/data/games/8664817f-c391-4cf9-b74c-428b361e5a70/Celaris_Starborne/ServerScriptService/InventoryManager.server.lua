--!strict
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Remotes = ReplicatedStorage:WaitForChild("Remotes")
local InvEvents = Remotes:WaitForChild("RPGEvents"):WaitForChild("Inventory")
local ItemCatalog = require(ReplicatedStorage:WaitForChild("Modules"):WaitForChild("ItemCatalog"))

local MAX_INVENTORY_SIZE = 20

local function addItem(player: Player, itemId: string, quantity: number)
	local inventory = player:GetAttribute("Inventory") or {}
	
	if #inventory + quantity > MAX_INVENTORY_SIZE then
		InvEvents.Error:FireClient(player, "Inventory Full")
		return false
	end
	
	inventory[itemId] = (inventory[itemId] or 0) + quantity
	player:SetAttribute("Inventory", inventory)
	
	InvEvents.ItemAdded:FireClient(player, itemId, quantity)
	return true
end

local function removeItem(player: Player, itemId: string, quantity: number)
	local inventory = player:GetAttribute("Inventory") or {}
	
	if not inventory[itemId] or inventory[itemId] < quantity then
		InvEvents.Error:FireClient(player, "Insufficient Items")
		return false
	end
	
	inventory[itemId] -= quantity
	if inventory[itemId] <= 0 then
		inventory[itemId] = nil
	end
	player:SetAttribute("Inventory", inventory)
	
	InvEvents.ItemRemoved:FireClient(player, itemId, quantity)
	return true
end

local function equipModule(player: Player, slot: number, itemId: string)
	local itemDef = ItemCatalog.Items[itemId]
	if not itemDef or itemDef.Type ~= "Module" then return end
	
	-- Logic to equip module to ship stats
	InvEvents.ModuleEquipped:FireClient(player, slot, itemId)
end

InvEvents.OnServerEvent:Connect(function(player, action, data)
	if action == "Pickup" then
		addItem(player, data.itemId, data.quantity)
	elseif action == "Drop" then
		removeItem(player, data.itemId, data.quantity)
	elseif action == "Equip" then
		equipModule(player, data.slot, data.itemId)
	end
end)

print("InventoryManager initialized.")