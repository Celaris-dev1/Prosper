-- Client-side simulation loop and interaction
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")
local RunService = game:GetService("RunService")
local SimEvents = require(ReplicatedStorage.Remotes.SimEvents)
local Config = require(ReplicatedStorage.Modules.Config)

local player = Players.LocalPlayer
local mouse = player:GetMouse()
local ui = script.Parent:WaitForChild("SimHUD")
local shopUI = script.Parent:WaitForChild("ShopGui"):WaitForChild("ShopUI")

-- Local state
local localData = {
    coins = 0,
    totalCoins = 0,
    rebirths = 0,
    multiplier = 1.0,
    upgrades = {},
    pets = {},
    equippedPet = nil,
    petSlots = 1,
    vipActive = false
}

-- UI References
local coinLabel = ui:FindFirstChild("CoinCounter")
local rebirthButton = ui:FindFirstChild("RebirthButton")
local petDisplay = ui:FindFirstChild("PetDisplay")
local multiplierLabel = ui:FindFirstChild("MultiplierDisplay")

-- Auto collect visual effect
local coinParticles = Instance.new("ParticleEmitter")
coinParticles.Color = ColorSequence.new(Color3.fromRGB(255, 215, 0))
coinParticles.Size = NumberSequence.new(0.5)
coinParticles.Speed = NumberSequence.new(1, 2)
coinParticles.Lifetime = NumberRange.new(0.5, 1)
coinParticles.Rate = 10
coinParticles.Transparency = NumberSequence.new(1, 0)
coinParticles.VelocitySpread = 90
coinParticles.Parent = workspace

function updateUI()
    if coinLabel then
        coinLabel.Text = string.format("%d", math.floor(localData.coins))
    end
    
    if multiplierLabel then
        multiplierLabel.Text = string.format("x%.2f", localData.multiplier)
    end
    
    if rebirthButton then
        local canRebirth = checkRebirthEligibility()
        rebirthButton.Enabled = canRebirth
        rebirthButton.Text = canRebirth and "Rebirth" or "Need more coins"
    end
end

function checkRebirthEligibility()
    -- Simplified check - actual logic in server
    return localData.coins >= 10000
end

function openShop()
    if shopUI then
        shopUI.Visible = not shopUI.Visible
    end
end

-- Remote Event Connections
SimEvents.CoinUpdate.OnClientEvent:Connect(function(data)
    localData.coins = data.coins
    localData.totalCoins = data.totalCoins
    localData.rebirths = data.rebirths
    localData.multiplier = data.multiplier
    updateUI()
end)

SimEvents.HUDUpdate.OnClientEvent:Connect(function(data)
    localData.upgrades = data.upgrades or {}
    localData.pets = data.pets or {}
    localData.equippedPet = data.equippedPet
    localData.petSlots = data.petSlots
    localData.vipActive = data.vipActive or false
    updateUI()
end)

-- Input handling
UserInputService.InputBegan:Connect(function(input, gameProcessed)
    if gameProcessed then return end
    
    if input.KeyCode == Enum.KeyCode.E then
        openShop()
    elseif input.KeyCode == Enum.KeyCode.B then
        -- Toggle rebirth prompt
        if check