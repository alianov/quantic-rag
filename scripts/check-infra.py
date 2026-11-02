#!/usr/bin/env python3
"""Check rendered container isolation without starting Docker or reading real secrets."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
expected = {
    "postgres": {"postgres_bootstrap_password"},
    "database_bootstrap": {
        "postgres_bootstrap_password", "database_migrator_password", "database_runtime_password"
    },
}
with tempfile.TemporaryDirectory(prefix="quantic-infra-check-") as directory:
    for name in expected["database_bootstrap"]:
        (Path(directory) / name).write_text("test-only-password\n")
    config = json.loads(subprocess.check_output(
        ["docker", "compose", "-f", str(root / "compose.yaml"), "config", "--format", "json"],
        env={**os.environ, "QUANTIC_SECRET_DIR": directory}, text=True,
    ))
    assert set(config["services"]) == set(expected), "Unexpected service"
    for name, allowed in expected.items():
        service = config["services"][name]
        assert {secret["source"] for secret in service["secrets"]} == allowed, name
        assert not service.get("ports"), f"Published port: {name}"
        assert service["read_only"], name
        assert service["cap_drop"] == ["ALL"], name
        assert set(service["networks"]) == {"vector_db"}, name
        for mount in service["volumes"]:
            if mount["type"] == "bind":
                assert mount["read_only"] and mount["source"] == str(root / "docker/postgres/provision.sh")
    assert config["networks"]["vector_db"]["internal"]
    assert set(config["secrets"]) == expected["database_bootstrap"]
    for name, secret in config["secrets"].items():
        assert secret["file"] == str(Path(directory) / name)
subprocess.run(["bash", "-n", str(root / "docker/postgres/provision.sh")], check=True)
print("Container secret scope, network isolation, and shell syntax checks passed.")
