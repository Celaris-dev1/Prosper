"""
core/roblox_subscription_system.py
=====================================
Complete Roblox subscription infrastructure generator — Prosper v5.4.

Generates:
  - SubscriptionService.server.lua  (tier checks, feature flags, grace period)
  - SubscriptionClient.client.lua   (upgrade prompts, subscriber UI)
  - SubscriptionGate.server.lua     (area/zone access enforcement)
"""
from __future__ import annotations

import subprocess
import os
from typing import Optional
from dataclasses import dataclass, field


def _lint_luau_code(code: str, filename: str) -> Optional[str]:
    """Lints Luau code using luacheck if available."""
    if not os.getenv('PROSPER_BUILDER_ALLOW_EXEC', '0') == '1' and not os.getenv('ALL_LOW_EXEC', '0') == '1':
        return None # Linter requires external execution

    try:
        # Check if luacheck is installed (or a similar Luau linter)
        subprocess.run(['luacheck', '--version'], capture_output=True, check=True, timeout=5)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print(f'[WARNING] luacheck not found. Cannot lint {filename}. Please install luacheck for better code quality checks.')
        return None

    try:
        process = subprocess.run(
            ['luacheck', '-', '--formatter', 'plain'], # Lint from stdin
            input=code.encode('utf-8'),
            capture_output=True,
            check=False, # Don't raise on linting errors, just capture output
            timeout=10
        )
        if process.stdout:
            # luacheck outputs warnings/errors to stdout
            return process.stdout.decode('utf-8')
        if process.stderr:
            # For actual execution errors (e.g., invalid arguments), not linting issues
            print(f'[ERROR] luacheck stderr for {filename}: {process.stderr.decode("utf-8")}')
        return None
    except Exception as e:
        print(f'[ERROR] Failed to run luacheck on {filename}: {e}')
        return None
from typing import Dict, List, Optional


@dataclass
class SubscriptionTier:
    tier_id: str
    name: str
    monthly_robux_price: int
    perks: List[str] = field(default_factory=list)
    feature_flags: Dict[str, bool] = field(default_factory=dict)
    content_areas: List[str] = field(default_factory=list)
    grace_period_days: int = 7


@dataclass
class SubscriptionSpec:
    tiers: List[SubscriptionTier] = field(default_factory=list)
    subscriber_only_areas: List[str] = field(default_factory=list)
    show_upgrade_prompts: bool = True
    check_on_join: bool = True


def default_subscription_spec() -> SubscriptionSpec:
    return SubscriptionSpec(
        tiers=[
            SubscriptionTier(
                "bronze", "Bronze", 99,
                perks=["Subscriber badge", "10% bonus XP", "Bronze chat color"],
                feature_flags={"bonus_xp": True, "chat_color": True},
                content_areas=[],
            ),
            SubscriptionTier(
                "silver", "Silver", 199,
                perks=["Silver badge", "20% bonus XP", "Silver chat color", "Exclusive emote"],
                feature_flags={"bonus_xp": True, "chat_color": True, "exclusive_emote": True},
                content_areas=["SilverLounge"],
            ),
            SubscriptionTier(
                "gold", "Gold", 299,
                perks=["Gold badge", "35% bonus XP", "Gold chat color", "All emotes", "Exclusive area"],
                feature_flags={"bonus_xp": True, "chat_color": True, "exclusive_emote": True, "exclusive_area": True},
                content_areas=["SilverLounge", "GoldVault"],
            ),
        ],
        subscriber_only_areas=["SilverLounge", "GoldVault"],
        show_upgrade_prompts=True,
    )


def generate_subscription_service(spec: SubscriptionSpec) -> str:
    tier_defs = "\n".join(
        f'\t{{id="{t.tier_id}", name="{t.name}", price={t.monthly_robux_price}, '
        f'graceDays={t.grace_period_days}}},'
        for t in spec.tiers
    )
    tier_checks = "\n\n".join(
        f'\t-- {t.name} ({t.monthly_robux_price} R$/mo)\n'
        f'\tdo\n'
        f'\t\tlocal ok, res = pcall(function()\n'
        f'\t\t\treturn mktplace:GetUserSubscriptionStatusAsync(player, "{t.tier_id}")\n'
        f'\t\tend)\n'
        f'\t\tif ok and res and res.IsSubscribed then\n'
        f'\t\t\tsubData["{t.tier_id}"] = true\n'
        f'\t\t\tsubData._highest = subData._highest or "{t.tier_id}"\n'
        f'\t\tend\n'
        f'\t\t-- Grace period: keep access for graceDays after lapse\n'
        f'\t\tif ok and res and not res.IsSubscribed and res.Expired then\n'
        f'\t\t\tlocal expiredAgo = (os.time() - (res.ExpirationTime or 0))\n'
        f'\t\t\tif expiredAgo < ({t.grace_period_days} * 86400) then\n'
        f'\t\t\t\tsubData["{t.tier_id}_grace"] = true\n'
        f'\t\t\t\tprint("[Subscription] Grace period active for", player.Name, "— {t.name}")\n'
        f'\t\t\tend\n'
        f'\t\tend\n'
        f'\tend'
        for t in spec.tiers
    )
    flag_grants = ""
    if any(t.feature_flags for t in spec.tiers):
        flag_grants = """
local function applyFeatureFlags(player)
\tlocal sub = _subscriptionData[player.UserId] or {}
\tlocal flags = {}
\t-- Accumulate flags from all active tiers (highest wins)
\tfor _, tier in ipairs(SUBSCRIPTION_TIERS) do
\t\tif sub[tier.id] or sub[tier.id .. "_grace"] then
\t\t\t-- Apply tier-specific flags via your game's systems
\t\t\tprint("[Subscription] Applying flags for", tier.name, "->", player.Name)
\t\tend
\tend
end
"""

    return f"""-- SubscriptionService.server.lua
-- Generated by Prosper v5.4

local Players            = game:GetService("Players")
local MarketplaceService = game:GetService("MarketplaceService")
local ReplicatedStorage  = game:GetService("ReplicatedStorage")
local mktplace           = MarketplaceService

local SUBSCRIPTION_TIERS = {{
{tier_defs}
}}

local Remotes = ReplicatedStorage:WaitForChild("Remotes", 10)
local function getOrCreate(name, class)
\tlocal r = Remotes:FindFirstChild(name)
\tif not r then r = Instance.new(class) r.Name = name r.Parent = Remotes end
\treturn r
end
local remote_CheckSub    = getOrCreate("CheckSubscription",    "RemoteFunction")
local remote_GetAllSubs  = getOrCreate("GetAllSubscriptions",  "RemoteFunction")
local remote_SubStatus   = getOrCreate("SubscriptionStatus",   "RemoteEvent")

local _subscriptionData = {{}}   -- [userId] -> {{tierId: bool}}

-- ── Load subscription status on join ─────────────────────────────────────────
local function loadSubscriptions(player)
\tlocal subData = {{}}
{tier_checks}
\t_subscriptionData[player.UserId] = subData
\t-- Notify client
\ttask.defer(function()
\t\tif player and player.Parent then
\t\t\tremote_SubStatus:FireClient(player, subData)
\t\tend
\tend)
\treturn subData
end
{flag_grants}

Players.PlayerAdded:Connect(function(player)
\ttask.spawn(function()
\t\tloadSubscriptions(player)
\t\tapplyFeatureFlags(player)
\tend)
end)

Players.PlayerRemoving:Connect(function(player)
\t_subscriptionData[player.UserId] = nil
end)

-- ── Remote handlers ───────────────────────────────────────────────────────────
remote_CheckSub.OnServerInvoke = function(player, tierId)
\tlocal data = _subscriptionData[player.UserId] or {{}}
\treturn data[tierId] or data[tierId .. "_grace"] or false
end

remote_GetAllSubs.OnServerInvoke = function(player)
\treturn _subscriptionData[player.UserId] or {{}}
end

-- ── Public API ────────────────────────────────────────────────────────────────
local SubscriptionService = {{}}

function SubscriptionService:IsSubscribed(player, tierId)
\tlocal data = _subscriptionData[player.UserId] or {{}}
\treturn data[tierId] == true
end

function SubscriptionService:HasAccess(player, tierId)
\tlocal data = _subscriptionData[player.UserId] or {{}}
\treturn data[tierId] == true or data[tierId .. "_grace"] == true
end

function SubscriptionService:GetHighestTier(player)
\tlocal data = _subscriptionData[player.UserId] or {{}}
\treturn data._highest
end

function SubscriptionService:RefreshPlayer(player)
\treturn loadSubscriptions(player)
end

return SubscriptionService
"""


def generate_subscription_client(spec: SubscriptionSpec) -> str:
    tier_names = ', '.join(f'"{t.name}"' for t in spec.tiers)
    no_tiers_warning = """
    -- WARNING: No subscription tiers configured
    -- TIPS: Generate package with /subscription/generate
    -- THEN: Register product IDs in Creator Hub and replace placeholder values
    -- SEE: https://create.roblox.com/docs/monetization/subscriptions
    """

    # Add warning if tiers is empty
    if not spec.tiers:
        return "-- ERROR: No subscription tiers defined. \n\n" + no_tiers_warning

    
    tier_names = ", ".join(f'"{t.name}"' for t in spec.tiers)
    return f"""-- SubscriptionClient.client.lua
-- Generated by Prosper v5.4

local Players           = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Remotes    = ReplicatedStorage:WaitForChild("Remotes", 10)
local remote_CheckSub   = Remotes:WaitForChild("CheckSubscription",   5)
local remote_GetAllSubs = Remotes:WaitForChild("GetAllSubscriptions",  5)
local remote_SubStatus  = Remotes:WaitForChild("SubscriptionStatus",   5)

local TIER_NAMES = {{{tier_names}}}
local _localSubData = {{}}

local SubscriptionClient = {{}}

function SubscriptionClient:IsSubscribed(tierId)
\treturn _localSubData[tierId] == true
end

function SubscriptionClient:HasAccess(tierId)
\treturn _localSubData[tierId] == true or _localSubData[tierId .. "_grace"] == true
end

function SubscriptionClient:GetAllSubscriptions()
\treturn _localSubData
end

function SubscriptionClient:ShowUpgradePrompt(tierId)
\tlocal mktplace = game:GetService("MarketplaceService")
\t-- Opens the native Roblox subscription purchase UI
\tpcall(function()
\t\tmktplace:PromptSubscriptionPurchase(Players.LocalPlayer, tierId)
\tend)
end

-- Sync from server on join
if remote_SubStatus then
\tremote_SubStatus.OnClientEvent:Connect(function(data)
\t\t_localSubData = data or {{}}
\tend)
end

return SubscriptionClient
"""


def generate_subscription_gate(spec: SubscriptionSpec) -> str:
    area_checks = "\n".join(
        f'\t\t\t\t"{area}",'
        for t in spec.tiers
        for area in t.content_areas
    )
    gated_areas_str = "\n".join(f'\t"{a}",' for a in spec.subscriber_only_areas)
    return f"""-- SubscriptionGate.server.lua
-- Generated by Prosper v5.4
-- Enforces subscriber-only area access.

local Players = game:GetService("Players")
local Workspace = game:GetService("Workspace")

-- Areas that require subscription to enter
local GATED_AREAS = {{
{gated_areas_str}
}}

local SubscriptionService  -- loaded lazily from ServerScriptService

local function getSubService()
\tif not SubscriptionService then
\t\tlocal ss = game.ServerScriptService:FindFirstChild("SubscriptionService")
\t\tif ss then SubscriptionService = require(ss) end
\tend
\treturn SubscriptionService
end

local function areaNameFromPart(part)
\tlocal model = part:FindFirstAncestorOfClass("Model")
\treturn model and model.Name or ""
end

local function isGatedArea(areaName)
\tfor _, name in ipairs(GATED_AREAS) do
\t\tif name == areaName then return true end
\tend
\treturn false
end

local function hasSubscriberAccess(player, areaName)
\tlocal svc = getSubService()
\tif not svc then return false end
\t-- Check if any tier grants access to this area
\tfor _, tier in ipairs({{"bronze", "silver", "gold"}}) do
\t\tif svc:HasAccess(player, tier) then
\t\t\treturn true  -- any active subscriber gets base access; refine per area if needed
\t\tend
\tend
\treturn false
end

-- Touch detection on gated zones
local function setupGate(zonePart)
\tzonePart.Touched:Connect(function(hit)
\t\t\t\tchar.HumanoidRootPart.CFrame = CFrame.new(0, 5, 0)
\t\t\t\tprint("[SubscriptionGate] Blocked", player.Name, "from", area)
\t\t\tend
\t\tend
\tend)
end

-- Find and gate all zone triggers in workspace
local function scanForGates()
\tfor _, obj in ipairs(Workspace:GetDescendants()) do
\t\tif obj:IsA("BasePart") and obj.Name:find("GateTrigger") then
\t\t\tsetupGate(obj)
\t\tend
\tend
end

task.defer(scanForGates)
Workspace.DescendantAdded:Connect(function(obj)
\tif obj:IsA("BasePart") and obj.Name:find("GateTrigger") then
\t\tsetupGate(obj)
\tend
end)

print("[SubscriptionGate] Active — gated areas:", #GATED_AREAS)
"""


def generate_subscription_files(spec: SubscriptionSpec) -> dict:
    return {
        "ServerScriptService/SubscriptionService.server.lua":
            generate_subscription_service(spec),
        "StarterPlayerScripts/SubscriptionClient.client.lua":
            generate_subscription_client(spec),
        "ServerScriptService/SubscriptionGate.server.lua":
            generate_subscription_gate(spec),
    }
