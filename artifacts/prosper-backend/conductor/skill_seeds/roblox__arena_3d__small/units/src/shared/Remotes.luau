--!strict
-- The two RemoteEvents. The server creates them; the client waits for them. Clients only ever send
-- intent (a direction); the server owns position, health, damage and score.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

export type Remotes = { Fire: RemoteEvent, State: RemoteEvent }

local function get(name: string): RemoteEvent
	local found = ReplicatedStorage:FindFirstChild(name)
	if found and found:IsA("RemoteEvent") then
		return found
	end
	if RunService:IsServer() then
		local remote = Instance.new("RemoteEvent")
		remote.Name = name
		remote.Parent = ReplicatedStorage
		return remote
	end
	return ReplicatedStorage:WaitForChild(name) :: RemoteEvent
end

return {
	Fire = get("IonFire"),
	State = get("IonState"),
} :: Remotes
