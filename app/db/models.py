"""SQLAlchemy 2.0 ORM models.

SQLite is used for local MVP. The model definitions are deliberately portable
so the same migrations work on Postgres or Azure SQL when the service moves to
Azure: no SQLite-only types, no implicit string lengths on indexed columns.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, Integer, String, Text, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class AuditEvent(Base):
    """One row per externally observable action.

    Captures everything required by §10.5 of the project plan: user identity,
    request, Snowflake objects accessed, queries executed, and outcomes.
    """

    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False, index=True
    )
    actor: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    action: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    # e.g. "metadata.list_tables", "metadata.list_columns", "snowflake.ping",
    # "validation.rejected"
    target_database: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    target_schema: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    target_object: Mapped[str | None] = mapped_column(String(255), nullable=True)
    template_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    sql_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    sql_params: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    result_row_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    outcome: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    # "ok" | "blocked" | "error"
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    model_version: Mapped[str | None] = mapped_column(String(64), nullable=True)


def make_engine(database_url: str):
    # check_same_thread=False is needed for SQLite under FastAPI's threadpool.
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    return create_engine(database_url, future=True, connect_args=connect_args)


def make_session_factory(database_url: str):
    engine = make_engine(database_url)
    return engine, sessionmaker(bind=engine, expire_on_commit=False, future=True)


def init_schema(database_url: str) -> None:
    engine = make_engine(database_url)
    Base.metadata.create_all(engine)
