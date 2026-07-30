-- @file QuestUI.lua
-- @brief Quest log UI

local QuestUI = {}
QuestUI.__index = QuestUI

function QuestUI:new()
    local instance = setmetatable({}, QuestUI)
    return instance
end

function QuestUI:DrawQuests(player: Player)
    -- Draw player quests
    local character = player.Character
    local quests = character:FindFirstChild("Quests")
    local questUI = Instance.new("ScreenGui")
    questUI.Name = "QuestUI"
    questUI.Parent = player.PlayerGui
    local questGrid = Instance.new("Frame")
    questGrid.Name = "QuestGrid"
    questGrid.Size = UDim2.new(0, 200, 0, 200)
    questGrid.Position = UDim2.new(0, 100, 0, 100)
    questGrid.BackgroundTransparency = 0.5
    questGrid.Parent = questUI
    for i, quest in pairs(quests:GetChildren()) do
        local questFrame = Instance.new("Frame")
        questFrame.Name = "QuestFrame"
        questFrame.Size = UDim2.new(0, 50, 0, 50)
        questFrame.Position = UDim2.new(0, (i - 1) * 50, 0, 0)
        questFrame.BackgroundTransparency = 0.5
        questFrame.Parent = questGrid
        local questName = Instance.new("TextLabel")
        questName.Name = "QuestName"
        questName.Text = quest.Name
        questName.Font = Enum.Font.SourceSans
        questName.FontSize = Enum.FontSize.Size24
        questName.TextColor3 = Color3.new(1, 1, 1)
        questName.BackgroundTransparency = 1
        questName.Parent = questFrame
        local questImage = Instance.new("ImageLabel")
        questImage.Name = "QuestImage"
        questImage.Image = "rbxassetid://"
        questImage.Size = UDim2.new(0, 50, 0, 50)
        questImage.Position = UDim2.new(0, 0, 0, 0)
        questImage.BackgroundTransparency = 0.5
        questImage.Parent = questFrame
    end
end

local questUI = QuestUI:new()

-- Connect to events
game.Players.PlayerAdded:Connect(function(player)
    questUI:DrawQuests(player)
end)