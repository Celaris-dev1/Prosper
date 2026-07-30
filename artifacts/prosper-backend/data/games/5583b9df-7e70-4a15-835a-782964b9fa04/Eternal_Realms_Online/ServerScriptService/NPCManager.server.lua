-- @file NPCManager.server.lua
-- @brief NPC spawning, dialogue, pathfinding

local NPCManager = {}
NPCManager.__index = NPCManager

function NPCManager:new()
    local instance = setmetatable({}, NPCManager)
    return instance
end

function NPCManager:SpawnNPC(npcId: string, position: Vector3)
    -- Handle NPC spawning
    local npc = Instance.new("Model")
    npc.Name = npcId
    npc.Position = position
    game.Workspace:AddChild(npc)
end

function NPCManager:OnDialogue(player: Player, npcId: string)
    -- Handle NPC dialogue
    local npc = game.Workspace[npcId]
    local dialogue = npc:GetChildren()[1]
    player:Chat(dialogue.Text)
end

local npcManager = NPCManager:new()

-- Connect to RemoteEvents
game.ReplicatedStorage.Remotes.RPGEvents.OnDialogue:Connect(npcManager.OnDialogue)