-- UIUtils.lua
-- Utility functions for creating and styling UI elements.

local UIUtils = {}

local TweenService = game:GetService("TweenService")

-- Default theme colors
UIUtils.Theme = {
	Background = Color3.fromRGB(30, 30, 40),
	Primary = Color3.fromRGB(0, 150, 255),
	Secondary = Color3.fromRGB(255, 170, 0),
	Text = Color3.fromRGB(255, 255, 255),
	Danger = Color3.fromRGB(255, 50, 50),
	Success = Color3.fromRGB(50, 255, 50),
}

-- Creates a basic frame with common properties
function UIUtils.CreateFrame(parent: Instance, size: UDim2, position: UDim2, backgroundTransparency: number?)
	local frame = Instance.new("Frame")
	frame.Size = size
	frame.Position = position
	frame.BackgroundColor3 = UIUtils.Theme.Background
	frame.BackgroundTransparency = backgroundTransparency or 0
	frame.BorderSizePixel = 0
	frame.Parent = parent
	return frame
end

-- Creates a text label with styling
function UIUtils.CreateLabel(parent: Instance, text: string, size: UDim2, position: UDim2, fontSize: number?, color: Color3?)
	local label = Instance.new("TextLabel")
	label.Size = size
	label.Position = position
	label.BackgroundTransparency = 1
	label.Text = text
	label.TextColor3 = color or UIUtils.Theme.Text
	label.TextScaled = true
	label.Font = Enum.Font.GothamBold
	label.FontSize = fontSize or 24
	label.Parent = parent
	return label
end

-- Creates a button with hover effect
function UIUtils.CreateButton(parent: Instance, text: string, size: UDim2, position: UDim2, callback: () -> ())
	local button = Instance.new("TextButton")
	button.Size = size
	button.Position = position
	button.BackgroundColor3 = UIUtils.Theme.Primary
	button.Text = text
	button.TextColor3 = UIUtils.Theme.Text
	button.TextScaled = true
	button.Font = Enum.Font.GothamBold
	button.BorderSizePixel = 0
	button.AutoButtonColor = false
	button.Parent = parent

	-- Hover effect
	button.MouseEnter:Connect(function()
		TweenService:Create(button, TweenInfo.new(0.2), { BackgroundColor3 = UIUtils.Theme.Secondary }):Play()
	end)
	button.MouseLeave:Connect(function()
		TweenService:Create(button, TweenInfo.new(0.2), { BackgroundColor3 = UIUtils.Theme.Primary }):Play()
	end)

	button.Activated:Connect(function()
		if callback then
			callback()
		end
	end)

	return button
end

-- Creates a progress bar (for health, etc.)
function UIUtils.CreateProgressBar(parent: Instance, size: UDim2, position: UDim2, fillColor: Color3?)
	local barFrame = UIUtils.CreateFrame(parent, size, position, 0.5)
	local fill = Instance.new("Frame")
	fill.Size = UDim2.new(1, 0, 1, 0)
	fill.BackgroundColor3 = fillColor or UIUtils.Theme.Success
	fill.BorderSizePixel = 0
	fill.Parent = barFrame
	return barFrame, fill
end

-- Updates a progress bar fill based on a ratio (0-1)
function UIUtils.UpdateProgressBar(fill: Frame, ratio: number)
	ratio = math.clamp(ratio, 0, 1)
	fill.Size = UDim2.new(ratio, 0, 1, 0)
end

-- Formats a number with commas (e.g., 1,234,567)
function UIUtils.FormatNumber(value: number)
	local formatted = tostring(value)
	local result = ""
	local count = 0
	for i = #formatted, 1, -1 do
		result = formatted:sub(i, i) .. result
		count = count + 1
		if count % 3 == 0 and i > 1 then
			result = "," .. result
		end
	end
	return result
end

return UIUtils