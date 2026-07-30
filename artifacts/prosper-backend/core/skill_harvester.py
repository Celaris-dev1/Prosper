"""
Skill Harvester — Prosper 3.0
==============================
After any successful task (build / think / conductor) with ≥3 meaningful
steps, this module makes one background LLM call to extract a reusable
skill doc and stores it in the SkillRegistry.

How to use
----------
At the end of a successful task, fire-and-forget:

    import asyncio
    from core.skill_harvester import maybe_harvest_skill

    asyncio.create_task(maybe_harvest_skill(
        task_type = "build",           # "build" | "think" | "conductor" | "code"
        goal      = job.goal,
        steps     = ["phase1: ...", "phase2: ..."],
        result    = job.final_summary,
    ))

The call will return immediately. The LLM extraction and registry write
happen in the background and never block the HTTP response.
"""
from __future__ import annotations

import asyncio
import json
import re
import time
from typing import List, Optional, Set, Tuple

from core.llm import llm_call
from memory.skill import get_skill_registry

_MIN_STEPS = 3           # don't bother harvesting trivial 1–2 step tasks
_MAX_CONCURRENT = 2      # at most 2 concurrent harvests to avoid LLM spam
_semaphore = asyncio.Semaphore(_MAX_CONCURRENT)

_HARVEST_SYSTEM = """You are Prosper's Skill Extractor.
Given a description of a completed task, extract a reusable procedural skill.
Return ONLY valid JSON — no prose, no markdown fences."""

_HARVEST_PROMPT = """A task just completed successfully. Extract a reusable skill from it.

TASK TYPE: {task_type}
GOAL: {goal}

STEPS TAKEN:
{steps_block}

RESULT SUMMARY:
{result}

Extract and return a JSON object with exactly these fields:
{
  "name": "short skill name (5–10 words)",
  "description": "one sentence describing what this skill does and when to use it",
  "procedure": "numbered step-by-step procedure (markdown list, 3–8 steps)",
  "pitfalls": "common mistakes or gotchas to avoid (1–3 bullet points)",
  "verification": "how to verify the task succeeded (1–3 checks)",
  "tags": ["tag1", "tag2", "tag3"],
  "language": "python | typescript | javascript | bash | any"
}"""


def _infer_dependencies_from_code(
    code_snippet: str,
    language: str,
    registry
) -> List[str]:
    """
    Analyze code snippet to infer dependencies on existing skills.

    Args:
        code_snippet: The code to analyze
        language: Programming language identifier
        registry: SkillRegistry instance to look up potential dependencies

    Returns:
        List of skill IDs that are likely dependencies
    """
    dependencies = set()

    if not code_snippet or not code_snippet.strip():
        return list(dependencies)

    # Normalize code for analysis
    code_lower = code_snippet.lower()
    lines = code_snippet.split('\n')

    # Language-specific dependency patterns
    if language in ("python", "py"):
        # Python imports
        import_patterns = [
            r'^\s*import\s+([a-zA-Z_][a-zA-Z0-9_]*)',
            r'^\s*from\s+([a-zA-Z_][a-zA-Z0-9_]*)\s+import',
            r'^\s*from\s+([a-zA-Z_][a-zA-Z0-9_.]*)\s+import\s+',
        ]

        for pattern in import_patterns:
            for line in lines:
                match = re.match(pattern, line)
                if match:
                    module_name = match.group(1).split('.')[0]  # Get top-level module
                    dep_skills = _find_skills_by_name_or_tags(registry, module_name, language)
                    dependencies.update(dep_skills)

    elif language in ("javascript", "typescript", "ts", "js"):
        # JS/TS imports and requires
        import_patterns = [
            r'require\s*\(\s*["\']([^"\']+)["\']\s*\)',
            r'import\s+.*\s+from\s+["\']([^"\']+)["\']',
            r'import\s+["\']([^"\']+)["\']',
        ]

        for pattern in import_patterns:
            for line in lines:
                matches = re.findall(pattern, line)
                for match in matches:
                    # Extract module name (remove path extensions and ./ prefixes)
                    module_name = re.sub(r'^[\./]+', '', match)
                    module_name = re.sub(r'\.[jt]sx?$', '', module_name)
                    dep_skills = _find_skills_by_name_or_tags(registry, module_name, language)
                    dependencies.update(dep_skills)

    elif language in ("gdscript", "gd"):
        # GDScript dependencies
        # preload() and load() calls
        preload_pattern = r'preload\s*\(\s*["\']([^"\']+)["\']\s*\)'
        load_pattern = r'load\s*\(\s*["\']([^"\']+)["\']\s*\)'

        for pattern in [preload_pattern, load_pattern]:
            for line in lines:
                matches = re.findall(pattern, line)
                for match in matches:
                    # Extract resource name without path and extension
                    res_name = re.sub(r'^[\./]+', '', match)
                    res_name = re.sub(r'\.[a-zA-Z]+$', '', res_name)
                    res_name = res_name.split('/')[-1]  # Get filename only
                    dep_skills = _find_skills_by_name_or_tags(registry, res_name, language)
                    dependencies.update(dep_skills)

        # extends keyword
        extends_pattern = r'^\s*extends\s+["\']([^"\']+)["\']'
        for line in lines:
            match = re.match(extends_pattern, line)
            if match:
                base_class = match.group(1).split('.')[-1]  # Get class name
                dep_skills = _find_skills_by_name_or_tags(registry, base_class, language)
                dependencies.update(dep_skills)

    # Language-agnostic patterns: look for function calls that might indicate dependencies
    # This is more heuristic and should be used carefully
    function_call_pattern = r'([a-zA-Z_][a-zA-Z0-9_]*)\s*\('
    for line in lines:
        matches = re.findall(function_call_pattern, line)
        for match in matches:
            # Skip common language keywords and built-ins
            if match.lower() in ('if', 'for', 'while', 'def', 'function', 'class', 'return',
                               'var', 'let', 'const', 'print', 'log', 'get', 'set'):
                continue
            # Look for skills matching this function name
            dep_skills = _find_skills_by_name_or_tags(registry, match, language)
            dependencies.update(dep_skills)

    return list(dependencies)


def _find_skills_by_name_or_tags(registry, term: str, language: str) -> Set[str]:
    """
    Find skill IDs that match a term by name, tags, or other attributes.

    Args:
        term: Search term
        language: Programming language to filter by

    Returns:
        Set of matching skill IDs
    """
    matches = set()
    term_lower = term.lower()

    try:
        # Get all skills (this might be inefficient for large registries,
        # but acceptable for now as harvesting is infrequent)
        all_skills = registry.get_all_skills()  # We'll need to add this method

        for skill in all_skills:
            # Check name similarity
            if term_lower in skill.name.lower() or skill.name.lower() in term_lower:
                matches.add(skill.id)
                continue

            # Check tags
            for tag in skill.tags:
                if term_lower in tag.lower() or tag.lower() in term_lower:
                    matches.add(skill.id)
                    break

            # Check description for keywords
            if term_lower in skill.description.lower():
                matches.add(skill.id)

    except Exception:
        # If we can't get all skills, fall back to search (if available)
        try:
            # Try to search by name
            name_results = registry.search(term, top_k=5)
            for skill_dict in name_results:
                matches.add(skill_dict["id"])
        except Exception:
            pass  # If search fails, continue with empty matches

    return matches


async def _harvest_with_dependencies(
    task_type: str,
    goal: str,
    steps: List[str],
    result: str,
) -> Optional[str]:
    """
    Enhanced harvest function that infers dependencies from code.
    """
    steps_block = "\n".join(f"  {i+1}. {s}" for i, s in enumerate(steps[:20]))
    prompt = _HARVEST_PROMPT.format(
        task_type=task_type,
        goal=goal[:500],
        steps_block=steps_block,
        result=(result or "")[:400],
    )

    try:
        raw = await llm_call(prompt, system=_HARVEST_SYSTEM, mode="code", json_mode=True)
    except Exception as e:
        print(f"[skill_harvester] LLM call failed: {e}")
        return None

    try:
        # Strip optional markdown fences
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.MULTILINE)
        data = json.loads(cleaned)
    except Exception as e:
        print(f"[skill_harvester] JSON parse failed: {e} | raw[:200]={raw[:200]}")
        return None

    name        = str(data.get("name", "")[:80]).strip()
    description = str(data.get("description", "")[:300]).strip()
    procedure   = str(data.get("procedure", "")[:2000]).strip()
    pitfalls    = str(data.get("pitfalls", "")[:500]).strip()
    verification = str(data.get("verification", "")[:400]).strip()
    tags        = [str(t)[:40] for t in data.get("tags", []) if t][:8]
    language    = str(data.get("language", "any"))

    if not name or not description or not procedure:
        print(f"[skill_harvester] Incomplete skill data — skipping.")
        return None

    code_snippet = f"# Procedure\n{procedure}\n\n# Pitfalls\n{pitfalls}\n\n# Verification\n{verification}"

    # NEW: Infer dependencies from code snippet
    registry = get_skill_registry()
    inferred_deps = _infer_dependencies_from_code(code_snippet, language, registry)

    tags += [f"auto:{task_type}", f"goal:{goal[:30]}"]

    try:
        skill_id = await registry.add(
            name=name,
            description=description,
            code_snippet=code_snippet,
            language=language,
            tags=list(dict.fromkeys(tags)),
            source="auto",
            metadata={
                "task_type":   task_type,
                "goal":        goal[:200],
                "harvested_at": time.time(),
                "steps_count": len(steps),
            },
            depends_on=inferred_deps,  # NEW: Pass inferred dependencies
        )
        print(f"[skill_harvester] ✅ Harvested skill '{name}' (id={skill_id}) from {task_type} task")
        if inferred_deps:
            print(f"[skill_harvester]   Inferred dependencies: {inferred_deps}")
        return skill_id
    except Exception as e:
        print(f"[skill_harvester] Registry write failed: {e}")
        return None


async def maybe_harvest_skill(
    task_type: str,
    goal: str,
    steps: List[str],
    result: str = "",
) -> Optional[str]:
    """
    Fire-and-forget entry point. Returns the new skill_id on success,
    None if skipped or failed.
    """
    if len(steps) < _MIN_STEPS:
        return None

    async with _semaphore:
        return await _harvest_with_dependencies(task_type, goal, steps, result)