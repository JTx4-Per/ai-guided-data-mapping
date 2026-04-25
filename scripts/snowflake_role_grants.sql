-- =============================================================================
-- AI-Guided Data Mapping — Read-Only Service Role Provisioning
-- =============================================================================
--
-- Run as ACCOUNTADMIN (or equivalent). Replace the placeholders before running:
--   <PILOT_DB_1>, <PILOT_DB_2>   = pilot databases (mirror config/allowlist.yaml)
--   <SVC_USER_PASSWORD_HASH>     = leave blank if using key-pair auth only
--   <SVC_USER_RSA_PUBLIC_KEY>    = base64 RSA public key (PEM body, no headers)
--
-- Safety notes:
--   * The role is granted USAGE only — never OWNERSHIP, MODIFY, CREATE, INSERT,
--     UPDATE, DELETE, MERGE, COPY, GRANT, REVOKE, or task execution.
--   * Future grant changes must be reviewed; widening the role's scope is a
--     governance decision, not an engineering one.
-- =============================================================================

USE ROLE ACCOUNTADMIN;

-- 1. Role + warehouse + service user --------------------------------------------------

CREATE ROLE IF NOT EXISTS AGDM_READONLY_ROLE
    COMMENT = 'Read-only metadata access for the AI-Guided Data Mapping service.';

CREATE WAREHOUSE IF NOT EXISTS AGDM_WH_XS
    WITH WAREHOUSE_SIZE = 'XSMALL'
         AUTO_SUSPEND = 60
         AUTO_RESUME = TRUE
         INITIALLY_SUSPENDED = TRUE
    COMMENT = 'Small warehouse dedicated to AGDM metadata queries.';

GRANT USAGE ON WAREHOUSE AGDM_WH_XS TO ROLE AGDM_READONLY_ROLE;

CREATE USER IF NOT EXISTS AGDM_SVC_USER
    DEFAULT_ROLE = AGDM_READONLY_ROLE
    DEFAULT_WAREHOUSE = AGDM_WH_XS
    MUST_CHANGE_PASSWORD = FALSE
    COMMENT = 'Service account for the AGDM application. Key-pair auth only.';

-- Bind the RSA public key (key-pair JWT). Generate offline; never store the
-- private key in Snowflake.
ALTER USER AGDM_SVC_USER SET RSA_PUBLIC_KEY = '<SVC_USER_RSA_PUBLIC_KEY>';

GRANT ROLE AGDM_READONLY_ROLE TO USER AGDM_SVC_USER;

-- 2. Database / schema usage grants ---------------------------------------------------
--
-- Repeat this block for each pilot database. INFORMATION_SCHEMA is implicitly
-- accessible once USAGE is granted on the database.

GRANT USAGE ON DATABASE <PILOT_DB_1> TO ROLE AGDM_READONLY_ROLE;
GRANT USAGE ON ALL SCHEMAS IN DATABASE <PILOT_DB_1> TO ROLE AGDM_READONLY_ROLE;
GRANT USAGE ON FUTURE SCHEMAS IN DATABASE <PILOT_DB_1> TO ROLE AGDM_READONLY_ROLE;
GRANT REFERENCES ON ALL TABLES IN DATABASE <PILOT_DB_1> TO ROLE AGDM_READONLY_ROLE;
GRANT REFERENCES ON FUTURE TABLES IN DATABASE <PILOT_DB_1> TO ROLE AGDM_READONLY_ROLE;
GRANT REFERENCES ON ALL VIEWS IN DATABASE <PILOT_DB_1> TO ROLE AGDM_READONLY_ROLE;
GRANT REFERENCES ON FUTURE VIEWS IN DATABASE <PILOT_DB_1> TO ROLE AGDM_READONLY_ROLE;

GRANT USAGE ON DATABASE <PILOT_DB_2> TO ROLE AGDM_READONLY_ROLE;
GRANT USAGE ON ALL SCHEMAS IN DATABASE <PILOT_DB_2> TO ROLE AGDM_READONLY_ROLE;
GRANT USAGE ON FUTURE SCHEMAS IN DATABASE <PILOT_DB_2> TO ROLE AGDM_READONLY_ROLE;
GRANT REFERENCES ON ALL TABLES IN DATABASE <PILOT_DB_2> TO ROLE AGDM_READONLY_ROLE;
GRANT REFERENCES ON FUTURE TABLES IN DATABASE <PILOT_DB_2> TO ROLE AGDM_READONLY_ROLE;
GRANT REFERENCES ON ALL VIEWS IN DATABASE <PILOT_DB_2> TO ROLE AGDM_READONLY_ROLE;
GRANT REFERENCES ON FUTURE VIEWS IN DATABASE <PILOT_DB_2> TO ROLE AGDM_READONLY_ROLE;

-- 3. Verification ---------------------------------------------------------------------
--
-- After running the grants above, confirm the role has no write privileges:
--
--   USE ROLE AGDM_READONLY_ROLE;
--   USE WAREHOUSE AGDM_WH_XS;
--   SHOW GRANTS TO ROLE AGDM_READONLY_ROLE;
--
-- The output should contain only USAGE and REFERENCES privileges. Any privilege
-- granting INSERT, UPDATE, DELETE, MERGE, COPY, OWNERSHIP, MODIFY, CREATE,
-- TRUNCATE, GRANT, REVOKE, or EXECUTE TASK is a finding to be remediated
-- before enabling the application.
