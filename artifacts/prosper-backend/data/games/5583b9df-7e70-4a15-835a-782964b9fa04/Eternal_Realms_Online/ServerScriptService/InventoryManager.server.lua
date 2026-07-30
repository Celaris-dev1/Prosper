-- @file InventoryManager.server.lua
-- @brief Item pickups, drops, equipment logic

local InventoryManager = {}
InventoryManager.__index = InventoryManager

function InventoryManager:new()
    local instance = setmetatable({}, InventoryManager)
    return instance
end

function InventoryManager:PickupItem(player: Player, itemId: string)
    -- Handle item pickup
    local playerData = DataStoreService:GetPlayerData(player.UserId)
    playerData.Inventory[itemId] = true
    DataStoreService:SetPlayerData(player.UserId, playerData)
end

function InventoryManager:DropItem(player: Player, itemId: string)
    -- Handle item drop
    local playerData = DataStoreService:GetPlayerData(player.UserId)
    playerData.Inventory[itemId] = nil
    DataStoreService:SetPlayerData(player.UserId, playerData)
end

function InventoryManager:EquipItem(player: Player, itemId: string)
    -- Handle item equipment
    local playerData = DataStoreService:GetPlayerData(player.UserId)
    playerData.Equipment[itemId] = true
    DataStoreService:SetPlayerData(player.UserId, playerData)
end

local inventoryManager = InventoryManager:new()

-- Connect to RemoteEvents
game.ReplicatedStorage.Remotes.RPGEvents.OnPickupItem:Connect(inventoryManager.PickupItem)
game.ReplicatedStorage.Remotes.RPGEvents.OnDropItem:Connect(inventoryManager.DropItem)
game.ReplicatedStorage.Remotes.RPGEvents.OnEquipItem:Connect(inventoryManager.EquipItem)