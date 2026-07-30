"""
Skill Injector — Prosper 3.0
==============================
Before a build / think / conductor task starts, search the SkillRegistry
for prior skills relevant to the current goal and inject them into the
system prompt as context.

How to use
----------
    from core.skill_injector import inject_skills

    system_prompt = inject_skills(goal, base_system_prompt, mode="build")

If no relevant skills are found the original system_prompt is returned
unchanged, so this is always safe to call.
"""
from __future__ import annotations

from typing import Optional

from core.skill_registry import get_game_skill_registry

_TOP_K          = 3      # max skills to inject
_MIN_SCORE      = 0.05   # very low bar — relevance beats precision here
_INJECT_HEADER  = "\n\n[PRIOR SKILLS — reuse these procedures where applicable]\n"
_INJECT_FOOTER  = "\n[END PRIOR SKILLS]\n"

_MODES_THAT_INJECT = {"build", "plan", "think", "conductor_plan", "conductor_build"}


async def get_skill_context(goal: str, top_k: int = _TOP_K) -> Optional[str]:
    """
    Returns a formatted skill block string, or None if registry is empty
    or no relevant skills found.
    """
    try:
        registry = get_game_skill_registry()
        # GameSkillRegistry.search is synchronous - no await needed
        skills = registry.search(goal, top_k=top_k)
    except Exception as e:
        print(f"[skill_injector] Registry search failed: {e}")
        return None

    if not skills:
        return None

    lines = [_INJECT_HEADER]
    for i, skill in enumerate(skills, 1):
        lines.append(f"## Skill {i}: {skill['name']}")
        lines.append(f"**When to use:** {skill['description']}")
        # GameSkillRegistry uses genre/platform/mechanic instead of tags
        tag_parts = []
        if skill.get('genre'): tag_parts.append(skill['genre'])
        if skill.get('platform'): tag_parts.append(skill['platform'])
        if skill.get('mechanic'): tag_parts.append(skill['mechanic'])
        if tag_parts:
            lines.append(f"**Tags:** {', '.join(tag_parts[:5])}")
        lines.append(skill["code_snippet"][:800])
        lines.append("")
    lines.append(_INJECT_FOOTER)
    return "\n".join(lines)


async def inject_skills(
    goal: str,
    system_prompt: str,
    mode: str = "build",
) -> str:
    """
    Returns the system_prompt with relevant skills prepended.
    Falls back to the original system_prompt on any error.
    """
    if mode not in _MODES_THAT_INJECT:
        return system_prompt

    ctx = await get_skill_context(goal)
    if not ctx:
        return system_prompt

    return system_prompt + ctx
