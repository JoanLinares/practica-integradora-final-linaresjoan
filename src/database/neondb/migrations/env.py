from __future__ import annotations

import os
from pathlib import Path
from logging.config import fileConfig

from alembic import context
from dotenv import load_dotenv
from sqlalchemy import engine_from_config
from sqlalchemy import pool


def _load_project_env() -> None:
    for parent in Path(__file__).resolve().parents:
        env_file = parent / ".env"
        if env_file.exists():
            load_dotenv(env_file)
            return

    load_dotenv()


_load_project_env()

if not hasattr(context, "config"):
    raise RuntimeError(
        "Run migrations with Alembic: "
        "python -m alembic -c src/database/neondb/alembic.ini upgrade head"
    )

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)


def _get_database_url() -> str:
    return os.getenv("NEON_DATABASE_URL") or os.getenv("DATABASE_URL") or ""


target_metadata = None


def run_migrations_offline() -> None:
    url = _get_database_url()
    if not url:
        raise RuntimeError("NEON_DATABASE_URL or DATABASE_URL must be set")

    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    url = _get_database_url()
    if not url:
        raise RuntimeError("NEON_DATABASE_URL or DATABASE_URL must be set")

    configuration = config.get_section(config.config_ini_section, {})
    configuration["sqlalchemy.url"] = url

    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
