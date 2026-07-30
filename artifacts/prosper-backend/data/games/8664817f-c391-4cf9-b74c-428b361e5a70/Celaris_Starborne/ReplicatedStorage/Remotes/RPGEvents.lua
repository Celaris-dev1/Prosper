--!strict
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local RPGEvents = Instance.new("Folder")
RPGEvents.Name = "RPGEvents"

local CombatFolder = Instance.new("Folder")
CombatFolder.Name = "Combat"
local CombatEvent = Instance.new("RemoteEvent")
CombatEvent.Name = "OnServerEvent"
CombatEvent.Parent = CombatFolder

local QuestFolder = Instance.new("Folder")
QuestFolder.Name = "Quest"
local QuestEvent = Instance.new("RemoteEvent")
QuestEvent.Name = "OnServerEvent"
QuestEvent.Parent = QuestFolder

local NPCFolder = Instance.new("Folder")
NPCFolder.Name = "NPC"
local NPCEvent = Instance.new("RemoteEvent")
NPCEvent.Name = "OnServerEvent"
NPCEvent.Parent = NPCFolder

local InvFolder = Instance.new("Folder")
InvFolder.Name = "Inventory"
local InvEvent = Instance.new("RemoteEvent")
InvEvent.Name = "OnServerEvent"
InvEvent.Parent = InvFolder

RPGEvents:AddChild(CombatFolder)
RPGEvents:AddChild(QuestFolder)
RPGEvents:AddChild(NPCFolder)
RPGEvents:AddChild(InvFolder)

RPGEvents.Parent = ReplicatedStorage

print("RPGEvents created.")