--!strict
--[[
	Neon Leap Adventure - Data Management
	Handles DataStore persistence for progress and stats.
]]

local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")

local DATA_STORE_KEY = "NeonLeap_Advance_v1"
local PLAYER_DATA_KEY = "PlayerProgress_"

local DataStore = DataStoreService:GetDataStore(DATA_STORE_KEY)

local function SaveData(player: Player, data: { [string]: any })
	local success, err = pcall(function()
		DataStore:SetAsync(PLAYER_DATA_KEY .. player.UserId, data)
	end)
	if not success then
		warn(("Failed to save data for %s: %s"):format(player.Name, tostring(err)))
	end
end

local function LoadData(player: Player): { [string]: any }
	local success, result = pcall(function()
		return DataStore:GetAsync(PLAYER_DATA_KEY .. player.UserId)
	end)
	if not success then
		warn(("Failed to load data for %s: %s"):format(player.Name, tostring(result)))
		return {}
	end
	return result or {}
end

local function OnPlayerRemoving(player: Player)
	SaveData(player, {
		Collectibles = player:GetAttribute("Collectibles") or 0,
		Lives = player:GetAttribute("Lives") or 3,
		BestTime = player:GetAttribute("BestTime") or nil,
	})
end

local function OnPlayerAdded(player: Player)
	player:SetAttribute("Collectibles", 0)
	player:SetAttribute("Lives", 3)
	player:SetAttribute("BestTime", nil)
	
	local savedData = LoadData(player)
	if savedData.Collectibles then
		player:SetAttribute("Collectibles", savedData.Collectibles)
	end
	if savedData.Lives then
		player:SetAttribute("Lives", savedData.Lives)
	end
	if savedData.BestTime then
		player:SetAttribute("BestTime", savedData.BestTime)
	end
end

Players.PlayerAdding:Connect(OnPlayerAdded)
Players.PlayerRemoving:Connect(OnPlayerRemoving)

-- BindToClose for final saves
game:GetService("RunService"):BindToClose(function()
	for _, player in ipairs(Players:GetPlayers()) do
		OnPlayerRemoving(player)
	end
end)

print("DataManager initialized.")