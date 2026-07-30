--!strict
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local MPEvents = Instance.new("Folder")
MPEvents.Name = "MPEvents"

local PartyFolder = Instance.new("Folder")
PartyFolder.Name = "Party"
local PartyEvent = Instance.new("RemoteEvent")
PartyEvent.Name = "OnServerEvent"
PartyEvent.Parent = PartyFolder

local TradeFolder = Instance.new("Folder")
TradeFolder.Name = "Trade"
local TradeEvent = Instance.new("RemoteEvent")
TradeEvent.Name = "OnServerEvent"
TradeEvent.Parent = TradeFolder

MPEvents:AddChild(PartyFolder)
MPEvents:AddChild(TradeFolder)

MPEvents.Parent = ReplicatedStorage

print("MPEvents created.")