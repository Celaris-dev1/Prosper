-- @module InventoryManager
-- @description Item pickups, drops, equipment logic

local Players = game:GetService("Players")
local DataStoreService = game:GetService("DataStoreService")
local PathfindingService = game:GetService("PathfindingService")
local CollectionService = game:GetService("CollectionService")
local Teams = game:GetService("Teams")
local VirtualUser = game:GetService("VirtualUser")

local Items = require(script:WaitForChild("Items"))
local Equipment = require(script:WaitForChild("Equipment"))

local function onItemPickedUp(player: Player, item: Item)
    -- Update player inventory in DataStore
    DataStoreService:GetInstance("Inventory"):UpdateInventory(player.UserId, item)
end

local function onItemDropped(player: Player, item: Item)
    -- Update player inventory in DataStore
    DataStoreService:GetInstance("Inventory"):UpdateInventory(player.UserId, item, false)
end

local function onEquipmentChanged(player: Player, equipment: Equipment)
    -- Update player equipment in DataStore
    DataStoreService:GetInstance("Inventory"):UpdateEquipment(player.UserId, equipment)
end

Items:Init()
Equipment:Init()

-- Bind events
Players.PlayerAdded:Connect(function(player)
    Items:SubscribeToItemEvents(player)
end)

-- Start the game loop
task.spawn(function()
    while true do
        task.wait()
    end
end)