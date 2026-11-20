#!/usr/bin/env bash
# Repeatable provisioning, including on existing volumes. Never print credentials.
set +x
set -Eeuo pipefail

read_secret() {
  local value
  value="$(cat "/run/secrets/$1")"
  if [[ -z "$value" || "$value" == *$'\n'* || "$value" == *$'\r'* ]]; then
    printf '%s must contain one non-empty line\n' "$1" >&2
    return 1
  fi
  printf '%s' "$value"
}

PGPASSWORD="$(read_secret postgres_bootstrap_password)"
QUANTIC_MIGRATOR_PASSWORD="$(read_secret database_migrator_password)"
QUANTIC_RUNTIME_PASSWORD="$(read_secret database_runtime_password)"
export PGPASSWORD QUANTIC_MIGRATOR_PASSWORD QUANTIC_RUNTIME_PASSWORD

# Import passwords inside psql; never place their values in process arguments.
psql --no-password --no-psqlrc --set=ON_ERROR_STOP=1 --set=ECHO=none --set=ECHO_HIDDEN=off <<'SQL'
SET log_statement = 'none';
SET log_min_error_statement = 'panic';
\getenv migrator_password QUANTIC_MIGRATOR_PASSWORD
\getenv runtime_password QUANTIC_RUNTIME_PASSWORD
BEGIN;
SELECT 'CREATE ROLE quantic_migrator'
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'quantic_migrator') \gexec
SELECT 'CREATE ROLE quantic_runtime'
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'quantic_runtime') \gexec
ALTER ROLE quantic_migrator LOGIN NOINHERIT NOSUPERUSER NOCREATEDB
  NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD :'migrator_password';
ALTER ROLE quantic_runtime LOGIN NOINHERIT NOSUPERUSER NOCREATEDB
  NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD :'runtime_password';
\unset migrator_password
\unset runtime_password

REVOKE ALL ON DATABASE quantic_rag FROM PUBLIC;
REVOKE ALL ON DATABASE postgres, template0, template1 FROM PUBLIC;
GRANT CONNECT ON DATABASE quantic_rag TO quantic_migrator, quantic_runtime;
CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA public;
ALTER EXTENSION vector UPDATE;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO quantic_migrator, quantic_runtime;
CREATE SCHEMA IF NOT EXISTS app AUTHORIZATION quantic_migrator;
ALTER SCHEMA app OWNER TO quantic_migrator;
REVOKE ALL ON SCHEMA app FROM PUBLIC;
GRANT USAGE ON SCHEMA app TO quantic_runtime;
ALTER DEFAULT PRIVILEGES FOR ROLE quantic_migrator IN SCHEMA app
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO quantic_runtime;
ALTER DEFAULT PRIVILEGES FOR ROLE quantic_migrator IN SCHEMA app
  GRANT USAGE, SELECT ON SEQUENCES TO quantic_runtime;
COMMIT;
SQL

unset PGPASSWORD QUANTIC_MIGRATOR_PASSWORD QUANTIC_RUNTIME_PASSWORD
