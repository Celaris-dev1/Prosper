-- @file QuestManager.server.lua
-- @brief Quest tracking, completion, rewards

local QuestManager = {}
QuestManager.__index = QuestManager

function QuestManager:new()
    local instance = setmetatable({}, QuestManager)
    return instance
end

function QuestManager:OnQuestComplete(player: Player, questId: string)
    -- Handle quest completion and rewards
    local playerData = DataStoreService:GetPlayerData(player.UserId)
    playerData.XP += 100
    DataStoreService:SetPlayerData(player.UserId, playerData)
end

function QuestManager:OnQuestStart(player: Player, questId: string)
    -- Handle quest start
    local playerData = DataStoreService:GetPlayerData(player.UserId)
    playerData.Quests[questId] = true
    DataStoreService:SetPlayerData(player.UserId, playerData)
end

local questManager = QuestManager:new()

-- Connect to RemoteEvents
game.ReplicatedStorage.Remotes.RPGEvents.OnQuestComplete:Connect(questManager.OnQuestComplete)
game.ReplicatedStorage.Remotes.RPGEvents.OnQuestStart:Connect(questManager.OnQuestStart)