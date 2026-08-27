"""Alembic env.py for Prosper Orchestrator.

v1.txt §3.5: schema migrations are now managed. This file wires
`alembic revision --autogenerate` to the live SQLAlchemy models in
`core.database_models` so new columns/tables produce a real migration
instead of being applied via ad-hoc `Base.metadata.create_all()` calls.
"""
from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context
import os
import sys
from pathlib import Path

# Make the backend root importable so `from core.database_models import Base`
# works regardless of the cwd from which `alembic` is invoked.
_BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

# this is the Alembic Config object
config = context.config

# Setup SQLAlchemy url from environment
sqlalchemy_url = os.getenv("DATABASE_URL", "sqlite:///./prosper.db")
config.set_main_option("sqlalchemy.url", sqlalchemy_url)

# Interpret the config file for Python logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# v1.txt §3.5: bind autogenerate to the live model metadata. Wrapped in a
# try/except so `alembic` still works in environments where the heavy model
# import chain is broken (CI without the full backend deps installed) — the
# migrations can still be applied by revision number in that case.
try:
    from core.database_models import Base as _ModelBase
    target_metadata = _ModelBase.metadata
except Exception as _import_e:
    import logging as _logging
    _logging.getLogger("alembic.env").warning(
        "Could not import core.database_models; running with target_metadata=None "
        "(autogenerate disabled, manual migrations still work). Reason: %s",
        _import_e,
    )
    target_metadata = None


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    configuration = config.get_section(config.config_ini_section)
    configuration["sqlalchemy.url"] = os.getenv("DATABASE_URL", "sqlite:///./prosper.db")
    
    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection, target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
