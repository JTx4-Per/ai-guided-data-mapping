"""Pre-execution validation for every Snowflake query.

Two layers run before any SQL leaves the process:

1. Template lookup. The caller must reference a registered template by name.
   No path exists for executing freeform SQL.
2. Allowlist enforcement. The target database/schema must be in the pilot
   allowlist. The Snowflake role enforces read-only at the server side; this
   layer rejects out-of-scope reads before we even open a cursor.

The validator returns the rendered SQL plus the bound parameters that should
be passed to the connector. It never executes the query itself.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.allowlist import Allowlist, AllowlistError
from app.snowflake import queries


class ValidationError(ValueError):
    """Raised when a query request fails safety validation."""


@dataclass(frozen=True)
class ValidatedQuery:
    template_name: str
    sql: str
    params: dict[str, Any]
    database: str | None
    schema: str | None


def validate(
    *,
    template_name: str,
    allowlist: Allowlist,
    database: str | None = None,
    schema: str | None = None,
    params: dict[str, Any] | None = None,
) -> ValidatedQuery:
    params = dict(params or {})

    try:
        template = queries.get_template(template_name)
    except queries.QueryNotFoundError as exc:
        raise ValidationError(str(exc)) from exc

    if template.requires_database:
        if database is None:
            raise ValidationError(f"Template {template_name} requires a database")
        try:
            allowlist.require_database(database)
        except AllowlistError as exc:
            raise ValidationError(str(exc)) from exc

    if schema is not None:
        if database is None:
            raise ValidationError("Schema scoping requires a database")
        try:
            allowlist.require_schema(database, schema)
        except AllowlistError as exc:
            raise ValidationError(str(exc)) from exc
        # Bind schema as a parameter for templates that filter by it.
        params.setdefault("schema", schema)

    try:
        sql, bound = template.render(database=database, params=params)
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc

    sql = queries.apply_row_limit(sql, allowlist)
    return ValidatedQuery(
        template_name=template.name,
        sql=sql,
        params=bound,
        database=database.upper() if database else None,
        schema=schema.upper() if schema else None,
    )
