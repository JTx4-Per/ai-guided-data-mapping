from __future__ import annotations

from pathlib import Path

import pytest

from app.allowlist import AllowlistError, load_allowlist


def test_explicit_schema_allowed(allowlist):
    allowlist.require_schema("ANALYTICS_DEV", "SALES")


def test_explicit_schema_case_insensitive(allowlist):
    allowlist.require_schema("analytics_dev", "sales")


def test_unknown_database_rejected(allowlist):
    with pytest.raises(AllowlistError):
        allowlist.require_database("FORBIDDEN_DB")


def test_unknown_schema_rejected(allowlist):
    with pytest.raises(AllowlistError):
        allowlist.require_schema("ANALYTICS_DEV", "PRIVATE")


def test_wildcard_database_allows_any_schema(allowlist):
    allowlist.require_schema("REFERENCE_DATA", "ANYTHING")


def test_load_from_yaml(tmp_path: Path):
    cfg = tmp_path / "allowlist.yaml"
    cfg.write_text(
        """
databases:
  - name: db1
    schemas: [public, sales]
  - name: db2
    schemas: ["*"]
controls:
  max_rows_per_query: 250
"""
    )
    al = load_allowlist(cfg)
    assert set(al.database_names()) == {"DB1", "DB2"}
    assert al.databases["DB1"].allows_schema("PUBLIC")
    assert not al.databases["DB1"].allows_schema("OTHER")
    assert al.databases["DB2"].all_schemas
    assert al.controls.max_rows_per_query == 250
    assert al.controls.account_usage_enabled is False


def test_load_missing_file(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        load_allowlist(tmp_path / "nope.yaml")
