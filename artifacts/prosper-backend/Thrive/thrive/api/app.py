"""Thrive API — the control-plane surface.

Auth: revocable bearer sessions (assessment 2.10). Object-level
authorization on goals. Nothing in the API invents state: every endpoint
is a view onto kernel structures.
"""
# NOTE: no `from __future__ import annotations` here on purpose —
# FastAPI must resolve the request-model classes defined inside
# create_app() at decoration time.
import asyncio
import hashlib
import hmac
import json
import time
from pathlib import Path

from fastapi import (Depends, FastAPI, Header, HTTPException, Query,
                    Request, WebSocket, WebSocketDisconnect)
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from ..approvals import ApprovalDenied, NotEligible
from ..config import Settings, get_settings
from ..ids import new_id, iso, utcnow
from ..kernel.policy import ACT_PHYSICAL, PolicyDenied
from ..kernel.budget import HardCeiling
from ..kernel.statemachine import CANCELLED, PAUSED
from ..services import Services

PUBLIC_PATHS = {"/health", "/auth/login", "/docs", "/openapi.json",
                "/redoc"}


def create_app(settings: Settings | None = None,
               services: Services | None = None) -> FastAPI:
    app = FastAPI(title="Thrive Control Plane", version="0.1.0")
    svc = services or Services(settings or get_settings())
    admin = svc.bootstrap()
    svc.seed_demo_corpus()
    app.state.services = svc
    app.state.admin_token = admin.get("_token") or \
        svc.settings.bootstrap_admin_token

    # ---- auth ------------------------------------------------------------

    def operator(request: Request,
                 authorization: str = Header(default="")) -> dict:
        token = authorization.removeprefix("Bearer ").strip() \
            if authorization else ""
        if not token:
            raise HTTPException(401, "missing bearer token")
        op = svc.operators.get_by_token(token)
        if not op:
            raise HTTPException(401, "invalid or revoked session")
        return {**op, "_token": token}

    def _maybe_operator(request: Request,
                        authorization: str = Header(default="")) -> dict | None:
        """Optional auth: returns the operator if a valid bearer is
        present, otherwise None. Used for endpoints that also accept
        a signed query string (artifact downloads)."""
        token = authorization.removeprefix("Bearer ").strip() \
            if authorization else ""
        if not token:
            return None
        op = svc.operators.get_by_token(token)
        if not op:
            return None
        return {**op, "_token": token}

    def _download_secret() -> bytes:
        # Prefer a dedicated secret; fall back to the bootstrap token
        # so the system works out of the box (a dedicated env var
        # should be set in any non-dev deployment).
        import os
        sec = os.environ.get("THRIVE_DOWNLOAD_SECRET", "")
        if sec:
            return sec.encode()
        return (app.state.admin_token or "thrive").encode()

    def _sign_download(aid: str, exp: int) -> str:
        msg = f"{aid}|{exp}".encode()
        return hmac.new(_download_secret(), msg,
                        hashlib.sha256).hexdigest()

    def _verify_download_sig(aid: str, exp: int, sig: str) -> bool:
        if not sig or not exp:
            return False
        if exp < int(time.time()):
            return False
        expected = _sign_download(aid, exp)
        return hmac.compare_digest(expected, sig)

    def require_admin(op: dict = None) -> dict:
        return op

    @app.exception_handler(PolicyDenied)
    async def _policy_denied(_, exc):
        return JSONResponse(status_code=403,
                            content={"detail": str(exc)})

    @app.middleware("http")
    async def public_paths(request, call_next):
        path = request.url.path
        if (path in PUBLIC_PATHS or path.startswith("/static")) and \
                not path.startswith("/goals"):
            return await call_next(request)
        return await call_next(request)

    # ---- health ----------------------------------------------------------

    @app.get("/health")
    def health():
        goals_active = len(svc.store.list_goals(
            statuses=("planning", "policy_check", "awaiting_approval",
                      "executing", "verifying", "paused", "created")))
        return {"ok": True, "service": "thrive",
                "active_goals": goals_active,
                "llm_chain": [l["provider"]
                              for l in svc.llm_router.chain]}

    @app.post("/auth/login")
    async def login(x_admin_token: str = Header(default=""),
                    operator_name: str = ""):
        """Bootstrap: exchange admin bootstrap token for a session.
        Multi-operator login comes from operator management below."""
        if x_admin_token and x_admin_token == app.state.admin_token:
            root = svc.store.one(
                "SELECT * FROM operators WHERE role='admin' AND name="
                "'root'")
            tok = svc.operators.issue_session(root["id"])
            svc.store.audit(root["id"], "auth", "login")
            return {"token": tok, "operator": root}
        raise HTTPException(401, "bad credentials")

    @app.post("/auth/logout")
    def logout(op: dict = Depends(operator)):
        svc.operators.revoke_session(op["_token"])
        return {"ok": True}

    @app.post("/auth/elevate")
    def elevate(op: dict = Depends(operator)):
        """Fresh high-assurance window for act_physical confirms."""
        out = svc.operators.elevate_assurance(op["_token"])
        return out

    # ---- operators ---------------------------------------------------------

    class NewOperator(BaseModel):
        name: str
        role: str = Field(pattern="^(admin|standard|restricted)$")
        can_approve_physical: bool = False

    @app.post("/operators")
    def create_operator(body: NewOperator,
                        op: dict = Depends(operator)):
        try:
            row = svc.operators.create(body.name, body.role, op,
                                       body.can_approve_physical)
            tok = svc.operators.issue_session(row["id"])
            return {"operator": row, "token": tok}
        except PermissionError as e:
            raise HTTPException(403, str(e))

    @app.get("/operators/me")
    def me(op: dict = Depends(operator)):
        return {k: v for k, v in op.items()}

    # ---- goals ---------------------------------------------------------------

    class DoneCriterion(BaseModel):
        type: str = Field(pattern="^(output_match|test_pass|"
                                  "self_quiz_threshold|human_confirm)$")
        path: str | None = None
        contains: list[str] | None = None
        command: str | None = None
        threshold: float | None = None

    class NewGoal(BaseModel):
        description: str
        domain: str = "general"
        constraints: list[str] = []
        done_criteria: list[DoneCriterion]
        permission_tier: str = Field(
            default="act_reversible",
            pattern="^(read|act_reversible|act_irreversible|"
                    "act_physical)$")
        max_duration_hours: float | None = None
        max_replans: int | None = None
        stall_window: int | None = None
        cost_limit_usd: float | None = None
        resource_limits: dict | None = None

    @app.post("/goals", status_code=201)
    async def create_goal(body: NewGoal, op: dict = Depends(operator),
                          x_confirm_network: str = Header(default="")):
        if op["role"] == "restricted":
            raise HTTPException(403, "restricted operators are "
                                     "read-only")
        crits = [c.model_dump(exclude_none=True)
                 for c in body.done_criteria]
        if not crits:
            raise HTTPException(422, "done_criteria required")
        limits = body.resource_limits or {}
        if limits.get("network"):
            # one-time checkpoint at goal creation for network access
            if x_confirm_network.lower() != "yes":
                raise HTTPException(
                    428, "network access above 'off' requires the "
                         "X-Confirm-Network: yes checkpoint header")
        gid = new_id("goal")
        goal = svc.store.create_goal(
            id=gid, description=body.description,
            domain=body.domain, constraints=body.constraints,
            done_criteria=crits, permission_tier=body.permission_tier,
            max_duration_hours=body.max_duration_hours or
            svc.settings.default_max_duration_hours,
            max_replans=body.max_replans or
            svc.settings.default_max_replans,
            stall_window=body.stall_window or
            svc.settings.default_stall_window,
            cost_limit_usd=body.cost_limit_usd,
            hard_cost_ceiling_usd=
            svc.settings.default_hard_cost_ceiling_usd,
            resource_limits=limits, created_by=op["id"])
        svc.store.audit(op["id"], "goal", "create", "goal", gid,
                        {"tier": body.permission_tier})
        task = svc.start_goal(gid)
        return {"goal": goal, "started": True}

    @app.get("/goals")
    def list_goals(status: str | None = None,
                   op: dict = Depends(operator)):
        rows = svc.store.list_goals(
            statuses=tuple(status.split(",")) if status else None)
        return [{**_object_authz(g, op),
                 "budget": svc.budget.snapshot(g)} for g in rows]

    @app.get("/goals/{gid}")
    def get_goal(gid: str, op: dict = Depends(operator)):
        g = _goal_or_404(gid, op)
        snap = svc.budget.snapshot(g)
        return {**g, "budget": snap}

    @app.get("/goals/{gid}/trace")
    def trace(gid: str, op: dict = Depends(operator)):
        _goal_or_404(gid, op)
        return svc.store.trace(gid)

    @app.post("/goals/{gid}/cancel")
    def cancel_goal(gid: str, op: dict = Depends(operator)):
        g = _goal_or_404(gid, op)
        if op["role"] == "restricted":
            raise HTTPException(403, "read-only operator")
        # kill the loop task first so it can't race the state write
        svc.cancel_goal_task(gid)
        svc.sm.transition(g, CANCELLED, f"by operator {op['name']}")
        return {"ok": True, "status": CANCELLED}

    @app.post("/goals/{gid}/resume")
    async def resume_goal(gid: str,
                          action: str = "extend",
                          op: dict = Depends(operator)):
        g = _goal_or_404(gid, op)
        if op["role"] == "restricted":
            raise HTTPException(403, "read-only operator")
        if g["status"] != PAUSED:
            raise HTTPException(409, f"goal is {g['status']}, not "
                                     f"paused")
        if action == "extend":
            soft, hard = svc.budget.goal_limits(g)
            spent = svc.budget.goal_spent_usd(gid)
            svc.store.set_goal_fields(
                gid, cost_limit_usd=min(spent + soft * 0.5, hard - 0.01))
        svc.sm.transition(g, PLANNING, f"resumed ({action}) by "
                          f"{op['name']}")
        svc.start_goal(gid)
        return {"ok": True}

    @app.post("/goals/{gid}/subgoals", status_code=201)
    async def spawn_subgoal(gid: str, body: NewGoal,
                            op: dict = Depends(operator)):
        parent = _goal_or_404(gid, op)
        runner = _runner_for(parent)
        crits = [c.model_dump(exclude_none=True)
                 for c in body.done_criteria]
        try:
            child_id, child_runner = runner.spawn_subgoal(
                parent, body.description, crits, body.domain,
                body.permission_tier)
        except ValueError as e:
            raise HTTPException(409, str(e))
        svc.start_goal(child_id)
        return {"child_id": child_id}

    def _runner_for(parent: dict):
        from .loop import GoalRunner
        return GoalRunner(svc.loop_ctx, parent["id"])

    def _goal_or_404(gid: str, op: dict) -> dict:
        g = svc.store.get_goal(gid)
        if not g:
            raise HTTPException(404, "no such goal")
        if op["role"] != "admin" and \
                g["created_by"] != op["id"] and g["depth"] == 0:
            raise HTTPException(403, "not your goal")
        return g

    def _object_authz(g: dict, op: dict) -> dict:
        if op["role"] != "admin" and g["created_by"] != op["id"]:
            return {k: ("<hidden>" if k in ("description",
                                            "constraints") else v)
                    for k, v in g.items()}
        return g

    # ---- approvals -------------------------------------------------------------

    @app.get("/approvals/queue")
    def approval_queue(op: dict = Depends(operator)):
        q = svc.approvals.queue()
        if op["role"] == "restricted":
            return [{**a, "args_redacted": "<hidden>"} for a in q]
        return q

    @app.post("/approvals/{aid}/approve")
    def approve(aid: str, op: dict = Depends(operator)):
        try:
            if not svc.approvals.eligible(op, _tier_of(svc, aid)):
                raise NotEligible("your role cannot approve this tier")
            row = svc.approvals.decide(aid, op["id"], "approve")
        except (ApprovalDenied, NotEligible) as e:
            raise HTTPException(403, str(e))
        return row

    @app.post("/approvals/{aid}/deny")
    def deny(aid: str, op: dict = Depends(operator)):
        try:
            if not svc.approvals.eligible(op, _tier_of(svc, aid)) and \
                    op["role"] != "standard":
                raise NotEligible("cannot approve this tier")
            row = svc.approvals.decide(aid, op["id"], "deny")
        except (ApprovalDenied, NotEligible) as e:
            raise HTTPException(403, str(e))
        return row

    @app.post("/approvals/{aid}/snooze")
    def snooze(aid: str, minutes: int = 15,
               op: dict = Depends(operator)):
        try:
            return svc.approvals.snooze(aid, minutes)
        except ApprovalDenied as e:
            raise HTTPException(409, str(e))

    @app.post("/approvals/{aid}/confirm-physical")
    def confirm_physical(aid: str, request: Request,
                         op: dict = Depends(operator)):
        try:
            return svc.approvals.confirm_physical(
                aid, op["_token"], svc.operators)
        except (ApprovalDenied, NotEligible) as e:
            raise HTTPException(403, str(e))

    @app.get("/approvals/history")
    def approval_history(goal_id: str | None = None,
                         op: dict = Depends(operator)):
        return svc.approvals.history(goal_id)

    def _tier_of(svc, aid: str) -> str:
        row = svc.approvals.get(aid)
        if not row:
            raise ApprovalDenied("unknown approval")
        return row["permission_tier"]

    # ---- proactivity ---------------------------------------------------------------

    @app.post("/proactivity/tick")
    def proactivity_tick(op: dict = Depends(operator)):
        fired = svc.triggers.tick()
        return {"fired": len(fired)}

    @app.get("/proactivity/feed")
    def proactivity_feed(limit: int = 100,
                         op: dict = Depends(operator)):
        return svc.triggers.feed(limit)

    @app.post("/proactivity/events/{eid}/verdict")
    def verdict(eid: str, verdict: str,
                op: dict = Depends(operator)):
        try:
            return svc.triggers.verdict(eid, verdict, op["id"])
        except ValueError as e:
            raise HTTPException(422, str(e))

    @app.get("/proactivity/triggers")
    def triggers_list(op: dict = Depends(operator)):
        out = []
        for t in svc.triggers.list():
            acc = svc.triggers.accuracy(t["name"])
            out.append({**t, "accuracy": acc})
        return out

    @app.post("/proactivity/triggers/{name}/promote")
    def trigger_promote(name: str, op: dict = Depends(operator)):
        try:
            return svc.triggers.promote(name, op)
        except (PermissionError, ValueError) as e:
            raise HTTPException(403 if isinstance(e, PermissionError)
                                else 404, str(e))

    @app.post("/proactivity/triggers/{name}/demote")
    def trigger_demote(name: str, op: dict = Depends(operator)):
        try:
            return svc.triggers.demote(name, op)
        except PermissionError as e:
            raise HTTPException(403, str(e))

    @app.post("/proactivity/triggers/{name}/revise")
    def trigger_revise(name: str, body: dict,
                       op: dict = Depends(operator)):
        """Material change => version bump => back to dry_run (assessment
        2.12: any material change returns the trigger to a dry-run
        state with a one-click rollback)."""
        try:
            return svc.triggers.revise(
                name, op,
                new_config=body.get("config"),
                new_cooldown=body.get("cooldown_minutes"))
        except (PermissionError, ValueError) as e:
            code = 403 if isinstance(e, PermissionError) else 404
            raise HTTPException(code, str(e))

    @app.put("/calendar/events")
    def put_calendar_event(body: dict,
                           op: dict = Depends(operator)):
        ev = {"id": body.get("id") or new_id("cal"),
              "title": body.get("title", ""),
              "start_ts": body["start_ts"],
              "end_ts": body["end_ts"],
              "deadline_for": body.get("deadline_for"),
              "source": body.get("source", "local")}
        svc.store.execute(
            "INSERT INTO calendar_events (id,title,start_ts,end_ts,"
            "deadline_for,source) VALUES (?,?,?,?,?,?)",
            (ev["id"], ev["title"], ev["start_ts"], ev["end_ts"],
             ev["deadline_for"], ev["source"]))
        return ev

    # ---- memory / skills / identity ---------------------------------------------------

    @app.get("/memory/search")
    def memory_search(q: str, k: int = 6,
                      op: dict = Depends(operator)):
        # object-level access filter: results clipped to the viewer's
        # clearance (restricted -> public only, admin -> everything)
        return svc.memory.search(q, k, viewer_role=op["role"])

    @app.get("/memory/topics")
    def memory_topics(op: dict = Depends(operator)):
        return svc.memory.topics()

    @app.get("/memory/contradictions")
    def memory_contradictions(status: str = "open",
                              op: dict = Depends(operator)):
        return svc.memory.contradictions(status)

    @app.post("/memory/contradictions/{cid}/resolve")
    def memory_resolve_contradiction(cid: str, body: dict,
                                     op: dict = Depends(operator)):
        if op["role"] != "admin":
            raise HTTPException(403, "only admins resolve contradictions")
        try:
            return svc.memory.resolve_contradiction(
                cid, body.get("keep", "new"), op["id"])
        except ValueError as e:
            raise HTTPException(422, str(e))

    @app.delete("/memory/{item_id}")
    def memory_forget(item_id: str, op: dict = Depends(operator)):
        # assessment 2.10: object-level authz — a restricted operator
        # must not be able to delete admin-labeled or operator-labeled
        # memory just by knowing the id.
        row = svc.store.one(
            "SELECT access_label FROM memory_items WHERE id=? AND "
            "active=1", (item_id,))
        if not row:
            raise HTTPException(404, "not found")
        label = row["access_label"] or "operator"
        need = {"public": "restricted", "operator": "standard",
                "admin": "admin"}.get(label, "admin")
        roles = {"restricted": 0, "standard": 1, "admin": 2}
        if roles.get(op["role"], 0) < roles[need]:
            raise HTTPException(403, "below access_label clearance")
        if not svc.memory.forget(item_id):
            raise HTTPException(404, "not found")
        svc.store.audit(op["id"], "memory", "forget", "memory_item",
                        item_id)
        return {"forgotten": item_id}

    class MemoryRecall(BaseModel):
        verdict: str   # "confirmed" | "refuted" | "outdated"

    @app.post("/memory/{item_id}/recall")
    def memory_recall(item_id: str, body: MemoryRecall,
                      op: dict = Depends(operator)):
        """Spaced-repetition reply: confirm the crystal is still
        accurate, refute it (auto-supersede), or mark it outdated
        (deactivate without deleting — searchable for review)."""
        if body.verdict not in ("confirmed", "refuted", "outdated"):
            raise HTTPException(400, "verdict must be confirmed | "
                                    "refuted | outdated")
        row = svc.store.one(
            "SELECT * FROM memory_items WHERE id=? AND active=1",
            (item_id,))
        if not row:
            raise HTTPException(404, "not found")
        if body.verdict == "confirmed":
            # bump recall counters so this crystal floats lower in
            # the spaced-repetition queue
            svc.store.execute(
                "UPDATE memory_items SET retrieval_count="
                "COALESCE(retrieval_count,0)+1, "
                "last_retrieved_at=? WHERE id=?",
                (iso(), item_id))
        elif body.verdict == "refuted":
            # mark superseded so future searches skip it; preserves
            # history for review
            svc.store.execute(
                "UPDATE memory_items SET active=0, "
                "superseded_by='refuted' WHERE id=?", (item_id,))
        elif body.verdict == "outdated":
            svc.store.execute(
                "UPDATE memory_items SET active=0, "
                "superseded_by='outdated' WHERE id=?", (item_id,))
        svc.store.audit(op["id"], "memory", f"recall:{body.verdict}",
                        "memory_item", item_id)
        return {"item_id": item_id, "verdict": body.verdict}

    @app.get("/skills")
    def skills_list(status: str | None = None,
                    op: dict = Depends(operator)):
        return svc.skills.list(status)

    @app.post("/skills/{sid}/promote")
    def skill_promote(sid: str, op: dict = Depends(operator)):
        try:
            return svc.skills.promote(sid, op)
        except (PermissionError, ValueError) as e:
            raise HTTPException(403, str(e))

    @app.post("/skills/flag-stale")
    def skill_flag(op: dict = Depends(operator)):
        return {"flagged": svc.skills.flag_for_review()}

    @app.get("/identity/facts")
    def identity_facts(op: dict = Depends(operator)):
        return svc.identity.all_active()

    @app.post("/identity/facts")
    def identity_state(body: dict, op: dict = Depends(operator)):
        if not op.get("can_edit_identity"):
            raise HTTPException(403, "identity editing requires admin")
        fact = svc.identity.state_fact(
            body.get("category", "preference"), body.get("content", ""),
            op["id"])
        svc.store.audit(op["id"], "identity", "state_fact", "fact",
                        fact["id"])
        return fact

    @app.get("/identity/proposals")
    def identity_proposals(op: dict = Depends(operator)):
        return svc.identity.proposals()

    @app.post("/identity/proposals/{fid}/confirm")
    def identity_confirm(fid: str, op: dict = Depends(operator)):
        if not op.get("can_edit_identity"):
            raise HTTPException(403, "requires admin")
        row = svc.identity.confirm(fid, op["id"])
        if not row:
            raise HTTPException(404, "no such proposal")
        return row

    @app.post("/identity/proposals/{fid}/reject")
    def identity_reject(fid: str, op: dict = Depends(operator)):
        if not op.get("can_edit_identity"):
            raise HTTPException(403, "requires admin")
        if not svc.identity.reject_proposal(fid):
            raise HTTPException(404, "no such proposal")
        return {"rejected": fid}

    # ---- logs / settings / sandbox / mcp ----------------------------------------------

    @app.get("/logs")
    def logs(level: str | None = None, limit: int = 200,
             op: dict = Depends(operator)):
        if level:
            return svc.store.query(
                "SELECT * FROM operational_logs WHERE level=? ORDER BY "
                "ts DESC LIMIT ?", (level, limit))
        return svc.store.query(
            "SELECT * FROM operational_logs ORDER BY ts DESC LIMIT ?",
            (limit,))

    @app.get("/settings/budget")
    def budget_settings(op: dict = Depends(operator)):
        s = svc.settings
        return {
            "max_cost_per_goal_usd": s.max_cost_per_goal_usd,
            "max_cost_per_day_usd": s.max_cost_per_day_usd,
            "max_tokens_per_goal": s.max_tokens_per_goal,
            "hard_ceiling_usd": s.default_hard_cost_ceiling_usd,
            "note": "hard ceiling changes require a settings change; "
                    "one-tap approvals can never override it"}

    @app.post("/sandbox/run")
    def sandbox_run(body: dict, op: dict = Depends(operator)):
        if op["role"] == "restricted":
            raise HTTPException(403, "read-only operator")
        try:
            result = svc.sandbox.run(
                body.get("code", ""), body.get("limits"),
                goal_ref=body.get("goal_ref", ""))
        except Exception as e:
            raise HTTPException(400, str(e))
        rec = svc.sandbox.crystallize_result(
            svc.memory, body.get("goal_ref", "manual experiment"),
            result)
        return {"result": result, "crystallized": rec}

    @app.post("/mcp/servers")
    def register_mcp_server(body: dict,
                            op: dict = Depends(operator)):
        if op["role"] != "admin":
            raise HTTPException(403, "admins manage MCP servers")
        summary = svc.registry.register_mcp_server(
            body["server"], body.get("tools", []),
            pinned_identity=body.get("pinned_identity", ""))
        return summary

    @app.post("/mcp/connect")
    async def mcp_connect(body: dict, op: dict = Depends(operator)):
        """Live-connect to an MCP server over stdio: discover tools,
        pin identity, register everything QUARANTINED. Admin only."""
        if op["role"] != "admin":
            raise HTTPException(403, "admins manage MCP servers")
        try:
            return await svc.mcp.connect(
                body["server"], body["command"],
                body.get("args", []), body.get("env", {}))
        except (ValueError, RuntimeError) as e:
            raise HTTPException(422, str(e))

    @app.post("/mcp/disconnect/{server}")
    async def mcp_disconnect(server: str, op: dict = Depends(operator)):
        if op["role"] != "admin":
            raise HTTPException(403, "admins manage MCP servers")
        return await svc.mcp.disconnect(server)

    @app.post("/mcp/review/{tool_name}")
    def mcp_review(tool_name: str, body: dict,
                   op: dict = Depends(operator)):
        """Admin verdict on a quarantined MCP tool. Read-only enable
        only; write-capable MCP stays unenablable by design."""
        try:
            return svc.mcp.review_tool(tool_name, op,
                                       enable=bool(body.get("enable",
                                                            True)))
        except PermissionError as e:
            raise HTTPException(403, str(e))
        except ValueError as e:
            raise HTTPException(422, str(e))

    # ---- phase 5: outbox (draft-only irreversible domain) ------------------------------

    @app.get("/outbox")
    def outbox_list(status: str | None = None,
                    op: dict = Depends(operator)):
        if status:
            return svc.store.query("SELECT * FROM outbox WHERE status=? "
                                   "ORDER BY created_at DESC", (status,))
        return svc.store.query("SELECT * FROM outbox ORDER BY created_at "
                               "DESC")

    @app.post("/outbox/{oid}/send")
    def outbox_send(oid: str, op: dict = Depends(operator)):
        """THE irreversible human step. Admin only, never a tool call;
        idempotent (re-send returns the same outcome)."""
        if op["role"] != "admin":
            raise HTTPException(403, "only admins dispatch drafts")
        row = svc.store.one("SELECT * FROM outbox WHERE id=?", (oid,))
        if not row:
            raise HTTPException(404, "not found")
        if row["status"] == "sent":
            return {**row, "resent": False}   # idempotent
        if row["status"] != "draft":
            raise HTTPException(422, f"cannot send from {row['status']}")
        # transmission adapter: local relay mirror (real channels —
        # email/Telegram — plug in here per domain rollout)
        relay = Path(svc.settings.data_dir) / "workspace" / "sent.jsonl"
        import json as _json
        with relay.open("a") as fh:
            fh.write(_json.dumps({"id": oid, "channel": row["channel"],
                                  "recipient": row["recipient"],
                                  "body": row["body"][:2000]}) + "\n")
        svc.store.execute(
            "UPDATE outbox SET status='sent', sent_by=?, sent_at=? "
            "WHERE id=?", (op["id"], iso(), oid))
        svc.store.audit(op["id"], "outbox", "send", "outbox", oid,
                        {"channel": row["channel"]})
        return svc.store.one("SELECT * FROM outbox WHERE id=?", (oid,))

    @app.post("/outbox/{oid}/cancel")
    def outbox_cancel(oid: str, op: dict = Depends(operator)):
        row = svc.store.one("SELECT * FROM outbox WHERE id=?", (oid,))
        if not row:
            raise HTTPException(404, "not found")
        if row["status"] != "draft":
            raise HTTPException(422, f"cannot cancel from "
                                     f"{row['status']}")
        svc.store.execute("UPDATE outbox SET status='cancelled' WHERE "
                          "id=?", (oid,))
        svc.store.audit(op["id"], "outbox", "cancel", "outbox", oid)
        return svc.store.one("SELECT * FROM outbox WHERE id=?", (oid,))

    @app.get("/tools")
    def tools_list(op: dict = Depends(operator)):
        return svc.registry.list_all()

    # ---- gateway (phase 4: comms-adapter seam) -----------------------------------------

    @app.post("/gateway/inbound")
    async def gateway_inbound(body: dict, request: Request,
                              authorization: str = Header(default=""),
                              x_gateway_token: str = Header(default="")):
        """Any surface (Hermes relay, Telegram bridge, ntfy, curl) posts
        {text, operator_id} here. Auth: valid session token OR the
        gateway token (defaults to the bootstrap admin token)."""
        tok = x_gateway_token or \
            authorization.removeprefix("Bearer ").strip()
        expected = getattr(svc.settings, "gateway_token", "") or \
            app.state.admin_token
        operator_id = body.get("operator_id", "")
        if tok != expected:
            op = None
            if tok:
                op = svc.operators.get_by_token(tok)
            if not op:
                raise HTTPException(401, "bad gateway credentials")
            operator_id = operator_id or op["id"]
        elif not operator_id:
            root = svc.store.one(
                "SELECT id FROM operators WHERE name='root'")
            operator_id = root["id"] if root else ""
        return await asyncio.to_thread(
            svc.gateway.handle_inbound, body.get("text", ""),
            operator_id)

    @app.get("/gateway/outbox")
    def gateway_outbox(limit: int = 50, op: dict = Depends(operator)):
        """Recent outbound events (audit of what surfaces received)."""
        return svc.store.query(
            "SELECT * FROM operational_logs WHERE component='gateway' "
            "ORDER BY ts DESC LIMIT ?", (limit,))

    # ---- chat sessions + messages + WebSocket stream --------------------

    class NewChat(BaseModel):
        title: str = ""
        origin: str = "web"

    class ChatMessage(BaseModel):
        text: str

    class ChatRename(BaseModel):
        title: str

    @app.post("/chat/sessions", status_code=201)
    def chat_create(body: NewChat, op: dict = Depends(operator)):
        return svc.chat.create_session(op["id"], body.title, body.origin)

    @app.get("/chat/sessions")
    def chat_list(include_archived: bool = False,
                  op: dict = Depends(operator)):
        return svc.chat.list_sessions(op["id"],
                                      include_archived=include_archived)

    @app.get("/chat/sessions/{sid}")
    def chat_get(sid: str, op: dict = Depends(operator)):
        s = svc.chat.get_session(sid)
        if not s:
            raise HTTPException(404, "no such chat")
        if op["role"] != "admin" and s["operator_id"] != op["id"]:
            raise HTTPException(403, "not your chat")
        return s

    @app.patch("/chat/sessions/{sid}")
    def chat_rename(sid: str, body: ChatRename,
                    op: dict = Depends(operator)):
        s = svc.chat.get_session(sid)
        if not s:
            raise HTTPException(404, "no such chat")
        if op["role"] != "admin" and s["operator_id"] != op["id"]:
            raise HTTPException(403, "not your chat")
        return svc.chat.rename_session(sid, body.title)

    @app.post("/chat/sessions/{sid}/archive")
    def chat_archive(sid: str, op: dict = Depends(operator)):
        s = svc.chat.get_session(sid)
        if not s:
            raise HTTPException(404, "no such chat")
        if op["role"] != "admin" and s["operator_id"] != op["id"]:
            raise HTTPException(403, "not your chat")
        return svc.chat.archive_session(sid, archived=True)

    @app.delete("/chat/sessions/{sid}")
    def chat_delete(sid: str, op: dict = Depends(operator)):
        s = svc.chat.get_session(sid)
        if not s:
            raise HTTPException(404, "no such chat")
        if op["role"] != "admin" and s["operator_id"] != op["id"]:
            raise HTTPException(403, "not your chat")
        svc.chat.delete_session(sid)
        return {"ok": True}

    @app.get("/chat/sessions/{sid}/messages")
    def chat_history(sid: str, since_id: str = "",
                     limit: int = 500,
                     op: dict = Depends(operator)):
        s = svc.chat.get_session(sid)
        if not s:
            raise HTTPException(404, "no such chat")
        if op["role"] != "admin" and s["operator_id"] != op["id"]:
            raise HTTPException(403, "not your chat")
        return svc.chat.history(sid, since_id=since_id, limit=limit)

    @app.post("/chat/sessions/{sid}/messages", status_code=201)
    async def chat_post(sid: str, body: ChatMessage,
                        op: dict = Depends(operator)):
        s = svc.chat.get_session(sid)
        if not s:
            raise HTTPException(404, "no such chat")
        if op["role"] != "admin" and s["operator_id"] != op["id"]:
            raise HTTPException(403, "not your chat")
        msg = await svc.chat.post_user_message(sid, op["id"], body.text)
        return msg

    @app.websocket("/chat/ws")
    async def chat_ws(ws: WebSocket, session: str = Query(...),
                      token: str = Query("")):
        """WebSocket stream. Auth via ?token=<session-token>. On connect:
        backlog dump. Then live events from the per-session pubsub
        topic. Client can also send JSON {"text": "..."} messages to
        drive the gateway (same path as /chat/sessions/{sid}/messages)."""
        op = svc.operators.get_by_token(token) if token else None
        if op is None:
            await ws.close(code=4401)
            return
        sess = svc.chat.get_session(session)
        if sess is None:
            await ws.close(code=4404)
            return
        if op["role"] != "admin" and sess["operator_id"] != op["id"]:
            await ws.close(code=4403)
            return
        await ws.accept()
        # send backlog
        try:
            for m in svc.chat.history(session, limit=200):
                await ws.send_json({"type": "message", "data": m})
            await ws.send_json({"type": "ready"})
        except Exception:                          # noqa: BLE001
            await ws.close()
            return
        # subscribe to live events
        topic = svc.chat.topic_for_session(session)
        stop = asyncio.Event()

        async def pump():
            async for ev in svc.pubsub.subscribe(topic):
                if stop.is_set():
                    break
                try:
                    await ws.send_json({"type": "message", "data": ev})
                except Exception:                  # noqa: BLE001
                    break

        pump_task = asyncio.create_task(pump())
        try:
            while True:
                payload = await ws.receive_json()
                if isinstance(payload, dict) and "text" in payload:
                    text = str(payload.get("text", "")).strip()
                    if text:
                        msg = await svc.chat.post_user_message(
                            session, op["id"], text)
                        # the pubsub will already deliver the assistant
                        # message; don't double-send
                        _ = msg
                elif isinstance(payload, dict) and \
                        payload.get("type") == "ping":
                    await ws.send_json({"type": "pong"})
        except WebSocketDisconnect:
            pass
        except Exception:                          # noqa: BLE001
            pass
        finally:
            stop.set()
            pump_task.cancel()
            try:
                await pump_task
            except (asyncio.CancelledError, Exception):
                pass

    # ---- artifacts (downloads) ------------------------------------------

    @app.get("/artifacts")
    def artifacts_list(goal_id: str = "", kind: str = "",
                       limit: int = 200,
                       op: dict = Depends(operator)):
        # admin sees everything; non-admins see their own + the
        # system-owned "loop" artifacts their goals produced
        if op["role"] == "admin":
            return svc.artifacts.list(goal_id=goal_id, kind=kind,
                                      limit=limit)
        rows = svc.store.query(
            "SELECT * FROM artifacts WHERE (owner_id=? OR owner_id "
            "IN ('', 'loop'))"
            + (" AND goal_id=?" if goal_id else "")
            + (" AND kind=?" if kind else "")
            + " ORDER BY created_at DESC LIMIT ?",
            tuple(p for p in (op["id"], goal_id or None, kind or None,
                              limit) if p is not None))
        return rows

    @app.get("/artifacts/{aid}")
    def artifacts_get(aid: str, op: dict = Depends(operator)):
        row = svc.artifacts.get(aid)
        if not row:
            raise HTTPException(404, "not found")
        if op["role"] != "admin" and row["owner_id"] not in (
                op["id"], "", "loop"):
            raise HTTPException(403, "not your artifact")
        return row

    @app.get("/artifacts/{aid}/download")
    def artifacts_download(aid: str, sig: str = "", exp: int = 0,
                           op: dict = Depends(_maybe_operator)):
        # Signed URLs let the UI hand a bare href to the browser
        # (no Authorization header). 5-min TTL, scoped to one
        # artifact, signed with the configured secret.
        row = svc.artifacts.get(aid)
        if not row:
            raise HTTPException(404, "not found")
        if op is not None:
            # a logged-in operator is also fine; enforce the same
            # access rule as before
            if op["role"] != "admin" and row["owner_id"] not in (
                    op["id"], "", "loop"):
                raise HTTPException(403, "not your artifact")
        else:
            # anonymous path: must carry a valid sig+exp
            if not _verify_download_sig(aid, exp, sig):
                raise HTTPException(401, "invalid or expired signature")
        p = Path(row["path"])
        if not p.exists():
            raise HTTPException(410, "artifact file no longer exists")
        return FileResponse(
            str(p), media_type=row["mime"],
            filename=row["filename"],
            content_disposition_type="attachment")

    @app.get("/artifacts/{aid}/download_url")
    def artifacts_download_url(aid: str, op: dict = Depends(operator)):
        """Mint a 5-min signed download URL. Returned as a query
        string the UI appends to /artifacts/{id}/download."""
        row = svc.artifacts.get(aid)
        if not row:
            raise HTTPException(404, "not found")
        if op["role"] != "admin" and row["owner_id"] not in (
                op["id"], "", "loop"):
            raise HTTPException(403, "not your artifact")
        exp = int(time.time()) + 300
        sig = _sign_download(aid, exp)
        return {"url": f"/artifacts/{aid}/download?sig={sig}&exp={exp}",
                "expires_at": exp}

    class ArtifactBundle(BaseModel):
        artifact_ids: list[str]
        title: str = "bundle"

    @app.post("/artifacts/bundle", status_code=201)
    def artifacts_bundle(body: ArtifactBundle,
                         op: dict = Depends(operator)):
        try:
            return svc.artifacts.bundle(body.artifact_ids, body.title)
        except ValueError as e:
            raise HTTPException(400, str(e))

    @app.get("/memory/export")
    def memory_export(topic: str = "", op: dict = Depends(operator)):
        """Dump crystals (optionally filtered by topic) as a single
        .jsonl artifact the user can download."""
        import json as _json
        arts = svc.artifacts
        out_dir = Path(svc.settings.data_dir) / "workspace" / "exports"
        out_dir.mkdir(parents=True, exist_ok=True)
        fname = (topic or "all").replace("/", "_")[:60] + ".jsonl"
        out = out_dir / fname
        rows = svc.memory.search(topic or " ", k=200,
                                 viewer_role=op["role"]) \
            if topic else []
        if not topic:
            # pull everything the viewer can see
            from thrive.memory.crystals import role_may_read
            all_rows = svc.store.query(
                "SELECT * FROM memory_items WHERE active=1 "
                "ORDER BY created_at DESC LIMIT 500")
            rows = [r for r in all_rows
                    if role_may_read(r.get("access_label", "operator"),
                                     op["role"])]
        with out.open("w") as f:
            for r in rows:
                f.write(_json.dumps({
                    "id": r.get("id"), "topic": r.get("topic"),
                    "title": r.get("title"),
                    "content": r.get("content"),
                    "sources": _json.loads(r.get("sources_json") or "[]"),
                    "tags": _json.loads(r.get("tags_json") or "[]"),
                    "untrusted": bool(r.get("untrusted")),
                    "access_label": r.get("access_label"),
                    "confidence": r.get("confidence"),
                    "created_at": r.get("created_at"),
                }, ensure_ascii=False) + "\n")
        return arts.register(
            owner_id=op["id"], kind="memory_export",
            path=str(out), title=topic or "all memory")

    # ---- static UI ---------------------------------------------------------------------

    static_dir = Path(__file__).parent.parent / "static"

    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(static_dir / "index.html")

    @app.on_event("shutdown")
    def _shutdown():
        for t in list(svc._tasks.values()):
            t.cancel()

    return app


app = None


def get_app():
    global app
    if app is None:
        app = create_app()
    return app
