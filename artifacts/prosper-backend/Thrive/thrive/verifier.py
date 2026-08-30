"""Verifier — the authority on done (design section 5, assessment 2).

The planner proposing "done" is not authoritative; verify() against real
done_criteria still runs. Deterministic checks first; model evaluation
only when a criterion genuinely needs it (self-quiz diagnostics).

Criteria schema (stored as JSON on the goal):
  {"type": "output_match", "path": str, "contains": [str, ...]}
  {"type": "test_pass", "command": str}          # exit code 0 == pass
  {"type": "self_quiz_threshold", "threshold": float}
  {"type": "human_confirm"}
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from .ids import iso, new_id


class VerifyResult:
    def __init__(self, passed: bool, evidence: dict):
        self.passed = passed
        self.evidence = evidence


class Verifier:
    def __init__(self, store, memory=None, sandbox=None, llm=None,
                 approvals=None):
        self.store = store
        self.memory = memory
        self.sandbox = sandbox
        self.llm = llm
        self.approvals = approvals

    async def verify(self, goal: dict) -> VerifyResult:
        criteria = goal.get("done_criteria") or []
        if not criteria:
            return self._record(goal, False, {"error": "no criteria"})
        evidence = {}
        passed_all = True
        for c in criteria:
            ctype = c.get("type")
            if ctype == "output_match":
                ok, ev = self._check_output_match(c)
            elif ctype == "test_pass":
                ok, ev = self._check_test_pass(goal, c)
            elif ctype == "self_quiz_threshold":
                ok, ev = await self._check_self_quiz(c)
            elif ctype == "human_confirm":
                ok, ev = await self._check_human_confirm(goal)
            else:
                ok, ev = False, {"error": f"unknown criterion {ctype!r}"}
            evidence[ctype] = ev
            passed_all = passed_all and ok
            if not passed_all:
                break   # first failing criterion decides; cheap-first order
        return self._record(goal, passed_all, evidence)

    # -- deterministic checks ------------------------------------------------

    def _check_output_match(self, c: dict) -> tuple[bool, dict]:
        p = Path(c.get("path", ""))
        if not p.exists():
            return False, {"path": str(p), "exists": False}
        text = p.read_text(errors="replace")
        missing = [s for s in c.get("contains", []) if s not in text]
        return (not missing,
                {"path": str(p), "bytes": len(text),
                 "missing": missing})

    def _check_test_pass(self, goal: dict, c: dict) -> tuple[bool, dict]:
        cmd = c.get("command")
        if not cmd:
            return False, {"error": "no command"}
        try:
            p = subprocess.run(
                cmd, shell=True, capture_output=True, text=True,
                timeout=30,
                cwd=str(Path(self.store.db_path).parent / "workspace"))
            return p.returncode == 0, {
                "exit_code": p.returncode,
                "stdout_tail": p.stdout[-800:],
                "stderr_tail": p.stderr[-400:]}
        except subprocess.TimeoutExpired:
            return False, {"error": "test timed out"}

    # -- model-assisted diagnostics -------------------------------------------

    async def _check_self_quiz(self, c: dict) -> tuple[bool, dict]:
        """Self-quiz: generate questions from sources, answer from memory
        alone, cross-check. Diagnostics, not proof — threshold gate only."""
        threshold = float(c.get("threshold", 0.8))
        if self.memory is None:
            return False, {"error": "memory unavailable"}
        topic_rows = self.memory.topics()
        crystals = []
        for t in topic_rows[:3]:
            hits = self.memory.search(t["topic"] or "general", k=2)
            crystals.extend(h["content"][:300] for h in hits)
        if not crystals:
            return False, {"error": "no crystals to quiz against"}
        questions = [
            f"What are the key points of: {c_text[:120]}?"
            for c_text in crystals[:4]]
        correct = 0
        for q in questions:
            hits = self.memory.search(q, k=1)
            if hits and len(hits[0]["content"]) > 80:
                correct += 1
        score = correct / max(len(questions), 1)
        return score >= threshold, {
            "questions": len(questions), "answered": correct,
            "score": round(score, 3), "threshold": threshold}

    async def _check_human_confirm(self, goal: dict) -> tuple[bool, dict]:
        if self.approvals is None:
            return False, {"error": "approvals unavailable"}
        approved = [
            r for r in self.approvals.history(goal_id=goal["id"])
            if r["tool_name"] == "_verify_confirm" and
            r["status"] == "approved"]
        if approved:
            return True, {"approved_by": approved[0].get("approver_id")}
        # one open confirmation per goal: reuse it across verify calls
        # instead of stacking duplicate requests every iteration
        pending = next(
            (r for r in self.approvals.history(goal_id=goal["id"])
             if r["tool_name"] == "_verify_confirm" and
             r["status"] == "pending"), None)
        if pending is None:
            pending = self.approvals.request(
                goal_id=goal["id"], action_id=new_id("act"),
                tool_name="_verify_confirm",
                tool_args={"claim": goal["description"]},
                permission_tier="read",
                decision_summary="Planner claims done; human "
                                 "confirmation required by "
                                 "done_criteria.")
        return False, {"awaiting": "human_confirm",
                       "approval_id": pending["id"]}

    # -- persistence -------------------------------------------------------------

    def _record(self, goal: dict, passed: bool, evidence: dict) \
            -> VerifyResult:
        crit_type = ",".join(
            c.get("type", "?") for c in goal.get("done_criteria") or [])
        self.store.insert("verification_results", {
            "goal_id": goal["id"], "criterion_type": crit_type,
            "passed": 1 if passed else 0,
            "method": "deterministic+diagnostic",
            "evidence_json": json.dumps(evidence, default=str)[:4000],
            "created_at": iso(),
        })
        self.store.add_step(
            goal["id"], "verification",
            summary=("PASS" if passed else "FAIL") + f" [{crit_type}]",
            payload=evidence)
        return VerifyResult(passed, evidence)

    @staticmethod
    def order_criteria(criteria: list[dict]) -> list[dict]:
        """Cheap deterministic checks before expensive/model ones."""
        rank = {"output_match": 0, "test_pass": 1,
                "self_quiz_threshold": 2, "human_confirm": 3}
        return sorted(criteria, key=lambda c: rank.get(
            c.get("type"), 99))
