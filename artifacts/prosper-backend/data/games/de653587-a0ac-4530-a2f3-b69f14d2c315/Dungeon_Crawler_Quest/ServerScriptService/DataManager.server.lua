local DataManager = {}

DataManager.__index = DataManager

function DataManager.new()
    local instance = setmetatable({}, DataManager)
    return instance
end

local function savePlayerData(player)
    local data = {}
    data.Level = player.Character:FindFirstChild("Level").Value
    data.XP = player.Character:FindFirstChild("XP").Value
    data.Inventory = {}
    for _, item in pairs(player.Character:FindFirstChild("Inventory"):GetChildren()) do
        table.insert(data.Inventory, item.Name)
    end
    data.Quests = {}
    for _, quest in pairs(game.ReplicatedStorage.Quests:GetChildren()) do
        if quest:FindFirstChild("Player") and quest:FindFirstChild("Player").Value == player.UserId then
            table.insert(data.Quests, quest.Name)
        end
    end
    local dataStore = game:GetService("DataStoreService"):GetDataStore("PlayerData")
    dataStore:SetAsync(player.UserId, data)
end

local function loadPlayerData(player)
    local dataStore = game:GetService("DataStoreService"):GetDataStore("PlayerData")
    local data = dataStore:GetAsync(player.UserId)
    if data then
        local level = data.Level
        local xp = data.XP
        local inventory = data.Inventory
        local quests = data.Quests
        player.Character:FindFirstChild("Level").Value = level
        player.Character:FindFirstChild("XP").Value = xp
        for _, item in pairs(inventory) do
            local itemInstance = game.ReplicatedStorage.Items:FindFirstChild(item)
            if itemInstance then
                local itemModel = itemInstance:Clone()
                itemModel.Parent = player.Character:FindFirstChild("Inventory")
            end
        end
        for _, quest in pairs(quests) do
            local questInstance = game.ReplicatedStorage.Quests:FindFirstChild(quest)
            if questInstance then
                questInstance:FindFirstChild("Player").Value = player.UserId
            end
        end
    end
end

local function handlePlayerRemoving(player)
    savePlayerData(player)
end

local function handleBindToClose()
    savePlayerData(game.Players.LocalPlayer)
end

local function init()
    game.Players.PlayerRemoving:Connect(handlePlayerRemoving)
    game.StarterGui.ScreenGui.CloseButton.MouseButton1Click:Connect(handleBindToClose)
end

init()