"""Service wiring — one container assembling the whole control plane."""
from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path

from .approvals import ApprovalService
from .config import Settings, get_settings
from .deterministic_planner import DeterministicPlanner
from .kernel.budget import BudgetLedger
from .kernel.executor import Executor
from .kernel.policy import PolicyEngine
from .kernel.store import Store
from .kernel.statemachine import StateMachine
from .llm import LLMRouter
from .loop import GoalRunner, LoopContext
from .memory.crystals import CrystalMemory
from .memory.identity import IdentityModel
from .operators import Operators
from .planner import LLMPlanner, PlannerError, ScriptedPlanner
from .proactivity import Triggers
from .sandbox import Sandbox
from .skills import Skills
from .tools.native import NativeTools, bind_handlers, register_all
from .tools.registry import ToolRegistry


class Services:
    """Assembled once per process; shared by API and loop tasks."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()
        s = self.settings
        if s.db_backend == "postgres":
            from .kernel.pgstore import PgStore
            self.store = PgStore(s.db_dsn, data_dir=s.data_dir)
        else:
            self.store = Store(s.db_path)
        self.registry = ToolRegistry(self.store)
        self.policy = PolicyEngine(self.store, s)
        self.budget = BudgetLedger(self.store, s)
        self.executor = Executor(self.store, self.budget, s)
        self.approvals = ApprovalService(self.store, s)
        self.memory = CrystalMemory(self.store)
        self.identity = IdentityModel(self.store)
        self.skills = Skills(self.store, Path(s.data_dir) / "skills")
        self.triggers = Triggers(self.store, s)
        # backref so proactivity can surface findings into the chat
        self.triggers.svc = None  # filled in below
        self.operators = Operators(self.store, s)
        self.sandbox = Sandbox(s, self.store)
        self.llm_router = LLMRouter(s)
        self.sm = StateMachine(self.store)

        self.native_tools = NativeTools(Path(s.data_dir), self.memory,
                                        settings=s, llm=self.llm_router,
                                        store=self.store)
        register_all(self.registry, self.native_tools)
        bind_handlers(self.executor, self.native_tools)

        # phase 4: comms-adapter seam (Hermes or any surface sits in
        # FRONT of these; they hold no authoritative state)
        from .artifacts import ArtifactsService
        from .chat import ChatService
        from .gateway import Gateway, Notifier
        from .pubsub import PubSub
        self.pubsub = PubSub()
        self.artifacts = ArtifactsService(self.store)
        self.notifier = Notifier(s, store=self.store)
        self.gateway = Gateway(self)
        # chat is built last so it can see gateway, notifier, pubsub
        self.chat = ChatService(self.store, self.gateway, self.notifier,
                                self.pubsub)
        self.triggers.svc = self  # let proactivity post into chat
        # back-reference so tools and notifier can register artifacts +
        # fan out goal events to the right chat session
        self.gateway.services = self
        self.notifier.chat = self.chat
        # wire native tools into chat + artifacts (built below chat)
        self.native_tools._artifacts_service = self.artifacts
        self.native_tools._chat = self.chat
        # artifacts service posts file_cards into the chat when a goal
        # produces a file
        self.artifacts._chat = self.chat

        from .mcp_manager import McpManager
        self.mcp = McpManager(self)
        # discover: when THRIVE_DISCOVER_MCP=1, spawn the Discover
        # MCP stdio server and register it (all its tools land
        # quarantined + disabled per assessment 2.9; admin reviews
        # before any become planner-visible).
        if os.environ.get("THRIVE_DISCOVER_MCP", "0") in ("1", "true",
                                                           "yes"):
            self._connect_discover_mcp()

        if s.default_planner == "llm" and self.llm_router.chain:
            planner = LLMPlanner(self.llm_router)
        else:
            planner = DeterministicPlanner(self.store,
                                           llm_router=self.llm_router)
        self.default_planner = planner

        self.loop_ctx = LoopContext(
            store=self.store, settings=s, registry=self.registry,
            policy=self.policy, budget=self.budget,
            executor=self.executor, approvals=self.approvals,
            memory=self.memory, identity=self.identity,
            skills=self.skills, planner=planner,
            llm_router=self.llm_router, notifier=self.notifier)

        self._tasks: dict[str, asyncio.Task] = {}

    # -- goal lifecycle ----------------------------------------------------

    def start_goal(self, goal_id: str, planner=None) -> asyncio.Task:
        runner = GoalRunner(self.loop_ctx, goal_id,
                            planner_override=planner)
        task = asyncio.create_task(runner.run(), name=f"goal:{goal_id}")

        def _announce(t: asyncio.Task) -> None:
            if t.cancelled():
                return
            status = t.result().get("status")
            if status in ("completed", "failed", "escalated", "paused"):
                goal = self.store.get_goal(goal_id)
                if goal:
                    import asyncio as _a
                    _a.get_running_loop().create_task(
                        self.notifier.goal_event(goal,
                                                 f"goal_{status}"))
        task.add_done_callback(_announce)
        self._tasks[goal_id] = task
        return task

    def cancel_goal_task(self, goal_id: str) -> bool:
        t = self._tasks.pop(goal_id, None)
        if t and not t.done():
            t.cancel()
            return True
        return False

    def _connect_discover_mcp(self) -> None:
        """Spawn the Discover MCP stdio server and register its tools
        (all quarantined + disabled until admin review)."""
        import shlex
        cmd_str = self.settings.discover_mcp_command
        try:
            parts = shlex.split(cmd_str)
        except ValueError:
            parts = cmd_str.split()
        if not parts:
            return
        command, *args = parts
        import asyncio as _a
        try:
            _a.get_event_loop().run_until_complete(
                self.mcp.connect("discover", command, args))
        except RuntimeError:
            # no running loop yet (e.g. during early bootstrap); defer
            import threading
            def _later():
                try:
                    _a.run(self.mcp.connect("discover", command, args))
                except Exception:                  # noqa: BLE001
                    pass
            threading.Thread(target=_later, daemon=True,
                             name="discover-mcp-bootstrap").start()
        except Exception:                          # noqa: BLE001
            pass

    def bootstrap(self) -> dict:
        admin = self.operators.bootstrap()
        # starter triggers ship dry_run (design section 9)
        if not self.triggers.get("calendar-conflict"):
            self.triggers.register("calendar-conflict",
                                   "calendar-conflict",
                                   permission_tier="act_reversible",
                                   mode="dry_run", cooldown_minutes=240)
        if not self.triggers.get("deadline-approaching"):
            self.triggers.register("deadline-approaching",
                                   "deadline-approaching",
                                   permission_tier="read",
                                   mode="dry_run", cooldown_minutes=120,
                                   config={"within_hours": 24})
        # spaced repetition: resurface a crystal that hasn't been
        # recalled in >=7 days; ask the user to confirm or refute
        if not self.triggers.get("spaced-repetition"):
            self.triggers.register("spaced-repetition",
                                   "spaced-repetition",
                                   permission_tier="read",
                                   mode="dry_run", cooldown_minutes=1440,
                                   config={"min_age_days": 7,
                                           "max_items": 3})
        return admin

    def seed_demo_corpus(self) -> None:
        corpus = self.settings.data_dir / "workspace" / "corpus.json"
        if corpus.exists():
            return
        corpus.parent.mkdir(parents=True, exist_ok=True)
        corpus.write_text(json.dumps([            {"title": "Sleep and memory consolidation",
             "url": "https://example.org/sleep-memory",
             "text": "Research shows sleep plays a critical role in "
                     "memory consolidation. During deep sleep the brain "
                     "replays neural patterns from learning sessions, "
                     "moving memories from short-term to long-term "
                     "storage. Sleep deprivation measurably reduces "
                     "recall accuracy."},
            {"title": "Spaced repetition effectiveness",
             "url": "https://example.org/spaced-repetition",
             "text": "Spaced repetition distributes review sessions over "
                     "increasing intervals and substantially improves "
                     "long-term retention compared with massed practice. "
                     "Optimal spacing expands as recall strengthens."},
            {"title": "Deliberate practice principles",
             "url": "https://example.org/deliberate-practice",
             "text": "Deliberate practice requires focused effort on "
                     "specific weaknesses with immediate feedback, "
                     "outside one's comfort zone. Ten thousand hours is "
                     "a myth; quality of practice structure matters more "
                     "than raw duration."},
        ]))
