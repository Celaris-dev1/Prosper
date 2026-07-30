local NPCManager = {}

NPCManager.__index = NPCManager

function NPCManager.new()
    local instance = setmetatable({}, NPCManager)
    return instance
end

local function getNPCs()
    local npcs = {}
    for _, npc in pairs(game.ReplicatedStorage.NPCs:GetChildren()) do
        table.insert(npcs, npc)
    end
    return npcs
end

local function getNPCDialogue(npc)
    local dialogue = npc:FindFirstChild("Dialogue")
    if dialogue then
        return dialogue.Value
    else
        return "No dialogue available"
    end
end

local function handleNPCDialogue(npc, player)
    local dialogue = getNPCDialogue(npc)
    local chat = player.Character:FindFirstChild("Chat")
    if chat then
        chat.Text = dialogue
    end
end

local function handleRemoteEvents(remoteEvents)
    remoteEvents.NPCDialogue.OnServerEvent:Connect(function(npcName, player)
        local npc = game.ReplicatedStorage.NPCs:FindFirstChild(npcName)
        if npc then
            handleNPCDialogue(npc, player)
        end
    end)
end

local function init()
    local remoteEvents = game.ReplicatedStorage.Remotes.RPGEvents
    handleRemoteEvents(remoteEvents)
end

init()