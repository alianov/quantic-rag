#!/usr/bin/env python3
"""Check real pgvector operations and migration/runtime permissions."""
from pathlib import Path
import subprocess
from uuid import uuid4

root = Path(__file__).resolve().parents[1]
probe = "infra_check_" + uuid4().hex

def sql(role, query):
    result = subprocess.run([
        "docker", "compose", "-f", str(root / "compose.yaml"), "run", "--rm", "--no-deps", "-T",
        "--env", "PGUSER=" + role, "--entrypoint", "/bin/bash", "database_bootstrap", "-c",
        'set -euo pipefail; export PGPASSWORD="$(cat "/run/secrets/database_${PGUSER#quantic_}_password")"; '
        'exec psql --no-password --no-psqlrc -At --set=ON_ERROR_STOP=1',
    ], input=query, text=True, capture_output=True)
    if result.returncode:
        raise RuntimeError(result.stderr.strip())
    return result.stdout.strip()

try:
    sql("quantic_migrator", f"CREATE TABLE app.{probe} (id bigserial PRIMARY KEY, embedding public.vector(3));")
    sql("quantic_runtime", f"INSERT INTO app.{probe}(embedding) VALUES ('[1,0,0]'),('[0,1,0]');")
    nearest = sql("quantic_runtime", f"SELECT id FROM app.{probe} ORDER BY embedding OPERATOR(public.<=>) '[1,0,0]'::public.vector LIMIT 1;")
    assert nearest == "1", f"Unexpected vector retrieval: {nearest}"
    allowed = sql("quantic_runtime", """
SELECT NOT (rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls)
 AND NOT has_database_privilege(current_user, current_database(), 'CREATE')
 AND NOT has_database_privilege(current_user, current_database(), 'TEMP')
 AND NOT has_schema_privilege(current_user, 'public', 'CREATE')
 AND NOT has_schema_privilege(current_user, 'app', 'CREATE')
 FROM pg_roles WHERE rolname=current_user;
""")
    assert allowed == "t", "Runtime has excessive privileges"
    owner = sql("quantic_migrator", "SELECT pg_get_userbyid(nspowner) FROM pg_namespace WHERE nspname='app';")
    assert owner == "quantic_migrator", "Migration role does not own app schema"
finally:
    sql("quantic_migrator", f"DROP TABLE IF EXISTS app.{probe};")
print("Live pgvector retrieval, runtime authentication, schema ownership and privilege checks passed.")
