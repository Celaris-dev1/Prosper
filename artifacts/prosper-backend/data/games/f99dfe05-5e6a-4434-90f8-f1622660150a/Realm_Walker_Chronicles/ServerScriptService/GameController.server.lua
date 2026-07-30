-- Server-side game controller for Realm Walker Chronicles
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")
local DataStores = game:GetService("DataStores")
local MarketplaceService = game:GetService("MarketplaceService")
local RunService = game:GetService("RunService")

-- Load config and item catalog
local Config = require(ReplicatedStorage.Modules.Config)
local ItemCatalog = require(ReplicatedStorage.Modules.ItemCatalog)

-- Initialize DataStore
local DataStore = DataStores:Get("RealmWalkerChronicles")

-- BindToClose handler for DataStore
local function BindToClose()
    DataStore:Save()
end

-- ProcessReceipt handler for MarketplaceService
local function ProcessReceipt(receipt)
    if receipt.ProductId == "RealmWalkerChroniclesGamePass" then
        -- Grant VIP server access
        local player = Players:GetPlayerByUserId(receipt.UserOwnerId)
        if player then
            player.Character:WaitForChild("VIPAccess"):Destroy()
        end
    end
    return true
end

MarketplaceService.ProcessReceipt = ProcessReceipt

-- Main server initialization
local function Initialize()
    -- BindToClose handler
    Players.PlayerRemoving:Connect(BindToClose)
    game:GetService("BindableEvent"):Get("BindToClose"):Connect(BindToClose)

    -- Initialize DataStore
    DataStore:Load()
end

-- Run server initialization
Initialize()