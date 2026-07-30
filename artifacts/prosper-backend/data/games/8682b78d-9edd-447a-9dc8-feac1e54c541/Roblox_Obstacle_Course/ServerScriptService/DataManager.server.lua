-- ServerScriptService/DataManager.server.lua

-- Import required modules
local DataStoreService = game:GetService("DataStoreService")

-- Define the DataManager class
local DataManager = {}
DataManager.__index = DataManager

-- Initialize the DataManager instance
local instance = setmetatable({}, DataManager)

-- Function to get a player's data store
function instance:GetPlayerDataStore(playerId)
    -- Get the player's data store
    local dataStore = DataStoreService:GetDataStore("player_data")
    
    -- Return the player's data store
    return dataStore:GetAsync("player_" .. playerId)
end

-- Function to save data to a player's data store
function instance:SetAsync(playerId, key, value)
    -- Get the player's data store
    local dataStore = DataStoreService:GetDataStore("player_data")
    
    -- Save the data to the data store
    dataStore:SetAsync("player_" .. playerId .. "/" .. key, value)
end

-- Function to load data from a player's data store
function instance:GetAsync(playerId, key)
    -- Get the player's data store
    local dataStore = DataStoreService:GetDataStore("player_data")
    
    -- Load the data from the data store
    local value = dataStore:GetAsync("player_" .. playerId .. "/" .. key)
    
    -- Return the loaded data
    return value
end

-- Return the DataManager instance
return instance