--!strict
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Remotes = ReplicatedStorage:WaitForChild("Remotes")
local QuestEvents = Remotes:WaitForChild("RPGEvents"):WaitForChild("Quest")
local Config = require(ReplicatedStorage:WaitForChild("Modules"):WaitForChild("Config"))

type QuestState = {
	Id: string,
	Status: string, -- 'active', 'completed'
	Progress: number,
	Objectives: {[string]: number}
}

local ActiveQuests: {[number]: QuestState} = {}

local function validateObjective(completedCount: number, requiredCount: number): boolean
	return completedCount >= requiredCount
end

local function updateQuestProgress(player: Player, questId: string, objectiveKey: string, amount: number)
	local state = ActiveQuests[player.UserId]
	if not state or state.Id ~= questId then return end
	
	state.Progress += amount
	if state.Progress >= 100 then
		state.Status = "completed"
		QuestEvents.QuestComplete:FireClient(player, questId)
	else
		QuestEvents.QuestUpdate:FireClient(player, questId, state.Progress)
	end
end

local function acceptQuest(player: Player, questId: string)
	ActiveQuests[player.UserId] = {
		Id = questId,
		Status = "active",
		Progress = 0,
		Objectives = {}
	}
	QuestEvents.QuestAccepted:FireClient(player, questId)
end

local function claimReward(player: Player, questId: string)
	local state = ActiveQuests[player.UserId]
	if not state or state.Status ~= "completed" then return end
	
	-- Grant rewards via DataManager
	-- Simplified for scaffold
	print(string.format("%s claimed reward for %s", player.Name, questId))
	
	ActiveQuests[player.UserId] = nil
end

QuestEvents.OnServerEvent:Connect(function(player, action, data)
	if action == "Accept" then
		acceptQuest(player, data.questId)
	elseif action == "Update" then
		updateQuestProgress(player, data.questId, data.objective, data.amount)
	elseif action == "Claim" then
		claimReward(player, data.questId)
	end
end)

print("QuestManager initialized.")