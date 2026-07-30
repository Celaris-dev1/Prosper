local InventoryUI = {}

InventoryUI.__index = InventoryUI

function InventoryUI.new()
    local instance = setmetatable({}, InventoryUI)
    return instance
end

local function getInventory(player)
    local character = player.Character
    if character then
        local inventory = character:FindFirstChild("Inventory")
        if inventory then
            return inventory
        end
    end
end

local function updateInventoryDisplay(player)
    local inventory = getInventory(player)
    if inventory then
        local inventoryUI = game.StarterGui.InventoryGui.InventoryUI
        local items = {}
        for _, item in pairs(inventory:GetChildren()) do
            table.insert(items, item.Name)
        end
        inventoryUI.Inventory.Text = table.concat(items, ", ")
    end
end

local function handlePlayerAdded(player)
    updateInventoryDisplay(player)
end

local function handleRemoteEvents(remoteEvents)
    remoteEvents.PlayerDamage.OnClientEvent:Connect(function(player, damage)
        local character = player.Character
        if character then
            local humanoid = character:FindFirstChild("Humanoid")
            if humanoid then
                humanoid.Health = humanoid.Health - damage
                if humanoid.Health <= 0 then
                    player.Character = nil
                    player.CharacterAdded:Wait()
                end
            end
        end
    end)

    remoteEvents.PlayerHealing.OnClientEvent:Connect(function(player, amount)
        local character = player.Character
        if character then
            local humanoid = character:FindFirstChild("Humanoid")
            if humanoid then
                humanoid.Health = humanoid.Health + amount
                if humanoid.Health > humanoid.MaxHealth then
                    humanoid.Health = humanoid.MaxHealth
                end
            end
        end
    end)
end

local function init()
    local remoteEvents = game.ReplicatedStorage.Remotes.RPGEvents
    handleRemoteEvents(remoteEvents)
end

init()

game.Players.PlayerAdded:Connect(handlePlayerAdded)