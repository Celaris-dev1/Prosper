-- LocalMain client script
-- Client init, input handling, camera setup

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage.Modules.Config)
local PlayerData = require(ReplicatedStorage.Modules.PlayerData)
local gameEvents = game:GetService("ReplicatedStorage"):WaitForChild("Remotes"):WaitForChild("GameEvents")

-- Initialize player data
PlayerData.score = 0
PlayerData.kills = 0

-- Set up camera
game.Workspace.CurrentCamera.FieldOfView = 60

-- Set up input handling
game:GetService("UserInputService").InputBegan:Connect(function(input)
    -- Handle input
    if input.KeyCode == Enum.KeyCode.Space then
        -- Start next round
        gameEvents:FireServer()
    end
end)

-- Set up game state display
local healthBar = game.StarterGui.HUD.HealthBar
local scoreDisplay = game.StarterGui.HUD.ScoreDisplay
local waveDisplay = game.StarterGui.HUD.WaveDisplay

-- Update game state display
while true do
    -- Update health bar
    healthBar.Text = "Health: " .. PlayerData.kills
    -- Update score display
    scoreDisplay.Text = "Score: " .. PlayerData.score
    -- Update wave display
    waveDisplay.Text = "Wave: " .. Config.wave
    -- Wait for frame
    task.wait()
end