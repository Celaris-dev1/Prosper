local QuestUI = {}

QuestUI.__index = QuestUI

function QuestUI.new()
    local instance = setmetatable({}, QuestUI)
    return instance
end

local function getQuests(player)
    local character = player.Character
    if character then
        local quests = character:FindFirstChild("Quests")
        if quests then
            return quests
        end
    end
end

local function updateQuestDisplay(player)
    local quests = getQuests(player)
    if quests then
        local questUI = game.StarterGui.QuestGui.QuestUI
        local questNames = {}
        for _, quest in pairs(quests:GetChildren()) do
            table.insert(questNames, quest.Name)
        end
        questUI.Quests.Text = table.concat(questNames, ", ")
    end
end

local function handlePlayerAdded(player)
    updateQuestDisplay(player)
end

local function handleRemoteEvents(remoteEvents)
    remoteEvents.QuestComplete.OnClientEvent:Connect(function(questName)
        local quest = game.ReplicatedStorage.Quests:FindFirstChild(questName)
        if quest then
            local player = game.Players.LocalPlayer
            local inventory = player.Character:FindFirstChild("Inventory")
            if inventory then
                for _, item in pairs(quest:FindFirstChild("Reward"):GetChildren()) do
                    if item:IsA("Model") then
                        local itemInstance = item:Clone()
                        itemInstance.Parent = inventory
                    end
                end
            end
        end
    end)

    remoteEvents.QuestStart.OnClientEvent:Connect(function(questName)
        local quest = game.ReplicatedStorage.Quests:FindFirstChild(questName)
        if quest then
            local player = game.Players.LocalPlayer
            local inventory = player.Character:FindFirstChild("Inventory")
            if inventory then
                for _, item in pairs(quest:FindFirstChild("Reward"):GetChildren()) do
                    if item:IsA("Model") then
                        local itemInstance = item:Clone()
                        itemInstance.Parent = inventory
                    end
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
```