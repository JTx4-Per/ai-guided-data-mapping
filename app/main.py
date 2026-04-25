"""FastAPI application entry point."""

from __future__ import annotations

import logging

from fastapi import FastAPI

from app import __version__
from app.api import admin, metadata
from app.config import get_settings
from app.db.models import init_schema


def create_app() -> FastAPI:
    settings = get_settings()
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    # Ensure SQLite schema exists for local dev. In Azure, schema migrations
    # will be managed by Alembic against the target database.
    init_schema(settings.database_url)

    app = FastAPI(
        title="AI-Guided Data Mapping",
        version=__version__,
        description=(
            "Phase 1: read-only Snowflake metadata discovery, allowlist-gated, "
            "with full audit logging. No write-back, no profiling, no row sampling."
        ),
    )
    app.include_router(admin.router)
    app.include_router(metadata.router)
    return app


app = create_app()
