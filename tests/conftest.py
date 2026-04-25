"""Shared fixtures.

Tests run entirely offline — no Snowflake connection is opened. Each test
gets a fresh in-memory SQLite database and a fixed allowlist.
"""

from __future__ import annotations

import pytest

from app.allowlist import Allowlist, Controls, DatabaseScope
from app.db.audit import AuditLogger
from app.db.models import Base, make_session_factory


@pytest.fixture
def allowlist() -> Allowlist:
    return Allowlist(
        databases={
            "ANALYTICS_DEV": DatabaseScope(
                name="ANALYTICS_DEV",
                schemas=frozenset({"PUBLIC", "SALES"}),
                all_schemas=False,
            ),
            "REFERENCE_DATA": DatabaseScope(
                name="REFERENCE_DATA",
                schemas=frozenset(),
                all_schemas=True,
            ),
        },
        controls=Controls(max_rows_per_query=100),
    )


@pytest.fixture
def audit_logger() -> AuditLogger:
    engine, factory = make_session_factory("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return AuditLogger(factory)
