"""
core/roblox_ugc_generator.py
==============================
UGC Avatar Item generator — Prosper v5.4.

Generates concepts, descriptions, and specs for Avatar Marketplace items
themed to the game. Produces a submission package for Creator Hub upload.

Note: Does NOT upload items (requires Studio mesh workflow).
Produces creative brief + specs ready for the developer to upload.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from core.llm import llm_call

ITEM_TYPES_BY_GENRE: Dict[str, List[str]] = {
    "rpg":         ["Hat", "Accessory", "Bundle", "Face"],
    "shooter":     ["Hat", "Accessory", "Bundle"],
    "tycoon":      ["Hat", "Face", "Accessory"],
    "obby":        ["Hat", "Face", "Accessory"],
    "survival":    ["Hat", "Accessory", "Bundle"],
    "racing":      ["Hat", "Accessory"],
    "horror":      ["Hat", "Face", "Bundle"],
    "platformer":  ["Hat", "Face", "Accessory"],
    "simulator":   ["Hat", "Accessory", "Bundle"],
    "default":     ["Hat", "Accessory", "Face"],
}

PRICE_RANGES: Dict[str, tuple] = {
    "Hat":       (50,  250),
    "Face":      (30,  150),
    "Accessory": (75,  300),
    "Bundle":    (500, 1500),
    "Shirt":     (5,   15),
    "Pants":     (5,   15),
}


@dataclass
class UGCItemConcept:
    name: str
    item_type: str
    theme: str
    description: str
    price_robux: int
    tags: List[str] = field(default_factory=list)
    image_prompt: str = ""
    submission_metadata: Dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "name":                self.name,
            "item_type":           self.item_type,
            "theme":               self.theme,
            "description":         self.description,
            "price_robux":         self.price_robux,
            "tags":                self.tags,
            "image_prompt":        self.image_prompt,
            "submission_metadata": self.submission_metadata,
        }


async def generate_ugc_concepts(
    game_spec: dict,
    num_items: int = 5,
) -> List[UGCItemConcept]:
    """Generate UGC avatar item concepts themed to the game."""
    genre  = game_spec.get("genre", "default")
    title  = game_spec.get("title", "Game")
    desc   = game_spec.get("description", title)
    style  = game_spec.get("art_style", "stylized")

    item_types = ITEM_TYPES_BY_GENRE.get(genre, ITEM_TYPES_BY_GENRE["default"])

    prompt = f"""You are a Roblox UGC creator designing avatar items for the game "{title}".

Game genre: {genre}
Art style: {style}
Game description: {desc[:300]}

Generate {num_items} distinct UGC avatar item concepts. Return a JSON array, each entry:
{{
  "name": "Dragon Knight Helm",
  "item_type": "Hat",
  "theme": "medieval fantasy knight",
  "description": "A battle-worn helm with dragon motifs...",
  "price_robux": 150,
  "tags": ["knight", "dragon", "fantasy", "armor"],
  "image_prompt": "3D render of a fantasy knight helmet with dragon wing accents, game asset, Roblox style..."
}}

Rules:
- item_type must be one of: {', '.join(set(item_types + ['Hat', 'Accessory', 'Bundle', 'Face']))}
- price_robux must match the ranges: Hat=50-250, Face=30-150, Accessory=75-300, Bundle=500-1500
- Make names and themes specific to the game's world
- image_prompt should be detailed enough for an AI image generator
- Include at least 1 Bundle if num_items >= 4
Return ONLY valid JSON array."""

    try:
        raw = await llm_call(prompt, system="You are a Roblox UGC design expert. Return only valid JSON.", mode="json")
        concepts_raw = json.loads(raw) if isinstance(raw, str) else raw
        if not isinstance(concepts_raw, list):
            raise ValueError("Not a list")
    except Exception:
        concepts_raw = _default_concepts(genre, title, num_items)

    concepts = []
    for c in concepts_raw[:num_items]:
        item_type = c.get("item_type", "Hat")
        low, high = PRICE_RANGES.get(item_type, (50, 250))
        price = max(low, min(high, c.get("price_robux", low)))
        concepts.append(UGCItemConcept(
            name=c.get("name", f"{title} Hat"),
            item_type=item_type,
            theme=c.get("theme", genre),
            description=c.get("description", ""),
            price_robux=price,
            tags=c.get("tags", [genre, title.lower()])[:8],
            image_prompt=c.get("image_prompt", f"3D render of {c.get('name', 'hat')}, Roblox game asset"),
            submission_metadata={
                "creator_type": "User",
                "asset_type":   item_type,
                "sale_status":  "OnSale",
                "is_limited":   False,
            },
        ))
    return concepts


def _default_concepts(genre: str, title: str, n: int) -> list:
    templates = [
        {"name": f"{title} Hero Helm",     "item_type": "Hat",       "price_robux": 150},
        {"name": f"{title} Starter Face",  "item_type": "Face",      "price_robux": 75},
        {"name": f"{title} Shoulder Pad",  "item_type": "Accessory", "price_robux": 200},
        {"name": f"{title} Champion Bundle", "item_type": "Bundle",  "price_robux": 800},
        {"name": f"{title} Lucky Cap",     "item_type": "Hat",       "price_robux": 100},
    ]
    return [
        {**t, "theme": genre, "description": f"A {genre}-themed {t['item_type'].lower()}",
         "tags": [genre, title.lower()], "image_prompt": f"3D Roblox avatar {t['item_type'].lower()}, {genre} theme"}
        for t in templates[:n]
    ]


def generate_ugc_submission_package(concepts: List[UGCItemConcept]) -> Dict[str, str]:
    """Generate files for the developer's UGC submission workflow."""
    concepts_json = json.dumps([c.to_dict() for c in concepts], indent=2)

    guide = _generate_upload_guide(concepts)
    pricing_analysis = _generate_pricing_analysis(concepts)
    integration_lua = generate_ugc_integration_lua(concepts)

    return {
        "ugc_concepts.json":         concepts_json,
        "ugc_submission_guide.md":   guide,
        "item_pricing_analysis.md":  pricing_analysis,
        "UGCItems.lua":              integration_lua,
    }


def _generate_upload_guide(concepts: List[UGCItemConcept]) -> str:
    lines = ["# UGC Avatar Item Upload Guide — Prosper v5.4", ""]
    lines += [
        "## Prerequisites",
        "- UGC Creator program membership (apply at create.roblox.com)",
        "- Roblox Studio installed",
        "- Each item modeled and textured (use image_prompt for AI-assisted art)",
        "",
        "## Upload Steps (per item)",
        "1. Open Roblox Studio",
        "2. Create a new baseplate",
        "3. Import your 3D mesh (File → Import 3D)",
        "4. Position the item where it should appear on the avatar",
        "5. Select the mesh → click **Publish to Marketplace**",
        "6. Fill in the metadata from the concepts below",
        "7. Set price and submit for moderation (24-72 hour review)",
        "",
        "## Items to Upload",
    ]
    for i, c in enumerate(concepts, 1):
        lines += [
            f"",
            f"### {i}. {c.name}",
            f"- **Type**: {c.item_type}",
            f"- **Price**: {c.price_robux} R$",
            f"- **Theme**: {c.theme}",
            f"- **Description**: {c.description}",
            f"- **Tags**: {', '.join(c.tags)}",
            f"- **Art Prompt**: `{c.image_prompt}`",
        ]
    lines += [
        "",
        "## After Upload",
        "1. Note the Asset ID from Creator Hub",
        "2. Update `UGCItems.lua` with the real Asset IDs",
        "3. Deploy the updated game to Roblox",
    ]
    return "\n".join(lines)


def _generate_pricing_analysis(concepts: List[UGCItemConcept]) -> str:
    lines = [
        "# UGC Pricing Analysis — Prosper v5.4", "",
        "| Item | Type | Price (R$) | Est. Monthly Revenue* |",
        "|------|------|------------|----------------------|",
    ]
    total_est = 0.0
    for c in concepts:
        # Rough estimate: 20 sales/month at full price
        est = c.price_robux * 0.3 * 0.0035 * 20
        total_est += est
        lines.append(f"| {c.name} | {c.item_type} | {c.price_robux} R$ | ${est:.2f} |")
    lines += [
        f"| **TOTAL** | | | **${total_est:.2f}** |",
        "",
        "> *Estimate based on ~20 sales/month per item after 70% platform cut at DevEx rate.",
        "> Actual revenue depends on game DAU and discoverability.",
        "",
        "## Pricing Strategy",
        "- Hats: 50-150 R$ for broad appeal, 150-250 R$ for premium",
        "- Bundles: 500-1500 R$ — bundle pricing increases attach rate",
        "- Limited items: 2-3x normal price during launch week",
    ]
    return "\n".join(lines)


def generate_ugc_integration_lua(concepts: List[UGCItemConcept]) -> str:
    """Luau module listing items and providing ownership checks for in-game perks."""
    entries = "\n".join(
        f'\t{{{{"assetId": 0, "name": "{c.name}", "type": "{c.item_type}", '
        f'"perk": "exclusive_emote"}}}},'  # placeholder ID 0 until uploaded
        for c in concepts
    )
    return f"""-- UGCItems.lua
-- Generated by Prosper v5.4
-- IMPORTANT: Replace assetId=0 with real IDs after uploading to Creator Hub.

local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")

local UGC_ITEMS = {{
{entries}
}}

local UGCItems = {{}}

function UGCItems:PlayerOwnsItem(player, assetId)
\tif assetId == 0 then return false end  -- not yet uploaded
\tlocal ok, owns = pcall(
\t\tMarketplaceService.PlayerOwnsAsset, MarketplaceService, player, assetId)
\treturn ok and owns
end

function UGCItems:GetOwnedItems(player)
\tlocal owned = {{}}
\tfor _, item in ipairs(UGC_ITEMS) do
\t\tif self:PlayerOwnsItem(player, item.assetId) then
\t\t\ttable.insert(owned, item)
\t\tend
\tend
\treturn owned
end

function UGCItems:GetAllItems()
\treturn UGC_ITEMS
end

return UGCItems
"""
