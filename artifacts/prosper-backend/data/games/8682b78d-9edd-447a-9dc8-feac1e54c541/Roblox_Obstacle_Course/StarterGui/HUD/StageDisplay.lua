-- StarterGui/HUD/StageDisplay.lua

-- Import required modules
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage:WaitForChild("Modules"):WaitForChild("Config"))

-- Define the StageDisplay class
local StageDisplay = {}
StageDisplay.__index = StageDisplay

-- Initialize the StageDisplay instance
local instance = setmetatable({}, StageDisplay)

-- Function to draw the stage display
function instance:Draw()
    -- Get the current stage
    local currentStage = game.Players.LocalPlayer.PlayerGui.StageDisplay.CurrentStage
    
    -- Draw the stage display
    local stageDisplay = Instance.new("TextLabel")
    stageDisplay.Name = "StageDisplay"
    stageDisplay.Parent = game.Players.LocalPlayer.PlayerGui.StageDisplay
    stageDisplay.BackgroundColor3 = Color3.new(1, 1, 1)
    stageDisplay.BackgroundTransparency = 0.5
    stageDisplay.BorderColor3 = Color3.new(0, 0, 0)
    stageDisplay.BorderSizePixel = 1
    stageDisplay.Position = UDim2.new(0, 0, 0, 0)
    stageDisplay.Size = UDim2.new(0, 200, 0, 50)
    stageDisplay.Font = Enum.Font.Arial
    stageDisplay.FontSize = Enum.FontSize.Size18
    stageDisplay.Text = "Stage " .. currentStage
    stageDisplay.TextColor3 = Color3.new(0, 0, 0)
    stageDisplay.TextTransparency = 1
    stageDisplay.TextWrapped = true
    
    -- Draw the timer display
    local timerDisplay = Instance.new("TextLabel")
    timerDisplay.Name = "TimerDisplay"
    timerDisplay.Parent = game.Players.LocalPlayer.PlayerGui.StageDisplay
    timerDisplay.BackgroundColor3 = Color3.new(1, 1, 1)
    timerDisplay.BackgroundTransparency = 0.5
    timerDisplay.BorderColor3 = Color3.new(0, 0, 0)
    timerDisplay.BorderSizePixel = 1
    timerDisplay.Position = UDim2.new(0, 0, 0, 60)
    timerDisplay.Size = UDim2.new(0, 200, 0, 50)
    timerDisplay.Font = Enum.Font.Arial
    timerDisplay.FontSize = Enum.FontSize.Size18
    timerDisplay.Text = "Time: 0"
    timerDisplay.TextColor3 = Color3.new(0, 0, 0)
    timerDisplay.TextTransparency = 1
    timerDisplay.TextWrapped = true
    
    -- Update the timer display
    local function UpdateTimerDisplay()
        -- Get the current time
        local currentTime = game.Players.LocalPlayer.PlayerGui.StageDisplay.TimerDisplay.Text
        
        -- Update the timer display
        game.Players.LocalPlayer.PlayerGui.StageDisplay.TimerDisplay.Text = "Time: " .. currentTime + 1
    end
    
    -- Run the UpdateTimerDisplay function every second
    game:GetService("RunService").RenderStepped:Connect(UpdateTimerDisplay)
end

-- Return the StageDisplay instance
return instance