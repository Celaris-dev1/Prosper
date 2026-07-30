-- @file TradeUI.lua
-- @brief Trade window UI

local TradeUI = {}
TradeUI.__index = TradeUI

function TradeUI:new()
    local instance = setmetatable({}, TradeUI)
    return instance
end

function TradeUI:DrawTrade(player: Player)
    -- Draw trade window
    local character = player.Character
    local trade = character:FindFirstChild("Trade")
    local tradeUI = Instance.new("ScreenGui")
    tradeUI.Name = "TradeUI"
    tradeUI.Parent = player.PlayerGui
    local tradeGrid = Instance.new("Frame")
    tradeGrid.Name = "TradeGrid"
    tradeGrid.Size = UDim2.new(0, 200, 0, 200)
    tradeGrid.Position = UDim2.new(0, 100, 0, 100)
    tradeGrid.BackgroundTransparency = 0.5
    tradeGrid.Parent = tradeUI
    for i, item in pairs(trade:GetChildren()) do
        local itemFrame = Instance.new("Frame")
        itemFrame.Name = "ItemFrame"
        itemFrame.Size = UDim2.new(0, 50, 0, 50)
        itemFrame.Position = UDim2.new(0, (i - 1) * 50, 0, 0)
        itemFrame.BackgroundTransparency = 0.5
        itemFrame.Parent = tradeGrid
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

local tradeUI = TradeUI:new()

-- Connect to events
game.Players.PlayerAdded:Connect(function(player)
    tradeUI:DrawTrade(player)
end)
```