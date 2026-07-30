--!strict
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local NavigationService = game:GetService("NavigationService")

local Remotes = ReplicatedStorage:WaitForChild("Remotes")
local NPCEvents = Remotes:WaitForChild("RPGEvents"):WaitForChild("NPC")

type NPCData = {
	Name: string,
	Dialogue: {string},
	Location: Vector3
}

local NPCs: {[string]: NPCData} = {
	["StationMaster"] = {
		Name = "Station Master",
		Dialogue = {"Welcome to Celaris.", "The trade routes are open."},
		Location = Vector3.new(0, 10, 0)
	}
}

local function triggerDialogue(player: Player, npcName: string)
	local npc = NPCs[npcName]
	if npc then
		NPCEvents.DialogueStart:FireClient(player, npc.Dialogue)
	end
end

local function findPath(start: Vector3, goal: Vector3): boolean
	if not NavigationService then return false end
	local navMesh = NavigationService:FindNavigationMeshInstance()
	if not navMesh then return false end
	-- Pathfinding logic would go here
	return true
end

NPCEvents.OnServerEvent:Connect(function(player, action, data)
	if action == "Interact" then
		triggerDialogue(player, data.npcName)
	elseif action == "Pathfind" then
		findPath(data.start, data.goal)
	end
end)

print("NPCManager initialized.")