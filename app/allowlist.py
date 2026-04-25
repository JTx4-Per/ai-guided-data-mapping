"""Allowlist loader and access checks.

The allowlist is the single source of truth for which Snowflake databases and
schemas the agent may touch. Every metadata query is checked against it before
execution, regardless of what the Snowflake role would technically permit.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml


class AllowlistError(ValueError):
    """Raised when a request targets an object outside the allowlist."""


@dataclass(frozen=True)
class DatabaseScope:
    name: str
    schemas: frozenset[str]
    all_schemas: bool

    def allows_schema(self, schema: str) -> bool:
        return self.all_schemas or schema.upper() in self.schemas


@dataclass(frozen=True)
class Controls:
    account_usage_enabled: bool = False
    profiling_enabled: bool = False
    row_sampling_enabled: bool = False
    max_rows_per_query: int = 5000


@dataclass(frozen=True)
class Allowlist:
    databases: dict[str, DatabaseScope] = field(default_factory=dict)
    controls: Controls = field(default_factory=Controls)

    def database_names(self) -> list[str]:
        return sorted(self.databases.keys())

    def require_database(self, database: str) -> DatabaseScope:
        scope = self.databases.get(database.upper())
        if scope is None:
            raise AllowlistError(f"Database '{database}' is not in the allowlist")
        return scope

    def require_schema(self, database: str, schema: str) -> None:
        scope = self.require_database(database)
        if not scope.allows_schema(schema):
            raise AllowlistError(
                f"Schema '{database}.{schema}' is not in the allowlist"
            )


def load_allowlist(path: Path) -> Allowlist:
    if not path.exists():
        raise FileNotFoundError(
            f"Allowlist file not found at {path}. Copy config/allowlist.example.yaml "
            f"to {path} and configure the pilot scope."
        )
    raw = yaml.safe_load(path.read_text()) or {}
    db_entries = raw.get("databases") or []
    databases: dict[str, DatabaseScope] = {}
    for entry in db_entries:
        name = str(entry["name"]).upper()
        schema_list = entry.get("schemas") or []
        all_schemas = schema_list == ["*"]
        schemas = frozenset() if all_schemas else frozenset(s.upper() for s in schema_list)
        databases[name] = DatabaseScope(name=name, schemas=schemas, all_schemas=all_schemas)

    controls_raw = raw.get("controls") or {}
    controls = Controls(
        account_usage_enabled=bool(controls_raw.get("account_usage_enabled", False)),
        profiling_enabled=bool(controls_raw.get("profiling_enabled", False)),
        row_sampling_enabled=bool(controls_raw.get("row_sampling_enabled", False)),
        max_rows_per_query=int(controls_raw.get("max_rows_per_query", 5000)),
    )
    return Allowlist(databases=databases, controls=controls)
