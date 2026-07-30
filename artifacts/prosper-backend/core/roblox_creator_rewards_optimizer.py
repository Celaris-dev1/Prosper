"""
core/roblox_creator_rewards_optimizer.py
=========================================
Creator Rewards session optimizer — Prosper v5.4.

Creator Rewards pays 5 Robux per active spending session per 10 minutes.
Session length is the key variable. This module analyzes a game loop and
recommends mechanics that extend session time, quantifying the revenue uplift.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import List, Optional

from core.llm import llm_call

CREATOR_REWARDS_PER_SESSION = 5.0        # Robux per active-spender per 10 min
CREATOR_REWARDS_INTERVAL    = 10.0       # minutes
DEVEX_RATE                  = 0.0035     # USD per Robux


@dataclass
class SessionExtensionMechanic:
    name: str
    description: str
    estimated_session_boost_minutes: float
    estimated_monthly_robux_gain_per_100_ccu: float
    implementation_complexity: str     # low | medium | high
    compatible_genres: List[str]
    code_hooks: List[str] = field(default_factory=list)


@dataclass
class CreatorRewardsReport:
    current_estimated_session_minutes: float
    target_session_minutes: float
    ccu: int
    current_monthly_robux: float
    optimized_monthly_robux: float
    current_monthly_usd: float
    optimized_monthly_usd: float
    monthly_uplift_usd: float
    mechanics: List[SessionExtensionMechanic]
    priority_recommendations: List[str]
    paying_player_ratio: float = 0.05

    def to_dict(self) -> dict:
        return {
            "current_session_minutes":     self.current_estimated_session_minutes,
            "target_session_minutes":      self.target_session_minutes,
            "ccu":                         self.ccu,
            "current_monthly_robux":       round(self.current_monthly_robux),
            "optimized_monthly_robux":     round(self.optimized_monthly_robux),
            "current_monthly_usd":         round(self.current_monthly_usd, 2),
            "optimized_monthly_usd":       round(self.optimized_monthly_usd, 2),
            "monthly_uplift_usd":          round(self.monthly_uplift_usd, 2),
            "paying_player_ratio":         self.paying_player_ratio,
            "recommended_mechanics":       [
                {
                    "name":        m.name,
                    "description": m.description,
                    "session_boost_minutes": m.estimated_session_boost_minutes,
                    "monthly_robux_gain_per_100_ccu": m.estimated_monthly_robux_gain_per_100_ccu,
                    "complexity":  m.implementation_complexity,
                    "code_hooks":  m.code_hooks,
                }
                for m in self.mechanics
            ],
            "priority_recommendations": self.priority_recommendations,
        }


# ── Mechanics catalog ─────────────────────────────────────────────────────────

KNOWN_SESSION_MECHANICS: List[SessionExtensionMechanic] = [
    SessionExtensionMechanic(
        name="Daily Login Bonus",
        description="Reward players for logging in each day. Brings them back and creates a habit loop.",
        estimated_session_boost_minutes=2.0,
        estimated_monthly_robux_gain_per_100_ccu=420.0,
        implementation_complexity="low",
        compatible_genres=["all"],
        code_hooks=["DailyReward:CheckAndGrant(player)", "DataManager:SetData(player, 'lastLogin', os.time())"],
    ),
    SessionExtensionMechanic(
        name="Daily Quests",
        description="3 rotating daily objectives. Players stay longer to complete them before reset.",
        estimated_session_boost_minutes=5.0,
        estimated_monthly_robux_gain_per_100_ccu=1050.0,
        implementation_complexity="medium",
        compatible_genres=["rpg", "shooter", "survival", "tycoon", "adventure"],
        code_hooks=["WeeklyChallenge:SetChallenges(dailySet)", "EventManager:IsActive('daily_quests')"],
    ),
    SessionExtensionMechanic(
        name="Social Trading / Gift System",
        description="Players can send items or currency to friends. Social interaction dramatically extends sessions.",
        estimated_session_boost_minutes=3.0,
        estimated_monthly_robux_gain_per_100_ccu=630.0,
        implementation_complexity="medium",
        compatible_genres=["rpg", "tycoon", "simulator", "social"],
        code_hooks=["TradeService:OfferTrade(sender, receiver, items)"],
    ),
    SessionExtensionMechanic(
        name="Leaderboard Competition",
        description="Visible leaderboard with real-time updates. Competitive players stay much longer to climb ranks.",
        estimated_session_boost_minutes=4.0,
        estimated_monthly_robux_gain_per_100_ccu=840.0,
        implementation_complexity="low",
        compatible_genres=["all"],
        code_hooks=["DataManager:GetLeaderboardData(10)", "LeaderboardGui:Update(data)"],
    ),
    SessionExtensionMechanic(
        name="Progression Milestones",
        description="Visible progress bar with rewards at milestone levels. Players play 'just one more' to reach the next reward.",
        estimated_session_boost_minutes=3.0,
        estimated_monthly_robux_gain_per_100_ccu=630.0,
        implementation_complexity="low",
        compatible_genres=["all"],
        code_hooks=["MilestoneManager:CheckProgress(player)", "DataManager:IncrementData(player, 'xp', amount)"],
    ),
    SessionExtensionMechanic(
        name="Guild / Team System",
        description="Social groups with shared goals. Guild members play together and stay longer for group rewards.",
        estimated_session_boost_minutes=6.0,
        estimated_monthly_robux_gain_per_100_ccu=1260.0,
        implementation_complexity="high",
        compatible_genres=["rpg", "survival", "mmo", "shooter"],
        code_hooks=["GuildService:GetGuild(player)", "GuildService:UpdateContribution(player, amount)"],
    ),
    SessionExtensionMechanic(
        name="Live Events / Server Events",
        description="Timed server-wide events (boss spawns, double rewards, treasure hunts). Creates urgency to stay.",
        estimated_session_boost_minutes=8.0,
        estimated_monthly_robux_gain_per_100_ccu=1680.0,
        implementation_complexity="medium",
        compatible_genres=["all"],
        code_hooks=["EventManager:StartEvent('server_boss', 0.5)", "EventManager:IsActive('double_rewards')"],
    ),
    SessionExtensionMechanic(
        name="Achievement System",
        description="Long-term achievement tree. Players pursue rare achievements across many sessions.",
        estimated_session_boost_minutes=3.0,
        estimated_monthly_robux_gain_per_100_ccu=630.0,
        implementation_complexity="medium",
        compatible_genres=["all"],
        code_hooks=["AchievementService:Check(player, 'achieve_first_kill')", "AchievementService:Grant(player, badge)"],
    ),
    SessionExtensionMechanic(
        name="Pet / Companion System",
        description="Tameable or purchasable companions with stats. Players invest time in raising and upgrading them.",
        estimated_session_boost_minutes=4.0,
        estimated_monthly_robux_gain_per_100_ccu=840.0,
        implementation_complexity="high",
        compatible_genres=["rpg", "adventure", "simulator", "obby"],
        code_hooks=["PetService:SummonPet(player, petId)", "PetService:FeedPet(player, petId, food)"],
    ),
    SessionExtensionMechanic(
        name="Crafting / Upgrade System",
        description="Resource gathering + crafting loop. Highly addictive session-extension mechanic.",
        estimated_session_boost_minutes=5.0,
        estimated_monthly_robux_gain_per_100_ccu=1050.0,
        implementation_complexity="medium",
        compatible_genres=["survival", "rpg", "tycoon", "simulator"],
        code_hooks=["CraftingService:Craft(player, recipe)", "DataManager:IncrementData(player, 'wood', -cost)"],
    ),
]


def _calculate_monthly_robux(session_minutes: float, ccu: int, paying_ratio: float) -> float:
    """Calculate monthly Creator Rewards Robux from session metrics."""
    dau = ccu * 0.3
    paying_dau = dau * paying_ratio
    sessions_per_day = session_minutes / CREATOR_REWARDS_INTERVAL
    daily_robux = paying_dau * sessions_per_day * CREATOR_REWARDS_PER_SESSION
    return daily_robux * 30


def _compatible_with_genre(mechanic: SessionExtensionMechanic, genre: str) -> bool:
    return "all" in mechanic.compatible_genres or genre.lower() in mechanic.compatible_genres


async def analyze_game_for_creator_rewards(
    game_spec: dict,
    current_session_minutes: float = 8.0,
    ccu: int = 100,
    paying_ratio: float = 0.05,
) -> CreatorRewardsReport:
    """Analyze game loop and output Creator Rewards optimization suggestions."""
    genre = game_spec.get("genre", "adventure")
    title = game_spec.get("title", "Game")
    desc  = game_spec.get("description", title)

    # Filter mechanics by genre compatibility
    compatible = [m for m in KNOWN_SESSION_MECHANICS if _compatible_with_genre(m, genre)]

    # Detect which mechanics are already in the spec description
    existing_keywords = desc.lower()
    missing = []
    for m in compatible:
        already_present = any(
            kw in existing_keywords
            for kw in m.name.lower().split() + m.description.lower().split()[:3]
        )
        if not already_present:
            missing.append(m)

    # Sort by revenue impact
    missing.sort(key=lambda m: m.estimated_monthly_robux_gain_per_100_ccu, reverse=True)
    top_missing = missing[:5]

    # Calculate totals
    additive_boost = sum(m.estimated_session_boost_minutes for m in top_missing)
    target_minutes = current_session_minutes + additive_boost

    current_robux   = _calculate_monthly_robux(current_session_minutes, ccu, paying_ratio)
    optimized_robux = _calculate_monthly_robux(target_minutes, ccu, paying_ratio)
    current_usd     = current_robux * DEVEX_RATE * 0.3   # after 70% cut
    optimized_usd   = optimized_robux * DEVEX_RATE * 0.3

    # LLM recommendations
    try:
        prompt = f"""Game: "{title}" (genre: {genre})
Current session: {current_session_minutes} min | Target: {target_minutes} min
Missing mechanics: {', '.join(m.name for m in top_missing)}

Give 3 specific, actionable recommendations for extending player session time in this game.
Format as JSON array of strings. Each string is one recommendation, 1-2 sentences, specific to the game's genre.
Return ONLY valid JSON array."""
        raw = await llm_call(prompt, system="You are a Roblox game monetization expert.", mode="json")
        recs = json.loads(raw) if isinstance(raw, str) else raw
        if not isinstance(recs, list):
            recs = [str(recs)]
    except Exception:
        recs = [
            f"Add daily quests tailored to {genre} gameplay — they're the highest single-mechanic session extender.",
            f"Implement a visible leaderboard — competitive players stay 4+ extra minutes per session.",
            f"Add a server-wide live event system — time-limited urgency keeps players from logging off.",
        ]

    return CreatorRewardsReport(
        current_estimated_session_minutes=current_session_minutes,
        target_session_minutes=round(target_minutes, 1),
        ccu=ccu,
        current_monthly_robux=current_robux,
        optimized_monthly_robux=optimized_robux,
        current_monthly_usd=current_usd,
        optimized_monthly_usd=optimized_usd,
        monthly_uplift_usd=optimized_usd - current_usd,
        mechanics=top_missing,
        priority_recommendations=recs[:3],
        paying_player_ratio=paying_ratio,
    )
