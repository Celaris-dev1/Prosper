local QuestManager = {}

QuestManager.__index = QuestManager

function QuestManager.new()
    local instance = setmetatable({}, QuestManager)
    return instance
end

local function getQuestsForPlayer(player)
    local quests = {}
    for _, quest in pairs(game.ReplicatedStorage.Quests:GetChildren()) do
        if quest:FindFirstChild("Player") and quest:FindFirstChild("Player").Value == player.UserId then
            table.insert(quests, quest)
        end
    end
    return quests
end

local function getQuestState(quest)
    local state = quest:FindFirstChild("State")
    if state then
        return state.Value
    else
        return "Not Started"
    end
end

local function updateQuestState(quest, newState)
    local state = quest:FindFirstChild("State")
    if state then
        state.Value = newState
    end
end

local function handleQuestCompletion(quest)
    local reward = quest:FindFirstChild("Reward")
    if reward then
        local player = game.Players:GetPlayerByUserId(quest:FindFirstChild("Player").Value)
        if player then
            local inventory = player.Character:FindFirstChild("Inventory")
            if inventory then
                for _, item in pairs(reward:GetChildren()) do
                    if item:IsA("Model") then
                        local itemInstance = item:Clone()
                        itemInstance.Parent = inventory
                    end
                end
            end
        end
    end
end

local function handleRemoteEvents(remoteEvents)
    remoteEvents.QuestComplete.OnServerEvent:Connect(function(player, questName)
        local quest = game.ReplicatedStorage.Quests:FindFirstChild(questName)
        if quest then
            handleQuestCompletion(quest)
            updateQuestState(quest, "Completed")
        end
    end)

    remoteEvents.QuestStart.OnServerEvent:Connect(function(player, questName)
        local quest = game.ReplicatedStorage.Quests:FindFirstChild(questName)
        if quest then
            updateQuestState(quest, "In Progress")
        end
    end)
end

local function init()
    local remoteEvents = game.ReplicatedStorage.Remotes.RPGEvents
    handleRemoteEvents(remoteEvents)
end

init()