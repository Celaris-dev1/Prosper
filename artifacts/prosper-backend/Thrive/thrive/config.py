"""Thrive configuration. Environment-driven, small loader, no hard deps."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _load_dotenv(path: Path) -> None:
    """Tiny .env parser; does not override existing env vars."""
    if not path.is_file():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        os.environ.setdefault(key, val)


def _f(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, "") or default)
    except ValueError:
        return default


def _i(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, "") or default)
    except ValueError:
        return default


@dataclass
class Settings:
    # --- storage -------------------------------------------------------
    data_dir: Path = field(default_factory=lambda: Path(
        os.environ.get("THRIVE_DATA_DIR", "./data")).expanduser().resolve())
    db_path: Path = field(default="")  # filled in __post_init__
    # 'sqlite' (default) or 'postgres' with THRIVE_DB_DSN
    db_backend: str = field(default_factory=lambda: os.environ.get(
        "THRIVE_DB_BACKEND", "sqlite"))
    db_dsn: str = field(default_factory=lambda: os.environ.get(
        "THRIVE_DB_DSN",
        "dbname=thrive user=thrive password=thrive host=127.0.0.1"))

    # --- auth ----------------------------------------------------------
    bootstrap_admin_token: str = field(default_factory=lambda: os.environ.get(
        "THRIVE_BOOTSTRAP_ADMIN_TOKEN", ""))

    # --- cost ceilings (section 14) -------------------------------------
    max_cost_per_goal_usd: float = field(default_factory=lambda: _f(
        "THRIVE_MAX_COST_PER_GOAL_USD", 5.00))
    max_cost_per_day_usd: float = field(default_factory=lambda: _f(
        "THRIVE_MAX_COST_PER_DAY_USD", 25.00))
    max_tokens_per_goal: int = field(default_factory=lambda: _i(
        "THRIVE_MAX_TOKENS_PER_GOAL", 500_000))
    planner_soft_warning_ratio: float = field(default_factory=lambda: _f(
        "THRIVE_PLANNER_SOFT_WARNING_RATIO", 0.3))

    # --- goal loop defaults (section 4) ---------------------------------
    default_hard_cost_ceiling_usd: float = field(default_factory=lambda: _f(
        "THRIVE_HARD_COST_CEILING_USD", 50.00))
    default_max_replans: int = field(default_factory=lambda: _i(
        "THRIVE_MAX_REPLANS", 8))
    default_stall_window: int = field(default_factory=lambda: _i(
        "THRIVE_STALL_WINDOW", 3))

    # --- research (phase 4) ------------------------------------------------
    # live web search via the DuckDuckGo HTML endpoint; no API key.
    # When off (or unreachable) search_sources falls back to the local
    # corpus so the loop stays deterministic and offline-capable.
    web_research_enabled: bool = field(default_factory=lambda: os.environ.get(
        "THRIVE_WEB_RESEARCH", "1") not in ("0", "false", "no"))
    web_fetch_timeout_s: float = field(default_factory=lambda: _f(
        "THRIVE_WEB_FETCH_TIMEOUT_S", 10.0))
    web_max_pages_per_search: int = field(default_factory=lambda: _i(
        "THRIVE_WEB_MAX_PAGES", 3))

    # --- gateway (phase 4: Hermes as a replaceable comms adapter) ------
    # outbound notifications POST here on approval/goal events; any
    # surface (Hermes relay, ntfy, Slack webhook) can subscribe.
    notify_webhook_url: str = field(default_factory=lambda: os.environ.get(
        "THRIVE_NOTIFY_WEBHOOK_URL", ""))
    # machine-to-machine token for /gateway/inbound; defaults to the
    # bootstrap admin token when unset.
    gateway_token: str = field(default_factory=lambda: os.environ.get(
        "THRIVE_GATEWAY_TOKEN", ""))
    default_max_duration_hours: float = field(default_factory=lambda: _f(
        "THRIVE_MAX_DURATION_HOURS", 24.0))
    approval_default_timeout_minutes: int = field(default_factory=lambda: _i(
        "THRIVE_APPROVAL_TIMEOUT_MINUTES", 60))
    physical_approval_timeout_minutes: int = field(default_factory=lambda: _i(
        "THRIVE_PHYSICAL_APPROVAL_TIMEOUT_MINUTES", 15))

    # --- Discover (external BFS web crawler; replaces Thrive's own
    #     search_sources when set) ----------------------------------
    discover_url: str = field(default_factory=lambda: os.environ.get(
        "THRIVE_DISCOVER_URL", ""))
    discover_token: str = field(default_factory=lambda: os.environ.get(
        "THRIVE_DISCOVER_TOKEN", ""))
    discover_mcp_command: str = field(default_factory=lambda: os.environ.get(
        "THRIVE_DISCOVER_MCP_COMMAND",
        "node /home/prosper/Desktop/Prosper/Discover/dist/mcp/server.js"))

    # --- build / deploy (Phase 6) -----------------------------------------
    # Where deploy_to_workspace is allowed to write real files. The
    # token $WORKSPACE is expanded to the live workspace dir. Default
    # is the existing builds/ sandbox; tighten this in production.
    project_roots: list[str] = field(default_factory=lambda:
        [s for s in os.environ.get("THRIVE_PROJECT_ROOTS",
                                   "$WORKSPACE/builds").split(":")
        if s.strip()])
    # Curated package allowlist for install_dependencies. Anything
    # not on the list is refused at policy time. Add intentionally.
    pypi_allowlist: list[str] = field(default_factory=lambda:
        [s.strip() for s in os.environ.get(
            "THRIVE_PYPI_ALLOWLIST",
            "fastapi,uvicorn,pydantic,httpx,requests,pytest,ruff,"
            "numpy,pandas,sqlalchemy,alembic,python-jose,passlib,"
            "bcrypt,python-dotenv,pyyaml,click,rich,tiktoken").split(",")
        if s.strip()])
    pypi_index_url: str = field(default_factory=lambda:
        os.environ.get("THRIVE_PYPI_INDEX_URL", "https://pypi.org/simple/"))

    # --- sub-agents (section 7) -----------------------------------------
    subagent_budget_slice: float = field(default_factory=lambda: _f(
        "THRIVE_SUBAGENT_BUDGET_SLICE", 0.40))
    max_recursion_depth: int = field(default_factory=lambda: _i(
        "THRIVE_MAX_RECURSION_DEPTH", 1))

    # --- sandbox (section 8) ---------------------------------------------
    sandbox_memory_mb: int = field(default_factory=lambda: _i(
        "THRIVE_SANDBOX_MEMORY_MB", 512))
    sandbox_cpus: float = field(default_factory=lambda: _f(
        "THRIVE_SANDBOX_CPUS", 1.0))
    sandbox_timeout_seconds: int = field(default_factory=lambda: _i(
        "THRIVE_SANDBOX_TIMEOUT_SECONDS", 60))
    sandbox_max_disk_mb: int = field(default_factory=lambda: _i(
        "THRIVE_SANDBOX_MAX_DISK_MB", 64))
    sandbox_network_off_by_default: bool = True
    sandbox_system_ceiling_memory_mb: int = field(default_factory=lambda: _i(
        "THRIVE_SANDBOX_CEILING_MEMORY_MB", 2048))
    sandbox_system_ceiling_cpus: float = field(default_factory=lambda: _f(
        "THRIVE_SANDBOX_CEILING_CPUS", 2.0))
    sandbox_system_ceiling_timeout_s: int = field(default_factory=lambda: _i(
        "THRIVE_SANDBOX_CEILING_TIMEOUT_S", 600))

    # --- proactivity promotion bar (section 9) ---------------------------
    promotion_min_events: int = field(default_factory=lambda: _i(
        "THRIVE_PROMOTION_MIN_EVENTS", 15))
    promotion_min_accuracy: float = field(default_factory=lambda: _f(
        "THRIVE_PROMOTION_MIN_ACCURACY", 0.90))

    # --- LLM provider chain (BYOK; section: Deployment & providers) ------
    llm_chain: list = field(default_factory=list)
    llm_timeout_seconds: float = field(default_factory=lambda: _f(
        "THRIVE_LLM_TIMEOUT_S", 45))
    default_planner: str = field(default_factory=lambda: os.environ.get(
        "THRIVE_DEFAULT_PLANNER", "deterministic"))  # deterministic | llm

    def __post_init__(self):
        self.db_path = self.data_dir / "thrive.sqlite3"
        if not self.llm_chain:
            # Order: cheapest/fastest first, fallback to larger models.
            # Model ids kept current as of 2026-08.
            chain = []
            for env_name, provider, model in (
                # Fireworks first — known-good deepseek v4 flash
                ("FIREWORKS_API_KEY", "fireworks",
                 "accounts/fireworks/models/deepseek-v4-flash-0731"),
                # Groq — generic 70B if key works
                ("GROQ_API_KEY", "groq", "llama-3.3-70b-versatile"),
                # Mistral medium
                ("MISTRAL_API_KEY", "mistral", "mistral-medium-latest"),
                # NVIDIA nemotron (most likely to be active on this key)
                ("NVIDIA_API_KEY", "nvidia",
                 "nvidia/llama-3.3-nemotron-super-49b-v1.5"),
                # Google + OpenAI + OpenRouter as last-ditch fallbacks
                ("GOOGLE_API_KEY", "gemini", "gemini-2.0-flash"),
                ("OPENROUTER_API_KEY", "openrouter", "openai/gpt-4o-mini"),
                ("OPENAI_API_KEY", "openai", "gpt-4o-mini"),
            ):
                if os.environ.get(env_name):
                    chain.append({
                        "provider": provider,
                        "model": model,
                        "key_env": env_name,
                    })
            self.llm_chain = chain

    def ensure_dirs(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        (self.data_dir / "skills").mkdir(exist_ok=True)
        (self.data_dir / "sandbox").mkdir(exist_ok=True)


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        # Optionally inherit Prosper's BYOK keys when THRIVE inherits env.
        base = Path(__file__).resolve()
        _load_dotenv(base.parent.parent / ".env")
        _settings = Settings()
        _settings.ensure_dirs()
    return _settings


def reset_settings() -> None:
    global _settings
    _settings = None
