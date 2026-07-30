local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local function updateHealthBar(player)
    local healthBar = player.PlayerGui.HealthBar
    local health = player.Character.Humanoid.Health
    healthBar.Frame.Bar.Size = UDim2.new(health / 100, 0, 0, 20)
end

local function onPlayerJoin(player)
    updateHealthBar(player)
end

local function onPlayerLeave(player)
    player.PlayerGui.HealthBar:Destroy()
end

game.Players.PlayerAdded:Connect(onPlayerJoin)
game.Players.PlayerRemoving:Connect(onPlayerLeave)

local function onHealthChanged(player)
    updateHealthBar(player)
end

player.Character.Humanoid.HealthChanged:Connect(onHealthChanged)