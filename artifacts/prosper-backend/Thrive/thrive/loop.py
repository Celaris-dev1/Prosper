"""The core goal loop (design sections 4–7).

plan → execute → verify → complete | progress | stall→new-approach |
replans-exhausted→escalate. Every iteration checks cancellation, budget,
duration cap. Progress ≠ success: a failed attempt that narrows the
problem resets the stall counter; only repeating the IDENTICAL failure
(mechanical hash detection) forces a replan.

Sub-agents are real peer Goals running the same loop recursively:
tier only tightens, budget is an inherited slice (~40%), depth capped.
"""
from __future__ import annotations

import asyncio
from datetime import timedelta

from .approvals import ApprovalDenied, NotEligible
from .ids import iso, new_id, utcnow
from .kernel.budget import (DailyCapReached, HardCeiling,
                            SoftLimitReached)
from .kernel.policy import (ACT_PHYSICAL, PolicyDenied, PolicyDecision,
                            TIER_ORDER)
from .kernel.statemachine import (ALLOWED, AWAITING_APPROVAL, CANCELLED,
                                  COMPLETED, ESCALATED, EXECUTING,
                                  FAILED, PAUSED, PLANNING, POLICY_CHECK,
                                  VERIFYING, StateMachine)
from .kernel.store import datetime_fromiso
from .planner import PlannerError, Proposal, assemble_context
from .verifier import Verifier


class LoopContext:
    """Dependency bundle shared by all goal loops."""

    def __init__(self, store, settings, registry, policy, budget,
                 executor, approvals, memory, identity, skills, planner,
                 llm_router=None, notifier=None):
        self.store = store
        self.settings = settings
        self.registry = registry
        self.policy = policy
        self.budget = budget
        self.executor = executor
        self.approvals = approvals
        self.memory = memory
        self.identity = identity
        self.skills = skills
        self.planner = planner          # default planner factory input
        self.llm_router = llm_router
        self.notifier = notifier        # outbound comms adapter (phase 4)


class GoalRunner:
    def __init__(self, ctx: LoopContext, goal_id: str,
                 planner_override=None):
        self.ctx = ctx
        self.goal_id = goal_id
        self.sm = StateMachine(ctx.store)
        self.planner = planner_override or ctx.planner
        self._last_proposal: Proposal | None = None

    # -- public -----------------------------------------------------------

    async def run(self) -> dict:
        while True:
            goal = self.ctx.store.get_goal(self.goal_id)
            if not goal:
                return {"status": "missing"}
            if goal["status"] in (COMPLETED, FAILED, CANCELLED):
                return {"status": goal["status"]}
            if goal["status"] == PAUSED:
                # soft-limit pause: stop this task; resume spawns a new one
                return {"status": PAUSED}
            if goal["status"] == ESCALATED:
                return {"status": ESCALATED}

            guard = self._guards(goal)
            if guard == "cancel":
                self.sm.transition(goal, CANCELLED, "cancelled by guard")
                continue
            if guard == "fail":
                self.sm.transition(goal, FAILED, "guard tripped")
                continue

            # Durability (assessment 2.2): if the process died while an
            # approval was pending, resume THAT checkpoint instead of
            # re-planning and duplicating work.
            if goal["status"] == AWAITING_APPROVAL:
                await self._resume_pending(goal)
                continue

            try:
                outcome = await self._iteration(goal)
            except SoftLimitReached as e:
                self.sm.transition(
                    goal, PAUSED, f"soft limit crossed: {e}")
                self.ctx.store.log("budget", f"goal {self.goal_id} "
                                   "paused at soft limit")
                continue
            except HardCeiling as e:
                # unconditional stop; approval cannot override this
                self.ctx.store.add_step(
                    self.goal_id, "escalation",
                    summary=f"HARD CEILING: {e}")
                self.sm.transition(goal, FAILED, f"hard ceiling: {e}")
                continue
            except DailyCapReached as e:
                self.sm.transition(goal, PAUSED, f"daily cap: {e}")
                continue

            if outcome in ("completed", "failed", "escalated",
                           "cancelled"):
                return {"status": outcome}
            await asyncio.sleep(0)

    # -- guards --------------------------------------------------------------

    def _guards(self, goal: dict) -> str | None:
        if goal["started_at"]:
            started = datetime_fromiso(goal["started_at"])
            cap_h = goal["max_duration_hours"]
            if utcnow() - started > timedelta(hours=cap_h):
                self.ctx.store.add_step(
                    self.goal_id, "escalation",
                    summary=f"duration cap {cap_h}h hit")
                return "fail"
        return None

    # -- one iteration ----------------------------------------------------------

    async def _iteration(self, goal: dict) -> str:
        store, sm = self.ctx.store, self.sm
        iteration = goal["iteration"]
        store.set_goal_fields(self.goal_id, iteration=iteration + 1)

        # ---- plan ----
        sm.transition(goal, PLANNING, reason=f"iteration {iteration + 1}")
        context = self._assemble(goal)
        proposal = await self._propose(context)
        store.add_step(self.goal_id, "model_proposal",
                       summary=proposal.decision_summary[:500],
                       payload={"decision": proposal.decision,
                                "tool_name": proposal.tool_name,
                                "tool_args": _safe_args(proposal),
                                "confidence": proposal.confidence})
        self._last_proposal = proposal

        if proposal.decision == "stuck":
            if iteration == 0:
                return self._escalate(goal, immediate=True)
            stall = goal["stall_count"] + 1
            store.set_goal_fields(self.goal_id, stall_count=stall)
            if stall >= goal["stall_window"]:
                return self._replan_or_escalate(
                    goal, "planner stuck repeatedly")
            return ""

        if proposal.decision == "done":
            # planner intent is NOT authoritative — verify runs anyway
            sm.transition(goal, VERIFYING, "planner proposed done")
            result = await Verifier(
                store, memory=self.ctx.memory,
                approvals=self.ctx.approvals).verify(goal)
            if result.passed:
                return self._complete(goal, result)
            # a human_confirm criterion means WAIT for the operator —
            # waiting is not failing (trucks-goal bug: the loop used to
            # spin here, stacking confirm requests until escalation)
            awaiting = (result.evidence.get("human_confirm") or {}).get(
                "awaiting")
            if awaiting == "human_confirm":
                return await self._await_human_confirm(goal)
            # claiming done without evidence is no progress
            stall = goal["stall_count"] + 1
            store.set_goal_fields(self.goal_id, stall_count=stall)
            if stall >= goal["stall_window"]:
                return self._replan_or_escalate(
                    goal, "done claims keep failing verification")
            return ""   # keep looping; verifier evidence guides next plan

        # ---- act ----
        sm.transition(goal, POLICY_CHECK, "evaluating proposed action")
        tool_name = proposal.tool_name
        tool_args = proposal.tool_args

        try:
            decision = self.ctx.policy.evaluate(tool_name, tool_args,
                                                goal)
        except PolicyDenied as e:
            # denied/denied-unknown becomes history, not a crash — but a
            # REPEATED identical denial is no new information either.
            ahash_now = _hash_of(tool_name, tool_args)
            prior_denials = [
                s for s in store.trace(self.goal_id)
                if s["kind"] == "policy_decision"
                and (s["payload"] or {}).get("args_hash") == ahash_now]
            store.add_step(self.goal_id, "policy_decision",
                           summary=f"DENIED: {e}",
                           payload={"tool": tool_name,
                                    "args_hash": ahash_now[:16]})
            if len(prior_denials) >= 1:
                stall = goal["stall_count"] + 1
                store.set_goal_fields(self.goal_id,
                                      stall_count=stall)
                if stall >= goal["stall_window"]:
                    return self._replan_or_escalate(
                        goal, f"policy keeps denying {tool_name}")
            else:
                store.set_goal_fields(self.goal_id,
                                      stall_count=goal["stall_count"])
            return ""

        if decision.exceeds_goal_cap:
            return self._escalate(
                goal, note=f"proposed {tool_name} at tier "
                           f"{decision.effective_tier} exceeds the "
                           f"goal's permission cap")

        store.add_step(self.goal_id, "policy_decision",
                       summary=f"{decision.effective_tier} "
                               f"({', '.join(decision.reasons)})",
                       payload={"tier": decision.effective_tier,
                                "requires_approval":
                                    decision.requires_approval})

        # ---- checkpoint / approval ----
        if decision.requires_approval:
            sm.transition(goal, AWAITING_APPROVAL,
                          f"{decision.effective_tier} requires "
                          "checkpoint")
            # the immutable action record exists BEFORE the checkpoint so
            # a crash/restart can resume exactly this action
            # (assessment 2.5: approvals authorize the exact action)
            action_id = new_id("act")
            from .ids import args_hash as _ah, canonical_json as _cj, \
                idempotency_key as _ik
            ah = _ah(tool_name, tool_args)
            self.ctx.store.insert("action_attempts", {
                "id": action_id, "goal_id": self.goal_id,
                "idempotency_key": _ik(self.goal_id, ah),
                "tool_name": tool_name, "tool_version": "1",
                "args_canonical_json": _cj(tool_args),
                "args_hash": ah,
                "effective_tier": decision.effective_tier,
                "policy_reasons_json": _cj(decision.reasons),
                "status": "pending", "created_at": iso(),
            })
            apr = self.ctx.approvals.request(
                goal_id=self.goal_id,
                action_id=action_id, tool_name=tool_name,
                tool_args=tool_args,
                permission_tier=decision.effective_tier,
                decision_summary=proposal.decision_summary)
            store.add_step(self.goal_id, "approval_decision",
                           summary=f"requested {apr['id']}",
                           payload={"approval_id": apr["id"],
                                    "action_hash":
                                        apr["action_hash"][:16]})
            if self.ctx.notifier is not None:
                await self.ctx.notifier.approval_requested(apr, goal)
            resolved = await self.ctx.approvals.wait_for(apr["id"])
            # confirm-your-confirm: once approved, a PHYSICAL action parks
            # on this SAME checkpoint (no new planning, no new requests)
            # until the high-assurance second confirmation lands.
            while resolved["status"] == "approved" and \
                    resolved["permission_tier"] == ACT_PHYSICAL and \
                    not resolved.get("physical_confirmed"):
                store.add_step(
                    self.goal_id, "approval_decision",
                    summary="approved; parked awaiting "
                            "confirm-your-confirm",
                    payload={"approval_id": apr["id"]})
                await asyncio.sleep(0.3)
                resolved = self.ctx.approvals.get(apr["id"])
            if resolved["status"] != "approved":
                store.add_step(
                    self.goal_id, "approval_decision",
                    summary=f"{resolved['status']} — action skipped",
                    payload={"approval_id": apr["id"]})
                sm.transition(goal, POLICY_CHECK,
                              f"approval {resolved['status']}")
                sm.transition(goal, PLANNING,
                              "continue after unresolved checkpoint")
                # repeated denials/expiries of the SAME action must not
                # ping-pong forever: apply the stall window.
                stall = goal["stall_count"] + 1
                store.set_goal_fields(self.goal_id,
                                      stall_count=stall)
                if stall >= goal["stall_window"]:
                    return self._replan_or_escalate(
                        goal, f"checkpoint {resolved['status']} "
                              "repeatedly")
                return ""
            sm.transition(goal, POLICY_CHECK, "approved(+confirmed)")

        # ---- execute (idempotent) ----
        sm.transition(goal, EXECUTING)
        prior_attempts = store.query(
            "SELECT args_hash, status FROM action_attempts WHERE "
            "goal_id=?", (self.goal_id,))
        result = self.ctx.executor.execute(goal, tool_name, tool_args,
                                           decision)
        store.add_step(
            self.goal_id, "execution_result",
            summary=f"{result.status}"
                    + (" (idempotent replay)" if result.replayed else ""),
            payload={"ok": result.ok, "error": result.error,
                     "result": _clip(result.result)})

        # ---- progress accounting ----
        # Progress ≠ success. Mechanical rule: repeating the EXACT same
        # action (same canonical-args hash) adds no information whether it
        # "succeeded" or failed — only genuinely new actions reset the
        # stall counter. A failed attempt that narrows the problem (new
        # args, or unresolved timeout) counts as progress.
        current_hash = _hash_of(tool_name, tool_args)
        seen_before = any(a["args_hash"] == current_hash
                          for a in prior_attempts)
        previously_failed_same = any(
            a["args_hash"] == current_hash and a["status"] == "failed"
            for a in prior_attempts)
        stalled_now = False
        if result.ok:
            stalled_now = seen_before   # replaying yourself ≠ progress
        elif result.status == "timeout_unresolved":
            stalled_now = False         # unknown outcome: keep planning
        else:
            stalled_now = previously_failed_same

        if stalled_now:
            stall = goal["stall_count"] + 1
            store.set_goal_fields(self.goal_id, stall_count=stall)
            if stall >= goal["stall_window"]:
                return self._replan_or_escalate(
                    goal, "no new information: repeated identical "
                          "action")
        else:
            store.set_goal_fields(self.goal_id, stall_count=0)

        # opportunistic deterministic verification after every action
        if _has_deterministic_criteria(goal):
            sm.transition(goal, VERIFYING,
                          "deterministic criteria check")
            vres = await Verifier(
                store, memory=self.ctx.memory,
                approvals=self.ctx.approvals).verify(goal)
            if vres.passed:
                return self._complete(goal, vres)
            sm.transition(goal, PLANNING, "not done yet")
        return ""

    # -- human confirmation checkpoint -----------------------------------------

    async def _await_human_confirm(self, goal: dict) -> str:
        """Park the goal on its open _verify_confirm request until the
        operator answers. Approve → re-verify (verifier is still the
        authority). Deny/expiry → back to planning with stall cost."""
        sm, store = self.sm, self.ctx.store
        apr = next(
            (a for a in self.ctx.approvals.history(self.goal_id)
             if a["tool_name"] == "_verify_confirm" and
             a["status"] == "pending"), None)
        if apr is None:   # raced to resolution between verify and here
            sm.transition(goal, PLANNING, "confirmation already resolved")
            return ""
        sm.transition(goal, AWAITING_APPROVAL,
                      "awaiting human confirmation")
        store.add_step(self.goal_id, "approval_decision",
                       summary=f"requested {apr['id']} "
                               "(human confirm done_criteria)",
                       payload={"approval_id": apr["id"]})
        if self.ctx.notifier is not None:
            await self.ctx.notifier.approval_requested(apr, goal)
        resolved = await self.ctx.approvals.wait_for(apr["id"])
        goal = store.get_goal(self.goal_id) or goal
        if resolved["status"] == "approved":
            sm.transition(goal, VERIFYING, "human confirmed; re-verify")
            vres = await Verifier(
                store, memory=self.ctx.memory,
                approvals=self.ctx.approvals).verify(goal)
            if vres.passed:
                return self._complete(goal, vres)
            sm.transition(goal, PLANNING, "confirmed but criteria unmet")
            return ""
        store.add_step(
            self.goal_id, "approval_decision",
            summary=f"confirmation {resolved['status']}",
            payload={"approval_id": apr["id"]})
        sm.transition(goal, PLANNING,
                      f"confirmation {resolved['status']}")
        stall = goal["stall_count"] + 1
        store.set_goal_fields(self.goal_id, stall_count=stall)
        if stall >= goal["stall_window"]:
            return self._replan_or_escalate(
                goal, f"human confirmation {resolved['status']}")
        return ""

    # -- checkpoint recovery -------------------------------------------------

    async def _resume_pending(self, goal: dict) -> None:
        """Resume the checkpoint this goal was blocked on when the
        process died. Picks the LATEST approval for the goal; waits it
        out if still pending; replays the approved action from its
        immutable attempt record. Never re-plans, never duplicates."""
        hist = [a for a in self.ctx.approvals.history(self.goal_id)]
        if not hist:
            self.sm.transition(goal, POLICY_CHECK,
                               "no approvals found; resume")
            return
        apr = hist[0]   # history is newest-first
        if apr["status"] == "pending":
            apr = await self.ctx.approvals.wait_for(apr["id"])

        if apr["status"] == "approved":
            if apr["permission_tier"] == "act_physical" and \
                    not apr.get("physical_confirmed"):
                # stay parked until confirm-your-confirm arrives
                await asyncio.sleep(0.2)
                return
            att = self.ctx.store.one(
                "SELECT * FROM action_attempts WHERE id=?",
                (apr["action_id"],))
            if att is None:
                # human-confirmation checkpoint: nothing to execute —
                # re-enter verification directly (verifier is authority).
                # (Without this, crash-recovery spun forever on an
                # approved confirm with no action row.)
                goal2 = self.ctx.store.get_goal(self.goal_id)
                if goal2["status"] == AWAITING_APPROVAL:
                    self.sm.transition(goal2, VERIFYING,
                                       "resumed confirmed checkpoint")
                vres = await Verifier(
                    self.ctx.store, memory=self.ctx.memory,
                    approvals=self.ctx.approvals).verify(goal2)
                if vres.passed:
                    self._complete(goal2, vres)
                    return
                self.sm.transition(goal2, PLANNING,
                                   "resume: criteria unmet")
                return
            import json as _json
            args = _json.loads(att["args_canonical_json"])
            decision = PolicyDecision(
                att["effective_tier"],
                _l(att.get("policy_reasons_json")),
                requires_approval=False)
            goal2 = self.ctx.store.get_goal(self.goal_id)
            self.sm.transition(goal2, EXECUTING,
                               "resumed approved action")
            result = self.ctx.executor.execute(goal2, att[
                "tool_name"], args, decision)
            self.ctx.store.add_step(
                self.goal_id, "execution_result",
                summary=f"{result.status} (resumed)",
                payload={"ok": result.ok, "error": result.error})
            self.sm.transition(goal2, VERIFYING,
                               "post-resume verify")
            vres = await Verifier(
                self.ctx.store, memory=self.ctx.memory,
                approvals=self.ctx.approvals).verify(goal2)
            if vres.passed:
                self._complete(goal2, vres)
                return
            self.sm.transition(goal2, PLANNING,
                               "resume: criteria unmet")
            return

        # denied / expired / unresolvable → continue with stall cost
        self.ctx.store.add_step(
            self.goal_id, "approval_decision",
            summary=f"resumed checkpoint {apr['status']}")
        self.sm.transition(goal, POLICY_CHECK,
                           f"checkpoint {apr['status']}")
        stall = goal["stall_count"] + 1
        self.ctx.store.set_goal_fields(self.goal_id,
                                       stall_count=stall)
        if stall >= goal["stall_window"]:
            self._replan_or_escalate(
                self.ctx.store.get_goal(self.goal_id),
                f"checkpoint {apr['status']} on resume")

    # -- helpers ---------------------------------------------------------------

    def _assemble(self, goal: dict) -> dict:
        ctx = self.ctx
        trace = ctx.store.trace(self.goal_id)
        stalled = goal["stall_count"] > 0
        failed_hashes = [
            r["args_hash"] for r in ctx.store.query(
                "SELECT DISTINCT args_hash FROM action_attempts WHERE "
                "goal_id=? AND status='failed' LIMIT 5",
                (self.goal_id,))]
        return assemble_context(
            goal, trace, ctx.registry.visible_to_planner(),
            ctx.memory.search(goal["description"], k=6),
            ctx.identity.all_active(),
            ctx.skills.list(status="promoted")[:5],
            stalled, failed_hashes, self._last_proposal)

    async def _propose(self, context: dict) -> Proposal:
        try:
            p = self.planner.propose(context)
            if asyncio.iscoroutine(p):
                p = await p
            err = p.validate()
            if err:
                raise PlannerError(err)
            return p
        except PlannerError as e:
            # malformed output feeds back as history instead of crashing
            self.ctx.store.add_step(
                self.goal_id, "model_proposal",
                summary=f"MALFORMED: {e}")
            stall = self.ctx.store.get_goal(
                self.goal_id)["stall_count"] + 1
            self.ctx.store.set_goal_fields(self.goal_id,
                                           stall_count=stall)
            return Proposal(decision_summary=f"(malformed: {e})",
                            decision="stuck", confidence=0.0)

    def _replan_or_escalate(self, goal: dict, why: str) -> str:
        replans = goal["replan_count"] + 1
        if replans > goal["max_replans"]:
            return self._escalate(goal, note=why)
        self.ctx.store.set_goal_fields(self.goal_id,
                                       replan_count=replays_safe(replans))
        self.ctx.store.add_step(
            self.goal_id, "state_transition",
            summary=f"Forcing genuinely new approach ({why}); replan "
                    f"{replans}/{goal['max_replans']}")
        self.ctx.store.set_goal_fields(self.goal_id, stall_count=0)
        return ""

    def _escalate(self, goal: dict, immediate: bool = False,
                  note: str = "") -> str:
        # normalize to a legal transition path: whatever state the loop
        # is in, route through PLANNING when ESCALATED isn't directly
        # reachable (the strict machine forbids e.g. executing→escalated)
        if ESCALATED not in ALLOWED.get(goal["status"], set()):
            if PLANNING in ALLOWED.get(goal["status"], set()):
                self.sm.transition(goal, PLANNING,
                                   "normalizing before escalation")
        steps = self.ctx.store.trace(self.goal_id)
        tried = [s["summary"] for s in steps
                 if s["kind"] in ("execution_result", "policy_decision",
                                  "verification")][-6:]
        failures = [s["summary"] for s in steps
                    if s["kind"] == "execution_result"
                    and not s["payload"].get("ok", True)][-3:]
        best_guess = next((s["summary"] for s in reversed(steps)
                           if s["kind"] == "model_proposal"), "")
        payload = {
            "condensed": {
                "what_i_tried": tried,
                "why_it_failed": failures or ["no direct failures logged"],
                "best_guess_next": best_guess,
                "note": note,
                "immediate": immediate,
            },
            "goal_id": self.goal_id,
        }
        self.ctx.store.add_step(self.goal_id, "escalation",
                                summary="Escalating to human: "
                                        + (note or "stalled"),
                                payload=payload)
        self.sm.transition(goal, ESCALATED, note or "escalated")
        self.ctx.store.audit("loop", "goal", "escalated", "goal",
                             self.goal_id, {"note": note})
        return ESCALATED

    def _complete(self, goal: dict, vres) -> str:
        self.sm.transition(goal, COMPLETED,
                           "done_criteria verified")
        maybe_capture_skill(self.ctx, goal)
        return COMPLETED

    # -- sub-agents (design section 7) ---------------------------------------------

    def spawn_subgoal(self, parent: dict, description: str,
                      done_criteria: list[dict], domain: str,
                      requested_tier: str,
                      planner=None) -> tuple[str, GoalRunner]:
        if parent["depth"] >= self.ctx.settings.max_recursion_depth:
            raise ValueError("recursion depth cap reached (1)")
        tightened = requested_tier \
            if TIER_ORDER[requested_tier] < \
            TIER_ORDER[parent["permission_tier"]] \
            else parent["permission_tier"]
        soft, hard = self.ctx.budget.goal_limits(parent)
        remaining_soft = max(soft - self.ctx.budget.goal_spent_usd(
            parent["id"]), 0.01)
        slice_soft = round(remaining_soft *
                           self.ctx.settings.subagent_budget_slice, 4)
        child_id = new_id("goal")
        child = self.ctx.store.create_goal(
            id=child_id, description=description, domain=domain,
            done_criteria=done_criteria, permission_tier=tightened,
            cost_limit_usd=min(slice_soft, soft),
            hard_cost_ceiling_usd=min(slice_soft * 2, hard),
            max_duration_hours=min(parent["max_duration_hours"], 8.0),
            max_replans=max(2, parent["max_replans"] // 2),
            parent_goal_id=parent["id"], depth=parent["depth"] + 1,
            created_by=parent["created_by"])
        self.ctx.store.add_step(
            parent["id"], "subgoal",
            summary=f"spawned peer goal {child_id}",
            payload={"child": child_id, "tier": tightened,
                     "budget_slice_usd": slice_soft})
        runner = GoalRunner(self.ctx, child_id,
                            planner_override=planner)
        return child_id, runner


def _l(raw):
    import json
    try:
        return json.loads(raw) if raw else []
    except (ValueError, TypeError):
        return []


def replays_safe(n: int) -> int:
    return n


def _has_deterministic_criteria(goal: dict) -> bool:
    return any(c.get("type") in ("output_match", "test_pass")
               for c in goal.get("done_criteria") or [])


def _hash_of(tool_name: str, tool_args: dict) -> str:
    from .ids import args_hash
    return args_hash(tool_name, tool_args)


def _safe_args(p: Proposal) -> dict:
    out = {}
    for k, v in (p.tool_args or {}).items():
        kl = k.lower()
        out[k] = "***redacted***" if any(
            s in kl for s in ("secret", "token", "password")) else v
    return out


def _clip(obj, n=1500):
    s = obj if isinstance(obj, str) else None
    if s and len(s) > n:
        return s[:n]
    return obj


def maybe_capture_skill(ctx: LoopContext, goal: dict) -> None:
    """On completion, log a skill doc if the procedure looks novel
    (quarantined until promoted — never auto-trusted)."""
    steps = [s for s in ctx.store.trace(goal["id"])
             if s["kind"] == "model_proposal"]
    tools_used = sorted({s["payload"].get("tool_name") or ""
                         for s in steps} - {""})
    if len(tools_used) < 2 or goal["domain"] != "research":
        return   # trivial procedures aren't skills
    name = "-".join(t.replace("_", "-") for t in tools_used)[:60]
    dup = ctx.store.one("SELECT id FROM skills WHERE name=?", (name,))
    if dup:
        return
    md = (
        "---\n"
        f"name: {name}\n"
        "description: procedure distilled from a completed research "
        "goal\n"
        "---\n"
        f"# {name}\n\nGoal pattern: {goal['description']}\n\n"
        "Tools used, in order:\n"
        + "\n".join(f"- {t}" for t in tools_used) + "\n")
    ctx.skills.create(md, domain=goal["domain"])
