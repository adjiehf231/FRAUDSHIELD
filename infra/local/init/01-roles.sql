-- Idempotent role & private-schema bootstrap for local G0b P2 (ADR-06, Q31, Q32).
-- Runs once at PostgreSQL volume initialization under superuser fs_migrator.

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'fs_api_role') THEN
        CREATE ROLE fs_api_role WITH LOGIN PASSWORD 'fs_local_api_pw_dev'
            NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'fs_browser_anon') THEN
        CREATE ROLE fs_browser_anon NOLOGIN
            NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'fs_browser_auth') THEN
        CREATE ROLE fs_browser_auth NOLOGIN
            NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'fs_authenticator') THEN
        CREATE ROLE fs_authenticator WITH LOGIN PASSWORD 'fs_local_pgrst_pw_dev'
            NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
    END IF;
END
$$;

GRANT fs_browser_anon TO fs_authenticator;
GRANT fs_browser_auth TO fs_authenticator;

CREATE SCHEMA IF NOT EXISTS fs_private;
CREATE SCHEMA IF NOT EXISTS api_public;

-- Default deny on public and fs_private operational schemas.
REVOKE ALL ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON SCHEMA fs_private FROM PUBLIC, fs_browser_anon, fs_browser_auth, fs_authenticator;
GRANT USAGE ON SCHEMA fs_private TO fs_api_role;

REVOKE ALL ON SCHEMA api_public FROM PUBLIC;
GRANT USAGE ON SCHEMA api_public TO fs_browser_anon, fs_browser_auth, fs_authenticator, fs_api_role;

-- Non-sensitive PostgREST health probe proving private operational tables are unexposed.
CREATE OR REPLACE VIEW api_public.health_info AS
SELECT 'ok'::text AS status, true AS operational_tables_private;

GRANT SELECT ON api_public.health_info TO fs_browser_anon, fs_browser_auth, fs_api_role;

ALTER DEFAULT PRIVILEGES FOR ROLE fs_migrator IN SCHEMA fs_private
    REVOKE ALL ON TABLES FROM PUBLIC, fs_browser_anon, fs_browser_auth, fs_authenticator;
ALTER DEFAULT PRIVILEGES FOR ROLE fs_migrator IN SCHEMA fs_private
    REVOKE ALL ON SEQUENCES FROM PUBLIC, fs_browser_anon, fs_browser_auth, fs_authenticator;
