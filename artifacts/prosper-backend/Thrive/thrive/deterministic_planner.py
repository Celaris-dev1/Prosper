"""Deterministic planner — the offline-capable default.

Encodes the canonical research flow (search → crystallize → write cited
report) as rules over assembled context. Used when THRIVE_DEFAULT_PLANNER
is 'deterministic' or when no LLM provider is reachable, so the whole
system is verifiable without network. LLMPlanner is a drop-in swap.

Report WRITING goes through ReportSynthesizer: LLM prose when the BYOK
chain answers, extractive bullets otherwise — same citations, same
UNTRUSTED tagging either way.
"""
from __future__ import annotations

from pathlib import Path

from .planner import Proposal
from .synthesis import ReportSynthesizer


class DeterministicPlanner:
    def __init__(self, store=None, llm_router=None):
        self.store = store
        self.synth = ReportSynthesizer(llm_router)

    async def propose(self, context: dict) -> Proposal:
        goal = context["goal"]
        criteria = goal.get("done_criteria") or []
        memory = context.get("memory") or []

        om = next((c for c in criteria
                   if c.get("type") == "output_match"), None)
        if om:
            path = Path(om["path"])
            if not path.exists():
                useful = [m for m in memory
                          if len(m.get("content", "")) >= 30]
                if useful:
                    content, engine = await self.synth.synthesize(
                        goal["description"], useful)
                    return Proposal(
                        decision_summary=(
                            f"Assemble cited report ({engine}) from "
                            f"{len(useful)} retrieved crystals into "
                            f"{om['path']}"),
                        decision="act", tool_name="write_report",
                        tool_args={"path": om["path"],
                                   "content": content},
                        confidence=0.8)
                return Proposal(
                    decision_summary=f"Search sources for: "
                                     f"{goal['description'][:80]}",
                    decision="act", tool_name="search_sources",
                    tool_args={"query": goal["description"]},
                    confidence=0.7)

        quiz = next((c for c in criteria
                     if c.get("type") == "self_quiz_threshold"), None)
        if quiz and not memory:
            return Proposal("No crystals yet — search sources first",
                            "act", "search_sources",
                            {"query": goal["description"]}, 0.6)

        # ---- domain-specific flows FIRST, research as the fallback ----
        actions = [a.get("tool_name") for a in
                   context.get("recent_actions", [])]

        # Build flow ("build me X in the sandbox"): draft via LLM, run
        # it in the hardened sandbox, then ask the human to confirm.
        if goal.get("domain") == "code" and not om and not quiz:
            drafted = self._drafted_path(goal)
            ran = "sandbox_exec" in actions
            if drafted is not None and not Path(drafted).exists():
                return Proposal(
                    decision_summary=f"Draft a program for: "
                                     f"{goal['description'][:80]}",
                    decision="act", tool_name="draft_code",
                    tool_args={"spec": goal["description"],
                               "goal_id": goal["id"]},
                    confidence=0.7)
            if drafted is not None and Path(drafted).exists() and not ran:
                return Proposal(
                    decision_summary="Run the draft inside the hardened "
                                     "sandbox",
                    decision="act", tool_name="sandbox_exec",
                    tool_args={"path": drafted}, confidence=0.7)

        # Schedule flow ("schedule X tomorrow at 3pm"): parse the when,
        # propose the calendar mutation — policy checkpoints it.
        if goal.get("domain") == "schedule":
            when = self.parse_when(goal["description"])
            created = "calendar_create" in actions
            if when and not created:
                title = self._schedule_title(goal["description"])
                return Proposal(
                    decision_summary=f"Create calendar event "
                                     f"{title!r} at {when[0]}",
                    decision="act", tool_name="calendar_create",
                    tool_args={"title": title,
                               "start_ts": when[0],
                               "end_ts": when[1],
                               "goal_id": goal["id"]},
                    confidence=0.7)
            if not when:
                return Proposal(
                    decision_summary="Could not parse a date/time from "
                                     "the request",
                    decision="stuck", confidence=0.3)

        # Goals judged by a human (or with no mechanical criterion) still
        # deserve the canonical research flow: gather sources, produce a
        # cited deliverable, THEN ask for confirmation. Claiming done on
        # an empty desk is what stranded the trucks goals.
        if not om and not quiz:
            searched_before = "search_sources" in actions
            memory_reads = sum(1 for a in context.get("recent_actions", [])
                               if a.get("tool_name") == "read_memory")
            # rough count of materials gathered so far (memory +
            # search). The synthesizer wants >=6 to produce a real
            # multi-section report.
            relevant = self._relevant_memory(goal, memory)
            n_materials = len(relevant)
            n_searches = sum(1 for a in context.get("recent_actions", [])
                             if a.get("tool_name") == "search_sources")
            n_writes = sum(1 for a in context.get("recent_actions", [])
                           if a.get("tool_name") == "write_report")
            # decompose the topic into sub-angles so each one becomes
            # a section in the synthesized report
            sub_angles = self._sub_angles(goal, already_searched=searched_before)
            # 1) read memory once per sub-angle — but skip if we
            # already have plenty of relevant material in context
            if (sub_angles and memory_reads < len(sub_angles)
                    and not searched_before
                    and n_materials < 3):
                angle = sub_angles[memory_reads]
                return Proposal(
                    decision_summary=(
                        f"Gather memory crystals on sub-angle "
                        f"{memory_reads+1}/{len(sub_angles)}: {angle}"),
                    decision="act", tool_name="read_memory",
                    tool_args={"query": angle, "k": 5},
                    confidence=0.7)
            # 2) search the corpus for fresh material
            if not searched_before and not sub_angles:
                # no decomposition possible; just search the description
                return Proposal(
                    decision_summary=f"No usable sources yet — search "
                                     f"for: {goal['description'][:80]}",
                    decision="act", tool_name="search_sources",
                    tool_args={"query": goal["description"]},
                    confidence=0.7)
            if sub_angles and n_searches < len(sub_angles) \
                    and n_materials < 8 \
                    and n_materials < 2 * len(sub_angles):
                angle = sub_angles[n_searches]
                return Proposal(
                    decision_summary=(
                        f"Search sub-angle {n_searches+1}/"
                        f"{len(sub_angles)}: {angle}"),
                    decision="act", tool_name="search_sources",
                    tool_args={"query": angle, "max_results": 6},
                    confidence=0.7)
            # 3) write the multi-section report
            if relevant and n_writes == 0:
                report = self._deliverable_path(goal)
                if report is not None:
                    # enrich the materials list with sections so the
                    # synthesizer can group per sub-angle
                    sectioned = self._section_materials(goal, relevant)
                    content, engine = await self.synth.synthesize(
                        goal["description"], sectioned)
                    return Proposal(
                        decision_summary=(
                            f"Assemble long-form cited research "
                            f"deliverable ({engine}, {len(content)}b) "
                            f"at {report} for human review"),
                        decision="act", tool_name="write_report",
                        tool_args={"path": str(report),
                                   "content": content},
                        confidence=0.8)

        # nothing actionable left to propose; claim done — the verifier
        # still runs and remains the authority.
        return Proposal(
            decision_summary="All plannable work complete; requesting "
                             "verification of done_criteria.",
            decision="done", confidence=0.6)

    # generic scaffolding in goal descriptions — never counts as
    # evidence that a crystal is about THIS goal ("research about X"
    # must match on X, not on 'research')
    _SCAFFOLD = {"research", "about", "find", "info", "information",
                 "tell", "topic", "general", "please", "learn",
                 "study", "look", "report", "write", "stuff", "things"}

    def _relevant_memory(self, goal: dict, memory: list) -> list:
        """Only crystals actually ABOUT this goal count as material.
        Matching ignores scaffolding words: one distinctive shared term
        suffices ('trucks' in 'research about trucks'), but pure
        scaffold overlap does not."""
        from .memory.crystals import CrystalMemory
        q = CrystalMemory._informative_tokens(goal["description"])
        distinctive = q - self._SCAFFOLD
        if not distinctive:
            distinctive = q
        out = []
        for m in memory or []:
            if len(m.get("content", "")) < 30:
                continue
            terms = CrystalMemory._informative_tokens(
                f"{m.get('title', '')} {m.get('content', '')}")
            if distinctive & terms:
                out.append(m)
        return out

    # -- multi-section deep-dive -------------------------------------------

    # Generic sub-angle templates — combined with the topic's distinctive
    # tokens to produce concrete search queries. Keeps the planner offline.
    _SUB_ANGLE_TEMPLATES = (
        "overview of {topic}",
        "history of {topic}",
        "{topic} types and categories",
        "{topic} examples and cases",
        "{topic} how it works",
        "{topic} advantages and disadvantages",
        "{topic} current research",
        "{topic} practical applications",
    )

    def _sub_angles(self, goal: dict, already_searched: bool) -> list[str]:
        """Decompose the topic into 5-8 sub-angles for multi-section
        research. Pure-string decomposition: no LLM, no network, fully
        deterministic so the planner is testable offline."""
        from .memory.crystals import CrystalMemory
        q = CrystalMemory._informative_tokens(goal["description"])
        topic_words = [w for w in q
                       if w.lower() not in self._SCAFFOLD
                       and len(w) >= 4]
        if not topic_words:
            # last-ditch: use the raw description
            topic = goal["description"].strip().rstrip(".")[:60]
            if not topic:
                return []
        else:
            topic = " ".join(topic_words[:4])[:60].strip()
        angles = [tpl.format(topic=topic) for tpl in self._SUB_ANGLE_TEMPLATES]
        return angles[:6]

    def _section_materials(self, goal: dict,
                           materials: list[dict]) -> list[dict]:
        """Tag each material with a section name so the synthesizer
        can produce one subsection per angle. Heuristic: assign by
        overlap with each sub-angle's distinctive tokens."""
        from .memory.crystals import CrystalMemory
        angles = self._sub_angles(goal, already_searched=True)
        if not angles:
            return [{**m, "section": "Background"} for m in materials]
        # precompute angle token sets
        angle_tokens = []
        for a in angles:
            toks = CrystalMemory._informative_tokens(a)
            angle_tokens.append(toks)
        out = []
        for m in materials:
            text = f"{m.get('title', '')} {m.get('content', '')}"
            mtoks = CrystalMemory._informative_tokens(text)
            best_i, best_score = 0, -1
            for i, at in enumerate(angle_tokens):
                score = len(mtoks & at)
                if score > best_score:
                    best_i, best_score = i, score
            section = angles[best_i].replace(goal.get("description", "")
                                             [:40], "").strip(" .,?") \
                or angles[best_i]
            out.append({**m, "section": section[:60]})
        return out

    # ---- schedule parsing -------------------------------------------------

    _WHEN_RE = None

    @classmethod
    def parse_when(cls, text: str) -> tuple[str, str] | None:
        """Deterministic when-parser v1: 'today|tomorrow at H[:MM]
        [am|pm]' or an explicit ISO datetime. Returns
        (start_iso, end_iso) with end = start + 1h."""
        import re
        from datetime import datetime, timedelta
        if cls._WHEN_RE is None:
            cls._WHEN_RE = re.compile(
                r"\b(today|tomorrow)\s+(?:at\s+)?(\d{1,2})(?::(\d{2}))?"
                r"\s*(am|pm)?\b", re.I)
        m = cls._WHEN_RE.search(text.lower())
        if m:
            day = 1 if m.group(1) == "tomorrow" else 0
            hour = int(m.group(2))
            minute = int(m.group(3) or 0)
            ap = (m.group(4) or "").lower()
            if ap == "pm" and hour < 12:
                hour += 12
            if ap == "am" and hour == 12:
                hour = 0
            start = (datetime.now().replace(microsecond=0,
                                            second=0, minute=minute,
                                            hour=hour) +
                     timedelta(days=day))
        else:
            iso = re.search(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", text)
            if not iso:
                return None
            try:
                start = datetime.fromisoformat(iso.group(0))
            except ValueError:
                return None
        return start.isoformat(), (start + timedelta(hours=1)) \
            .isoformat()

    @staticmethod
    def _schedule_title(description: str) -> str:
        """Strip scheduling scaffolding from the description for the
        event title."""
        import re
        t = re.sub(r"(?i)^schedule\s+", "", description)
        t = re.sub(r"(?i)\b(today|tomorrow)\s+at\s+.*$", "", t)
        return t.strip(" ,.") or "event"

    def _drafted_path(self, goal: dict) -> str | None:
        """Where this goal's code draft lives (mirrors draft_code)."""
        import re as _re
        words = _re.sub(r"[^a-z0-9]+", "-",
                        goal["description"].lower()).strip("-")[:40]
        suffix = goal["id"].replace("goal_", "")[-8:]
        here = Path(__file__).resolve().parent
        base = self.store.db_path.parent if self.store else \
            here.parent / "data"
        return str(base / "workspace" / "builds" /
                   f"{words or 'draft'}-{suffix}.py")

    def _deliverable_path(self, goal: dict) -> str | None:
        """Cited report inside the Thrive data workspace (scratch space,
        so policy keeps it reversible — no checkpoint needed). One file
        PER GOAL: rerunning the same topic must do fresh research, not
        mistake last run's artifact for its own."""
        import re as _re
        words = _re.sub(r"[^a-z0-9]+", "-",
                        goal["description"].lower()).strip("-")
        slug = (words or "goal")[:48]
        suffix = goal["id"].replace("goal_", "")[-8:]
        here = Path(__file__).resolve().parent      # thrive/
        default_data = here.parent / "data"         # Thrive/data
        base = self.store.db_path.parent if self.store else default_data
        return str(base / "workspace" / "reports" /
                   f"{slug}-{suffix}.md")
