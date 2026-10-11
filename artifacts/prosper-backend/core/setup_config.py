"""
Prosper Setup Wizard - Configuration Catalog
Complete list of all environment variables, their purposes, and setup guidance.
"""

from enum import Enum
from core.paths import DATA_ROOT
from typing import Optional, Dict, List, Any
from dataclasses import dataclass


class VarCategory(Enum):
    """Variable categories for setup wizard."""
    CORE = "Core Settings"
    DATABASE = "Database"
    LLM = "AI Models & LLM Providers"
    QUEUE = "Task Queue & Background Jobs"
    SECURITY = "Security & Authentication"
    STORAGE = "Storage & Memory"
    INTEGRATIONS = "Third-Party Integrations"
    MONITORING = "Monitoring & Logging"
    CONTENT = "Content Generation"
    ADVANCED = "Advanced Settings"


@dataclass
class EnvironmentVar:
    """Definition of an environment variable."""
    name: str
    category: VarCategory
    description: str
    type: str  # "string", "number", "boolean", "url", "secret"
    required: bool = False
    default: Optional[str] = None
    example: Optional[str] = None
    help_text: Optional[str] = None
    validation: Optional[callable] = None


# Complete catalog of all Prosper environment variables
PROSPER_VARIABLES = [
    # ============================================================================
    # CORE SETTINGS
    # ============================================================================
    EnvironmentVar(
        name="ENVIRONMENT",
        category=VarCategory.CORE,
        description="Deployment environment",
        type="string",
        required=True,
        default="development",
        example="production",
        help_text="Set to 'production' when launching publicly",
    ),
    EnvironmentVar(
        name="HOST",
        category=VarCategory.CORE,
        description="Server host address",
        type="string",
        required=False,
        default="0.0.0.0",
        example="localhost",
        help_text="0.0.0.0 allows external connections",
    ),
    EnvironmentVar(
        name="PORT",
        category=VarCategory.CORE,
        description="Server port",
        type="number",
        required=False,
        default="8000",
        example="8000",
        help_text="Port where Prosper API listens",
    ),
    EnvironmentVar(
        name="DEBUG",
        category=VarCategory.CORE,
        description="Enable debug mode",
        type="boolean",
        required=False,
        default="false",
        help_text="Set to 'true' during development only",
    ),
    EnvironmentVar(
        name="LOG_LEVEL",
        category=VarCategory.CORE,
        description="Logging verbosity",
        type="string",
        required=False,
        default="INFO",
        example="DEBUG",
        help_text="Options: DEBUG, INFO, WARNING, ERROR, CRITICAL",
    ),

    # ============================================================================
    # DATABASE
    # ============================================================================
    EnvironmentVar(
        name="DATABASE_URL",
        category=VarCategory.DATABASE,
        description="PostgreSQL database connection string",
        type="secret",
        required=True,
        default="sqlite:///./prosper.db",
        example="postgresql://user:password@localhost:5432/prosper",
        help_text="Format: postgresql://user:password@host:port/dbname\nLeave default for SQLite (dev only)",
    ),
    EnvironmentVar(
        name="DB_POOL_SIZE",
        category=VarCategory.DATABASE,
        description="Database connection pool size",
        type="number",
        required=False,
        default="20",
        help_text="Number of persistent connections to maintain",
    ),
    EnvironmentVar(
        name="DB_MAX_OVERFLOW",
        category=VarCategory.DATABASE,
        description="Max overflow connections",
        type="number",
        required=False,
        default="10",
        help_text="Additional connections beyond pool size",
    ),
    EnvironmentVar(
        name="DB_POOL_TIMEOUT",
        category=VarCategory.DATABASE,
        description="Connection timeout (seconds)",
        type="number",
        required=False,
        default="30",
    ),
    EnvironmentVar(
        name="DB_POOL_RECYCLE",
        category=VarCategory.DATABASE,
        description="Connection recycle time (seconds)",
        type="number",
        required=False,
        default="3600",
        help_text="Recycle connections every hour",
    ),

    # ============================================================================
    # LLM PROVIDERS
    # ============================================================================
    # NOTE: this section is the LLM fallback chain core/cost_router.py actually
    # uses, in its real attempt order. ANTHROPIC_API_KEY is listed separately
    # below for direct Anthropic calls elsewhere in the codebase, but it is
    # NOT part of cost_router.py's fallback chain — don't assume setting it
    # alone gives you fallback coverage.
    EnvironmentVar(
        name="ANTHROPIC_API_KEY",
        category=VarCategory.LLM,
        description="Anthropic Claude API key (direct calls, not part of the cost_router fallback chain)",
        type="secret",
        required=False,
        example="sk-ant-...",
        help_text="Get from: https://console.anthropic.com/account/keys",
    ),
    EnvironmentVar(
        name="ANTHROPIC_MODEL",
        category=VarCategory.LLM,
        description="Default Anthropic model",
        type="string",
        required=False,
        default="claude-opus-4-6",
        help_text="Latest Claude model for best quality",
    ),

    # --- core/cost_router.py fallback chain, in actual attempt order: ---
    EnvironmentVar(
        name="FIREWORKS_BASE",
        category=VarCategory.LLM,
        description="Fireworks AI endpoint (fallback chain step 1)",
        type="url",
        required=False,
        default="https://api.fireworks.ai/inference/v1",
        help_text="Fireworks AI inference API endpoint. Used with FIREWORKS_API_KEY.",
    ),
    EnvironmentVar(
        name="GOOGLE_API_KEY",
        category=VarCategory.LLM,
        description="Google Gemini API key (fallback chain step 2)",
        type="secret",
        required=False,
        help_text="Free tier. Get from: https://makersuite.google.com/app/apikey",
    ),
    EnvironmentVar(
        name="GROQ_API_KEY",
        category=VarCategory.LLM,
        description="Groq API key for fast inference (fallback chain step 3)",
        type="secret",
        required=False,
        help_text="Free tier, fast. Get from: https://console.groq.com/",
    ),
    EnvironmentVar(
        name="OPENROUTER_API_KEY",
        category=VarCategory.LLM,
        description="OpenRouter API key (fallback chain step 4)",
        type="secret",
        required=False,
        help_text="Pay-as-you-go. Get from: https://openrouter.ai/keys",
    ),
    EnvironmentVar(
        name="OPENAI_API_KEY",
        category=VarCategory.LLM,
        description="OpenAI API key (fallback chain step 5)",
        type="secret",
        required=False,
        example="sk-...",
        help_text="Pay-as-you-go. Get from: https://platform.openai.com/account/api-keys",
    ),
    EnvironmentVar(
        name="OPENAI_MODEL",
        category=VarCategory.LLM,
        description="Default OpenAI model",
        type="string",
        required=False,
        default="gpt-4-turbo",
    ),
    EnvironmentVar(
        name="TOKENMIX_API_KEY",
        category=VarCategory.LLM,
        description="TokenMix API key (fallback chain step 6, last resort)",
        type="secret",
        required=False,
        help_text="Get from: https://tokenmix.ai/",
    ),

    # ============================================================================
    # TASK QUEUE & BACKGROUND JOBS
    # ============================================================================
    EnvironmentVar(
        name="CELERY_BROKER_URL",
        category=VarCategory.QUEUE,
        description="Celery message broker (Redis)",
        type="url",
        required=False,
        default="redis://localhost:6379/0",
        help_text="Redis connection for task queue",
    ),
    EnvironmentVar(
        name="CELERY_RESULT_BACKEND",
        category=VarCategory.QUEUE,
        description="Celery result backend",
        type="url",
        required=False,
        default="redis://localhost:6379/1",
        help_text="Redis for storing task results",
    ),
    EnvironmentVar(
        name="REDIS_URL",
        category=VarCategory.QUEUE,
        description="Redis connection string",
        type="url",
        required=False,
        help_text="Used for caching and sessions",
    ),
    EnvironmentVar(
        name="CELERY_TASK_TIMEOUT",
        category=VarCategory.QUEUE,
        description="Task timeout (seconds)",
        type="number",
        required=False,
        default="3600",
        help_text="Max time for a background task",
    ),

    # ============================================================================
    # SECURITY & AUTHENTICATION
    # ============================================================================
    EnvironmentVar(
        name="PROSPER_SECRET_KEY",
        category=VarCategory.SECURITY,
        description="Secret key for signing",
        type="secret",
        required=False,
        help_text=(
            "No safe static default — generate your own with "
            "`openssl rand -hex 32`. If left unset: in production this now "
            "fails fast at startup (core/secrets.py) rather than silently "
            "using a guessable value; in development a random value is "
            "generated per-process instead."
        ),
    ),
    EnvironmentVar(
        name="CORS_ORIGINS",
        category=VarCategory.SECURITY,
        description="Allowed CORS origins",
        type="string",
        required=False,
        default="http://localhost:3000",
        example="https://prosper.prolu.dev,http://localhost:3000",
        help_text="Comma-separated list of allowed origins",
    ),
    EnvironmentVar(
        name="SENTRY_DSN",
        category=VarCategory.SECURITY,
        description="Sentry error tracking DSN",
        type="secret",
        required=False,
        help_text="Get from: https://sentry.io/",
    ),

    # ============================================================================
    # STORAGE & MEMORY
    # ============================================================================
    EnvironmentVar(
        name="PROSPER_WORKSPACE_DIR",
        category=VarCategory.STORAGE,
        description="Workspace directory for data",
        type="string",
        required=False,
        default="/workspace",
        help_text="Where Prosper stores projects, memory, assets",
    ),
    EnvironmentVar(
        name="PROSPER_MEMORY_DIR",
        category=VarCategory.STORAGE,
        description="Memory directory for vector/graph stores",
        type="string",
        required=False,
        default=f"{DATA_ROOT}/memory",
        help_text="Where learned knowledge is stored",
    ),
    EnvironmentVar(
        name="UPSTASH_REDIS_REST_URL",
        category=VarCategory.STORAGE,
        description="Upstash Redis REST URL",
        type="url",
        required=False,
        help_text="For Layer 2 working memory (cloud Redis)",
    ),
    EnvironmentVar(
        name="UPSTASH_REDIS_REST_TOKEN",
        category=VarCategory.STORAGE,
        description="Upstash Redis API token",
        type="secret",
        required=False,
    ),
    EnvironmentVar(
        name="PROSPER_PROXY_URL",
        category=VarCategory.STORAGE,
        description="Outbound HTTP/HTTPS proxy for /learn and /search/mechanic crawling",
        type="url",
        required=False,
        help_text=(
            "Routes the browser agent's crawler through a proxy "
            "(e.g. http://user:pass@proxy-host:port). Needed on hosts like "
            "Hugging Face Spaces, where shared-infrastructure IP ranges are "
            "blocked by some sites regardless of crawler behavior."
        ),
    ),

    # ============================================================================
    # INTEGRATIONS
    # ============================================================================
    EnvironmentVar(
        name="STRIPE_SECRET_KEY",
        category=VarCategory.INTEGRATIONS,
        description="Stripe API key for payments",
        type="secret",
        required=False,
        help_text="Get from: https://dashboard.stripe.com/apikeys",
    ),
    EnvironmentVar(
        name="STRIPE_WEBHOOK_SECRET",
        category=VarCategory.INTEGRATIONS,
        description="Stripe webhook signing secret",
        type="secret",
        required=False,
    ),
    EnvironmentVar(
        name="PAYSTACK_SECRET_KEY",
        category=VarCategory.INTEGRATIONS,
        description="Paystack API key for Nigerian payments",
        type="secret",
        required=False,
        help_text="Get from: https://dashboard.paystack.co/settings/developers",
    ),
    EnvironmentVar(
        name="GITHUB_TOKEN",
        category=VarCategory.INTEGRATIONS,
        description="GitHub personal access token",
        type="secret",
        required=False,
        help_text="For code fetching, repo access",
    ),
    EnvironmentVar(
        name="GITHUB_USER",
        category=VarCategory.INTEGRATIONS,
        description="GitHub username",
        type="string",
        required=False,
    ),
    EnvironmentVar(
        name="SENDGRID_API_KEY",
        category=VarCategory.INTEGRATIONS,
        description="SendGrid for email",
        type="secret",
        required=False,
        help_text="Get from: https://app.sendgrid.com/settings/api_keys",
    ),
    EnvironmentVar(
        name="TELEGRAM_BOT_TOKEN",
        category=VarCategory.INTEGRATIONS,
        description="Telegram bot token for notifications",
        type="secret",
        required=False,
    ),
    EnvironmentVar(
        name="TELEGRAM_CHANNEL_ID",
        category=VarCategory.INTEGRATIONS,
        description="Telegram channel ID",
        type="string",
        required=False,
    ),
    EnvironmentVar(
        name="ROBLOX_API_KEY",
        category=VarCategory.INTEGRATIONS,
        description="Roblox API key",
        type="secret",
        required=False,
    ),
    EnvironmentVar(
        name="LUMA_API_KEY",
        category=VarCategory.CONTENT,
        description="Luma AI 3D/video generation API",
        type="secret",
        required=False,
    ),
    EnvironmentVar(
        name="ELEVENLABS_API_KEY",
        category=VarCategory.CONTENT,
        description="ElevenLabs text-to-speech API",
        type="secret",
        required=False,
    ),

    # ============================================================================
    # MONITORING
    # ============================================================================
    EnvironmentVar(
        name="ENABLE_METRICS",
        category=VarCategory.MONITORING,
        description="Enable Prometheus metrics",
        type="boolean",
        required=False,
        default="true",
    ),
    EnvironmentVar(
        name="ENABLE_HEALTH_CHECKS",
        category=VarCategory.MONITORING,
        description="Enable health check endpoints",
        type="boolean",
        required=False,
        default="true",
    ),
    EnvironmentVar(
        name="HEALTH_CHECK_INTERVAL",
        category=VarCategory.MONITORING,
        description="Health check interval (seconds)",
        type="number",
        required=False,
        default="300",
    ),
]


def get_required_vars() -> List[EnvironmentVar]:
    """Get only required variables."""
    return [v for v in PROSPER_VARIABLES if v.required]


def get_vars_by_category(category: VarCategory) -> List[EnvironmentVar]:
    """Get variables for a specific category."""
    return [v for v in PROSPER_VARIABLES if v.category == category]


def get_all_categories() -> List[VarCategory]:
    """Get all unique categories."""
    categories = list(set(v.category for v in PROSPER_VARIABLES))
    # Sort by the value string since enum comparison isn't supported
    return sorted(categories, key=lambda x: x.value)


__all__ = [
    "EnvironmentVar",
    "VarCategory",
    "PROSPER_VARIABLES",
    "get_required_vars",
    "get_vars_by_category",
    "get_all_categories",
]
