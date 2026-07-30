--[=[
	@class DataManager
	Handles DataStore persistence for player progress.
]=]

local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local DATA_STORE_NAME = "SkyboundJumper_Progress_v1"
local dataStores = {}

local function GetOrCreateDataStore(name: string): DataStore
	if not dataStores[name] then
		dataStores[name] = DataStoreService:GetDataStore(name)
	end
	return dataStores[name]
end

local function SavePlayerData(player: Player)
	local success, err = pcall(function()
		local store = GetOrCreateDataStore(DATA_STORE_NAME)
		local data = {
			Collectibles = 0,
			Deaths = 0,
			LastCheckpoint = "Start",
			TotalTime = 0,
		}
		
		-- In a real scenario, fetch current stats from LevelManager here
		-- For scaffolding, we assume LevelManager syncs this data later or stores it temporarily
		store:SetAsync(tostring(player.UserId), data)
	end)

	if not success then
		warn(string.format("Failed to save data for %s: %s", player.Name, tostring(err)))
	end
end

local function LoadPlayerData(player: Player)
	local success, result = pcall(function()
		local store = GetOrCreateDataStore(DATA_STORE_NAME)
		return store:GetAsync(tostring(player.UserId))
	end)

	if not success then
		warn(string.format("Failed to load data for %s: %s", player.Name, tostring(result)))
		return nil
	end
	
	return result
end

Players.PlayerAdded:Connect(function(player)
	task.spawn(function()
		local data = LoadPlayerData(player)
		if data then
			player:SetAttribute("CollectedItems", data.Collectibles)
			player:SetAttribute("Deaths", data.Deaths)
		else
			player:SetAttribute("CollectedItems", 0)
			player:SetAttribute("Deaths", 0)
		end
	end)
end)

Players.PlayerRemoving:Connect(function(player)
	SavePlayerData(player)
end)

-- Global Save Hook
game:BindToClose(function()
	for _, player in ipairs(Players:GetPlayers()) do
		SavePlayerData(player)
	end
end)

return {
	Save = SavePlayerData,
	Load = LoadPlayerData,
}