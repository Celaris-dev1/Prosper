--!strict
--[[
	Data Management Module for Neon Platformer Run
	Handles DataStore persistence, loading, and saving.
]]

local Players = game:GetService("Players")
local DataStoreService = game:GetService("DataStoreService")
local RunService = game:GetService("RunService")
local Config = require(script.Parent.Parent.ReplicatedStorage.Modules.Config)

local DataStore = DataStoreService:GetDataStore("NeonPlatformer_v1")
local PlayerDataCache = {} :: { [Player]: { score: number, lives: number, deaths: number, lastCheckpoint: Vector3 } }

-- Save Function
local function SaveData(player: Player)
	local userId = player.UserId
	local data = PlayerDataCache[player]
	
	if not data then return end
	
	local success, err = pcall(function()
		DataStore:SetAsync(tostring(userId), data)
	end)
	
	if not success then
		warn(string.format("Failed to save data for %s: %s", player.Name, err))
	else
		print(string.format("Saved data for %s", player.Name))
	end
end

-- Load Function
local function LoadData(player: Player)
	local userId = tostring(player.UserId)
	local success, result = pcall(function()
		return DataStore:GetAsync(userId)
	end)
	
	if success and result then
		PlayerDataCache[player] = result
		print(string.format("Loaded data for %s", player.Name))
	else
		-- Initialize default data
		PlayerDataCache[player] = {
			score = 0,
			lives = Config.MaxLives,
			deaths = 0,
			lastCheckpoint = Vector3.new(0, 10, 0)
		}
		print(string.format("Created new data for %s", player.Name))
	end
end

-- Cleanup on Player Leaving
Players.PlayerRemoving:Connect(function(player: Player)
	SaveData(player)
	PlayerDataCache[player] = nil
end)

-- Global Cleanup on Game Close
game:BindToClose(function()
	for _, player in ipairs(Players:GetPlayers()) do
		SaveData(player)
	end
end)

-- Initial Load
Players.PlayerAdded:Connect(function(player: Player)
	LoadData(player)
end)

-- Periodic Auto-Save (Optional safety net)
RunService.Heartbeat:Connect(function()
	for _, player in ipairs(Players:GetPlayers()) do
		if PlayerDataCache[player] then
			-- Only save periodically to avoid spamming
			-- For this scaffold, we rely on explicit triggers mostly
		end
	end
end)

return {
	Save = SaveData,
	GetData = function(player: Player)
		return PlayerDataCache[player]
	end,
	SetScore = function(player: Player, amount: number)
		if PlayerDataCache[player] then
			PlayerDataCache[player].score += amount
		end
	end,
	SetLives = function(player: Player, amount: number)
		if PlayerDataCache[player] then
			PlayerDataCache[player].lives = math.max(0, amount)
		end
	end,
}