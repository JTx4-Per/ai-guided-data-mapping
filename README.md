# AI-Guided Data Mapping

A lightweight agentic AI system for **safe, read-only** Snowflake metadata discovery, data dictionary drafting, and source-to-target mapping support.

The system is designed so that the AI agent can assist with discovery and documentation **without creating operational or compliance risk**: it cannot write, update, delete, transform, or execute mutating operations against Snowflake. Every recommendation is a draft requiring human review.

See [`project-plan.md`](project-plan.md) for the full charter, scope, governance model, and phased delivery plan.

---

## Status

**Phase 1 — Foundation and Guardrails: complete.**

Phase 1 delivers the safety floor that all later AI features sit on top of: read-only Snowflake connectivity, an allowlist-gated query engine, a parameterized template registry, persistent audit logging, and a metadata discovery API. No LLM calls are made in Phase 1.

| Phase | Scope | Status |
| --- | --- | --- |
| 0 | Discovery and alignment | Plan in repo |
| **1** | **Foundation, read-only connector, query validation, audit log** | **Done** |
| 2 | Data dictionary MVP (LLM-drafted entries, review workflow) | Not started |
| 3 | Data mapping MVP (source-to-target suggestions) | Not started |
| 4 | Metadata quality / governance enhancements | Not started |
| 5 | Pilot and hardening | Not started |

---

## Phase 1 capability

What the system can do **today**:

- Authenticate to Snowflake with key-pair JWT using a dedicated read-only role
- Discover databases, schemas, tables, views, and columns through a JSON API
- Search columns by name pattern across an allowlisted database
- Reject any request targeting a database or schema outside the configured allowlist
- Block any SQL that is not one of six registered, parameterized `INFORMATION_SCHEMA` templates
- Record every interaction (and every blocked request) to a SQLite audit log with retention purge
- Expose health, allowlist, and recent-audit views for operators

What it deliberately **cannot do** in Phase 1:

- No write-back to Snowflake (no `INSERT`, `UPDATE`, `DELETE`, `MERGE`, `COPY`, DDL, grants, tags, or comment edits)
- No row sampling, no aggregate profiling
- No `ACCOUNT_USAGE` views (gated behind a feature flag for a later release)
- No LLM calls, no AI-drafted dictionary entries, no mapping suggestions
- No exports (CSV/Markdown formatters land in Phase 2)
- No web UI, no auth — local development only

---

## Architecture

```
                 ┌──────────────────────────────────────┐
HTTP ──▶ FastAPI │  /metadata/...   /allowlist          │
                 │  /audit/recent   /health             │
                 └──────────────┬───────────────────────┘
                                │
              ┌─────────────────┼─────────────────┐
              ▼                 ▼                 ▼
       ┌────────────┐    ┌────────────┐    ┌────────────┐
       │ Allowlist  │    │  Validator │    │   Audit    │
       │  (YAML)    │    │ (template- │    │  (SQLite)  │
       │            │    │  registry) │    │            │
       └────────────┘    └─────┬──────┘    └────────────┘
                               │
                               ▼
                     ┌────────────────────┐
                     │  Snowflake conn.   │
                     │  (key-pair JWT,    │
                     │  read-only role)   │
                     └─────────┬──────────┘
                               ▼
                          Snowflake
                       INFORMATION_SCHEMA
```

Three independent layers must approve every query before it leaves the process:

1. **Snowflake role** — `AGDM_READONLY_ROLE` is granted only `USAGE` and `REFERENCES`. No `INSERT`, `UPDATE`, `DELETE`, `MERGE`, `COPY`, `OWNERSHIP`, `MODIFY`, `CREATE`, `TRUNCATE`, `GRANT`, `REVOKE`, or `EXECUTE TASK`.
2. **Template registry** — calls reference SQL by name (`list_columns`, `search_columns_by_name`, etc.). There is no path for arbitrary SQL.
3. **Allowlist** — a YAML file enumerates which databases and schemas are in scope for the pilot. Anything outside is rejected before a cursor opens.

Audit rows are written for `ok`, `blocked`, and `error` outcomes alike.

---

## Quick start (local development)

Requires Python 3.11+.

```bash
# 1. Install
pip install -e ".[dev]"

# 2. Configure
cp .env.example .env
cp config/allowlist.example.yaml config/allowlist.yaml
# Edit both files: Snowflake account/user/role/warehouse, pilot DBs/schemas.

# 3. Generate a key pair for Snowflake JWT auth
./scripts/generate_keypair.sh ./secrets/agdm
# Then register the matching public key on the Snowflake user — see
# scripts/snowflake_role_grants.sql

# 4. Initialize local SQLite (audit log)
python -m app.cli init-db

# 5. Smoke-test the Snowflake connection
python -m app.cli test-connection

# 6. Run the API
uvicorn app.main:app --reload
# OpenAPI docs at http://127.0.0.1:8000/docs
```

### Provisioning Snowflake

`scripts/snowflake_role_grants.sql` provisions the read-only role, warehouse, and service user. Run as `ACCOUNTADMIN`. Replace the `<PILOT_DB_*>` and `<SVC_USER_RSA_PUBLIC_KEY>` placeholders before executing. The script grants `USAGE` and `REFERENCES` only — verify with `SHOW GRANTS TO ROLE AGDM_READONLY_ROLE` before enabling the application.

---

## API surface

All endpoints are JSON. Identify the caller by setting an `X-Actor` header (defaults to `local-dev` when missing).

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Snowflake reachability + role/warehouse echo |
| GET | `/allowlist` | Active allowlist + control flags |
| GET | `/audit/recent?limit=100` | Recent audit events |
| GET | `/metadata/databases` | Allowlisted databases visible to the role |
| GET | `/metadata/databases/{db}/schemas` | Schemas in a database |
| GET | `/metadata/databases/{db}/schemas/{schema}/tables` | Tables in a schema |
| GET | `/metadata/databases/{db}/schemas/{schema}/views` | Views in a schema |
| GET | `/metadata/databases/{db}/schemas/{schema}/tables/{table}/columns` | Columns of a table or view |
| GET | `/metadata/databases/{db}/columns/search?pattern=%CUSTOMER%` | Find columns by name across a database |

---

## CLI

```
python -m app.cli init-db           # create SQLite audit tables
python -m app.cli test-connection   # verify Snowflake key-pair auth
python -m app.cli show-allowlist    # print the active allowlist as JSON
python -m app.cli purge-audit       # delete audit rows older than retention window
```

---

## Configuration

| Variable | Default | Notes |
| --- | --- | --- |
| `SNOWFLAKE_ACCOUNT` | — | Account identifier (e.g. `xy12345.eu-west-1`) |
| `SNOWFLAKE_USER` | — | Service user (e.g. `AGDM_SVC_USER`) |
| `SNOWFLAKE_ROLE` | — | Read-only role enforced on every session |
| `SNOWFLAKE_WAREHOUSE` | — | Warehouse for metadata queries |
| `SNOWFLAKE_PRIVATE_KEY_PATH` | — | PEM-encoded private key on disk |
| `SNOWFLAKE_PRIVATE_KEY_PASSPHRASE` | _(unset)_ | Optional, only if the key is encrypted |
| `ALLOWLIST_PATH` | `./config/allowlist.yaml` | Pilot scope definition |
| `DATABASE_URL` | `sqlite:///./data/agdm.db` | Audit + persistence; designed to swap to Postgres / Azure SQL |
| `AUDIT_RETENTION_DAYS` | `90` | Window enforced by `agdm purge-audit` |
| `LOG_LEVEL` | `INFO` | |

Local development uses `.env`. Future Azure deployment should source the same values from Azure Key Vault.

---

## Tests

```
pytest -q
```

The test suite is offline — no live Snowflake required. Coverage focuses on safety boundaries: allowlist enforcement, validator rejection of unknown templates / out-of-scope databases / missing parameters / identifier injection, and audit completeness.

---

## Project layout

```
app/
  main.py               FastAPI app factory
  config.py             Pydantic settings (env / .env / future Key Vault)
  allowlist.py          YAML loader + access checks
  cli.py                Typer admin CLI
  api/
    deps.py             FastAPI dependency wiring
    metadata.py         /metadata endpoints
    admin.py            /health, /allowlist, /audit/recent
    schemas.py          Pydantic response models
  snowflake/
    connector.py        Key-pair JWT, read-only sessions
    queries.py          Template registry (INFORMATION_SCHEMA only)
  validators/
    query_validator.py  Single chokepoint for safety checks
  db/
    models.py           SQLAlchemy 2.0 models
    audit.py            Audit logger + retention purge
  llm/
    provider.py         Abstract LLM interface (no calls in Phase 1)

config/allowlist.example.yaml   Pilot scope template
scripts/snowflake_role_grants.sql   Read-only role provisioning
scripts/generate_keypair.sh         JWT key pair generator
tests/                              Offline safety tests
```

---

## Roadmap

- **Phase 2** — Data dictionary MVP. Adds the Azure OpenAI provider behind `app/llm/`, dictionary drafting workflow, confidence scoring, review states, CSV / Markdown export.
- **Phase 3** — Source-to-target mapping suggestions, ambiguity flagging, mapping packets.
- **Phase 4** — Metadata gap analysis, naming consistency checks, governance dashboards.
- **Phase 5** — Pilot, hardening, security review, production readiness.

Future hosting target is Azure (FastAPI on Container Apps or App Service, Azure SQL or Postgres flexible server, Azure Key Vault for secrets, Azure OpenAI for the LLM provider).

---

## License

Copyright 2026 Obsidian Edge.

Licensed under the Apache License, Version 2.0. See [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE).
