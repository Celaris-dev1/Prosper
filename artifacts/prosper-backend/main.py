"""
Prosper Orchestrator — main.py 5.1
=====================================
3.14 additions:
  - Full React + Vite + TypeScript UI (ui/) replacing the legacy single-file dashboard
  - Complete backend coverage: every subsystem now has a dedicated UI page
  - 17 new UI pages: Run, Act, Analyze, Archive, Files, Scaffold, Team, Master,
    Database, QA, Design, License, Telemetry, Inspector, YouTube, Viral, LLMProviders
  - Goal Runner (run) promoted to primary nav with ✦ 3.14 badge
  - Collapsible sidebar with 6 navigation groups (Interact, Build, Knowledge,
    Create, Connect, System) — 35 total pages
  - Version badge "v3.14" in sidebar header

3.12 additions:
  - /run — Natural Language Goal Runner: accepts any plain-English multi-step
    goal and autonomously routes it through research → think → build → write
    without requiring slash commands. Streams live SSE progress.
  - core/intent_router.py — LLM pipeline decomposer powering /run
  - website/admin.html — Secure browser admin dashboard for license management
"""

import sys as _sys
for _s in (_sys.stdout, _sys.stderr):                  # a console or log file in a legacy code page (Windows) must not crash on symbols in log lines
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
# Load .env first — before any other imports so all env vars are available
import os as _os
from pathlib import Path as _Path
try:
    from dotenv import load_dotenv as _load_dotenv
    _env_file = _Path(__file__).parent / ".env"
    if _env_file.exists():
        _load_dotenv(str(_env_file), override=False)  # override=False: Replit secrets win
except ImportError:
    pass

# Run startup sequence (setup wizard, license validation, init)
import sys as _sys

# ── Single source of truth for the application version (v1.txt §3.3) ──
# All other call sites (FastAPI app, /health JSON, system.started event,
# /version endpoint) read from APP_VERSION below. Bump here, bump nowhere else.
APP_VERSION = "5.5.0"

try:
    from core.startup_integration import startup_sequence
    if not startup_sequence():
        print("❌ Startup sequence failed")
        _sys.exit(1)
except Exception as e:
    print(f"⚠️ Warning during startup: {e}")
    # Don't exit on warning, try to continue

import asyncio
import sys
import hmac
import json
import os
import psutil
import time
import threading
from collections import deque
from contextlib import asynccontextmanager
from typing import Dict

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

# ── Existing routes ─────────────────────────────────────────────────
from routes.think       import router as think_router
from routes.think_v2    import router as think_v2_router
from routes.search      import router as search_router
from routes.code        import router as code_router
from routes.archive     import router as archive_router
from routes.connect     import router as connect_router
from routes.act         import router as act_router
from routes.analyze     import router as analyze_router
from routes.secure      import router as secure_router
from routes.remember    import router as remember_router
from routes.status      import router as status_router
from routes.render      import router as render_router
from routes.projects    import router as projects_router
from routes.scaffold    import router as scaffold_router
from routes.autonomous  import router as autonomous_router
from routes.team        import router as team_router
from routes.memory      import router as memory_router
from routes.build       import router as build_router
from routes.foreman     import router as foreman_router
from routes.master      import router as master_router
from routes.api_integrations import router as api_integrations_router
from routes.planner     import router as planner_router
from routes.database    import router as database_router
from routes.qa          import router as qa_router
from routes.design      import router as design_router
from routes.learn       import router as learn_router
from routes.skills      import router as skills_router
from routes.user_packs  import router as user_packs_router
from routes.files       import router as files_router
from routes.terminal    import router as terminal_router
from routes.settings    import router as settings_router
from routes.conductor_gui import router as conductor_gui_router
from routes.chat        import router as chat_router
from routes.activation  import router as activation_router
from routes.credentials import router as credentials_router  # 3.06
from routes.payments   import router as payments_router      # 3.07
from routes.bank_payments import router as bank_payments_router  # 3.10
from routes.paystack_payments import router as paystack_payments_router  # 3.11
from routes.buy_page import router as buy_page_router  # 3.12
from routes.payments_admin import router as payments_admin_router  # 3.09

# ── V29 new routes ──────────────────────────────────────────────────
from routes.dashboard      import router as dashboard_router
from routes.memory_browser import router as memory_browser_router
from routes.inspector      import router as inspector_router
from routes.telemetry      import router as telemetry_router

# ── Video & Content routes ───────────────────────────────────────────
from routes.broll          import router as broll_router
from routes.youtube        import router as youtube_router
from routes.viral          import router as viral_router
from routes.remotion       import router as remotion_router
from routes.capcut         import router as capcut_router
from routes.llm_providers  import router as llm_providers_router

# ── 3.12: Natural Language Goal Runner ──────────────────────────────
from routes.run            import router as run_router

from routes.gdd_upload import router as gdd_upload_router
# ── 3.2: Game Development Pipeline ──────────────────────────────────
from routes.game           import router as game_router
from routes.roblox         import router as roblox_router
from routes.game_assets    import router as game_assets_router

# ── Unified Conductor (replaces game_conductor, game_conductor_v2, game_conductor_mmo) ──
from routes.conductor_unified import router as conductor_router

# ── 5.0: Game Dev — GDD Ingestor ──
from routes.gdd_ingestor     import router as gdd_ingestor_router

# ── 5.1: Godot Live Editor Integration ─────────────────────────────
from routes.godot import router as godot_router

# ── 5.5: MCP Client + Server ────────────────────────────────────────
from routes.mcp import router as mcp_router

# ── 5.5: Narrative & Dialogue System ────────────────────────────────
from routes.narrative import router as narrative_router

# ── 5.3: Inspection, Perf, Regression, Webhook, Builder UI, Mechanic Search ──
from routes.inspect         import router as inspect_router
from routes.perf            import router as perf_router
from routes.regression      import router as regression_router
from routes.webhook         import router as webhook_router
from routes.builder_ui      import router as builder_ui_router
from routes.search_mechanic import router as search_mechanic_router
from routes.setup_wizard_web import router as setup_wizard_router
from routes.first_build import router as first_build_router

# ── 4.0: Production APIs ─────────────────────────────────────────────
from routes.conductor_api   import router as conductor_api_router
from routes.custom_providers_api import router as custom_providers_router
from routes.data_sharing import router as data_sharing_router
from routes.metrics_api     import router as metrics_api_router
from routes.validation_api  import router as validation_api_router
from routes.webhooks        import router as webhooks_router

# ── Core state ──────────────────────────────────────────────────────
from memory.layer1  import SensoryMemory
from memory.layer2  import WorkingMemory
from memory.layer3  import DeepMemory
from memory.vector_store import LocalVectorStore as SemanticMemory
from memory.graph_store import LocalGraphStore as GraphMemory
from memory.retrieval import MemoryRetriever
from core.autonomous  import AutonomousRunner
from core.foreman     import Foreman
from core.workers     import WorkerPool
from core.project_memory import ProjectMemory
from core.team_network   import TeamNetwork
from core.learn_scheduler import LearnScheduler
from core.learn_state import LearningState

# ── 4.0: Production Infrastructure ──────────────────────────────────
from core.logging_setup import add_middleware_to_app, setup_error_handlers, ErrorHandlingMiddleware, RequestLoggingMiddleware
from core.rate_limiter import RateLimitMiddleware, RateLimiter
# from core.auth import auth_router  # Not implemented yet


async def _license_periodic_recheck():
    """Re-verify the licence with the activation server every PROSPER_RECHECK_HOURS (default 72): a revoked licence stops working after the
    grace period, and an unreachable server never locks anyone out before PROSPER_LICENSE_GRACE_DAYS (default 7)."""
    from core.license_verifier import periodic_recheck
    from core.license_gate import invalidate
    async def _inv():
        while True:
            await asyncio.sleep(300)
            invalidate()                 # so a revocation or a locked licence takes effect within minutes, not at the next cache expiry only
    asyncio.create_task(_inv())
    await periodic_recheck()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── 3.06: inject persisted credentials before license check ──
    try:
        from core.credentials_store import inject_into_env as _inj
        _loaded = _inj()
        if _loaded: print(f"\U0001f511 Prosper: loaded {len(_loaded)} saved credential(s)")
    except Exception as _e:
        print(f"\u26a0\ufe0f  Credentials store: {_e}")
    app.state.start_ts = time.time()
    # ── 3.05: periodic license re-verification (every 72 h) ──
    asyncio.create_task(_license_periodic_recheck())

    # ── 4.0: Setup production infrastructure ────────────────────
    # Middleware already added at app creation time
    setup_error_handlers(app)

    # ── 4.0: Rate limiter ──────────────────────────────────────
    app.state.rate_limiter = RateLimiter(max_requests=100, time_window_seconds=3600)

    # ── Memory layers ──────────────────────────────────────
    app.state.sensory  = SensoryMemory()
    app.state.working  = WorkingMemory()
    app.state.deep     = DeepMemory()
    app.state.semantic = SemanticMemory()
    app.state.graph    = GraphMemory()
    app.state.retriever = MemoryRetriever(app.state.semantic, app.state.graph, app.state.working)
    app.state.learn_state = LearningState(root=os.getenv("PROSPER_WORKSPACE_DIR", "/tmp/prosper/workspace"))

    await app.state.working.connect()
    await app.state.deep.connect()

    # ── Project / worker / foreman ─────────────────────────
    app.state.projects  = ProjectMemory()
    app.state.pool      = WorkerPool()
    app.state.foreman   = Foreman(app.state.pool, app.state.projects)
    # ── Builder ────────────────────────────────────────
    from core.builder import Builder
    app.state.builder   = Builder(app.state.projects)

    # ── Autonomous runner ──────────────────────────────────
    app.state.autonomous_runner = AutonomousRunner(app.state.working)

    # ── Team network + learn scheduler ────────────────────
    app.state.team_network    = TeamNetwork(app.state.working)
    app.state.team_network.start()  # sync method

    async def _noop_learn(spec): return {}
    app.state.learn_scheduler = LearnScheduler(
        root=os.getenv("PROSPER_WORKSPACE_DIR", "/tmp/prosper/workspace"),
        run_callback=_noop_learn,
    )
    app.state.learn_scheduler.start()

    # ── V29: Start deadlock detector ──────────────────────
    try:
        from core import deadlock_detector
        async def _on_deadlock(victim_id, cycle):
            from core.event_bus import publish
            await publish("mission.deadlock", victim=victim_id, cycle=cycle)
        deadlock_detector.start(on_deadlock=_on_deadlock)
    except Exception as e:
        print(f"[V29] Deadlock detector start failed: {e}")

    # ── 3.10: read the bank-alert mailbox (only on the owner's server, where IMAP_USER / IMAP_PASSWORD are set) ──
    try:
        from core import bank_transfer as _bank
        if _bank.mailbox_configured():
            import asyncio as _aio
            app.state.bank_poller = _aio.create_task(_bank.poll_forever(int(os.getenv("BANK_POLL_SECONDS", "60"))))
            print("\U0001f3e6 Bank-transfer poller started")
    except Exception as _e:
        print(f"\u26a0\ufe0f  Bank poller: {_e}")

    # ── V29: Emit startup event ────────────────────────────
    try:
        from core.event_bus import publish_sync
        publish_sync("system.started", version=APP_VERSION)
    except Exception:
        pass

    # ── 5.5: MCP client — connect to enabled servers ───────
    try:
        from core.mcp_registry import startup_connect as _mcp_startup
        _mcp_results = await _mcp_startup()
        connected = [k for k, v in _mcp_results.items() if v]
        if connected:
            print(f"🔌 MCP: connected to {connected}")
        else:
            print("🔌 MCP: no enabled servers (configure via /mcp/servers)")
    except Exception as _mcp_e:
        print(f"⚠️  MCP startup: {_mcp_e}")

    print("Prosper 5.5 orchestrator ready.")
    yield

    # ── Shutdown ───────────────────────────────────────────
    try:
        from core import deadlock_detector
        deadlock_detector.stop()
    except Exception:
        pass
    try:
        await app.state.team_network.stop()
    except Exception as e:
        print(f"Team network stop failed: {e}")
    try:
        await app.state.learn_scheduler.stop()
    except Exception as e:
        print(f"Learn scheduler stop failed: {e}")
    if app.state.autonomous_runner is not None:
        await app.state.autonomous_runner.shutdown()
    print("Prosper 5.3 orchestrator shut down.")


# ── App ─────────────────────────────────────────────────────────────
app = FastAPI(
    title="Prosper Orchestrator",
    version=APP_VERSION,
    description=f"P.R.O.S.P.E.R — {APP_VERSION} | Natural Language Goal Runner · Secure Admin Dashboard",
    lifespan=lifespan,
)

# ── Add all middleware FIRST (before routes) ─────────────────────────
# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# Error handling middleware
app.add_middleware(ErrorHandlingMiddleware)
app.add_middleware(RequestLoggingMiddleware)

# Licence gate (outermost, so it runs first): in a release build no API or websocket is reachable without a valid licence; default deny.
# A developer build skips it (PROSPER_DEV_MODE / PROSPER_SKIP_LICENSE / DEBUG); a release build ignores those.
from core.license_gate import LicenseGate
app.add_middleware(LicenseGate, ui_dir=os.path.join(os.path.dirname(os.path.abspath(__file__)), "ui", "dist"))

# ── Rate limiting ─────────────────────────────────────────────────────
_RATE_LIMIT_PER_MIN = int(os.getenv("PROSPER_RATE_LIMIT_PER_MIN", "120"))
_RATE_WINDOW_SECONDS = 60.0
_RATE_BUCKETS: Dict[str, deque] = {}
_RATE_LOCK = threading.Lock()
_RATE_EXEMPT_PATHS = {"/", "/health", "/status", "/status/summary"}


def _client_ip(request: Request) -> str:
    if os.getenv("PROSPER_TRUST_PROXY", "1") == "1":
        xff = request.headers.get("x-forwarded-for", "")
        if xff:
            return xff.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _rate_check(ip: str) -> bool:
    if _RATE_LIMIT_PER_MIN <= 0:
        return True
    now = time.time()
    cutoff = now - _RATE_WINDOW_SECONDS
    with _RATE_LOCK:
        bucket = _RATE_BUCKETS.setdefault(ip, deque())
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= _RATE_LIMIT_PER_MIN:
            return False
        bucket.append(now)
        return True


@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    path = request.url.path
    ip   = _client_ip(request)
    started = time.time()

    # Always pass CORS preflight through so browser requests work
    if request.method == "OPTIONS":
        return await call_next(request)

    if path not in _RATE_EXEMPT_PATHS and not _rate_check(ip):
        return JSONResponse(
            status_code=429,
            content={"error": "Too Many Requests"},
            headers={"Retry-After": "60"},
        )

    # HF authenticated users pass through
    if request.headers.get("X-Forwarded-User"):
        return await call_next(request)

    # First-run setup and activation: a new installation has no secret yet, so these two are open to the machine itself only.
    # A request that came through a proxy (X-Forwarded-For) or from another host still needs the secret.
    if ((path == "/setup" or path.startswith(("/setup/", "/activation/")))
            and request.client and request.client.host in ("127.0.0.1", "::1")
            and not request.headers.get("X-Forwarded-For")):
        return await call_next(request)

    # Public paths
    if path in ["/", "/health", "/status", "/status/summary", "/user/settings/github", "/favicon.ico", "/favicon.png", "/favicon.svg"] or path.startswith("/assets") or path.startswith("/user/settings") or path.startswith("/game/assets") or path.startswith("/builds") or (_dev_mode() and (path.startswith("/api/chat") or path.startswith("/chat"))):
        return await call_next(request)

    # Auth check — uses PROSPER_SECRET_KEY env var (never hardcoded)
    secret   = request.headers.get("X-Prosper-Secret") or request.query_params.get("secret") or ""
    expected = os.getenv("PROSPER_SECRET_KEY") or ""
    if not expected or not hmac.compare_digest(secret, expected):
        # V29: write to audit log
        try:
            from core.audit_log import record as audit_record
            audit_record(ip=ip, method=request.method, path=path,
                         status=401, outcome="auth_failed")
        except Exception:
            pass
        return JSONResponse(status_code=401, content={"error": "Unauthorized. Invalid X-Prosper-Secret."})

    response = await call_next(request)
    duration = (time.time() - started) * 1000

    # V29: audit log for successful requests
    try:
        from core.audit_log import record as audit_record
        secret_hint = secret[:8] if secret else ""
        audit_record(ip=ip, method=request.method, path=path,
                     status=response.status_code, duration_ms=duration,
                     session_hint=secret_hint)
    except Exception:
        pass

    return response


# ── Existing routers ─────────────────────────────────────────────────
app.include_router(think_router,   prefix="/think",   tags=["1. Plan Mode"])
app.include_router(custom_providers_router, prefix="/api/providers", tags=["Custom providers"])
app.include_router(data_sharing_router, prefix="/api/data-sharing", tags=["Data sharing"])
app.include_router(think_v2_router, prefix="/think/v2", tags=["1. Plan Mode V2"])
app.include_router(search_router,  prefix="/search",  tags=["2. Research Mode"])
app.include_router(code_router,    prefix="/code",    tags=["3. Task Mode - Code"])
app.include_router(archive_router, prefix="/archive", tags=["4. Memory - Archive"])
app.include_router(connect_router, prefix="/connect", tags=["5. Integrations"])
app.include_router(act_router,     prefix="/act",     tags=["6. Task Mode - Act"])
app.include_router(analyze_router, prefix="/analyze", tags=["7. Research Mode - Analyze"])
app.include_router(secure_router,  prefix="/secure",  tags=["8. Security"])
app.include_router(remember_router, prefix="/remember", tags=["9. Memory - Retrieve"])
app.include_router(status_router,  prefix="/status",  tags=["10. System Status"])
app.include_router(render_router,  prefix="/render",  tags=["11. Spatial Mode"])
app.include_router(projects_router, prefix="/projects", tags=["Projects"])
app.include_router(scaffold_router, prefix="/scaffold", tags=["12. Scaffolding"])
app.include_router(autonomous_router, prefix="/autonomous", tags=["13. Autonomous Runner"])
app.include_router(team_router,    prefix="/team",    tags=["14. Team Network"])
app.include_router(memory_router,  prefix="/memory",  tags=["15. Memory Management"])
app.include_router(build_router,   prefix="/build",   tags=["16. Builder"])
app.include_router(foreman_router, prefix="/foreman", tags=["17. Foreman"])
app.include_router(master_router,  prefix="/master",  tags=["23. Master"])
app.include_router(payments_admin_router, prefix="/payments_admin", tags=["3.09. Payments Admin"])
app.include_router(api_integrations_router, prefix="/api-integrations", tags=["24. Universal API"])
app.include_router(planner_router, prefix="/plan",    tags=["18. Planner"])
app.include_router(database_router, prefix="/database", tags=["19. Database"])
app.include_router(qa_router,      prefix="/qa",      tags=["20. QA"])
app.include_router(design_router,  prefix="/design",  tags=["21. Design"])
app.include_router(learn_router,   prefix="/learn",   tags=["22. Learning"])
app.include_router(skills_router,  prefix="/skills",  tags=["23. Skill Registry"])
app.include_router(user_packs_router, prefix="/user-packs", tags=["23.1. Your packs"])
app.include_router(files_router,   prefix="/files",   tags=["Files"])
app.include_router(terminal_router, prefix="/terminal", tags=["Terminal"])
app.include_router(settings_router, prefix="/user/settings", tags=["Settings"])
app.include_router(conductor_gui_router, prefix="/conductor", tags=["Conductor GUI"])
app.include_router(chat_router,    prefix="/chat",    tags=["Chat"])
app.include_router(activation_router, prefix="/activation", tags=["3.03. Licensing"])
app.include_router(credentials_router,                       tags=["3.06. Credentials"])  # /settings/credentials
app.include_router(payments_router,                           tags=["3.07. Payments"])     # /payments/...
app.include_router(paystack_payments_router)                                                 # /payments/paystack/... (3.11)
app.include_router(buy_page_router)                                                          # /buy (3.12)
app.include_router(bank_payments_router)                                                    # /payments/bank/... (3.10)

# ── V29 new routers ──────────────────────────────────────────────────
app.include_router(dashboard_router,      prefix="/dashboard", tags=["V29. Dashboard"])
app.include_router(memory_browser_router, prefix="/memory",    tags=["V29. Memory Browser"])
app.include_router(inspector_router,      prefix="/inspect",   tags=["V29. Inspector"])
app.include_router(telemetry_router,      prefix="/telemetry", tags=["V29. Telemetry"])

# ── Video & Content routers ───────────────────────────────────────────
app.include_router(broll_router,    prefix="/broll",    tags=["Video. B-Roll"])
app.include_router(youtube_router,  prefix="/youtube",  tags=["Video. YouTube Analysis"])
app.include_router(viral_router,    prefix="/viral",    tags=["Video. Viral Content"])
app.include_router(remotion_router, prefix="/remotion", tags=["Video. Motion Graphics"])
app.include_router(capcut_router,   prefix="/capcut",   tags=["Video. CapCut"])
app.include_router(llm_providers_router, prefix="/llm", tags=["LLM Providers"])

# ── 3.12 routers ─────────────────────────────────────────────────────
app.include_router(run_router, prefix="/run", tags=["3.12. Goal Runner"])

# ── 4.0: Production APIs ──────────────────────────────────────────────
# app.include_router(conductor_api_router, prefix="/api/conductor", tags=["4.0. Conductor API"])  # DEPRECATED - use conductor_unified
app.include_router(metrics_api_router, prefix="/api/metrics", tags=["4.0. Metrics API"])
app.include_router(validation_api_router, prefix="/api", tags=["4.0. Validation API"])
app.include_router(webhooks_router, prefix="/api/webhooks", tags=["4.0. Webhooks"])
# app.include_router(auth_router, tags=["4.0. Authentication"])  # Not implemented yet

# ── 5.0: Game Dev Routes ─────────────────────────────────────────────
app.include_router(gdd_ingestor_router,      tags=["5.0. GDD Ingestor"])
app.include_router(gdd_upload_router, tags=["5.0. GDD Upload"])
app.include_router(conductor_router, prefix="", tags=["Game Conductor"])
app.include_router(game_router, tags=["Game"])  # game.py router already carries prefix="/game"
app.include_router(game_assets_router, prefix="/game/assets", tags=["Game Assets"])
app.include_router(roblox_router, prefix="/roblox", tags=["roblox"])

# ── 5.5: MCP Client ──────────────────────────────────────────────────────────
app.include_router(mcp_router,                               tags=["5.5. MCP Client"])

# ── 5.5: Narrative & Dialogue System ─────────────────────────────────────────
app.include_router(narrative_router, prefix="/narrative",    tags=["5.5. Narrative System"])

# ── 5.3: New capability routers ──────────────────────────────────────────────
app.include_router(inspect_router,        prefix="/inspect",        tags=["5.3. Inspection"])
app.include_router(perf_router,           prefix="/perf",           tags=["5.3. Performance"])
app.include_router(regression_router,     prefix="/regression",     tags=["5.3. Regression"])
app.include_router(webhook_router,        prefix="/webhook",        tags=["5.3. CI/CD Webhook"])
app.include_router(builder_ui_router,     prefix="/builder",        tags=["5.3. Builder UI"])
app.include_router(search_mechanic_router,prefix="/search/mechanic",tags=["5.3. Mechanic Research"])
app.include_router(setup_wizard_router,   prefix="/setup",          tags=["0. Setup Wizard"])
app.include_router(first_build_router,    prefix="/setup/first-build", tags=["0. Setup Wizard"])


from core.release import dev_mode as _dev_mode, is_release as _is_release   # a release build ignores PROSPER_DEV_MODE


def _is_setup_required() -> bool:
    """
    True when no valid license is present and the first-run wizard should
    be shown. PROSPER_DEV_MODE=true bypasses this entirely (dev/local use,
    runs full Prosper with no license check) — see HF_SECRETS_AND_VARIABLES.md.
    """
    if _dev_mode():
        return False
    try:
        from core.license_verifier import check_license
        from pathlib import Path as _Path
        _lpath = _Path(os.getenv("PROSPER_LICENSE_PATH",
                       str(_Path.home() / ".prosper" / "license.json")))
        check_license(license_path=_lpath)
        return False
    except Exception:
        return True


# ── Health check V29 ─────────────────────────────────────────────────
@app.get("/health")
async def health(request: Request):
    checks: dict = {}

    # DB connectivity
    try:
        import sqlite3
        conn = sqlite3.connect(":memory:")
        conn.execute("SELECT 1")
        conn.close()
        checks["sqlite"] = "ok"
    except Exception as e:
        checks["sqlite"] = f"error: {e}"

    # Redis / working memory
    try:
        await request.app.state.working.ping()
        checks["redis"] = "ok"
    except Exception:
        checks["redis"] = "degraded (no redis — working in memory-only mode)"

    # LLM key availability — checks the real cost_router.py fallback chain
    # (previously checked DEEPSEEK_API_KEY and TOKENMIX_API_KEY only, but
    # DEEPSEEK_API_KEY isn't a real provider in the chain — see
    # core/setup_config.py's corrected LLM Providers section)
    chain_keys = {
        "google":     bool(os.getenv("GOOGLE_API_KEY")),
        "groq":       bool(os.getenv("GROQ_API_KEY")),
        "openrouter": bool(os.getenv("OPENROUTER_API_KEY")),
        "openai":     bool(os.getenv("OPENAI_API_KEY")),
        "tokenmix":   bool(os.getenv("TOKENMIX_API_KEY")),
    }
    for provider, has_key in chain_keys.items():
        checks[f"llm_{provider}"] = "ok" if has_key else "missing key"
    any_llm_key = any(chain_keys.values())

    overall = "healthy" if (all("error" not in str(v) for v in checks.values())
                             and any_llm_key) else "degraded"

    setup_required = _is_setup_required()
    if _dev_mode():
        print("⚠️  WARNING: PROSPER_DEV_MODE is enabled. License verification is bypassed.")

    return {
        "status":         overall,
        "version":        APP_VERSION,
        "setup_required": setup_required,
        "release":        _is_release(),
        "cpu":            psutil.cpu_percent(),
        "ram":            psutil.virtual_memory().percent,
        "uptime_seconds": round(time.time() - getattr(request.app.state, "start_ts", time.time())),
        "checks":         checks,
    }



# ── /activate — top-level alias for first-run wizard ─────────────────
# The setup wizard calls POST /activate directly. This proxies to
# routes/activation.py's activate() so we don't duplicate logic.
from routes.activation import activate as _activate_fn, ActivateRequest as _ActivateRequest

@app.post("/activate", tags=["Licensing"])
async def activate_alias(body: _ActivateRequest, request: Request):
    """Top-level alias → routes/activation.py:activate(). Used by the setup wizard."""
    return await _activate_fn(body, request)

# ── UI Serving ────────────────────────────────────────────────────────
_UI_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ui", "dist")

@app.get("/")
async def serve_ui_root():
    # First-run: no valid license and not in dev mode → send the user to
    # the setup wizard instead of the normal UI (or its JSON fallback).
    # Previously, setup_required was computed in /health but nothing ever
    # acted on it — a fresh deployment had no way to discover /setup
    # existed unless someone already knew the URL.
    if _is_setup_required():
        return RedirectResponse(url="/setup")
    idx = os.path.join(_UI_DIR, "index.html")
    if os.path.isfile(idx):
        return FileResponse(idx)
    return JSONResponse({"status": "ok", "version": APP_VERSION, "service": f"Prosper {APP_VERSION} Orchestrator"})

@app.get("/{full_path:path}")
async def serve_ui_fallback(full_path: str):
    # Don't serve frontend for API routes or the /builds game-player mount.
    # NOTE: /builds is mounted in the UI-section block right below; it must be
    # registered BEFORE this catch-all or this fallback would shadow it.
    if full_path.startswith("api/") or full_path.startswith("game/") or full_path.startswith("files/") or full_path.startswith("builds/"):
        return JSONResponse({"error": "not found"}, status_code=404)

    file_path = os.path.join(_UI_DIR, full_path)
    if os.path.isfile(file_path):
        return FileResponse(file_path)
    idx = os.path.join(_UI_DIR, "index.html")
    if os.path.isfile(idx):
        return FileResponse(idx)
    return JSONResponse({"error": "not found"}, status_code=404)


# ── /prosper-api prefix-strip ───────────────────────────────────────────
# Originally written for Replit's reverse proxy (routes /backend/* through
# without rewriting paths), this now also serves a second purpose: the
# prosper-ui React frontend's lib/prosper.ts hardcodes "/prosper-api" as
# its API base path. Whether fronted by Replit's proxy or served directly
# by FastAPI (e.g. on Hugging Face Spaces), this strips /prosper-api so
# the same route definitions work in both cases with no per-route changes.
_fastapi_app = app
_PREFIX = "/prosper-api"
_PREFIX_LEN = len(_PREFIX)

class _StripBackendPrefix:
    """ASGI wrapper: strips /prosper-api prefix so FastAPI routes work without it.

    v1.txt §3.10: this is the LAST assignment to `app`. The previous
    `_fastapi_app` variable still holds the real FastAPI instance for
    in-process route registration, middleware, exception handlers, etc.
    External callers (TestClient, uvicorn) get the wrapper, which is a
    pure ASGI3 callable — do NOT add FastAPI-specific methods
    (add_middleware / include_router / openapi / exception_handler) to
    this class. If you need to register anything, use `_fastapi_app`
    (defined just above) BEFORE this wrap is created.
    """
    async def __call__(self, scope, receive, send):
        if scope.get("type") in ("http", "websocket"):
            path = scope.get("path", "")
            if path.startswith(_PREFIX + "/") or path == _PREFIX:
                scope = dict(scope)
                scope["path"] = path[_PREFIX_LEN:] or "/"
                scope["raw_path"] = scope["path"].encode()
        await _fastapi_app(scope, receive, send)

app = _StripBackendPrefix()

# ── Build output static serving (in-browser game player) ──────────────
import fastapi.staticfiles as _staticfiles
from starlette.routing import Mount as _Mount
# Serve the folder the conductor actually writes builds to (its workspace), not a fixed path: otherwise "Play in browser" finds nothing.
from conductor.cli import _workspace as _conductor_workspace
_builds_root = os.path.join(str(_conductor_workspace()), "projects")
os.makedirs(_builds_root, exist_ok=True)
if os.path.isdir(_builds_root):
    _builds_mount = _Mount("/builds", _staticfiles.StaticFiles(directory=_builds_root, html=True), name="builds")
    # Insert at the FRONT of the route list so it always precedes the
    # /{full_path:path} SPA catch-all (registered earlier -> shadows mounts).
    _fastapi_app.router.routes.insert(0, _builds_mount)


# Mount static assets on the inner FastAPI app (before wrapping)
_assets_dir = os.path.join(_UI_DIR, "assets")
if os.path.isdir(_assets_dir):
    _fastapi_app.mount("/assets", StaticFiles(directory=_assets_dir), name="assets")


# COOP/COEP headers for /builds (SharedArrayBuffer for WASM heavy lifts)
import fastapi as _fastapi

@_fastapi_app.middleware("http")
async def add_build_headers(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/builds/"):
        response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
        response.headers["Cross-Origin-Embedder-Policy"] = "require-corp"
    return response
