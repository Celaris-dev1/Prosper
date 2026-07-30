local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage:WaitForChild("Modules"):WaitForChild("Config"))
local ObbyEvents = require(ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("ObbyEvents"))

local StageDisplay = script.Parent
local StageText = StageDisplay:WaitForChild("StageText")
local StageCounter = StageDisplay:WaitForChild("StageCounter")
local TimerText = StageDisplay:WaitForChild("TimerText")
local LivesText = StageDisplay:WaitForChild("LivesText")

local function updateStage()
    local stage = ObbyEvents.stageEvent:GetPlayerOwner().Value
    StageText.Text = "Stage " .. stage
    StageCounter.Text = "Stage " .. stage .. "/" .. Config.stageCount
end

local function updateTimer()
    local timeLeft = Config.timeLimit - (game:GetService("Game").GetTime() - game:GetService("Game").GetTime())
    TimerText.Text = "Time: " .. math.floor(timeLeft)
end

local function updateLives()
    local lives = game.Players.LocalPlayer.Character:WaitForChild("Humanoid").MaxHealth
    LivesText.Text = "Lives: " .. lives
end

ObbyEvents.stageEvent.OnClientEvent:Connect(updateStage)
updateStage()

game:GetService("RunService").RenderStepped:Connect(function()
    updateTimer()
    updateLives()
end)