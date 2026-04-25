"""Audit logger.

Phase 1 logs every Snowflake interaction and every blocked request to SQLite.
Failures to write the audit row are logged but never silently swallowed; the
caller decides whether to surface them.

Retention enforcement is intentionally simple — a delete-by-age helper that
the CLI invokes. Background scheduling is out of scope for Phase 1.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import AuditEvent

logger = logging.getLogger(__name__)


@dataclass
class AuditRecord:
    actor: str
    action: str
    outcome: str  # "ok" | "blocked" | "error"
    target_database: str | None = None
    target_schema: str | None = None
    target_object: str | None = None
    template_name: str | None = None
    sql_text: str | None = None
    sql_params: dict[str, Any] | None = None
    result_row_count: int | None = None
    error_message: str | None = None
    model_version: str | None = None


class AuditLogger:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def record(self, event: AuditRecord) -> int:
        with self._session_factory() as session:
            row = AuditEvent(
                actor=event.actor,
                action=event.action,
                outcome=event.outcome,
                target_database=event.target_database,
                target_schema=event.target_schema,
                target_object=event.target_object,
                template_name=event.template_name,
                sql_text=event.sql_text,
                sql_params=event.sql_params,
                result_row_count=event.result_row_count,
                error_message=event.error_message,
                model_version=event.model_version,
            )
            session.add(row)
            session.commit()
            return row.id

    def recent(self, limit: int = 100) -> list[AuditEvent]:
        with self._session_factory() as session:
            stmt = select(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(limit)
            return list(session.scalars(stmt))

    def purge_older_than(self, days: int) -> int:
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        with self._session_factory() as session:
            stmt = delete(AuditEvent).where(AuditEvent.created_at < cutoff)
            result = session.execute(stmt)
            session.commit()
            return result.rowcount or 0
