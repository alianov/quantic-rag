"""Keep the Docker package migration safe and repeatable without touching the host."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class DockerPackageMigrationTests(unittest.TestCase):
    def test_only_installed_distribution_packages_are_removed_and_failures_stop_setup(self):
        source = (ROOT / "infra/startup.sh").read_text()
        start = source.index("docker_conflicts=")
        guard = source[start:source.index("\nfi", start) + len("\nfi")]
        with tempfile.TemporaryDirectory(prefix="quantic-docker-setup-") as directory:
            root = Path(directory)
            runner = root / "command.py"
            runner.write_text("#!" + sys.executable + "\n" + '''import json, os
from pathlib import Path
import sys
if Path(sys.argv[0]).name == "dpkg-query":
    print(os.environ["PACKAGE_STATUS"])
    sys.exit(1)  # A missing queried package must not hide installed conflicts.
with open(os.environ["PACKAGE_LOG"], "a") as stream:
    stream.write(json.dumps([Path(sys.argv[0]).name, *sys.argv[1:]]) + "\\n")
sys.exit(int(os.environ.get("REMOVE_FAILURE", "0")) if Path(sys.argv[0]).name == "apt-get" else 0)
''')
            runner.chmod(0o755)
            for name in ("dpkg-query", "apt-get", "systemctl"):
                (root / name).symlink_to(runner)
            log = root / "calls.jsonl"
            environment = {**os.environ, "PATH": str(root) + os.pathsep + os.environ["PATH"],
                           "PACKAGE_LOG": str(log)}
            scenarios = [
                ("docker.io ii \ncontainerd ii \nrunc ii \ndocker-compose-v2 rc ", 0,
                 [["systemctl", "stop", "docker.service", "docker.socket"],
                  ["apt-get", "-o", "DPkg::Lock::Timeout=180", "remove", "-y", "docker.io", "containerd", "runc"]]),
                ("docker.io rc \ncontainerd rc \nrunc rc \ndocker-compose-v2 rc ", 0, []),
                ("docker.io ii ", 1,
                 [["systemctl", "stop", "docker.service", "docker.socket"],
                  ["apt-get", "-o", "DPkg::Lock::Timeout=180", "remove", "-y", "docker.io"]]),
            ]
            for status, failure, expected in scenarios:
                with self.subTest(status=status, removal_failure=failure):
                    log.unlink(missing_ok=True)
                    result = subprocess.run(["bash", "-euo", "pipefail", "-c", guard],
                        env={**environment, "PACKAGE_STATUS": status, "REMOVE_FAILURE": str(failure)},
                        text=True, capture_output=True)
                    self.assertEqual(result.returncode, failure, result.stderr)
                    calls = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
                    self.assertEqual(calls, expected)


if __name__ == "__main__":
    unittest.main()
