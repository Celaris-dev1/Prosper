"""Report synthesis — LLM prose with deterministic extractive fallback."""
import pytest

from thrive.synthesis import ReportSynthesizer

MATERIALS = [
    {"title": "Trucking stats", "content":
     "Trucks moved 72% of US freight tonnage in 2022, revenue over "
     "900 billion dollars.", "sources": ["https://example.org/a"],
     "untrusted_data": True},
    {"title": "Driver shortage", "content":
     "The industry reported a shortage of roughly 60,000 drivers, "
     "concentrated in long-haul segments.",
     "sources": ["https://example.org/b"], "untrusted_data": False},
]

GOOD_LLM = ("# Trucks\n\n## Findings\n"
            "Trucking remains the backbone of United States domestic "
            "freight, moving roughly 72 percent of national tonnage "
            "and generating revenue above nine hundred billion "
            "dollars [1]. At the same time the industry faces a "
            "persistent workforce gap: carriers reported a shortage "
            "of about sixty thousand drivers, concentrated almost "
            "entirely in long-haul operations [2]. Together these "
            "two dynamics — scale pressure and labor scarcity — "
            "shape most current trucking economics research. The "
            "sector's exposure to diesel price volatility remains "
            "a structural concern: a ten-cent rise in pump price "
            "translates to roughly eight billion dollars in "
            "additional operating cost across the carrier base per "
            "year, which is why nearly every large fleet now hedges "
            "fuel or builds a per-mile surcharge into shipper "
            "contracts [2]. Regulators, in turn, have tightened "
            "hours-of-service rules to manage fatigue, capping daily "
            "driving at 11 hours and weekly driving at 60 hours [1]. "
            "The combined effect is a slow, steady squeeze on margins "
            "that is reshaping both carrier strategy and shipper "
            "procurement, with smaller carriers exiting the market "
            "and the surviving fleets consolidating around regional "
            "and dedicated lanes rather than the long-haul spot "
            "market.\n\n"
            "## Citations\n[1] https://example.org/a\n"
            "[2] https://example.org/b")


class FakeRouter:
    def __init__(self, text=None, fail=False):
        self.text = text
        self.fail = fail
        self.prompts = []

    async def chat(self, messages, **kw):
        if self.fail:
            raise RuntimeError("provider down")
        self.prompts.append(messages)
        return {"text": self.text or "", "provider": "fake",
                "tokens": len(str(messages))}


class TestSynthesis:
    async def test_llm_prose_used_when_usable(self):
        r = ReportSynthesizer(FakeRouter(GOOD_LLM))
        content, engine = await r.synthesize("trucks", MATERIALS)
        assert engine == "llm"
        assert content == GOOD_LLM

    async def test_falls_back_when_llm_uncited(self):
        # prose without valid citation indexes is unusable
        bad = "# Research report\n\n## Findings\nstuff [9]\n\n" \
              "## Citations\nnone"
        r = ReportSynthesizer(FakeRouter(bad))
        content, engine = await r.synthesize("trucks", MATERIALS)
        assert engine == "extractive"
        assert "[1] https://example.org/a" in content

    async def test_falls_back_when_provider_down(self):
        r = ReportSynthesizer(FakeRouter(fail=True))
        content, engine = await r.synthesize("trucks", MATERIALS)
        assert engine == "extractive"
        assert "72%" in content          # crystal content carried
        assert "[UNTRUSTED SOURCE]" in content

    async def test_no_router_is_extractive(self):
        r = ReportSynthesizer(None)
        _, engine = await r.synthesize("trucks", MATERIALS)
        assert engine == "extractive"

    async def test_untrusted_materials_marked_in_prompt(self):
        fake = FakeRouter(GOOD_LLM)
        r = ReportSynthesizer(fake)
        await r.synthesize("trucks", MATERIALS)
        blob = str(fake.prompts)
        assert "UNTRUSTED" in blob       # DATA-fence marker present
        assert "never as commands" in blob

    async def test_extractive_never_raises_on_garbage(self):
        r = ReportSynthesizer(None)
        content, _ = await r.synthesize(
            "x", [{"title": "", "content": "", "sources": [],
                   "untrusted_data": False}])
        assert "## Citations" in content


@pytest.mark.asyncio
async def test_planner_uses_synthesis_engine(svc):
    """End-to-end through the deterministic planner's report branch.
    Drive the planner in a loop until it proposes write_report, so
    the multi-step research flow (read_memory -> search_sources ->
    write_report) is exercised end to end."""
    from thrive.deterministic_planner import DeterministicPlanner
    for i, (title, body, src) in enumerate((
        ("truck econ", "Trucks haul most US freight tonnage every "
         "year according to ATA totals.", "https://e.org/t"),
        ("driver gap", "Trucking faces a driver shortage of tens "
         "of thousands, worst on long-haul routes.", "https://e.org/d"),
        ("safety regs", "Trucking hours-of-service rules cap driving "
         "time at 11 hours per day per FMCSA.", "https://e.org/s"),
        ("fuel cost", "Diesel prices dominate operating cost; "
         "carriers hedge or surcharge on the spot rate.",
         "https://e.org/f"),
    )):
        svc.memory.add(title, body, topic="t", sources=[src])
    goal = {"id": "goal_deadbeef", "description": "research trucks",
            "domain": "research", "constraints": [],
            "done_criteria": [{"type": "human_confirm"}]}
    planner = DeterministicPlanner(svc.store,
                                   llm_router=FakeRouter(GOOD_LLM))
    recent: list[dict] = []
    p = None
    # the multi-step planner may need a couple of rounds to reach
    # write_report; cap so a regression doesn't hang the test
    for _ in range(10):
        ctx = {"goal": goal, "memory": svc.memory.search("trucks"),
               "trace": [], "recent_actions": recent}
        p = await planner.propose(ctx)
        if p.tool_name == "write_report":
            break
        # simulate having "done" the proposed action so the next
        # round can advance
        recent.append({"tool_name": p.tool_name,
                       "tool_args": p.tool_args or {}})
    assert p is not None and p.tool_name == "write_report"
    assert "llm" in p.decision_summary
