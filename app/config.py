"""Application settings loaded from environment / .env.

Pydantic-settings is used so the same model can later read from Azure Key Vault
via a custom settings source without changing call sites.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Snowflake connection
    snowflake_account: str = Field(..., description="Snowflake account identifier")
    snowflake_user: str = Field(..., description="Service user")
    snowflake_role: str = Field(..., description="Read-only role enforced for every session")
    snowflake_warehouse: str = Field(..., description="Warehouse for metadata queries")
    snowflake_private_key_path: Path = Field(..., description="PEM-encoded private key path")
    snowflake_private_key_passphrase: SecretStr | None = None

    # Application
    allowlist_path: Path = Path("./config/allowlist.yaml")
    database_url: str = "sqlite:///./data/agdm.db"
    audit_retention_days: int = 90
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
