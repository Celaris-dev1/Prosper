"""
core/roblox_monetization_manager.py
=====================================
Six-channel Roblox monetization scaffold — Prosper v5.4.

Channels:
  1. GAMEPASS          — MarketplaceService:PromptGamePassPurchase
  2. DEVELOPER_PRODUCT — ProcessReceipt one-time grants
  3. SUBSCRIPTION      — GetUserSubscriptionStatusAsync + tier gating
  4. REWARDED_AD       — AdService:ShowRewardedVideo + cooldown
  5. IMMERSIVE_AD      — AdService banner/interstitial + frequency cap
  6. AVATAR_ITEM       — AvatarEditorService + UGC ownership
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from typing import Dict, List, Optional, Optional
import os
import subprocess


def _lint_luau_code(code: str, filename: str) -> Optional[str]:
    """Lints Luau code using luacheck if available."""
    if not os.getenv("PROSPER_BUILDER_ALLOW_EXEC", "0") == "1":
        return None # Linter requires external execution

    try:
        # Check if luacheck is installed (or a similar Luau linter)
        subprocess.run(['luacheck', '--version'], capture_output=True, check=True, timeout=5)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print(f"[WARNING] luacheck not found. Cannot lint {filename}. Please install luacheck for better code quality checks.")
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
            print(f"[ERROR] luacheck stderr for {filename}: {process.stderr.decode('utf-8')}")
        return None
    except Exception as e:
        print(f"[ERROR] Failed to run luacheck on {filename}: {e}")
        return None


class MonetizationChannel(str, Enum):
    GAMEPASS          = "GAMEPASS"
    DEVELOPER_PRODUCT = "DEVELOPER_PRODUCT"
    SUBSCRIPTION      = "SUBSCRIPTION"
    REWARDED_AD       = "REWARDED_AD"
    IMMERSIVE_AD      = "IMMERSIVE_AD"
    AVATAR_ITEM       = "AVATAR_ITEM"


@dataclass
class GamepassDef:
    pass_id: int
    name: str
    price_robux: int
    description: str = ""
    perks: List[str] = field(default_factory=list)


@dataclass
class ProductDef:
    product_id: int
    name: str
    price_robux: int
    description: str = ""
    grant: str = "currency"  # currency | item | boost


@dataclass
class SubscriptionTierDef:
    tier_id: str
    name: str
    monthly_robux_price: int
    perks: List[str] = field(default_factory=list)
    feature_flags: Dict[str, bool] = field(default_factory=dict)


@dataclass
class MonetizationSpec:
    channels: List[MonetizationChannel] = field(default_factory=list)
    gamepasses: List[GamepassDef] = field(default_factory=list)
    products: List[ProductDef] = field(default_factory=list)
    subscription_tiers: List[SubscriptionTierDef] = field(default_factory=list)
    avatar_item_ids: List[int] = field(default_factory=list)
    rewarded_ad_cooldown_seconds: int = 300
    immersive_ad_frequency_cap: int = 3


def monetization_spec_from_gdd(gdd_dict: dict) -> "MonetizationSpec":
    """Parse a GDD/spec dict into a MonetizationSpec."""
    spec = MonetizationSpec()
    mon = gdd_dict.get("monetization", {})

    channels_raw = mon.get("channels", ["GAMEPASS", "DEVELOPER_PRODUCT"])
    spec.channels = [MonetizationChannel(c) for c in channels_raw
                     if c in MonetizationChannel._value2member_map_]

    for gp in mon.get("gamepasses", []):
        spec.gamepasses.append(GamepassDef(
            pass_id=gp.get("id", 0),
            name=gp.get("name", "VIP"),
            price_robux=gp.get("price", 100),
            description=gp.get("description", ""),
            perks=gp.get("perks", []),
        ))
    if not spec.gamepasses and MonetizationChannel.GAMEPASS in spec.channels:
        spec.gamepasses.append(
            GamepassDef(0, "VIP Pass", 100, "Unlock VIP perks",
                        ["2x rewards", "VIP chat tag", "Exclusive area access"])
        )

    for pr in mon.get("products", []):
        spec.products.append(ProductDef(
            product_id=pr.get("id", 0),
            name=pr.get("name", "Coin Bundle"),
            price_robux=pr.get("price", 25),
            grant=pr.get("grant", "currency"),
        ))
    if not spec.products and MonetizationChannel.DEVELOPER_PRODUCT in spec.channels:
        spec.products.extend([
            ProductDef(0, "100 Coins", 25, "100 in-game coins", "currency"),
            ProductDef(0, "500 Coins", 100, "500 in-game coins + bonus", "currency"),
        ])

    for tier in mon.get("subscription_tiers", []):
        spec.subscription_tiers.append(SubscriptionTierDef(
            tier_id=tier.get("id", "bronze"),
            name=tier.get("name", "Bronze"),
            monthly_robux_price=tier.get("price", 99),
            perks=tier.get("perks", []),
            feature_flags=tier.get("feature_flags", {}),
        ))
    if not spec.subscription_tiers and MonetizationChannel.SUBSCRIPTION in spec.channels:
        spec.subscription_tiers = [
            SubscriptionTierDef("bronze", "Bronze", 99,
                                ["Subscriber badge", "10% bonus XP"],
                                {"bonus_xp": True}),
            SubscriptionTierDef("gold", "Gold", 299,
                                ["Gold badge", "25% bonus XP", "Exclusive area"],
                                {"bonus_xp": True, "exclusive_area": True}),
        ]

    spec.avatar_item_ids = mon.get("avatar_item_ids", [])
    spec.rewarded_ad_cooldown_seconds = mon.get("rewarded_ad_cooldown_seconds", 300)
    spec.immersive_ad_frequency_cap = mon.get("immersive_ad_frequency_cap", 3)
    return spec


# ── Luau generators ───────────────────────────────────────────────────────────

def generate_monetization_service(spec: MonetizationSpec) -> str:
    gp_table = "\n".join(
        f"\t[{gp.pass_id}] = \"{gp.name}\"," for gp in spec.gamepasses
    ) or "\t-- No gamepasses configured"
    pr_table = "\n".join(
        f"\t[{pr.product_id}] = \"{pr.name}\"," for pr in spec.products
    ) or "\t-- No products configured"

    sub_section = ""
    if MonetizationChannel.SUBSCRIPTION in spec.channels and spec.subscription_tiers:
        tier_checks = "\n\n".join(
            f"\tlocal ok_{t.tier_id}, res_{t.tier_id} = pcall(function()\n"
            f"\t\treturn mktplace:GetUserSubscriptionStatusAsync(player, \"{t.tier_id}\")\n"
            f"\tend)\n"
            f"\tsubData[\"{t.tier_id}\"] = (ok_{t.tier_id} and res_{t.tier_id} and "
            f"res_{t.tier_id}.IsSubscribed) or false"
            for t in spec.subscription_tiers
        )
        sub_section = f"""
-- ── Subscriptions ────────────────────────────────────────────────────────────
local function loadSubscriptionStatus(player)
\tlocal subData = {{}}
{tier_checks}
\t_subscriptionCache[player.UserId] = subData
\treturn subData
end

remote_CheckSubscription.OnServerInvoke = function(player, tierId)
\tlocal cache = _subscriptionCache[player.UserId]
\tif not cache then cache = loadSubscriptionStatus(player) end
\treturn cache[tierId] or false
end

remote_GetAllSubscriptions.OnServerInvoke = function(player)
\tlocal cache = _subscriptionCache[player.UserId]
\tif not cache then cache = loadSubscriptionStatus(player) end
\treturn cache
end
"""

    rewarded_section = ""
    if MonetizationChannel.REWARDED_AD in spec.channels:
        rewarded_section = f"""
-- ── Rewarded Ads ─────────────────────────────────────────────────────────────
local AdService = game:GetService("AdService")
local _adCooldowns = {{}}
local AD_COOLDOWN = {spec.rewarded_ad_cooldown_seconds}
local AD_REWARD_CURRENCY = 50

local function canShowRewardedAd(player)
\tlocal last = _adCooldowns[player.UserId] or 0
\treturn (tick() - last) >= AD_COOLDOWN
end

local function grantAdReward(player)
\tlocal data = _playerData[player.UserId]
\tif data then
\t\tdata.currency = (data.currency or 0) + AD_REWARD_CURRENCY
\t\tprint("[Monetization] Rewarded ad payout:", AD_REWARD_CURRENCY, "to", player.Name)
\tend
end

remote_ShowRewardedAd.OnServerInvoke = function(player)
\tif not canShowRewardedAd(player) then
\t\treturn false, string.format("Cooldown: %.0fs remaining",
\t\t\tAD_COOLDOWN - (tick() - (_adCooldowns[player.UserId] or 0)))
\tend
\tlocal ok, err = pcall(function()
\t\tAdService:ShowRewardedVideoAsync(player)
\tend)
\tif ok then
\t\t_adCooldowns[player.UserId] = tick()
\t\tgrantAdReward(player)
\t\treturn true, "Reward granted"
\tend
\treturn false, tostring(err)
end
"""

    immersive_section = ""
    if MonetizationChannel.IMMERSIVE_AD in spec.channels:
        immersive_section = f"""
-- ── Immersive Ads ─────────────────────────────────────────────────────────────
local _immersiveAdCount = {{}}
local IMMERSIVE_AD_CAP = {spec.immersive_ad_frequency_cap}
local FIRST_AD_DELAY   = 30  -- seconds after join before first ad

Players.PlayerAdded:Connect(function(player)
\t_immersiveAdCount[player.UserId] = 0
\ttask.delay(FIRST_AD_DELAY, function()
\t\tif not player or not player.Parent then return end
\t\tif (_immersiveAdCount[player.UserId] or 0) < IMMERSIVE_AD_CAP then
\t\t\tlocal AdService = game:GetService("AdService")
\t\t\tpcall(function() AdService:ShowInterstitialAdAsync(player) end)
\t\t\t_immersiveAdCount[player.UserId] = (_immersiveAdCount[player.UserId] or 0) + 1
\t\tend
\tend)
end)
"""

    avatar_section = ""
    if MonetizationChannel.AVATAR_ITEM in spec.channels:
        item_ids_str = ", ".join(str(i) for i in spec.avatar_item_ids) if spec.avatar_item_ids else "-- replace with real asset IDs"
        avatar_section = f"""
-- ── Avatar Items ──────────────────────────────────────────────────────────────
local AvatarEditorService = game:GetService("AvatarEditorService")
local UGC_ITEM_IDS = {{{item_ids_str}}}

local function playerOwnsUGCItem(player, itemId)
\tlocal ok, result = pcall(function()
\t\treturn AvatarEditorService:GetInventoryAsync(
\t\t\tplayer, {{Enum.AvatarAssetType.Hat}})
\tend)
\tif not ok or not result then return false end
\tfor _, item in ipairs(result) do
\t\tif item.AssetId == itemId then return true end
\tend
\treturn false
end

remote_CheckAvatarItem.OnServerInvoke = function(player, itemId)
\treturn playerOwnsUGCItem(player, itemId)
end

remote_PromptUGCPurchase.OnServerEvent:Connect(function(player, itemId)
\tpcall(function()
\t\tAvatarEditorService:PromptCreateAvatarAsync(player)
\tend)
end)
"""

    channels_str = ", ".join(c.value for c in spec.channels)
    return f"""-- MonetizationService.server.lua
-- Generated by Prosper v5.4 — Six-Channel Monetization Scaffold
-- Active channels: {channels_str}

local Players            = game:GetService("Players")
local MarketplaceService = game:GetService("MarketplaceService")
local ReplicatedStorage  = game:GetService("ReplicatedStorage")
local mktplace           = MarketplaceService

-- ── Remote setup ──────────────────────────────────────────────────────────────
local Remotes = ReplicatedStorage:FindFirstChild("Remotes")
if not Remotes then
\tRemotes = Instance.new("Folder")
\tRemotes.Name = "Remotes"
\tRemotes.Parent = ReplicatedStorage
end

local function getOrCreate(name, class)
\tlocal r = Remotes:FindFirstChild(name)
\tif not r then
\t\tr = Instance.new(class)
\t\tr.Name = name
\t\tr.Parent = Remotes
\tend
\treturn r
end

local remote_PurchasePass      = getOrCreate("PurchasePass",      "RemoteEvent")
local remote_PurchaseProduct   = getOrCreate("PurchaseProduct",   "RemoteEvent")
local remote_ShowRewardedAd    = getOrCreate("ShowRewardedAd",    "RemoteFunction")
local remote_CheckSubscription = getOrCreate("CheckSubscription", "RemoteFunction")
local remote_GetAllSubscriptions = getOrCreate("GetAllSubscriptions", "RemoteFunction")
local remote_CheckAvatarItem   = getOrCreate("CheckAvatarItem",   "RemoteFunction")
local remote_PromptUGCPurchase = getOrCreate("PromptUGCPurchase", "RemoteEvent")

-- ── Tables ────────────────────────────────────────────────────────────────────
local GAMEPASS_IDS = {{
{gp_table}
}}

local PRODUCT_IDS = {{
{pr_table}
}}

-- ── Runtime state ─────────────────────────────────────────────────────────────
local _ownershipCache    = {{}}   -- [userId][passId] = bool
local _subscriptionCache = {{}}   -- [userId] = {{tierId: bool}}
local _playerData        = {{}}   -- lightweight currency cache

-- ── Ownership helpers ─────────────────────────────────────────────────────────
local function ownsGamepass(player, passId)
\tlocal uid = player.UserId
\t_ownershipCache[uid] = _ownershipCache[uid] or {{}}
\tif _ownershipCache[uid][passId] == nil then
\t\tlocal ok, owns = pcall(MarketplaceService.UserOwnsGamePassAsync,
\t\t\t\t\t\t\t   MarketplaceService, uid, passId)
\t\t_ownershipCache[uid][passId] = ok and owns or false
\tend
\treturn _ownershipCache[uid][passId]
end

-- ── ProcessReceipt ────────────────────────────────────────────────────────────
local function processReceipt(info)
\tlocal player = Players:GetPlayerByUserId(info.PlayerId)
\tif not player then return Enum.ProductPurchaseDecision.NotProcessedYet end

\tlocal productId = info.ProductId
\tlocal name = PRODUCT_IDS[productId] or ""

\tlocal ok = pcall(function()
\t\tlocal data = _playerData[player.UserId] or {{}}
\t\tlocal qty = tonumber(name:match("%d+")) or 100
\t\tif name:lower():find("coin") or name:lower():find("cash") or name:lower():find("gem") then
\t\t\tdata.currency = (data.currency or 0) + qty
\t\t\t_playerData[player.UserId] = data
\t\telseif name:lower():find("boost") then
\t\t\tdata.boost_expires = os.time() + 3600
\t\t\t_playerData[player.UserId] = data
\t\tend
\tend)

\treturn ok
\t\tand Enum.ProductPurchaseDecision.PurchaseGranted
\t\tor  Enum.ProductPurchaseDecision.NotProcessedYet
end
MarketplaceService.ProcessReceipt = processReceipt

-- ── Gamepass prompts & purchase events ───────────────────────────────────────
remote_PurchasePass.OnServerEvent:Connect(function(player, passId)
\tif GAMEPASS_IDS[passId] and not ownsGamepass(player, passId) then
\t\tMarketplaceService:PromptGamePassPurchase(player, passId)
\tend
end)

MarketplaceService.PromptGamePassPurchaseFinished:Connect(function(player, passId, purchased)
\tif purchased then
\t\t_ownershipCache[player.UserId] = _ownershipCache[player.UserId] or {{}}
\t\t_ownershipCache[player.UserId][passId] = true
\t\tprint("[Monetization] Gamepass purchased:", GAMEPASS_IDS[passId], "by", player.Name)
\tend
end)
{sub_section}
{rewarded_section}
{immersive_section}
{avatar_section}
-- ── Cleanup ───────────────────────────────────────────────────────────────────
Players.PlayerRemoving:Connect(function(player)
\tlocal uid = player.UserId
\t_ownershipCache[uid]    = nil
\t_subscriptionCache[uid] = nil
\t_playerData[uid]        = nil
end)

print("[MonetizationService] v5.4 loaded — channels: {channels_str}")
"""


def generate_monetization_client(spec: MonetizationSpec) -> str:
    gp_defs = "\n".join(
        f'\t{{passId={gp.pass_id}, name="{gp.name}", price={gp.price_robux}}},'
        for gp in spec.gamepasses
    ) or "\t-- No gamepasses"
    return f"""-- MonetizationClient.client.lua
-- Generated by Prosper v5.4

local Players            = game:GetService("Players")
local ReplicatedStorage  = game:GetService("ReplicatedStorage")

local Remotes = ReplicatedStorage:WaitForChild("Remotes", 10)

local function safeGet(name, class)
\treturn Remotes:WaitForChild(name, 5)
end

local remote_PurchasePass        = safeGet("PurchasePass")
local remote_ShowRewardedAd      = safeGet("ShowRewardedAd")
local remote_CheckSubscription   = safeGet("CheckSubscription")
local remote_GetAllSubscriptions = safeGet("GetAllSubscriptions")
local remote_CheckAvatarItem     = safeGet("CheckAvatarItem")
local remote_PromptUGCPurchase   = safeGet("PromptUGCPurchase")

local GAMEPASS_DEFS = {{
{gp_defs}
}}

local Monetization = {{}}

function Monetization:PromptGamepass(passId)
\tremote_PurchasePass:FireServer(passId)
end

function Monetization:ShowRewardedAd()
\tif not remote_ShowRewardedAd then return false, "Ad remote not found" end
\treturn remote_ShowRewardedAd:InvokeServer()
end

function Monetization:IsSubscribed(tierId)
\tif not remote_CheckSubscription then return false end
\treturn remote_CheckSubscription:InvokeServer(tierId)
end
end

function Monetization:CheckAvatarItem(itemId)
\tif not remote_CheckAvatarItem then return false end
\treturn remote_CheckAvatarItem:InvokeServer(itemId)
end

function Monetization:PromptUGCPurchase(itemId)
\tif remote_PromptUGCPurchase then
\t\tremote_PromptUGCPurchase:FireServer(itemId)
\tend
end

function Monetization:GetGamepassDefs()
\treturn GAMEPASS_DEFS
end

return Monetization
"""


def generate_monetization_files(spec: MonetizationSpec) -> dict:
    files = {
        "ServerScriptService/MonetizationService.server.lua":
            generate_monetization_service(spec),
        "StarterPlayerScripts/MonetizationClient.client.lua":
            generate_monetization_client(spec),
    }
    channels_list = "\n".join(f"- {c.value}" for c in spec.channels)
    gp_list = "\n".join(
        f"- ID {gp.pass_id}: {gp.name} ({gp.price_robux} R$)"
        for gp in spec.gamepasses
    ) or "- None configured"
    pr_list = "\n".join(
        f"- ID {pr.product_id}: {pr.name} ({pr.price_robux} R$)"
        for pr in spec.products
    ) or "- None configured"
    sub_list = "\n".join(
        f"- {t.name}: {t.monthly_robux_price} R$/month"
        for t in spec.subscription_tiers
    ) or "- None configured"
    files["MONETIZATION_README.md"] = f"""# Monetization System — Prosper v5.4

## Active Channels
{channels_list}

## Gamepasses
{gp_list}

## Developer Products
{pr_list}

## Subscriptions
{sub_list}

## Setup Steps
1. Create gamepasses and products in [Roblox Creator Hub](https://create.roblox.com)
2. Replace placeholder IDs (0) with real IDs from Creator Hub
3. `ProcessReceipt` auto-grants currency/boost rewards based on product name
4. Rewarded ads require AdService enabled in **Experience Settings → Monetization**
5. Subscriptions require Subscription products created in Creator Hub
6. Avatar items require UGC creator program membership

## Revenue Channels Explained
| Channel | When to Use | Avg Revenue Share |
|---------|-------------|-------------------|
| Gamepass | Permanent unlocks, VIP | High LTV per buyer |
| Developer Product | Consumables, coins | High volume, low ticket |
| Subscription | Ongoing value, exclusives | Predictable MRR |
| Rewarded Ad | Free-to-play, casual | Scales with DAU |
| Immersive Ad | High traffic games | CPM-based |
| Avatar Item | Brand extension | Passive, perpetual |
"""
    return files
