local ReplicatedStorage = game:GetService("ReplicatedStorage")
local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")
local MarketplaceService = game:GetService("MarketplaceService")

local Config = require(ReplicatedStorage.Modules.Config)
local DataManager = require(ReplicatedStorage.ServerScriptService.DataManager)

local function loadLevel(player: Player)
    local level = player:LoadLevel("NeonLeapAdventure")
    level.Name = "NeonLeapAdventure"
    level.DescendantAdded:Connect(function(descendant)
        if descendant:IsA("Model") then
            local checkpoint = descendant:WaitForChild("Checkpoint")
            if checkpoint then
                checkpoint.Transparency = 1
            end
        end
    end)
end

local function saveLevel(player: Player)
    local level = player.Level
    local checkpoint = level:FindFirstChild("Checkpoint")
    if checkpoint then
        DataManager:SaveCheckpoint(player.UserId, checkpoint.Position)
    end
end

local function onPlayerRemoving(player: Player)
    saveLevel(player)
    DataManager:SavePlayerProgress(player.UserId)
end

local function onPlayerBindToClose(player: Player)
    saveLevel(player)
    DataManager:SavePlayerProgress(player.UserId)
end

local function onLevelComplete(player: Player)
    local level = player.Level
    local checkpoint = level:FindFirstChild("Checkpoint")
    if checkpoint then
        DataManager:SaveCheckpoint(player.UserId, checkpoint.Position)
    end
    DataManager:SavePlayerProgress(player.UserId)
end

local function onCollectablePickedUp(player: Player, collectable: BasePart)
    local collectableValue = Config.CollectableValues[collectable.Name]
    if collectableValue then
        DataManager:IncrementPlayerScore(player.UserId, collectableValue)
    end
end

local function onPlayerDied(player: Player)
    local level = player.Level
    local checkpoint = level:FindFirstChild("Checkpoint")
    if checkpoint then
        DataManager:SaveCheckpoint(player.UserId, checkpoint.Position)
    end
    DataManager:IncrementPlayerDeaths(player.UserId)
end

local function onTimerUpdated(player: Player, time: number)
    DataManager:SavePlayerTime(player.UserId, time)
end

local function onGamePassPurchase(player: Player, gamePassId: string)
    if gamePassId == "VIP Access - Custom Character Skin" then
        player.Character.HumanoidRootPart.Transparency = 0.5
    elseif gamePassId == "Double XP Boost" then
        DataManager:IncrementPlayerXpBoost(player.UserId)
    end
end

local function onPlayerJoined(player: Player)
    loadLevel(player)
end

local function onPlayerLeft(player: Player)
    saveLevel(player)
end

local function onPlatformerEvent(player: Player, event: string, ...)
    if event == "LevelComplete" then
        onLevelComplete(player)
    elseif event == "CollectablePickedUp" then
        onCollectablePickedUp(player, ...)
    elseif event == "PlayerDied" then
        onPlayerDied(player)
    elseif event == "TimerUpdated" then
        onTimerUpdated(player, ...)
    elseif event == "GamePassPurchase" then
        onGamePassPurchase(player, ...)
    end
end

local function onRemoteEvent(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnClientEvent:Connect(onRemoteEvent)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnClientEvent:Disconnect(onRemoteEvent)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventConnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Connect(onRemoteEventReceived)
end

local function onRemoteEventDisconnected(remoteEvent: RemoteEvent)
    remoteEvent.OnServerEvent:Disconnect(onRemoteEventReceived)
end

local function onRemoteEventReceived(remoteEvent: RemoteEvent, player: Player)
    local event = remoteEvent:Wait()
    if event then
        onPlatformerEvent(player, event.Name, event.Args)
    end
end

local function onRemoteEventSent(remoteEvent: RemoteEvent)
    remoteEvent