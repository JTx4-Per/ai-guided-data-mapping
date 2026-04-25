"""Parameterized metadata query templates.

Phase 1 ships a strict allowlist: queries can only be issued by *name* against
this registry, with values bound as parameters. There is no path for arbitrary
SQL. This is the primary safety boundary on the Snowflake side, layered with
the read-only role.

All templates target INFORMATION_SCHEMA. ACCOUNT_USAGE views are gated behind
a feature flag in the allowlist controls and are not used in Phase 1.

Snowflake's Python connector binds parameters with the qmark / numeric paramstyle.
We use named binding via %(name)s with paramstyle='pyformat'. Identifiers cannot
be parameter-bound, so the database name is interpolated *only after* the
allowlist check has passed.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.allowlist import Allowlist


class QueryNotFoundError(LookupError):
    """The requested template is not registered."""


@dataclass(frozen=True)
class QueryTemplate:
    name: str
    description: str
    sql: str
    required_params: frozenset[str]
    requires_database: bool = False  # If True, {database} is interpolated into the FROM clause.

    def render(self, *, database: str | None, params: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        missing = self.required_params - params.keys()
        if missing:
            raise ValueError(f"Missing parameters for {self.name}: {sorted(missing)}")
        if self.requires_database and not database:
            raise ValueError(f"Template {self.name} requires a database")
        sql = self.sql
        if self.requires_database:
            # The database identifier is whitelisted upstream; quote it defensively.
            assert database is not None
            sql = sql.format(database=_quote_ident(database))
        return sql, {k: params[k] for k in self.required_params}


def _quote_ident(ident: str) -> str:
    # Snowflake identifier quoting: wrap in double quotes and escape internal quotes.
    if not ident or any(c in ident for c in '"\n\r\x00'):
        raise ValueError(f"Invalid identifier: {ident!r}")
    return '"' + ident.upper() + '"'


# --- Template registry -------------------------------------------------------
#
# Conventions:
#   - All comparisons on schema/table/column names use UPPER() to match
#     Snowflake's default unquoted identifier casing.
#   - Result columns use lowercase aliases for stable JSON output.
#   - LIMIT is appended at the call site using allowlist.controls.max_rows_per_query.

_TEMPLATES: dict[str, QueryTemplate] = {}


def _register(template: QueryTemplate) -> QueryTemplate:
    _TEMPLATES[template.name] = template
    return template


list_databases = _register(
    QueryTemplate(
        name="list_databases",
        description="List databases visible to the current role.",
        sql="""
            SELECT
                database_name AS name,
                database_owner AS owner,
                comment,
                created,
                last_altered
            FROM SNOWFLAKE.INFORMATION_SCHEMA.DATABASES
            ORDER BY database_name
        """,
        required_params=frozenset(),
    )
)

list_schemas = _register(
    QueryTemplate(
        name="list_schemas",
        description="List schemas in a database.",
        sql="""
            SELECT
                schema_name AS name,
                schema_owner AS owner,
                comment,
                created,
                last_altered
            FROM {database}.INFORMATION_SCHEMA.SCHEMATA
            WHERE schema_name <> 'INFORMATION_SCHEMA'
            ORDER BY schema_name
        """,
        required_params=frozenset(),
        requires_database=True,
    )
)

list_tables = _register(
    QueryTemplate(
        name="list_tables",
        description="List tables and views in a schema.",
        sql="""
            SELECT
                table_schema AS schema,
                table_name AS name,
                table_type AS type,
                row_count,
                bytes,
                comment,
                created,
                last_altered
            FROM {database}.INFORMATION_SCHEMA.TABLES
            WHERE UPPER(table_schema) = UPPER(%(schema)s)
            ORDER BY table_name
        """,
        required_params=frozenset({"schema"}),
        requires_database=True,
    )
)

list_views = _register(
    QueryTemplate(
        name="list_views",
        description="List views in a schema with their definitions (DDL text only).",
        sql="""
            SELECT
                table_schema AS schema,
                table_name AS name,
                comment,
                created,
                last_altered,
                is_secure
            FROM {database}.INFORMATION_SCHEMA.VIEWS
            WHERE UPPER(table_schema) = UPPER(%(schema)s)
            ORDER BY table_name
        """,
        required_params=frozenset({"schema"}),
        requires_database=True,
    )
)

list_columns = _register(
    QueryTemplate(
        name="list_columns",
        description="List columns for a table or view.",
        sql="""
            SELECT
                column_name AS name,
                ordinal_position AS position,
                data_type,
                is_nullable,
                column_default,
                character_maximum_length,
                numeric_precision,
                numeric_scale,
                comment
            FROM {database}.INFORMATION_SCHEMA.COLUMNS
            WHERE UPPER(table_schema) = UPPER(%(schema)s)
              AND UPPER(table_name) = UPPER(%(table)s)
            ORDER BY ordinal_position
        """,
        required_params=frozenset({"schema", "table"}),
        requires_database=True,
    )
)

search_columns_by_name = _register(
    QueryTemplate(
        name="search_columns_by_name",
        description="Find columns whose name matches a LIKE pattern within a database.",
        sql="""
            SELECT
                table_schema AS schema,
                table_name AS table,
                column_name AS name,
                data_type,
                comment
            FROM {database}.INFORMATION_SCHEMA.COLUMNS
            WHERE UPPER(column_name) LIKE UPPER(%(pattern)s)
            ORDER BY table_schema, table_name, column_name
        """,
        required_params=frozenset({"pattern"}),
        requires_database=True,
    )
)


def get_template(name: str) -> QueryTemplate:
    try:
        return _TEMPLATES[name]
    except KeyError as exc:
        raise QueryNotFoundError(f"Unknown query template: {name}") from exc


def template_names() -> list[str]:
    return sorted(_TEMPLATES.keys())


def apply_row_limit(sql: str, allowlist: Allowlist) -> str:
    """Append a defensive LIMIT to every query."""
    return f"{sql.rstrip().rstrip(';')}\nLIMIT {int(allowlist.controls.max_rows_per_query)}"
