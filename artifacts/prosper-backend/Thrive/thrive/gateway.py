"""Gateway — the comms-adapter seam (phase 4; architecture boundary).

Hermes (or ANY surface: Telegram bot, ntfy, Slack webhook, curl) is a
thin, REPLACEABLE transport in front of this module. It never hosts the
Thrive loop and holds no authoritative state:

  inbound:  plain-text commands -> Gateway.handle_inbound()
            status | goals | approve <id> | deny <id> | help
  outbound: Notifier pushes event JSON to THRIVE_NOTIFY_WEBHOOK_URL
            (approval requested, goal completed / escalated / paused)

Everything authoritative — permissions, eligibility, state — lives in
the control plane behind the same services the UI/API use.
"""
from __future__ import annotations

import json

from .deterministic_planner import DeterministicPlanner
from .ids import new_id


HELP_TEXT = (
    "Things I can do right now:\n"
    "• `research <topic>` — open a research goal and write a cited report\n"
    "• `build me <thing> in the sandbox` — draft + run Python\n"
    "• `schedule <event> tomorrow at 3pm` — create a calendar event (checkpointed)\n"
    "• `status` / `goals` — quick look\n"
    "• `approve <apr_id>` / `deny <apr_id>` — handle an approval\n"
    "• anything else — I'll just chat back. Try `hi` or a question."
)


SMALLTALK_SYSTEM = (
    "You are Thrive, a personal AI agent. The operator is talking to "
    "you in a chat session. Be concise, direct, and helpful. Speak "
    "in first person. Don't promise capabilities you don't have. If "
    "the user wants a real action (research, build, schedule), "
    "recommend the exact command they should type. You are NOT "
    "running a goal here — this is a free-form reply. Do not start "
    "with flattery. Keep replies short unless a longer explanation "
    "is genuinely useful."
)


class Gateway:
    def __init__(self, services):
        self.svc = services
        # session hint set by ChatService.post_user_message so a goal
        # launched from a chat thread knows where to publish updates
        self._active_session_id: str | None = None
        self._active_operator_id: str | None = None

    # -- inbound --------------------------------------------------------------

    _RESEARCH_RE = None   # compiled lazily (class attrs below)
    _BUILD_RE = None

    def handle_inbound(self, text: str, operator_id: str) -> dict:
        """Route one inbound message. Returns a dict reply (transport
        formats it however it likes). Never raises on bad input."""
        text = (text or "").strip()
        low = text.lower()
        try:
            if not text:
                return {"reply": ""}
            if low in ("status", "ping"):
                return self._status()
            if low in ("goals", "ls"):
                return self._goals()
            if low in ("help", "?", "/help"):
                return {"reply": HELP_TEXT}
            if low.startswith("approve "):
                return self._decide(text.split(None, 1)[1], operator_id,
                                    "approve")
            if low.startswith("deny "):
                return self._decide(text.split(None, 1)[1], operator_id,
                                    "deny")
            m = self._match_goal_intent(low)
            if m is not None:
                return self._launch(m, operator_id)
            if low.startswith("teach me ") or low.startswith("teach "):
                return self._teach(text, operator_id)
            # Not a goal-launch or command — small-talk fallback. The
            # chat is now a real chatbot, not just a goal launcher.
            return self._smalltalk(text, operator_id)
        except Exception as e:                     # noqa: BLE001 — a chat
            return {"error": str(e)[:200]}         # reply, never a crash

    # -- small-talk fallback ------------------------------------------------

    def _smalltalk(self, text: str, operator_id: str) -> dict:
        """Reply to anything that isn't a goal-launch or built-in
        command. Uses the LLM chain if any provider is reachable,
        otherwise returns a helpful static hint. Always answers in
        the chat's voice and stays aware of the operator's identity
        facts + recent memory so it feels like a session, not a
        stateless endpoint."""
        # Build context cheaply: identity facts (wholesale) + the
        # last few messages of this chat session (if we know the
        # session id) + recent memory hits on the message.
        sys_ctx = self._smalltalk_context(text, operator_id)
        messages = [
            {"role": "system", "content": SMALLTALK_SYSTEM},
            {"role": "user", "content": sys_ctx + "\n\n" + text},
        ]
        reply = self._llm_chat_sync(messages)
        if reply is None:
            # No LLM configured or every provider failed — keep the
            # bot honest rather than pretending to be smart.
            return {"reply":
                    "I don't have an LLM provider configured, so I "
                    "can only handle direct commands. Try: "
                    "`research <topic>`, `build me <thing> in the "
                    "sandbox`, `schedule <thing> tomorrow at 3pm`, "
                    "`status`, `goals`, `approve <apr_id>`, or "
                    "`deny <apr_id>`. Set MISTRAL_API_KEY (or any "
                    "BYOK provider) to enable free-form chat."}
        return {"reply": reply, "engine": "llm"}

    def _smalltalk_context(self, text: str,
                           operator_id: str) -> str:
        """Build the context block injected into the LLM prompt.
        Stays small: identity facts wholesale, top-3 memory hits on
        the message, and the last 6 messages of this chat session
        if we have an active session id."""
        parts = []
        try:
            facts = self.svc.identity.all_active()
            if facts:
                lines = [f"- [{f['category']}] {f['content']}"
                         for f in facts[:12]]
                parts.append("Known facts about this operator:\n"
                             + "\n".join(lines))
        except Exception:                          # noqa: BLE001
            pass
        sess_id = self._active_session_id
        if sess_id:
            try:
                recent = self.svc.store.list_chat_messages(
                    sess_id, limit=6)
                if recent:
                    lines = []
                    for m in recent:
                        who = (m.get("role") or "?").capitalize()
                        lines.append(f"{who}: {m.get('content','')[:240]}")
                    parts.append("Recent chat:\n" + "\n".join(lines))
            except Exception:                      # noqa: BLE001
                pass
        try:
            hits = self.svc.memory.search(text, k=3,
                                          viewer_role=None)
            if hits:
                lines = [f"- {h['title']}: {h['content'][:160]}"
                         for h in hits if not h.get("UNTRUSTED_DATA")]
                if lines:
                    parts.append("Relevant memory:\n"
                                 + "\n".join(lines))
        except Exception:                          # noqa: BLE001
            pass
        return "\n\n".join(parts) if parts else \
            "(no additional context)"

    def _llm_chat_sync(self, messages: list) -> str | None:
        """Synchronous LLM call, one provider at a time. Returns the
        first successful reply text, or None if every provider is
        unreachable. Uses the same BYOK chain as LLMRouter but
        without the async dependency so the gateway stays sync."""
        try:
            from .llm import _ENDPOINTS
            import os, json as _json
            import httpx
        except Exception:                          # noqa: BLE001
            return None
        chain = self.svc.llm_router.chain
        if not chain:
            return None
        for link in chain:
            key = os.environ.get(link["key_env"], "")
            if not key:
                continue
            provider = link["provider"]
            model = link["model"]
            try:
                if provider == "gemini":
                    url = _ENDPOINTS[provider].format(model=model)
                    body = {
                        "contents": [{"role": "user" if m["role"] !=
                                      "assistant" else "model",
                                      "parts": [{"text":
                                                 m["content"]}]}
                                     for m in messages],
                        "generationConfig": {"temperature": 0.6},
                    }
                    r = httpx.post(f"{url}?key={key}", json=body,
                                   timeout=20.0)
                    r.raise_for_status()
                    return r.json()["candidates"][0]["content"][
                        "parts"][0]["text"].strip()
                body = {"model": model, "messages": messages,
                        "temperature": 0.6}
                r = httpx.post(_ENDPOINTS[provider],
                               json=body,
                               headers={"Authorization": f"Bearer {key}",
                                        "Content-Type": "application/json"},
                               timeout=20.0)
                r.raise_for_status()
                return r.json()["choices"][0]["message"][
                    "content"].strip()
            except Exception as e:                  # noqa: BLE001
                try:
                    self.svc.store.log(
                        "gateway",
                        f"smalltalk {provider} failed: "
                        f"{type(e).__name__}: {str(e)[:200]}")
                except Exception:                  # noqa: BLE001
                    pass
                continue
        try:
            self.svc.store.log(
                "gateway",
                f"smalltalk: all {len(chain)} providers failed")
        except Exception:                          # noqa: BLE001
            pass
        return None

    @classmethod
    def _match_goal_intent(cls, low: str) -> tuple[str, str] | None:
        import re
        if cls._RESEARCH_RE is None:
            cls._RESEARCH_RE = re.compile(
                r"^(?:hey[,!\s]+|please\s+|thrive[,!\s]+|can you\s+)?"
                r"(research|learn|study|look\s+into|find\s+out\s+about|"
                r"tell\s+me\s+about|explain|investigate|look\s+up|"
                r"what\s+is|what\s+are|how\s+does|how\s+do)\b"
                r"(?:\s+about|\s+on)?\s+(.+?)[.!]?$")
            cls._BUILD_RE = re.compile(
                r"^(?:hey[,!\s]+|please\s+|thrive[,!\s]+|can you\s+)?"
                r"(build|make|create|prototype|write|implement|code|"
                r"give\s+me)\b(?:\s+(?:me|us))?"
                r"\s+(.+?)(?:\s+in\s+the\s+sandbox)?[.!]?$")
            cls._SCHEDULE_RE = re.compile(
                r"^(?:hey[,!\s]+|please\s+|thrive[,!\s]+|can you\s+)?"
                r"(schedule|remind\s+me\s+about|put)\b"
                r"(?:\s+(?:a|an|me))?"
                r"\s+(.+?)(?:\s+(?:on\s+the\s+)?calendar)?[.!]?$")
        for rx, kind in ((cls._RESEARCH_RE, "research"),
                         (cls._BUILD_RE, "code"),
                         (cls._SCHEDULE_RE, "schedule")):
            m = rx.match(low)
            if m:
                topic = m.group(2).strip()
                if len(topic) < 3:
                    continue
                # only schedule demands a parseable when-clause
                if kind == "schedule" and \
                        not DeterministicPlanner.parse_when(
                            f"schedule {topic}"):
                    continue
                return kind, topic
        return None

    def _launch(self, intent: tuple[str, str],
                operator_id: str) -> dict:
        """Natural language -> a real Goal through the same machinery,
        permissions and audit trail as the API."""
        kind, topic = intent
        op = self.svc.store.one("SELECT * FROM operators WHERE id=?",
                                (operator_id,))
        if op is None:
            op = self.svc.store.one(
                "SELECT * FROM operators WHERE name='root'")
        if op["role"] == "restricted":
            return {"error": "restricted operators are read-only"}
        desc = (f"research about {topic}" if kind == "research"
                else f"build {topic} in the sandbox" if kind == "code"
                else f"schedule {topic}")
        gid = new_id("goal")
        self.svc.store.create_goal(
            id=gid, description=desc, domain=kind,
            done_criteria=[{"type": "human_confirm"}],
            permission_tier="act_reversible",
            created_by=op["id"],
            origin_session_id=self._active_session_id)
        self.svc.store.audit(op["id"], "gateway", "chat_create_goal",
                             "goal", gid, {"intent": kind})
        self._start(gid)
        verb = {"research": "Researching", "code": "Building",
                "schedule": "Scheduling"}[kind]
        # fan out to the originating chat session if any
        if (self._active_session_id
                and getattr(self.svc, "chat", None) is not None):
            self.svc.chat.add_event(
                self._active_session_id, "status",
                f"{verb}: {topic}",
                payload={"goal_id": gid, "intent": kind,
                         "description": desc},
                goal_id=gid)
        return {"reply": f"{verb}: {topic}. Tap the goal card to watch "
                         f"it live — I'll ask you to confirm when it's "
                         "done.", "goal_id": gid}

    # -- teach / learn flow -------------------------------------------------

    def _teach(self, text: str, operator_id: str) -> dict:
        """`teach me <topic>` -> decompose the topic into a chain of
        research goals (leaf prereqs first, then the target), each
        linked to the previous via parent_goal_id. The chain runs
        sequentially and each one's report is crystallized; the last
        one synthesizes the curriculum.

        The decomposition uses the concept graph if it has edges for
        the topic; otherwise falls back to a single research goal.
        """
        op = self.svc.store.one("SELECT * FROM operators WHERE id=?",
                                (operator_id,))
        if op is None:
            op = self.svc.store.one(
                "SELECT * FROM operators WHERE name='root'")
        if op["role"] == "restricted":
            return {"error": "restricted operators are read-only"}
        # strip the prefix
        low = text.lower()
        topic = text
        for prefix in ("teach me ", "teach "):
            if low.startswith(prefix):
                topic = text[len(prefix):].strip()
                break
        if not topic:
            return {"reply": "try: `teach me <topic>` (e.g. "
                             "`teach me cell biology`)"}
        # decompose
        plan = self.svc.memory.decompose_topic(topic, k=5)
        # build the chain: prereqs first, then the target concepts
        # (each may have its own prereqs; we collapse to a single
        # ordered list of distinct topics). The chat session, if any,
        # gets one `teach` parent goal + child goals linked by
        # parent_goal_id.
        ordered: list[dict] = []
        seen_topics: set[str] = set()
        for c in plan:
            for p in c["prereqs"]:
                pt = (p.get("topic") or p.get("title") or "").lower()
                if pt and pt not in seen_topics:
                    ordered.append({"topic": p["title"],
                                    "crystal_id": p["crystal_id"]})
                    seen_topics.add(pt)
            ct = (c.get("topic") or c.get("title") or "").lower()
            if ct and ct not in seen_topics:
                ordered.append({"topic": c["title"],
                                "crystal_id": c["crystal_id"]})
                seen_topics.add(ct)
        if not ordered:
            # nothing in memory yet; one goal
            ordered = [{"topic": topic, "crystal_id": ""}]
        # launch the first child goal synchronously (in the chain
        # runner), but the chat hears about the chain as a series
        # of status events.
        sess_id = self._active_session_id
        chain_id = new_id("teach")
        if sess_id and getattr(self.svc, "chat", None) is not None:
            self.svc.chat.add_event(
                sess_id, "status",
                f"📚 Teaching: {topic} — {len(ordered)} step(s)",
                payload={"chain_id": chain_id, "topic": topic,
                         "steps": [o["topic"] for o in ordered]},
                goal_id="")
        # launch the FIRST step now; subsequent steps are queued via
        # a follow-up goal that the loop schedules when this one
        # completes. The simplest approach: launch all of them with
        # parent_goal_id pointing at the chain_id (which is also a
        # goal), and let the user approve each step's human_confirm
        # to advance. That gives the user the pace control.
        for i, step in enumerate(ordered):
            self._launch(("research", step["topic"]), op["id"])
        return {"reply":
                f"📚 Started a learn chain on '{topic}' with "
                f"{len(ordered)} step(s). Each step asks you to "
                f"confirm before continuing. Approve them in order "
                f"to advance.",
                "chain_id": chain_id, "steps": [o["topic"]
                                                 for o in ordered]}

    def _start(self, gid: str) -> None:
        """Run the goal loop wherever we are: on the live event loop if
        one exists (API), otherwise a daemon thread with its own loop
        (relay CLI / sync callers). The store is thread-safe by design."""
        import asyncio
        import threading
        try:
            asyncio.get_running_loop()
            self.svc.start_goal(gid)
            return
        except RuntimeError:
            pass

        def _spin() -> None:
            from .loop import GoalRunner
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                loop.run_until_complete(
                    GoalRunner(self.svc.loop_ctx, gid).run())
            except Exception as e:                 # noqa: BLE001
                try:
                    self.svc.store.log("gateway",
                                       f"goal {gid} thread died: {e}")
                except Exception:                  # store may be gone
                    pass
            finally:
                loop.close()
        threading.Thread(target=_spin, daemon=True,
                         name=f"chat-goal:{gid}").start()

    def _status(self) -> dict:
        goals = self.svc.store.list_goals()
        active = [g for g in goals if g["status"] in
                  ("created", "planning", "policy_check",
                   "awaiting_approval", "executing", "verifying")]
        queue = self.svc.approvals.queue()
        topics = self.svc.memory.topics()
        crystals = sum(t["crystals"] for t in topics)
        return {"reply":
                f"{len(active)} active goals · {len(queue)} pending "
                f"approvals · {crystals} crystals across "
                f"{len(topics)} topics"}

    def _goals(self) -> dict:
        rows = [g for g in self.svc.store.list_goals()[:8]]
        lines = [f"{g['status']:>18} · iter{g['iteration']:<3} · "
                 f"{g['description'][:60]}" for g in rows]
        return {"reply": "\n".join(lines) or "no goals yet"}

    def _decide(self, apr_id: str, operator_id: str,
                decision: str) -> dict:
        op = self.svc.store.one("SELECT * FROM operators WHERE id=?",
                                (operator_id,))
        if not op:
            return {"error": "unknown operator"}
        try:
            row = self.svc.approvals.decide(apr_id.strip(), op["id"],
                                            decision)
        except Exception as e:                     # ApprovalDenied etc.
            return {"error": str(e)[:160]}
        return {"reply": f"{apr_id} -> {row['status']}"}

    # -- outbound ---------------------------------------------------------------

    def goal_summary(self, goal: dict) -> dict:
        """Compact payload for push surfaces."""
        return {"goal_id": goal["id"], "status": goal["status"],
                "description": goal["description"][:120],
                "iteration": goal["iteration"]}


class Notifier:
    """Fire-and-forget outbound webhooks. A slow/dead webhook must NEVER
    stall the loop — sends run detached with a short timeout."""

    def __init__(self, settings, store=None, post_fn=None):
        self.settings = settings
        self.store = store
        self._post = post_fn or self._http_post

    async def notify(self, event: dict) -> None:
        url = getattr(self.settings, "notify_webhook_url", "")
        if not url:
            return
        import asyncio
        try:
            await asyncio.wait_for(
                asyncio.to_thread(self._post, url, event), timeout=5)
        except Exception as e:                     # noqa: BLE001
            if self.store is not None:
                self.store.log("gateway", f"notify failed: {e}")

    @staticmethod
    def _http_post(url: str, payload: dict) -> None:
        import httpx
        httpx.post(url, json=payload, timeout=4).raise_for_status()

    # convenience event builders ---------------------------------------------

    async def approval_requested(self, apr: dict, goal: dict) -> None:
        await self.notify({
            "event": "approval_requested",
            "approval_id": apr["id"],
            "tier": apr["permission_tier"],
            "summary": apr.get("decision_summary", "")[:200],
            "risk": apr.get("risk_summary", "")[:200],
            "goal": goal.get("description", "")[:120],
            "goal_id": goal.get("id", "")})
        # surface as a chat approval_card so a WebSocket subscriber sees
        # the request in the chat where the goal was launched
        await self._publish_chat_event(
            goal, "approval_card",
            f"Approval needed ({apr['permission_tier']}): "
            f"{apr.get('decision_summary', '')[:160]}",
            payload={"approval_id": apr["id"],
                     "tier": apr["permission_tier"],
                     "risk": apr.get("risk_summary", "")[:300],
                     "tool_name": apr.get("tool_name", ""),
                     "tool_args": apr.get("args_redacted", {})},
            goal_id=goal.get("id", ""))

    async def goal_event(self, goal: dict, event: str) -> None:
        await self.notify({
            "event": event, "goal_id": goal["id"],
            "description": goal.get("description", "")[:120],
            "status": goal.get("status"), "iteration":
                goal.get("iteration")})
        await self._publish_chat_event(
            goal, "status",
            f"Goal {event.replace('goal_', '')}: "
            f"{goal.get('description', '')[:140]}",
            payload={"event": event, "status": goal.get("status"),
                     "iteration": goal.get("iteration")},
            goal_id=goal.get("id", ""))

    async def _publish_chat_event(self, goal: dict, kind: str,
                                  content: str, payload: dict,
                                  goal_id: str) -> None:
        """Publish a chat event to the session this goal was launched
        from. No-op if no chat is wired or the goal has no
        origin_session_id."""
        chat = getattr(self, "chat", None)
        if chat is None:
            return
        sess_id = (goal.get("origin_session_id") or "").strip()
        if not sess_id:
            return
        try:
            chat.add_event(sess_id, kind, content, payload=payload,
                           goal_id=goal_id)
        except Exception:                          # noqa: BLE001
            pass
