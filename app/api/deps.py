"""FastAPI dependency wiring.

A simple X-Actor header identifies the caller for audit purposes. Phase 1 has
no auth — the service is local-only. Authentication (Azure AD / OAuth) lands
when the service moves to Azure.
"""

from __future__ import annotations

from functools import lru_cache

from fastapi import Header

from app.allowlist import Allowlist, load_allowlist
from app.config import Settings, get_settings
from app.db.audit import AuditLogger
from app.db.models import make_session_factory
from app.snowflake.connector import SnowflakeReadOnlyConnector


@lru_cache
def _allowlist(settings: Settings) -> Allowlist:
    return load_allowlist(settings.allowlist_path)


@lru_cache
def _audit_logger(database_url: str) -> AuditLogger:
    _engine, factory = make_session_factory(database_url)
    return AuditLogger(factory)


@lru_cache
def _connector(_cache_key: str) -> SnowflakeReadOnlyConnector:
    # _cache_key is a stable digest of relevant settings to keep the cache valid.
    return SnowflakeReadOnlyConnector(get_settings())


def get_allowlist() -> Allowlist:
    return _allowlist(get_settings())


def get_audit_logger() -> AuditLogger:
    return _audit_logger(get_settings().database_url)


def get_connector() -> SnowflakeReadOnlyConnector:
    s = get_settings()
    cache_key = f"{s.snowflake_account}|{s.snowflake_user}|{s.snowflake_role}"
    return _connector(cache_key)


def get_actor(x_actor: str | None = Header(default=None, alias="X-Actor")) -> str:
    """Identify the caller. Local dev defaults to 'local-dev' when missing."""
    return x_actor or "local-dev"
