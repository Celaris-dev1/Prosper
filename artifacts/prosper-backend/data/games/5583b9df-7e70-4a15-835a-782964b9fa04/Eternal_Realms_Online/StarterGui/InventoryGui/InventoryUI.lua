-- @file InventoryUI.lua
-- @brief Inventory grid UI with drag and drop

local InventoryUI = {}
InventoryUI.__index = InventoryUI

function InventoryUI:new()
    local instance = setmetatable({}, InventoryUI)
    return instance
end

function InventoryUI:DrawInventory(player: Player)
    -- Draw player inventory
    local character = player.Character
    local inventory = character:FindFirstChild("Inventory")
    local inventoryUI = Instance.new("ScreenGui")
    inventoryUI.Name = "InventoryUI"
    inventoryUI.Parent = player.PlayerGui
    local inventoryGrid = Instance.new("Frame")
    inventoryGrid.Name = "InventoryGrid"
    inventoryGrid.Size = UDim2.new(0, 200, 0, 200)
    inventoryGrid.Position = UDim2.new(0, 100, 0, 100)
    inventoryGrid.BackgroundTransparency = 0.5
    inventoryGrid.Parent = inventoryUI
    for i, item in pairs(inventory:GetChildren()) do
        local itemFrame = Instance.new("Frame")
        itemFrame.Name = "ItemFrame"
        itemFrame.Size = UDim2.new(0, 50, 0, 50)
        itemFrame.Position = UDim2.new(0, (i - 1) * 50, 0, 0)
        itemFrame.BackgroundTransparency = 0.5
        itemFrame.Parent = inventoryGrid
        local itemName = Instance.new("TextLabel")
        itemName.Name = "ItemName"
        itemName.Text = item.Name
        itemName.Font = Enum.Font.SourceSans
        itemName.FontSize = Enum.FontSize.Size24
        itemName.TextColor3 = Color3.new(1, 1, 1)
        itemName.BackgroundTransparency = 1
        itemName.Parent = itemFrame
        local itemImage = Instance.new("ImageLabel")
        itemImage.Name = "ItemImage"
        itemImage.Image = "rbxassetid://"
        itemImage.Size = UDim2.new(0, 50, 0, 50)
        itemImage.Position = UDim2.new(0, 0, 0, 0)
        itemImage.BackgroundTransparency = 0.5
        itemImage.Parent = itemFrame
    end
end

local inventoryUI = InventoryUI:new()

-- Connect to events
game.Players.PlayerAdded:Connect(function(player)
    inventoryUI:DrawInventory(player)
end)