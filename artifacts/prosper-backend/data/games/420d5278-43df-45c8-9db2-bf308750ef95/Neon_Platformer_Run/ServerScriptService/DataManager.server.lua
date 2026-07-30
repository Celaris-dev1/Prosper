--[=[
	@module DataManager
	Handles DataStore persistence for player progress.
]=]

local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")
local PlatformerEvents = require(script.Parent.Parent.ReplicatedStorage.Remotes.PlatformerEvents)
local Config = require(script.Parent.Parent.ReplicatedStorage.Modules.Config)

local DataStore = DataStoreService:GetDataStore("NeonPlatformer_Progress_v1")

type PlayerData = {
	Level: number,
	Collectibles: number,
	Deaths: number,
	LastSaved: number
}

local SavingQueue = {}
local IsSaving = false

local function SaveData(player: Player, data: PlayerData)
	local success, err = pcall(function()
		DataStore:SetAsync(tostring(player.UserId), data)
	end)

	if not success then
		warn("Failed to save data for " .. player.Name .. ": " .. tostring(err))
	else
		data.LastSaved = tick()
		SavingQueue[player.UserId] = nil
	end
end

local function LoadData(player: Player): PlayerData
	local success, data = pcall(function()
		return DataStore:GetAsync(tostring(player.UserId))
	end)

	if success and data then
		return data :: PlayerData
	else
		return {
			Level = 1,
			Collectibles = 0,
			Deaths = 0,
			LastSaved = 0
		}
	end
end

local function QueueSave(player: Player)
	SavingQueue[player.UserId] = true
	task.spawn(function()
		task.wait(5) -- Debounce saves
		if SavingQueue[player.UserId] then
			local data = LoadData(player)
			SaveData(player, data)
		end
	end)
end

Players.PlayerAdded:Connect(function(player)
	player.CharacterAdded:Connect(function()
		-- Wait for character to load fully before setting data
		local char = player.Character or player.CharacterAdded:Wait()
		char:WaitForChild("Humanoid")
		
		local data = LoadData(player)
		-- Store data in a ModuleTable or Attribute for access
		player:SetAttribute("NeonData", data)
		
		PlatformerEvents.FireClient(player, "RequestLevelData", data.Level, data.Collectibles)
	end)
end)

Players.PlayerRemoving:Connect(function(player)
	QueueSave(player)
end)

game:BindToClose(function()
	for _, player in ipairs(Players:GetPlayers()) do
		QueueSave(player)
	end
	while table.size(SavingQueue) > 0 do
		task.wait(1)
	end
end)

return {
	Load = LoadData,
	QueueSave = QueueSave,
	GetAttribute = function(player: Player)
		return player:GetAttribute("NeonData") :: PlayerData?
	end
}