"""Admin endpoints: health, allowlist inspection, audit log read."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from app.allowlist import Allowlist
from app.api.deps import get_allowlist, get_audit_logger, get_connector
from app.api.schemas import AuditEventOut, HealthOut
from app.db.audit import AuditLogger
from app.snowflake.connector import SnowflakeReadOnlyConnector

router = APIRouter(tags=["admin"])


@router.get("/health", response_model=HealthOut)
def health(
    connector: SnowflakeReadOnlyConnector = Depends(get_connector),
) -> HealthOut:
    try:
        info = connector.ping()
        return HealthOut(status="ok", snowflake=info)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=503, detail=f"Snowflake unreachable: {exc}") from exc


@router.get("/allowlist")
def show_allowlist(allowlist: Allowlist = Depends(get_allowlist)) -> dict:
    return {
        "databases": [
            {
                "name": scope.name,
                "all_schemas": scope.all_schemas,
                "schemas": sorted(scope.schemas),
            }
            for scope in allowlist.databases.values()
        ],
        "controls": {
            "account_usage_enabled": allowlist.controls.account_usage_enabled,
            "profiling_enabled": allowlist.controls.profiling_enabled,
            "row_sampling_enabled": allowlist.controls.row_sampling_enabled,
            "max_rows_per_query": allowlist.controls.max_rows_per_query,
        },
    }


@router.get("/audit/recent", response_model=list[AuditEventOut])
def recent_audit(
    limit: int = Query(100, ge=1, le=1000),
    audit: AuditLogger = Depends(get_audit_logger),
) -> list[AuditEventOut]:
    events = audit.recent(limit=limit)
    return [
        AuditEventOut(
            id=e.id,
            created_at=e.created_at,
            actor=e.actor,
            action=e.action,
            outcome=e.outcome,
            target_database=e.target_database,
            target_schema=e.target_schema,
            target_object=e.target_object,
            template_name=e.template_name,
            sql_text=e.sql_text,
            sql_params=e.sql_params,
            result_row_count=e.result_row_count,
            error_message=e.error_message,
        )
        for e in events
    ]
