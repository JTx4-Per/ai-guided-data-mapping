"""Response models for the metadata API."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class DatabaseOut(BaseModel):
    name: str
    owner: str | None = None
    comment: str | None = None
    created: datetime | None = None
    last_altered: datetime | None = None


class SchemaOut(BaseModel):
    name: str
    owner: str | None = None
    comment: str | None = None
    created: datetime | None = None
    last_altered: datetime | None = None


class TableOut(BaseModel):
    schema_: str = Field(alias="schema")
    name: str
    type: str | None = None
    row_count: int | None = None
    bytes: int | None = None
    comment: str | None = None
    created: datetime | None = None
    last_altered: datetime | None = None

    model_config = {"populate_by_name": True}


class ViewOut(BaseModel):
    schema_: str = Field(alias="schema")
    name: str
    comment: str | None = None
    created: datetime | None = None
    last_altered: datetime | None = None
    is_secure: str | None = None

    model_config = {"populate_by_name": True}


class ColumnOut(BaseModel):
    name: str
    position: int | None = None
    data_type: str | None = None
    is_nullable: str | None = None
    column_default: str | None = None
    character_maximum_length: int | None = None
    numeric_precision: int | None = None
    numeric_scale: int | None = None
    comment: str | None = None


class ColumnSearchHit(BaseModel):
    schema_: str = Field(alias="schema")
    table: str
    name: str
    data_type: str | None = None
    comment: str | None = None

    model_config = {"populate_by_name": True}


class AuditEventOut(BaseModel):
    id: int
    created_at: datetime
    actor: str
    action: str
    outcome: str
    target_database: str | None = None
    target_schema: str | None = None
    target_object: str | None = None
    template_name: str | None = None
    sql_text: str | None = None
    sql_params: dict[str, Any] | None = None
    result_row_count: int | None = None
    error_message: str | None = None


class HealthOut(BaseModel):
    status: str
    snowflake: dict[str, Any] | None = None
