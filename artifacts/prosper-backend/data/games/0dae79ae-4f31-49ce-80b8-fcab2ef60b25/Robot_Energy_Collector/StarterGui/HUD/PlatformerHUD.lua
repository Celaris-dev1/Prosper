local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage.Config)

local PlatformerHUD = {}

PlatformerHUD.Health = Instance.new("TextLabel")
PlatformerHUD.Health.Name = "Health"
PlatformerHUD.Health.Parent = game.StarterGui.ScreenGui
PlatformerHUD.Health.BackgroundColor3 = Config.hud_bg
PlatformerHUD.Health.Text = "Health: 100"
PlatformerHUD.Health.Font = Enum.Font.Arial
PlatformerHUD.Health.FontSize = Enum.FontSize.Size18
PlatformerHUD.Health.TextColor3 = Config.hud_text

PlatformerHUD.Score = Instance.new("TextLabel")
PlatformerHUD.Score.Name = "Score"
PlatformerHUD.Score.Parent = game.StarterGui.ScreenGui
PlatformerHUD.Score.BackgroundColor3 = Config.hud_bg
PlatformerHUD.Score.Text = "Score: 0"
PlatformerHUD.Score.Font = Enum.Font.Arial
PlatformerHUD.Score.FontSize = Enum.FontSize.Size18
PlatformerHUD.Score.TextColor3 = Config.hud_text

PlatformerHUD.Level = Instance.new("TextLabel")
PlatformerHUD.Level.Name = "Level"
PlatformerHUD.Level.Parent = game.StarterGui.ScreenGui
PlatformerHUD.Level.BackgroundColor3 = Config.hud_bg
PlatformerHUD.Level.Text = "Level: 1"
PlatformerHUD.Level.Font = Enum.Font.Arial
PlatformerHUD.Level.FontSize = Enum.FontSize.Size18
PlatformerHUD.Level.TextColor3 = Config.hud_text

PlatformerHUD.Actions = Instance.new("TextLabel")
PlatformerHUD.Actions.Name = "Actions"
PlatformerHUD.Actions.Parent = game.StarterGui.ScreenGui
PlatformerHUD.Actions.BackgroundColor3 = Config.hud_bg
PlatformerHUD.Actions.Text = "Actions: Jump, Dash"
PlatformerHUD.Actions.Font = Enum.Font.Arial
PlatformerHUD.Actions.FontSize = Enum.FontSize.Size18
PlatformerHUD.Actions.TextColor3 = Config.hud_text

PlatformerHUD.Minimap = Instance.new("TextLabel")
PlatformerHUD.Minimap.Name = "Minimap"
PlatformerHUD.Minimap.Parent = game.StarterGui.ScreenGui
PlatformerHUD.Minimap.BackgroundColor3 = Config.hud_bg
PlatformerHUD.Minimap.Text = "Minimap"
PlatformerHUD.Minimap.Font = Enum.Font.Arial
PlatformerHUD.Minimap.FontSize = Enum.FontSize.Size18
PlatformerHUD.Minimap.TextColor3 = Config.hud_text

return PlatformerHUD