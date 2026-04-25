"""Admin CLI.

Run via `python -m app.cli ...` during local dev or `agdm ...` once installed.
"""

from __future__ import annotations

import json

import typer

from app.allowlist import load_allowlist
from app.config import get_settings
from app.db.audit import AuditLogger
from app.db.models import init_schema, make_session_factory
from app.snowflake.connector import SnowflakeReadOnlyConnector

app = typer.Typer(add_completion=False, help="AI-Guided Data Mapping admin CLI")


@app.command("init-db")
def init_db() -> None:
    """Create local SQLite tables for audit + persistence."""
    settings = get_settings()
    init_schema(settings.database_url)
    typer.echo(f"Initialized schema at {settings.database_url}")


@app.command("test-connection")
def test_connection() -> None:
    """Open a Snowflake session and report account/role/warehouse."""
    connector = SnowflakeReadOnlyConnector(get_settings())
    info = connector.ping()
    typer.echo(json.dumps(info, indent=2, default=str))


@app.command("show-allowlist")
def show_allowlist() -> None:
    """Print the active allowlist."""
    settings = get_settings()
    allowlist = load_allowlist(settings.allowlist_path)
    payload = {
        "databases": [
            {
                "name": s.name,
                "all_schemas": s.all_schemas,
                "schemas": sorted(s.schemas),
            }
            for s in allowlist.databases.values()
        ],
        "controls": {
            "account_usage_enabled": allowlist.controls.account_usage_enabled,
            "profiling_enabled": allowlist.controls.profiling_enabled,
            "row_sampling_enabled": allowlist.controls.row_sampling_enabled,
            "max_rows_per_query": allowlist.controls.max_rows_per_query,
        },
    }
    typer.echo(json.dumps(payload, indent=2))


@app.command("purge-audit")
def purge_audit(
    days: int = typer.Option(None, help="Override retention days (default from settings).")
) -> None:
    """Delete audit rows older than the retention window."""
    settings = get_settings()
    days = days if days is not None else settings.audit_retention_days
    _engine, factory = make_session_factory(settings.database_url)
    audit = AuditLogger(factory)
    deleted = audit.purge_older_than(days)
    typer.echo(f"Deleted {deleted} audit rows older than {days} days")


if __name__ == "__main__":
    app()
