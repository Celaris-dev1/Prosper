local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Players = game:GetService("Players")
local UserInputService = game:GetService("UserInputService")

local function updateCrosshair(player)
    local crosshair = player.PlayerGui.Crosshair
    local camera = player.Character:WaitForChild("Camera")
    local mousePosition = UserInputService:GetMouseLocation()
    local raycast = camera:Raycast(mousePosition, camera.CFrame.LookVector)
    if raycast then
        crosshair.Frame.Position = UDim2.new(0, raycast.Position.X, 0, raycast.Position.Y)
    end
end

local function onPlayerJoin(player)
    updateCrosshair(player)
end

local function onPlayerLeave(player)
    player.PlayerGui.Crosshair:Destroy()
end

game.Players.PlayerAdded:Connect(onPlayerJoin)
game.Players.PlayerRemoving:Connect(onPlayerLeave)