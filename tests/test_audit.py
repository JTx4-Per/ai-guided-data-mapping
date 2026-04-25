from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.db.audit import AuditRecord
from app.db.models import AuditEvent


def test_record_and_recent(audit_logger):
    audit_logger.record(
        AuditRecord(
            actor="tester",
            action="metadata.list_databases",
            outcome="ok",
            template_name="list_databases",
            sql_text="SELECT 1",
            sql_params={},
            result_row_count=3,
        )
    )
    events = audit_logger.recent(limit=10)
    assert len(events) == 1
    assert events[0].actor == "tester"
    assert events[0].outcome == "ok"
    assert events[0].result_row_count == 3


def test_blocked_request_is_recorded(audit_logger):
    audit_logger.record(
        AuditRecord(
            actor="tester",
            action="metadata.list_tables",
            outcome="blocked",
            target_database="FORBIDDEN_DB",
            error_message="Database 'FORBIDDEN_DB' is not in the allowlist",
        )
    )
    events = audit_logger.recent()
    assert events[0].outcome == "blocked"
    assert events[0].target_database == "FORBIDDEN_DB"


def test_purge_deletes_old_rows(audit_logger):
    audit_logger.record(
        AuditRecord(actor="a", action="x", outcome="ok")
    )
    # Backdate one row beyond the retention window.
    with audit_logger._session_factory() as session:
        old = session.query(AuditEvent).first()
        old.created_at = datetime.now(timezone.utc) - timedelta(days=120)
        session.commit()

    deleted = audit_logger.purge_older_than(days=90)
    assert deleted == 1
    assert audit_logger.recent() == []
