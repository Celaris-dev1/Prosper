-- @file PartyUI.lua
-- @brief Party member list with health bars

local PartyUI = {}
PartyUI.__index = PartyUI

function PartyUI:new()
    local instance = setmetatable({}, PartyUI)
    return instance
end

function PartyUI:DrawParty(player: Player)
    -- Draw party members
    local character = player.Character
    local party = character:FindFirstChild("Party")
    local partyUI = Instance.new("ScreenGui")
    partyUI.Name = "PartyUI"
    partyUI.Parent = player.PlayerGui
    local partyGrid = Instance.new("Frame")
    partyGrid.Name = "PartyGrid"
    partyGrid.Size = UDim2.new(0, 200, 0, 200)
    partyGrid.Position = UDim2.new(0, 100, 0, 100)
    partyGrid.BackgroundTransparency = 0.5
    partyGrid.Parent = partyUI
    for i, member in pairs(party:GetChildren()) do
        local memberFrame = Instance.new("Frame")
        memberFrame.Name = "MemberFrame"
        memberFrame.Size = UDim2.new(0, 50, 0, 50)
        memberFrame.Position = UDim2.new(0, (i - 1) * 50, 0, 0)
        memberFrame.BackgroundTransparency = 0.5
        memberFrame.Parent = partyGrid
        local memberName = Instance.new("TextLabel")
        memberName.Name = "MemberName"
        memberName.Text = member.Name
        memberName.Font = Enum.Font.SourceSans
        memberName.FontSize = Enum.FontSize.Size24
        memberName.TextColor3 = Color3.new(1, 1, 1)
        memberName.BackgroundTransparency = 1
        memberName.Parent = memberFrame
        local healthBar = Instance.new("Frame")
        healthBar.Name = "HealthBar"
        healthBar.Size = UDim2.new(0, 50, 0, 10)
        healthBar.Position = UDim2.new(0, 0, 0, 40)
        healthBar.BackgroundTransparency = 0.5
        healthBar.Parent = memberFrame
        local healthText = Instance.new("TextLabel")
        healthText.Name = "HealthText"
        healthText.Text = "Health: " .. member.Health.Value
        healthText.Font = Enum.Font.SourceSans
        healthText.FontSize = Enum.FontSize.Size24
        healthText.TextColor3 = Color3.new(1, 1, 1)
        healthText.BackgroundTransparency = 1
        healthText.Parent = healthBar
    end
end

local partyUI = PartyUI:new()

-- Connect to events
game.Players.PlayerAdded:Connect(function(player)
    partyUI:DrawParty(player)
end)