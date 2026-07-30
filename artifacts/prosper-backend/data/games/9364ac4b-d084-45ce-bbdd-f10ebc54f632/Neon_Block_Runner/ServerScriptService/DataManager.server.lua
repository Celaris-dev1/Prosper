--!strict
-- Handles persistent data storage using DataStoreService
-- Saves on PlayerRemoving and BindToClose

local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local DATA_STORE_KEY = "NeonBlockRunner_Data_v1"
local STORE = DataStoreService:GetDataStore(DATA_STORE_KEY)

local PlayerData = {} -- Cache active player data

local function LoadData(player: Player)
	local success, data = pcall(function()
		return STORE:GetAsync(player.UserId)
	end)

	if success and data then
		PlayerData[player.UserId] = data
	else
		PlayerData[player.UserId] = {
			Coins = 0,
			Deaths = 0,
			BestTime = nil,
			LastCheckpoint = nil,
		}
	end
end

local function SaveData(player: Player)
	local userId = player.UserId
	local data = PlayerData[userId]

	if not data then return end

	local success, err = pcall(function()
		STORE:SetAsync(userId, data)
	end)

	if not success then
		warn("Failed to save data for " .. player.Name .. ": " .. tostring(err))
	end
end

local function OnPlayerAdded(player: Player)
	LoadData(player)
	
	player.CharacterAdded:Connect(function(character)
		-- Reset temporary state on respawn
		if PlayerData[player.UserId] then
			PlayerData[player.UserId].CurrentLives = 3
		end
	end)
end

local function OnPlayerRemoving(player: Player)
	SaveData(player)
	PlayerData[player.UserId] = nil
end

-- BindToClose for server shutdown
game:BindToClose(function()
	for _, player in ipairs(Players:GetPlayers()) do
		SaveData(player)
	end
	print("[DataManager] Server closing. All data saved.")
end)

Players.PlayerAdded:Connect(OnPlayerAdded)
Players.PlayerRemoving:Connect(OnPlayerRemoving)

-- Initial load for existing players
for _, player in ipairs(Players:GetPlayers()) do
	OnPlayerAdded(player)
end

print("[DataManager] Initialized.")