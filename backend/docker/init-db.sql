-- Runs once, on first boot of an empty Postgres data volume.
--
-- Two roles by design:
--   postgres  - owns the schema, runs migrations
--   app_user  - what the application connects as: NOSUPERUSER and no BYPASSRLS,
--               so the row-level security policies added in phase 4 actually
--               apply to it. A superuser would silently bypass every policy.

CREATE ROLE app_user WITH LOGIN PASSWORD 'app_password' NOSUPERUSER NOCREATEDB NOCREATEROLE;

CREATE DATABASE ledger OWNER postgres;
CREATE DATABASE ledger_test OWNER postgres;

\connect ledger

GRANT CONNECT ON DATABASE ledger TO app_user;
GRANT USAGE ON SCHEMA public TO app_user;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO app_user;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO app_user;
-- Tables created later by migrations (run as postgres) inherit these grants.
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO app_user;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO app_user;

\connect ledger_test

GRANT CONNECT ON DATABASE ledger_test TO app_user;
GRANT USAGE ON SCHEMA public TO app_user;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO app_user;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO app_user;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO app_user;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO app_user;

-- The test suite creates and drops tables directly, so it needs schema rights
-- the dev database deliberately withholds from app_user.
GRANT CREATE ON SCHEMA public TO app_user;
