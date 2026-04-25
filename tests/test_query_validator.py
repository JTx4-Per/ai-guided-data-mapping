"""Safety tests for the validator.

These tests guard the core Phase 1 promise: nothing reaches Snowflake unless
it's a registered template targeting an allowlisted database/schema.
"""

from __future__ import annotations

import pytest

from app.snowflake import queries
from app.validators.query_validator import ValidationError, validate


def test_unknown_template_rejected(allowlist):
    with pytest.raises(ValidationError):
        validate(template_name="DROP_EVERYTHING", allowlist=allowlist)


def test_database_required_for_scoped_template(allowlist):
    with pytest.raises(ValidationError):
        validate(template_name="list_schemas", allowlist=allowlist)


def test_database_outside_allowlist_rejected(allowlist):
    with pytest.raises(ValidationError):
        validate(
            template_name="list_schemas",
            allowlist=allowlist,
            database="FORBIDDEN_DB",
        )


def test_schema_outside_allowlist_rejected(allowlist):
    with pytest.raises(ValidationError):
        validate(
            template_name="list_tables",
            allowlist=allowlist,
            database="ANALYTICS_DEV",
            schema="PRIVATE",
        )


def test_missing_required_param_rejected(allowlist):
    with pytest.raises(ValidationError):
        validate(
            template_name="list_columns",
            allowlist=allowlist,
            database="ANALYTICS_DEV",
            schema="PUBLIC",
            # 'table' is missing
        )


def test_happy_path_renders_sql_and_binds_params(allowlist):
    q = validate(
        template_name="list_columns",
        allowlist=allowlist,
        database="ANALYTICS_DEV",
        schema="PUBLIC",
        params={"table": "ORDERS"},
    )
    assert q.template_name == "list_columns"
    assert '"ANALYTICS_DEV"' in q.sql
    assert "INFORMATION_SCHEMA.COLUMNS" in q.sql
    assert q.params == {"schema": "PUBLIC", "table": "ORDERS"}
    # Defensive LIMIT is always appended.
    assert "LIMIT 100" in q.sql


def test_wildcard_database_passes_validation(allowlist):
    q = validate(
        template_name="list_tables",
        allowlist=allowlist,
        database="REFERENCE_DATA",
        schema="ANYTHING",
    )
    assert '"REFERENCE_DATA"' in q.sql
    assert q.params == {"schema": "ANYTHING"}


def test_identifier_with_quote_rejected(allowlist):
    # Defense against database names that try to break out of the identifier.
    with pytest.raises(Exception):
        # The allowlist would reject this first, but if a malicious entry ever
        # reached the renderer, _quote_ident must reject embedded quotes.
        queries.list_schemas.render(database='EVIL"; DROP TABLE x; --', params={})


def test_search_columns_pattern_is_bound_not_interpolated(allowlist):
    q = validate(
        template_name="search_columns_by_name",
        allowlist=allowlist,
        database="ANALYTICS_DEV",
        params={"pattern": "%CUSTOMER%"},
    )
    # The pattern must travel as a parameter, not appear in the SQL text.
    assert "%CUSTOMER%" not in q.sql
    assert q.params == {"pattern": "%CUSTOMER%"}


def test_template_registry_only_contains_select_statements():
    for name in queries.template_names():
        sql = queries.get_template(name).sql.strip().upper()
        # The first significant token must be SELECT.
        first_token = sql.split(None, 1)[0]
        assert first_token == "SELECT", f"Template {name} starts with {first_token}"
