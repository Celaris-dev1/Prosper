"""
core/economy_simulator.py
==========================
Economy & Progression Simulator — simulates player economic loops over time.
Detects runaway inflation, progression cliffs, pay-to-win leverage points,
and resource sink imbalances. All numbers from GDDBuildSpec.economy_rules.
"""
from __future__ import annotations

import json
import math
import os
import random
import statistics
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import httpx

from core.gdd_parser import GDDBuildSpec, EconomyRule


# ── Economy data models ───────────────────────────────────────────────────────

@dataclass
class PlayerAgent:
    """A simulated player moving through the economy."""
    player_id: int
    playstyle: str          # "casual", "regular", "hardcore"
    hours_per_day: float
    current_day: int = 0
    currency: float = 0.0
    items: Dict[str, int] = field(default_factory=dict)
    level: int = 1
    progression_score: float = 0.0
    total_earned: float = 0.0
    total_spent: float = 0.0


@dataclass
class EconomySnapshot:
    day: int
    total_currency_supply: float
    avg_player_currency: float
    median_player_currency: float
    gini_coefficient: float         # 0=equal, 1=max_inequality
    avg_player_level: float
    avg_progression_score: float
    inflation_index: float          # baseline=1.0
    resource_inflow: float
    resource_outflow: float
    active_players: int


@dataclass
class ProgressionReport:
    game_title: str
    genre: str
    simulation_days: int
    player_count: int
    snapshots: List[EconomySnapshot]
    final_gini: float
    inflation_detected: bool
    deflation_detected: bool
    pay_to_win_leverage: float      # 0.0=none, 1.0=extreme
    progression_cliff_days: List[int]
    resource_sinks: List[str]
    resource_taps: List[str]
    flags: List[str]
    llm_recommendations: str

    def to_dict(self) -> dict:
        return {
            "game_title": self.game_title,
            "genre": self.genre,
            "simulation_days": self.simulation_days,
            "player_count": self.player_count,
            "final_gini": round(self.final_gini, 4),
            "inflation_detected": self.inflation_detected,
            "deflation_detected": self.deflation_detected,
            "pay_to_win_leverage": round(self.pay_to_win_leverage, 3),
            "progression_cliff_days": self.progression_cliff_days,
            "resource_sinks": self.resource_sinks,
            "resource_taps": self.resource_taps,
            "flags": self.flags,
            "snapshots": [
                {
                    "day": s.day,
                    "currency_supply": round(s.total_currency_supply, 2),
                    "avg_currency": round(s.avg_player_currency, 2),
                    "gini": round(s.gini_coefficient, 4),
                    "avg_level": round(s.avg_player_level, 2),
                    "inflation_index": round(s.inflation_index, 4),
                    "inflow": round(s.resource_inflow, 2),
                    "outflow": round(s.resource_outflow, 2),
                }
                for s in self.snapshots[::max(1, len(self.snapshots) // 30)]  # sample to ~30 data points
            ],
            "llm_recommendations": self.llm_recommendations,
        }


# ── Economy rule extractor ────────────────────────────────────────────────────

@dataclass
class EconomyConfig:
    daily_earn_casual: float = 500.0
    daily_earn_regular: float = 1500.0
    daily_earn_hardcore: float = 5000.0
    base_item_cost: float = 200.0
    upgrade_cost_multiplier: float = 2.5
    sink_efficiency: float = 0.6        # fraction of earned currency that sinks
    pay_to_win_daily_bonus: float = 0.0 # extra currency from real-money
    starting_currency: float = 0.0
    currency_name: str = "credits"
    level_xp_requirements: List[float] = field(default_factory=list)
    xp_per_hour_casual: float = 100.0
    xp_per_hour_regular: float = 200.0
    xp_per_hour_hardcore: float = 400.0


def _extract_economy_config(rules: List[EconomyRule], genre: str) -> EconomyConfig:
    cfg = EconomyConfig()
    rule_map: Dict[str, EconomyRule] = {r.name.lower(): r for r in rules}

    def get(key: str, default: float) -> float:
        for rk, rv in rule_map.items():
            if key in rk:
                try:
                    return float(rv.value)
                except (TypeError, ValueError):
                    pass
        return default

    cfg.daily_earn_casual   = get("casual", get("earn", 500.0))
    cfg.daily_earn_regular  = get("regular", cfg.daily_earn_casual * 3.0)
    cfg.daily_earn_hardcore = get("hardcore", cfg.daily_earn_casual * 10.0)
    cfg.base_item_cost      = get("cost", get("price", 200.0))
    cfg.sink_efficiency     = get("sink", get("tax", 0.6))
    cfg.pay_to_win_daily_bonus = get("premium", get("paid", 0.0))
    cfg.starting_currency   = get("start", get("initial", 0.0))

    # XP
    cfg.xp_per_hour_casual   = get("xp", 100.0)
    cfg.xp_per_hour_regular  = cfg.xp_per_hour_casual * 2.0
    cfg.xp_per_hour_hardcore = cfg.xp_per_hour_casual * 4.0

    # Level requirements (quadratic scaling by default)
    cfg.level_xp_requirements = [0.0] + [
        100.0 * (lvl ** 1.8) for lvl in range(1, 61)
    ]

    # Currency name from rules
    for r in rules:
        if "currency" in r.name.lower() or "credit" in r.name.lower() or "gold" in r.name.lower():
            cfg.currency_name = r.name
            break

    return cfg


# ── Gini coefficient ──────────────────────────────────────────────────────────

def _gini(values: List[float]) -> float:
    if not values:
        return 0.0
    arr = sorted(values)
    n = len(arr)
    if n == 0 or sum(arr) == 0:
        return 0.0
    total = sum(arr)
    cumsum = 0.0
    for i, v in enumerate(arr):
        cumsum += v
    # Lorenz curve area
    lorenz_area = sum((i + 1) * v for i, v in enumerate(arr)) / (n * total)
    return 2.0 * lorenz_area - 1.0 - 1.0 / n


# ── Simulation engine ──────────────────────────────────────────────────────────

def _simulate_day(players: List[PlayerAgent], cfg: EconomyConfig, day: int) -> Tuple[float, float]:
    """Returns (total_inflow, total_outflow) for the day."""
    inflow = outflow = 0.0

    for p in players:
        # Determine earnings by playstyle
        if p.playstyle == "casual":
            earned = cfg.daily_earn_casual * (0.8 + random.random() * 0.4)
        elif p.playstyle == "regular":
            earned = cfg.daily_earn_regular * (0.8 + random.random() * 0.4)
        else:
            earned = cfg.daily_earn_hardcore * (0.8 + random.random() * 0.4)

        # Pay-to-win bonus
        if cfg.pay_to_win_daily_bonus > 0 and p.playstyle == "hardcore":
            earned += cfg.pay_to_win_daily_bonus

        p.currency += earned
        p.total_earned += earned
        inflow += earned

        # XP & leveling
        hours = p.hours_per_day
        xph = (cfg.xp_per_hour_casual if p.playstyle == "casual"
               else cfg.xp_per_hour_regular if p.playstyle == "regular"
               else cfg.xp_per_hour_hardcore)
        xp_gained = xph * hours * (0.9 + random.random() * 0.2)

        if p.level < len(cfg.level_xp_requirements):
            p.progression_score += xp_gained
            next_thresh = cfg.level_xp_requirements[min(p.level, len(cfg.level_xp_requirements) - 1)]
            if p.progression_score >= next_thresh:
                p.level += 1
                # Level-up purchase
                upgrade_cost = cfg.base_item_cost * (cfg.upgrade_cost_multiplier ** (p.level - 1))
                if p.currency >= upgrade_cost:
                    p.currency -= upgrade_cost
                    p.total_spent += upgrade_cost
                    outflow += upgrade_cost

        # Regular spending (item purchases, maintenance)
        daily_spend = earned * cfg.sink_efficiency * (0.8 + random.random() * 0.4)
        daily_spend = min(daily_spend, p.currency)
        p.currency -= daily_spend
        p.total_spent += daily_spend
        outflow += daily_spend

        p.current_day = day

    return inflow, outflow


def _snapshot(players: List[PlayerAgent], day: int,
               inflow: float, outflow: float, baseline_supply: float) -> EconomySnapshot:
    currencies = [p.currency for p in players]
    levels     = [p.level for p in players]
    total_supply = sum(currencies)

    return EconomySnapshot(
        day=day,
        total_currency_supply=total_supply,
        avg_player_currency=statistics.mean(currencies) if currencies else 0.0,
        median_player_currency=statistics.median(currencies) if currencies else 0.0,
        gini_coefficient=_gini(currencies),
        avg_player_level=statistics.mean(levels) if levels else 1.0,
        avg_progression_score=statistics.mean(p.progression_score for p in players) if players else 0.0,
        inflation_index=total_supply / max(baseline_supply, 1.0),
        resource_inflow=inflow,
        resource_outflow=outflow,
        active_players=len(players),
    )


# ── Flag analysis ──────────────────────────────────────────────────────────────

def _analyze_snapshots(snapshots: List[EconomySnapshot],
                       cfg: EconomyConfig) -> Tuple[List[str], List[int], float, bool, bool]:
    flags: List[str] = []
    cliff_days: List[int] = []

    if not snapshots:
        return flags, cliff_days, 0.0, False, False

    # Inflation: supply grew >10x over simulation
    inflation = snapshots[-1].inflation_index > 10.0
    deflation = snapshots[-1].total_currency_supply < snapshots[0].total_currency_supply * 0.5

    if inflation:
        flags.append(f"INFLATION: currency supply grew {snapshots[-1].inflation_index:.1f}x — add stronger sinks")
    if deflation:
        flags.append("DEFLATION: currency supply shrinking — reduce costs or add taps")

    # Progression cliffs: big drops in XP/level gain rate
    for i in range(1, len(snapshots)):
        lvl_gain = snapshots[i].avg_player_level - snapshots[i-1].avg_player_level
        if i > 5 and lvl_gain < 0.02 and snapshots[i].avg_player_level < 30:
            cliff_days.append(snapshots[i].day)
            if snapshots[i].day not in cliff_days[:-1]:  # dedupe
                flags.append(f"PROGRESSION CLIFF at day {snapshots[i].day} level {snapshots[i].avg_player_level:.1f}")

    # Gini
    final_gini = snapshots[-1].gini_coefficient
    if final_gini > 0.6:
        flags.append(f"HIGH INEQUALITY: Gini={final_gini:.3f} — consider wealth redistribution mechanics")

    # Pay-to-win leverage
    p2w_leverage = 0.0
    if cfg.pay_to_win_daily_bonus > 0:
        p2w_ratio = cfg.pay_to_win_daily_bonus / max(cfg.daily_earn_casual, 1.0)
        p2w_leverage = min(p2w_ratio / 10.0, 1.0)
        if p2w_leverage > 0.3:
            flags.append(f"PAY-TO-WIN: premium players earn {p2w_ratio:.1f}x more than casual — consider cosmetics-only IAP")

    # Inflow/outflow imbalance
    for s in snapshots[-7:]:
        if s.resource_outflow < s.resource_inflow * 0.4:
            flags.append(f"SINK INSUFFICIENT day {s.day}: only {s.resource_outflow/max(s.resource_inflow,1)*100:.0f}% of income re-absorbed")
            break

    return flags, cliff_days, p2w_leverage, inflation, deflation


# ── LLM analysis ──────────────────────────────────────────────────────────────

def _llm_analyze(summary: dict) -> str:
    url = os.getenv("PUTER_BASE", "http://localhost:3099/v1") + "/chat/completions"
    secret = os.getenv("PROSPER_SECRET_KEY", "")
    payload = {
        "model": "gpt-5.4-nano",
        "max_tokens": 2000,
        "messages": [
            {"role": "system",
             "content": "You are a game economy expert (Eve Online, Path of Exile). "
                        "Analyze this simulation report and provide 4-6 actionable recommendations. Be specific."},
            {"role": "user", "content": json.dumps(summary)},
        ],
    }
    try:
        r = httpx.post(url, json=payload,
                       headers={"X-Prosper-Secret": secret} if secret else {},
                       timeout=60)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
    except Exception as e:
        return f"LLM analysis unavailable: {e}"


# ── Public API ────────────────────────────────────────────────────────────────

def simulate_economy(spec: GDDBuildSpec,
                     simulation_days: int = 90,
                     player_count: int = 300) -> ProgressionReport:
    """
    Simulate game economy for `simulation_days` with `player_count` agents.
    Returns a ProgressionReport with flags and LLM recommendations.
    """
    cfg = _extract_economy_config(spec.economy_rules, spec.genre)

    # Identify resource sources and sinks
    taps   = [r.name for r in spec.economy_rules if any(k in r.name.lower()
              for k in ("earn", "reward", "drop", "mine", "quest", "daily"))]
    sinks  = [r.name for r in spec.economy_rules if any(k in r.name.lower()
              for k in ("cost", "price", "fee", "tax", "repair", "craft"))]

    if not taps:
        taps = ["quest_rewards", "combat_drops", "daily_login"]
    if not sinks:
        sinks = ["item_purchases", "ship_upgrades", "skill_training", "market_tax"]

    # Build player population
    playstyle_ratios = {"casual": 0.60, "regular": 0.30, "hardcore": 0.10}
    players: List[PlayerAgent] = []
    hours_map = {"casual": 1.0, "regular": 3.0, "hardcore": 7.0}
    pid = 0
    for style, ratio in playstyle_ratios.items():
        n = int(player_count * ratio)
        for _ in range(n):
            players.append(PlayerAgent(
                player_id=pid,
                playstyle=style,
                hours_per_day=hours_map[style] * (0.8 + random.random() * 0.4),
                currency=cfg.starting_currency + random.uniform(0, cfg.daily_earn_casual),
            ))
            pid += 1

    snapshots: List[EconomySnapshot] = []
    baseline_supply = sum(p.currency for p in players) or 1.0
    snapshot_interval = max(1, simulation_days // 30)

    for day in range(1, simulation_days + 1):
        inflow, outflow = _simulate_day(players, cfg, day)
        if day % snapshot_interval == 0 or day == 1 or day == simulation_days:
            snap = _snapshot(players, day, inflow, outflow, baseline_supply)
            snapshots.append(snap)

    # Analyse
    flags, cliff_days, p2w_leverage, inflation, deflation = _analyze_snapshots(snapshots, cfg)

    # LLM
    summary = {
        "genre": spec.genre,
        "days": simulation_days,
        "players": player_count,
        "inflation": snapshots[-1].inflation_index if snapshots else 1.0,
        "final_gini": snapshots[-1].gini_coefficient if snapshots else 0.0,
        "flags": flags,
        "cliff_days": cliff_days[:5],
        "taps": taps,
        "sinks": sinks,
    }
    llm_recs = _llm_analyze(summary)

    return ProgressionReport(
        game_title=spec.title,
        genre=spec.genre,
        simulation_days=simulation_days,
        player_count=len(players),
        snapshots=snapshots,
        final_gini=snapshots[-1].gini_coefficient if snapshots else 0.0,
        inflation_detected=inflation,
        deflation_detected=deflation,
        pay_to_win_leverage=p2w_leverage,
        progression_cliff_days=cliff_days,
        resource_sinks=sinks,
        resource_taps=taps,
        flags=flags,
        llm_recommendations=llm_recs,
    )


# ═══════════════════════════════════════════════════════════════════════════════
# Prosper v5.4 — Roblox-Aware Economy Simulator Extension
# ═══════════════════════════════════════════════════════════════════════════════

# ==============================================================================
# Prosper v5.4 -- Roblox-Aware Economy Simulator Extension
# ==============================================================================

import math as _math
from dataclasses import dataclass as _dc
from dataclasses import field as _f
from typing import List as _L


@_dc
class PlayerSegmentConfig:
    """Player segment distribution for more accurate revenue modeling."""
    casual_pct: float = 0.60
    regular_pct: float = 0.30
    hardcore_pct: float = 0.10
    casual_spend_mult: float = 0.5
    regular_spend_mult: float = 1.0
    hardcore_spend_mult: float = 3.0


@_dc
class RobloxEconomyConfig:
    """Roblox-specific revenue configuration for the economy simulator."""
    gamepass_price_robux: int = 100
    gamepass_attach_rate: float = 0.05          # fraction of DAU who buy
    product_prices_robux: _L[int] = _f(default_factory=lambda: [25, 100, 500])
    product_purchase_rate: float = 0.03         # purchases per DAU per day
    subscription_price_robux: int = 199
    subscription_rate: float = 0.01             # fraction of DAU who subscribe
    rewarded_ad_rpm: float = 3.50               # USD per 1000 impressions
    rewarded_ad_per_user_per_day: float = 1.5   # avg views per DAU per day
    creator_rewards_per_session: float = 5.0    # Robux per active-spender per 10 min
    avg_session_minutes: float = 12.0           # mean session length
    paying_player_ratio: float = 0.05
    platform_cut: float = 0.70                  # Roblox's share
    player_segments: PlayerSegmentConfig = _f(default_factory=PlayerSegmentConfig)
@_dc
class RobloxRevenueProjection:
    """Monthly Roblox revenue projection by channel."""
    ccu: int
    dau: int
    monthly_gamepass_robux: float
    monthly_product_robux: float
    monthly_subscription_robux: float
    monthly_rewarded_ad_usd: float
    monthly_creator_rewards_robux: float
    total_gross_robux: float
    total_net_robux: float
    total_net_usd: float
    channel_breakdown: dict

    def to_dict(self) -> dict:
        return {
            "ccu":                            self.ccu,
            "dau":                            self.dau,
            "monthly_gamepass_robux":         round(self.monthly_gamepass_robux),
            "monthly_product_robux":          round(self.monthly_product_robux),
            "monthly_subscription_robux":     round(self.monthly_subscription_robux),
            "monthly_rewarded_ad_usd":        round(self.monthly_rewarded_ad_usd, 2),
            "monthly_creator_rewards_robux":  round(self.monthly_creator_rewards_robux),
            "total_gross_robux":              round(self.total_gross_robux),
            "total_net_robux":                round(self.total_net_robux),
            "total_net_usd":                  round(self.total_net_usd, 2),
            "channel_breakdown":              self.channel_breakdown,
        }


def simulate_roblox_revenue(
    ccu: int,
    config: "RobloxEconomyConfig",
    simulation_days: int = 30,
) -> "RobloxRevenueProjection":
    """
    Monte Carlo revenue projection for a Roblox game.

    Parameters
    ----------
    ccu : int          Concurrent users (peak; DAU estimated as ccu * 3)
    config :           RobloxEconomyConfig
    simulation_days :  Days to simulate (default 30)
    """
    dau = int(ccu * 3)
    paying_dau = dau * config.paying_player_ratio

    # ── Gamepass ────────────────────────────────────────────────────────────
    # One-time purchase; model as fraction of NEW players each day
    daily_new_players = dau * 0.10   # rough churn/growth assumption
    daily_gp_sales    = daily_new_players * config.gamepass_attach_rate
    monthly_gp_robux  = daily_gp_sales * config.gamepass_price_robux * simulation_days

    # ── Developer Products ───────────────────────────────────────────────────
    avg_product_price = sum(config.product_prices_robux) / max(len(config.product_prices_robux), 1)
    daily_pr_robux    = dau * config.product_purchase_rate * avg_product_price
    monthly_pr_robux  = daily_pr_robux * simulation_days

    # ── Subscriptions ────────────────────────────────────────────────────────
    subscriber_count  = dau * config.subscription_rate
    monthly_sub_robux = subscriber_count * config.subscription_price_robux

    # ── Rewarded Ads ─────────────────────────────────────────────────────────
    daily_ad_impressions = dau * config.rewarded_ad_per_user_per_day
    monthly_ad_usd       = (daily_ad_impressions * simulation_days / 1000) * config.rewarded_ad_rpm

    # ── Creator Rewards ──────────────────────────────────────────────────────
    sessions_per_day     = config.avg_session_minutes / 10.0
    daily_cr_robux       = paying_dau * sessions_per_day * config.creator_rewards_per_session
    monthly_cr_robux     = daily_cr_robux * simulation_days

    # ── Totals ────────────────────────────────────────────────────────────────
    total_gross = monthly_gp_robux + monthly_pr_robux + monthly_sub_robux + monthly_cr_robux
    total_net   = total_gross * (1 - config.platform_cut)
    total_usd   = total_net * config.devex_rate + monthly_ad_usd

    breakdown = {
        "gamepass": {
            "gross_robux": round(monthly_gp_robux),
            "net_robux":   round(monthly_gp_robux * (1 - config.platform_cut)),
            "net_usd":     round(monthly_gp_robux * (1 - config.platform_cut) * config.devex_rate, 2),
        },
        "developer_products": {
            "gross_robux": round(monthly_pr_robux),
            "net_robux":   round(monthly_pr_robux * (1 - config.platform_cut)),
            "net_usd":     round(monthly_pr_robux * (1 - config.platform_cut) * config.devex_rate, 2),
        },
        "subscriptions": {
            "gross_robux": round(monthly_sub_robux),
            "net_robux":   round(monthly_sub_robux * (1 - config.platform_cut)),
            "net_usd":     round(monthly_sub_robux * (1 - config.platform_cut) * config.devex_rate, 2),
        },
        "rewarded_ads": {
            "gross_usd":  round(monthly_ad_usd, 2),
            "net_usd":    round(monthly_ad_usd, 2),   # ad revenue is already USD, no further cut
        },
        "creator_rewards": {
            "gross_robux": round(monthly_cr_robux),
            "net_robux":   round(monthly_cr_robux),   # paid directly by Roblox
            "net_usd":     round(monthly_cr_robux * config.devex_rate, 2),
        },
    }

    return RobloxRevenueProjection(
        ccu=ccu,
        dau=dau,
        monthly_gamepass_robux=monthly_gp_robux,
        monthly_product_robux=monthly_pr_robux,
        monthly_subscription_robux=monthly_sub_robux,
        monthly_rewarded_ad_usd=monthly_ad_usd,
        monthly_creator_rewards_robux=monthly_cr_robux,
        total_gross_robux=total_gross,
        total_net_robux=total_net,
        total_net_usd=round(total_usd, 2),
        channel_breakdown=breakdown,
    )
