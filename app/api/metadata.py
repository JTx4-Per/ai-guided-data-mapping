"""Metadata discovery endpoints.

Each endpoint:
1. Validates the request against the allowlist + template registry.
2. Executes via the read-only Snowflake connector.
3. Writes an audit row regardless of outcome.

Endpoint URLs use lowercase plural nouns; Snowflake identifiers in path params
are accepted in any case and normalized upstream.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.allowlist import Allowlist
from app.api.deps import get_actor, get_allowlist, get_audit_logger, get_connector
from app.api.schemas import (
    ColumnOut,
    ColumnSearchHit,
    DatabaseOut,
    SchemaOut,
    TableOut,
    ViewOut,
)
from app.db.audit import AuditLogger, AuditRecord
from app.snowflake.connector import SnowflakeReadOnlyConnector
from app.validators.query_validator import ValidatedQuery, ValidationError, validate

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/metadata", tags=["metadata"])


def _run(
    *,
    actor: str,
    audit: AuditLogger,
    connector: SnowflakeReadOnlyConnector,
    query: ValidatedQuery,
    action: str,
    target_object: str | None = None,
) -> list[dict]:
    try:
        rows = connector.execute(query)
    except Exception as exc:  # surface the failure to the audit log first
        audit.record(
            AuditRecord(
                actor=actor,
                action=action,
                outcome="error",
                target_database=query.database,
                target_schema=query.schema,
                target_object=target_object,
                template_name=query.template_name,
                sql_text=query.sql,
                sql_params=query.params,
                error_message=str(exc),
            )
        )
        logger.exception("snowflake query failed: template=%s", query.template_name)
        raise HTTPException(status_code=502, detail="Snowflake query failed") from exc

    audit.record(
        AuditRecord(
            actor=actor,
            action=action,
            outcome="ok",
            target_database=query.database,
            target_schema=query.schema,
            target_object=target_object,
            template_name=query.template_name,
            sql_text=query.sql,
            sql_params=query.params,
            result_row_count=len(rows),
        )
    )
    return rows


def _reject(
    *,
    actor: str,
    audit: AuditLogger,
    action: str,
    error: str,
    database: str | None = None,
    schema: str | None = None,
    target_object: str | None = None,
) -> None:
    audit.record(
        AuditRecord(
            actor=actor,
            action=action,
            outcome="blocked",
            target_database=database,
            target_schema=schema,
            target_object=target_object,
            error_message=error,
        )
    )
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error)


@router.get("/databases", response_model=list[DatabaseOut])
def list_databases(
    actor: str = Depends(get_actor),
    allowlist: Allowlist = Depends(get_allowlist),
    audit: AuditLogger = Depends(get_audit_logger),
    connector: SnowflakeReadOnlyConnector = Depends(get_connector),
) -> list[DatabaseOut]:
    """List databases that are both in the allowlist and visible to the role."""
    query = validate(template_name="list_databases", allowlist=allowlist)
    rows = _run(
        actor=actor,
        audit=audit,
        connector=connector,
        query=query,
        action="metadata.list_databases",
    )
    allowed = set(allowlist.database_names())
    return [DatabaseOut(**r) for r in rows if r.get("name", "").upper() in allowed]


@router.get("/databases/{database}/schemas", response_model=list[SchemaOut])
def list_schemas(
    database: str,
    actor: str = Depends(get_actor),
    allowlist: Allowlist = Depends(get_allowlist),
    audit: AuditLogger = Depends(get_audit_logger),
    connector: SnowflakeReadOnlyConnector = Depends(get_connector),
) -> list[SchemaOut]:
    try:
        query = validate(
            template_name="list_schemas", allowlist=allowlist, database=database
        )
    except ValidationError as exc:
        _reject(
            actor=actor,
            audit=audit,
            action="metadata.list_schemas",
            error=str(exc),
            database=database,
        )

    rows = _run(
        actor=actor,
        audit=audit,
        connector=connector,
        query=query,
        action="metadata.list_schemas",
    )
    scope = allowlist.require_database(database)
    return [
        SchemaOut(**r)
        for r in rows
        if scope.allows_schema(r.get("name", ""))
    ]


@router.get("/databases/{database}/schemas/{schema}/tables", response_model=list[TableOut])
def list_tables(
    database: str,
    schema: str,
    actor: str = Depends(get_actor),
    allowlist: Allowlist = Depends(get_allowlist),
    audit: AuditLogger = Depends(get_audit_logger),
    connector: SnowflakeReadOnlyConnector = Depends(get_connector),
) -> list[TableOut]:
    try:
        query = validate(
            template_name="list_tables",
            allowlist=allowlist,
            database=database,
            schema=schema,
        )
    except ValidationError as exc:
        _reject(
            actor=actor,
            audit=audit,
            action="metadata.list_tables",
            error=str(exc),
            database=database,
            schema=schema,
        )
    rows = _run(
        actor=actor,
        audit=audit,
        connector=connector,
        query=query,
        action="metadata.list_tables",
    )
    return [TableOut(**r) for r in rows]


@router.get("/databases/{database}/schemas/{schema}/views", response_model=list[ViewOut])
def list_views(
    database: str,
    schema: str,
    actor: str = Depends(get_actor),
    allowlist: Allowlist = Depends(get_allowlist),
    audit: AuditLogger = Depends(get_audit_logger),
    connector: SnowflakeReadOnlyConnector = Depends(get_connector),
) -> list[ViewOut]:
    try:
        query = validate(
            template_name="list_views",
            allowlist=allowlist,
            database=database,
            schema=schema,
        )
    except ValidationError as exc:
        _reject(
            actor=actor,
            audit=audit,
            action="metadata.list_views",
            error=str(exc),
            database=database,
            schema=schema,
        )
    rows = _run(
        actor=actor,
        audit=audit,
        connector=connector,
        query=query,
        action="metadata.list_views",
    )
    return [ViewOut(**r) for r in rows]


@router.get(
    "/databases/{database}/schemas/{schema}/tables/{table}/columns",
    response_model=list[ColumnOut],
)
def list_columns(
    database: str,
    schema: str,
    table: str,
    actor: str = Depends(get_actor),
    allowlist: Allowlist = Depends(get_allowlist),
    audit: AuditLogger = Depends(get_audit_logger),
    connector: SnowflakeReadOnlyConnector = Depends(get_connector),
) -> list[ColumnOut]:
    try:
        query = validate(
            template_name="list_columns",
            allowlist=allowlist,
            database=database,
            schema=schema,
            params={"table": table},
        )
    except ValidationError as exc:
        _reject(
            actor=actor,
            audit=audit,
            action="metadata.list_columns",
            error=str(exc),
            database=database,
            schema=schema,
            target_object=table,
        )
    rows = _run(
        actor=actor,
        audit=audit,
        connector=connector,
        query=query,
        action="metadata.list_columns",
        target_object=table,
    )
    return [ColumnOut(**r) for r in rows]


@router.get("/databases/{database}/columns/search", response_model=list[ColumnSearchHit])
def search_columns(
    database: str,
    pattern: str = Query(..., description="LIKE pattern, e.g. '%CUSTOMER%'"),
    actor: str = Depends(get_actor),
    allowlist: Allowlist = Depends(get_allowlist),
    audit: AuditLogger = Depends(get_audit_logger),
    connector: SnowflakeReadOnlyConnector = Depends(get_connector),
) -> list[ColumnSearchHit]:
    try:
        query = validate(
            template_name="search_columns_by_name",
            allowlist=allowlist,
            database=database,
            params={"pattern": pattern},
        )
    except ValidationError as exc:
        _reject(
            actor=actor,
            audit=audit,
            action="metadata.search_columns",
            error=str(exc),
            database=database,
        )
    rows = _run(
        actor=actor,
        audit=audit,
        connector=connector,
        query=query,
        action="metadata.search_columns",
    )
    # Filter out hits in schemas not in the allowlist.
    scope = allowlist.require_database(database)
    return [ColumnSearchHit(**r) for r in rows if scope.allows_schema(r.get("schema", ""))]
