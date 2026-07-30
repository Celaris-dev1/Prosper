--!strict
local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")

local DataManager = {}

local ScoreStore = DataStoreService:GetDataStore("ArenaShooterScores")
local KillStore = DataStoreService:GetDataStore("ArenaShooterKills")

function DataManager.savePlayerData(player: Player)
	local userId = player.UserId
	local score = player:GetAttribute("Score") or 0
	local kills = player:GetAttribute("Kills") or 0
	
	local success, err = pcall(function()
		ScoreStore:SetAsync(tostring(userId), score)
		KillStore:SetAsync(tostring(userId), kills)
	end)
	
	if not success then
		warn("Failed to save data for " .. player.Name .. ": " .. tostring(err))
	end
end

function DataManager.loadPlayerData(player: Player)
	local userId = tostring(player.UserId)
	
	local success, score = pcall(function()
		return ScoreStore:GetAsync(userId)
	end)
	if success and score then
		player:SetAttribute("Score", score)
	end
	
	local success2, kills = pcall(function()
		return KillStore:GetAsync(userId)
	end)
	if success2 and kills then
		player:SetAttribute("Kills", kills)
	end
end

function DataManager.init()
	Players.PlayerRemoving:Connect(function(player)
		DataManager.savePlayerData(player)
	end)
	
	game.BindToClose:Connect(function()
		for _, player in ipairs(Players:GetPlayers()) do
			DataManager.savePlayerData(player)
		end
	end)
end

return DataManager