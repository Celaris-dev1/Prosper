--[[
	DataManager.server.lua
	Handles DataStore persistence for progress, collectables, and deaths.
]]

local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local DATA_STORE_KEY = "JumpingFrenzy_v1"
local PLAYER_DATA_CACHE = {}

local DataStore = DataStoreService:GetDataStore(DATA_STORE_KEY)

local function SaveData(player)
	local userId = player.UserId
	local data = PLAYER_DATA_CACHE[userId]
	
	if not data then return end
	
	task.spawn(function()
		local success, err = pcall(function()
			DataStore:SetAsync(userId, data)
		end)
		
		if not success then
			warn("Failed to save data for Player " .. player.Name .. ": " .. tostring(err))
		else
			print("Data saved for Player " .. player.Name)
		end
	end)
end

local function LoadData(player)
	local userId = player.UserId
	
	task.spawn(function()
		local success, data = pcall(function()
			return DataStore:GetAsync(userId)
		end)
		
		if success and data then
			PLAYER_DATA_CACHE[userId] = data
			print("Data loaded for Player " .. player.Name)
		else
			-- Initialize default data
			PLAYER_DATA_CACHE[userId] = {
				Level = 1,
				Coins = 0,
				Deaths = 0,
				BestTime = nil
			}
			print("New data created for Player " .. player.Name)
		end
	end)
end

Players.PlayerAdded:Connect(function(player)
	LoadData(player)
end)

Players.PlayerRemoving:Connect(function(player)
	local userId = player.UserId
	SaveData(player)
	PLAYER_DATA_CACHE[userId] = nil
end)

game:BindToClose(function()
	for _, player in ipairs(Players:GetPlayers()) do
		SaveData(player)
	end
	-- Force close cache
	PLAYER_DATA_CACHE = {}
end)

return {
	Save = SaveData,
	Load = LoadData,
	GetCache = function() return PLAYER_DATA_CACHE end
}