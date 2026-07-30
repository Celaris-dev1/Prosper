-- Server-side NPC manager for Realm Walker Chronicles
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

-- Load config and item catalog
local Config = require(ReplicatedStorage.Modules.Config)
local ItemCatalog = require(ReplicatedStorage.Modules.ItemCatalog)

-- Initialize NPC manager
local function Initialize()
    -- Create RemoteEvent for NPC interactions
    local NPCEvent = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("NPCEvents")
    local function ValidateNPCEvent(player, event)
        -- Validate player and event
        if player and event then
            -- Process NPC event
            local npc = event.NPC
            local dialogue = event.Dialogue
            -- Trigger dialogue
            npc:TriggerDialogue(dialogue)
        end
    end

    -- Connect RemoteEvent listener
    NPCEvent.OnServerEvent:Connect(ValidateNPCEvent)
end

-- Run NPC manager initialization
Initialize()