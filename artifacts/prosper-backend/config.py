"""
Prosper 4.0 Configuration
=========================
Centralized configuration management with environment variable support.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class DatabaseConfig:
    """Database configuration."""

    # SQLite (development)
    url: str = os.getenv(
        "DATABASE_URL",
        "sqlite+aiosqlite:///./prosper.db"
    )

    # PostgreSQL (production) — uncomment and set:
    # url: str = os.getenv(
    #     "DATABASE_URL",
    #     "postgresql+asyncpg://user:password@localhost:5432/prosper"
    # )

    # Connection pool settings (PostgreSQL only)
    # For SQLite, these are ignored
    pool_size: int = int(os.getenv("DB_POOL_SIZE", "20"))
    max_overflow: int = int(os.getenv("DB_MAX_OVERFLOW", "40"))
    pool_pre_ping: bool = os.getenv("DB_POOL_PRE_PING", "true").lower() == "true"

    @property
    def is_sqlite(self) -> bool:
        return self.url.startswith("sqlite")

    @property
    def pool_kwargs(self) -> dict:
        """Return pool kwargs appropriate for the database type."""
        if self.is_sqlite:
            return {}  # SQLite doesn't support pool parameters
        return {
            "pool_size": self.pool_size,
            "max_overflow": self.max_overflow,
            "pool_pre_ping": self.pool_pre_ping,
        }


@dataclass
class LLMConfig:
    """LLM Provider configuration."""
    
    # Puter.js (primary)
    puter_api_url: Optional[str] = os.getenv("PUTER_API_URL")
    puter_enabled: bool = bool(os.getenv("PUTER_ENABLED"))
    
    # Groq - multiple specialized keys
    groq_api_key: Optional[str] = os.getenv("GROQ_API_KEY")
    groq_api_key_text: Optional[str] = os.getenv("GROQ_API_KEY_TEXT")
    groq_api_key_function: Optional[str] = os.getenv("GROQ_API_KEY_FUNCTION")
    groq_api_key_reasoning: Optional[str] = os.getenv("GROQ_API_KEY_REASONING")
    groq_api_key_safety: Optional[str] = os.getenv("GROQ_API_KEY_SAFETY")
    groq_api_key_speech: Optional[str] = os.getenv("GROQ_API_KEY_SPEECH")
    groq_api_key_vision: Optional[str] = os.getenv("GROQ_API_KEY_VISION")

    groq_model: str = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    groq_model_text: str = os.getenv("GROQ_MODEL_TEXT", "openai/gpt-oss-120b")
    groq_model_function: str = os.getenv("GROQ_MODEL_FUNCTION", "meta-llama/llama-4-scout-17b-16e-instruct")
    groq_model_reasoning: str = os.getenv("GROQ_MODEL_REASONING", "qwen/qwen3-32b")
    groq_model_safety: str = os.getenv("GROQ_MODEL_SAFETY", "openai/gpt-oss-safeguard-20b")
    groq_model_vision: str = os.getenv("GROQ_MODEL_VISION", "meta-llama/llama-4-maverick-17b-128e-instruct")
    groq_model_speech: str = os.getenv("GROQ_MODEL_SPEECH", "whisper-large-v3-turbo")
    groq_base: str = os.getenv("GROQ_BASE", "https://api.groq.com/openai/v1")
    
    # Anthropic
    anthropic_api_key: Optional[str] = os.getenv("ANTHROPIC_API_KEY")
    anthropic_model: str = os.getenv("ANTHROPIC_MODEL", "claude-opus-4-6")
    
    # Google Gemini
    google_api_key: Optional[str] = os.getenv("GOOGLE_API_KEY")
    google_model: str = os.getenv("GOOGLE_MODEL", "gemini-pro")
    
    # OpenRouter (aggregator)
    openrouter_api_key: Optional[str] = os.getenv("OPENROUTER_API_KEY")
    openrouter_model: str = os.getenv("OPENROUTER_MODEL", "openrouter/auto")
    
    # LLM call configuration
    default_max_tokens: int = int(os.getenv("LLM_MAX_TOKENS", "2000"))
    default_temperature: float = float(os.getenv("LLM_TEMPERATURE", "0.7"))
    request_timeout_seconds: int = int(os.getenv("LLM_TIMEOUT", "60"))
    max_retries: int = int(os.getenv("LLM_MAX_RETRIES", "3"))


@dataclass
class JobQueueConfig:
    """Job queue configuration."""
    
    # Queue type: "memory" (single-instance) or "redis" (distributed)
    queue_type: str = os.getenv("QUEUE_TYPE", "memory")
    
    # Redis configuration (if using distributed queue)
    redis_url: Optional[str] = os.getenv("REDIS_URL")
    
    # Worker pool configuration
    num_workers: int = int(os.getenv("NUM_WORKERS", "4"))
    max_job_duration_seconds: int = int(os.getenv("MAX_JOB_DURATION", "3600"))


@dataclass
class ValidationConfig:
    """Code validation configuration."""
    
    # Validation thresholds
    min_test_pass_rate: float = float(os.getenv("MIN_TEST_PASS_RATE", "0.8"))
    max_security_issues: int = int(os.getenv("MAX_SECURITY_ISSUES", "0"))
    max_warnings: int = int(os.getenv("MAX_WARNINGS", "5"))
    
    # Features
    run_syntax_check: bool = os.getenv("VALIDATE_SYNTAX", "true").lower() == "true"
    run_import_check: bool = os.getenv("VALIDATE_IMPORTS", "true").lower() == "true"
    run_security_scan: bool = os.getenv("VALIDATE_SECURITY", "true").lower() == "true"
    run_tests: bool = os.getenv("RUN_TESTS", "true").lower() == "true"


@dataclass
class MonitoringConfig:
    """Monitoring and metrics configuration."""
    
    # Metrics collection
    enable_metrics: bool = os.getenv("ENABLE_METRICS", "true").lower() == "true"
    metrics_collection_interval_seconds: int = int(os.getenv("METRICS_INTERVAL", "60"))
    
    # Health checks
    enable_health_checks: bool = os.getenv("ENABLE_HEALTH_CHECKS", "true").lower() == "true"
    health_check_interval_seconds: int = int(os.getenv("HEALTH_CHECK_INTERVAL", "300"))
    
    # Alerting thresholds
    alert_on_job_failure_rate: float = float(os.getenv("ALERT_JOB_FAILURE_RATE", "0.1"))
    alert_on_llm_latency_ms: int = int(os.getenv("ALERT_LLM_LATENCY", "30000"))
    alert_on_queue_depth: int = int(os.getenv("ALERT_QUEUE_DEPTH", "100"))
    
    # Logging
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    enable_json_logging: bool = os.getenv("JSON_LOGGING", "false").lower() == "true"


@dataclass
class SecurityConfig:
    """Security configuration."""
    
    # API key for Prosper API (random by default)
    api_secret_key: str = os.getenv(
        "SECRET_KEY",
        "your-secret-key-change-in-production"
    )
    
    # JWT configuration
    jwt_algorithm: str = "HS256"
    jwt_expiration_hours: int = 24
    
    # CORS
    cors_origins: list = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")


@dataclass
class AppConfig:
    """Main application configuration."""
    
    # App metadata
    app_name: str = "Prosper 4.0"
    app_version: str = "4.0.0"
    
    # Server
    host: str = os.getenv("HOST", "0.0.0.0")
    port: int = int(os.getenv("PORT", "8000"))
    debug: bool = os.getenv("DEBUG", "false").lower() == "true"
    reload: bool = os.getenv("RELOAD", "false").lower() == "true"
    
    # Sub-configurations
    database: DatabaseConfig = None
    llm: LLMConfig = None
    queue: JobQueueConfig = None
    validation: ValidationConfig = None
    monitoring: MonitoringConfig = None
    security: SecurityConfig = None
    
    def __post_init__(self):
        """Initialize sub-configurations."""
        self.database = DatabaseConfig()
        self.llm = LLMConfig()
        self.queue = JobQueueConfig()
        self.validation = ValidationConfig()
        self.monitoring = MonitoringConfig()
        self.security = SecurityConfig()


# Global config instance
_global_config: Optional[AppConfig] = None


def get_config() -> AppConfig:
    """Get the global configuration instance."""
    global _global_config
    if _global_config is None:
        _global_config = AppConfig()
    return _global_config


def reload_config() -> AppConfig:
    """Reload configuration from environment variables."""
    global _global_config
    _global_config = AppConfig()
    return _global_config


if __name__ == "__main__":
    # Print current configuration (for debugging)
    config = get_config()
    print(f"App: {config.app_name} v{config.app_version}")
    print(f"Database: {config.database.url}")
    print(f"LLM Providers: {sum([bool(x) for x in [
        config.llm.puter_api_url,
        config.llm.groq_api_key,
        config.llm.anthropic_api_key,
        config.llm.google_api_key,
        config.llm.openrouter_api_key,
    ]])} configured")
    print(f"Workers: {config.queue.num_workers}")
    print(f"Log Level: {config.monitoring.log_level}")
