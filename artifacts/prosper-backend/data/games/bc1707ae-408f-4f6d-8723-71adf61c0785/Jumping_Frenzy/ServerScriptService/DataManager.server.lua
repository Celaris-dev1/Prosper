--!strict
--[[
	DataStore Management for Player Progress
	Handles Save/Load on PlayerRemoving and BindToClose
]]

local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")

local DataManager = {}
DataManager.__index = DataManager

local Store = DataStoreService:GetDataStore("JumpingFrenzy_Progress_v1")

function DataManager.New(player: Player)
	local self = setmetatable({}, DataManager)
	self.Player = player
	self.UserId = player.UserId
	self.Data = {
		Lives = 3,
		Score = 0,
		LevelCompleted = false,
		LastPlayed = os.time(),
	}
	
	task.spawn(function()
		self:LoadData()
	end)
	
	return self
end

function DataManager:LoadData()
	local success, result = pcall(function()
		return Store:GetAsync(self.UserId)
	end)
	
	if success and result then
		self.Data = result
	else
		warn("Failed to load data for UserId " .. tostring(self.UserId))
	end
end

function DataManager:SaveData()
	local success, err = pcall(function()
		Store:SetAsync(self.UserId, self.Data)
	end)
	
	if not success then
		warn("Failed to save data for UserId " .. tostring(self.UserId) .. ": " .. tostring(err))
	end
end

function DataManager:AddScore(amount: number)
	self.Data.Score += amount
end

function DataManager:DecrementLives()
	self.Data.Lives -= 1
end

function DataManager:ResetLives()
	self.Data.Lives = Config.MaxLives
end

function DataManager:MarkLevelComplete()
	self.Data.LevelCompleted = true
end

-- Cleanup Handler
function DataManager:Destroy()
	self:SaveData()
end

-- Global Handlers
Players.PlayerAdded:Connect(function(player)
	local manager = DataManager.New(player)
	player:SetAttribute("DataManager", manager)
end)

Players.PlayerRemoving:Connect(function(player)
	local manager = player:GetAttribute("DataManager")
	if manager then
		manager:Destroy()
	end
end)

game:BindToClose(function()
	for _, player in ipairs(Players:GetPlayers()) do
		local manager = player:GetAttribute("DataManager")
		if manager then
			manager:SaveData()
		end
	end
end)

return DataManager