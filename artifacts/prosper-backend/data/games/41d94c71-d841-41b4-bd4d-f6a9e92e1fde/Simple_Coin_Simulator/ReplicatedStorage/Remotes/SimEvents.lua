-- RemoteEvents for client-server communication
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SimEvents = Instance.new("Folder")
SimEvents.Name = "SimEvents"
SimEvents.Parent = ReplicatedStorage

-- Create RemoteEvents
local events = {
    ["CoinUpdate"] = Instance.new("RemoteEvent"),
    ["UpgradePurchase"] = Instance.new("RemoteFunction"),
    ["PetEquip"] = Instance.new("RemoteFunction"),
    ["PetUnlock"] = Instance.new("RemoteFunction"),
    ["RebirthRequest"] = Instance.new("RemoteFunction"),
    ["ShopOpen"] = Instance.new("RemoteEvent"),
    ["HUDUpdate"] = Instance.new("RemoteEvent"),
    ["PlayerDataLoad"] = Instance.new("RemoteFunction"),
    ["DataSave"] = Instance.new("RemoteEvent")
}

for eventName, event in pairs(events) do
    event.Name = eventName
    event.Parent = SimEvents
end

return SimEvents