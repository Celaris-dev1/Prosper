-- Server-side data manager for Realm Walker Chronicles
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")
local DataStores = game:GetService("DataStores")
local RunService = game:GetService("RunService")

-- Load config and item catalog
local Config = require(ReplicatedStorage.Modules.Config)
local ItemCatalog = require(ReplicatedStorage.Modules.ItemCatalog)

-- Initialize data manager
local function Initialize()
    -- Create DataStore
    local DataStore = DataStores:Get("RealmWalkerChronicles")

    -- BindToClose handler for DataStore
    local function BindToClose()
        DataStore:Save()
    end

    -- Connect BindToClose handler
    Players.PlayerRemoving:Connect(BindToClose)
    game:GetService("BindableEvent"):Get("BindToClose"):Connect(BindToClose)

    -- Load DataStore
    DataStore:Load()
end

-- Run data manager initialization
Initialize()