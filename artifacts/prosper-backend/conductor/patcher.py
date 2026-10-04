"""Targeted repair: fix the few files a gate blamed instead of regenerating the whole unit.

A gate failure is usually a handful of lines in one or two files (a wrong import path, a missing name, a call with the wrong arguments).
Regenerating the unit costs minutes and often moves the hole elsewhere; a patch sends only the blamed file and its errors and takes seconds.
Every patch is checked before it touches disk; when it cannot be trusted nothing is written and the caller falls back to regeneration.

    patch_files(project_dir, unit, problems, llm=...)    -> paths rewritten
    continue_truncated(body, path, llm=...)               -> the file completed from where the model stopped, or None
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Awaitable, Callable, Dict, List, Optional

MAX_FILE_CHARS = 24000          # larger files are regenerated, not patched: the reply would be cut off
_FENCE = re.compile(r"```[\w+-]*\s*\n(.*?)```", re.S)
_SYS = "You repair one source file. You output the complete corrected file and nothing else."

LLM = Callable[..., Awaitable[str]]


def _blamed_files(project_dir: Path, unit: str, problems: List[str]) -> Dict[str, List[str]]:
    """{path relative to the unit: [problem lines]} for lines that start with an existing file's path."""
    root = Path(project_dir) / unit
    out: Dict[str, List[str]] = {}
    for line in problems:
        m = re.match(r"\s*(?:\[[^\]]+\]\s*)?(?:" + re.escape(unit) + r"/)?([\w./@-]+\.(?:ts|tsx|js|jsx|mjs|gd|py)):?(\d+)?", line)
        if not m:
            continue
        rel = m.group(1)
        if (root / rel).is_file():
            out.setdefault(rel, []).append(line.strip())
    return out


def _code_of(reply: str) -> str:
    reply = reply or ""
    blocks = _FENCE.findall(reply)
    if blocks:
        return max(blocks, key=len).rstrip() + "\n"
    return reply.strip() + "\n" if reply.strip() else ""


def _trustworthy(old: str, new: str, rel: str) -> Optional[str]:
    """None when `new` may replace `old`, else the reason it may not."""
    from conductor.builder import _completeness_gate
    if not new.strip():
        return "empty reply"
    if len(new) < 0.6 * len(old):
        return f"reply is {len(new)} chars against {len(old)}: the model dropped code"
    bad = _completeness_gate([{"path": rel, "body": new}])
    if bad:
        return bad[0]
    import difflib
    if difflib.SequenceMatcher(None, old, new, autojunk=False).quick_ratio() > 0.999 and abs(len(new) - len(old)) < 20 \
            and len([1 for x, y in zip(old.splitlines(), new.splitlines()) if x != y]) < 2:
        return "reply changed almost nothing, so the problem is not fixed by a local edit"
    if re.search(r"\b(TODO|FIXME|placeholder)\b", new) and not re.search(r"\b(TODO|FIXME|placeholder)\b", old):
        return "reply added placeholders"
    return None


async def patch_files(project_dir: Path, unit: str, problems: List[str], llm: LLM, context: str = "", max_files: int = 3) -> List[str]:
    """Rewrite up to `max_files` of the unit's files that `problems` name. Returns the unit-relative paths written."""
    root = Path(project_dir) / unit
    blamed = _blamed_files(project_dir, unit, problems)
    written: List[str] = []
    for rel, lines in list(blamed.items())[:max_files]:
        path = root / rel
        try:
            old = path.read_text(encoding="utf-8")
        except Exception:
            continue
        if len(old) > MAX_FILE_CHARS:
            print(f"[patcher] {unit}/{rel} is {len(old)} chars: too large to patch, leaving it for regeneration")
            continue
        prompt = (
            f"File `{rel}` of unit `{unit}` fails a build check. Fix ONLY the problems listed, keep everything else exactly as it is, "
            "and return the complete corrected file in one code block. Do not remove features, shorten the file or add placeholders.\n\n"
            "PROBLEMS:\n" + "\n".join(f"- {x[:600]}" for x in lines[:12])
            + (f"\n\nFACTS YOU MAY RELY ON:\n{context[:3000]}" if context else "")
            + f"\n\nCURRENT FILE:\n```\n{old}\n```")
        try:
            reply = await llm(prompt, system=_SYS, mode="code")
        except Exception as e:
            print(f"[patcher] {unit}/{rel}: model call failed: {e}")
            continue
        new = _code_of(reply)
        why = _trustworthy(old, new, rel)
        if why:
            print(f"[patcher] {unit}/{rel}: patch refused ({why})")
            continue
        path.write_text(new, encoding="utf-8")
        written.append(rel)
        print(f"[patcher] {unit}/{rel}: patched ({len(lines)} problem(s), {len(old)}→{len(new)} chars)")
    return written


async def continue_truncated(body: str, path: str, llm: LLM, tail_lines: int = 40) -> Optional[str]:
    """A reply cut off mid-file: ask the model for the rest, from the last lines, instead of regenerating from scratch.

    Returns the joined file when it passes the completeness gate, else None."""
    from conductor.builder import _completeness_gate
    lines = (body or "").rstrip("\n").split("\n")
    tail = "\n".join(lines[-tail_lines:])
    prompt = (
        f"Your reply was cut off while writing `{path}`. Below are its last {min(tail_lines, len(lines))} lines. "
        "Continue from exactly where it stops: output ONLY the code that follows, starting mid-line if the last line is incomplete. "
        "Close every open bracket and finish the file. No explanation, no repeated lines, no code fence.\n\n" + tail)
    try:
        rest = await llm(prompt, system="You continue a source file exactly where it stopped.", mode="code")
    except Exception:
        return None
    rest = re.sub(r"^```[\w+-]*\s*\n|\n```\s*$", "", (rest or "").strip())
    if not rest.strip():
        return None
    # the model sometimes repeats the last line(s): drop the overlap
    for n in range(min(len(lines), 6), 0, -1):
        head = "\n".join(lines[-n:]).strip()
        if head and rest.startswith(head):
            lines = lines[:-n]
            break
    cut = lines[-1] if lines else ""
    if _midline(cut):
        joined = "\n".join(lines[:-1] + [cut + rest])     # the cut-off line continues
    else:
        joined = "\n".join(lines + [rest])
    joined = joined.rstrip("\n") + "\n"
    return None if _completeness_gate([{"path": path, "body": joined}]) else joined


def _midline(last: str) -> bool:
    """True when the cut-off line looks unfinished (the continuation then joins it instead of starting a new line)."""
    s = last.rstrip()
    return bool(s) and not s.endswith((";", "{", "}", ")", "]", ","))
