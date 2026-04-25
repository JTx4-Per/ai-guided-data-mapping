"""Snowflake read-only connector with key-pair JWT authentication.

The connector is intentionally narrow: it only knows how to execute a
ValidatedQuery produced by app.validators.query_validator. There is no
public path for executing raw SQL strings.
"""

from __future__ import annotations

import logging
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

import snowflake.connector
from cryptography.hazmat.primitives import serialization

from app.config import Settings
from app.validators.query_validator import ValidatedQuery

logger = logging.getLogger(__name__)


def _load_private_key(path: Path, passphrase: bytes | None) -> bytes:
    if not path.exists():
        raise FileNotFoundError(f"Snowflake private key not found at {path}")
    pem = path.read_bytes()
    key = serialization.load_pem_private_key(pem, password=passphrase)
    # Snowflake's connector wants DER-encoded PKCS8.
    return key.private_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )


class SnowflakeReadOnlyConnector:
    """Thin wrapper that enforces template-only execution.

    Each call opens a short-lived connection. This trades a small latency cost
    for a much simpler safety story (no shared session state, no leaked
    transactions). A connection pool can be added later if Phase 2 workloads
    warrant it.
    """

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        passphrase = (
            settings.snowflake_private_key_passphrase.get_secret_value().encode()
            if settings.snowflake_private_key_passphrase
            else None
        )
        self._private_key_der = _load_private_key(
            settings.snowflake_private_key_path, passphrase
        )

    @contextmanager
    def _connect(self) -> Iterator[snowflake.connector.SnowflakeConnection]:
        conn = snowflake.connector.connect(
            account=self._settings.snowflake_account,
            user=self._settings.snowflake_user,
            role=self._settings.snowflake_role,
            warehouse=self._settings.snowflake_warehouse,
            private_key=self._private_key_der,
            session_parameters={
                # Defense-in-depth: ensure every statement runs in autocommit and
                # is implicitly read-only. Snowflake has no SET TRANSACTION READ
                # ONLY, so we rely on the role's grants for the hard guarantee.
                "AUTOCOMMIT": True,
                "STATEMENT_TIMEOUT_IN_SECONDS": 60,
            },
        )
        try:
            yield conn
        finally:
            conn.close()

    def execute(self, query: ValidatedQuery) -> list[dict[str, Any]]:
        logger.info(
            "snowflake.execute template=%s database=%s schema=%s",
            query.template_name,
            query.database,
            query.schema,
        )
        with self._connect() as conn:
            cur = conn.cursor(snowflake.connector.DictCursor)
            try:
                cur.execute(query.sql, query.params)
                rows = cur.fetchall() or []
            finally:
                cur.close()
        # DictCursor returns rows with original column casing; normalize keys to lower.
        return [{(k.lower() if isinstance(k, str) else k): v for k, v in row.items()} for row in rows]

    def ping(self) -> dict[str, Any]:
        """Lightweight connectivity + role/warehouse check."""
        with self._connect() as conn:
            cur = conn.cursor(snowflake.connector.DictCursor)
            try:
                cur.execute(
                    "SELECT CURRENT_ACCOUNT() AS account, "
                    "CURRENT_USER() AS user, "
                    "CURRENT_ROLE() AS role, "
                    "CURRENT_WAREHOUSE() AS warehouse"
                )
                row = cur.fetchone() or {}
            finally:
                cur.close()
        return {(k.lower() if isinstance(k, str) else k): v for k, v in row.items()}
