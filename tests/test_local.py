"""Exercise the local commands without starting Docker or calling Gemini."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class LocalCommandsTests(unittest.TestCase):
    def test_first_run_restart_and_stop(self):
        with tempfile.TemporaryDirectory(prefix="quantic-local-check-") as directory:
            root = Path(directory).resolve()
            for name in ("Makefile", "requirements.txt"):
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, root / name)
            binary = root / "bin"
            binary.mkdir()
            runner = binary / "python3.13"
            runner.write_text(f"#!{sys.executable}\n" + '''import json, os
from pathlib import Path
import shutil, sys
args = sys.argv[1:]
with open("calls.jsonl", "a") as stream:
    stream.write(json.dumps({"command": [Path(sys.argv[0]).name, *args],
        "env": {key: os.environ.get(key) for key in ("APP_ENV", "DATABASE_HOST",
        "DATABASE_PORT", "DATABASE_PASSWORD", "GEMINI_API_KEY")}}) + "\\n")
if args == ["-m", "venv", ".venv"]:
    Path(".venv/bin").mkdir(parents=True)
    for name in ("python", "uvicorn"):
        shutil.copy2(sys.argv[0], ".venv/bin/" + name)
''')
            runner.chmod(0o755)
            shutil.copy2(runner, binary / "docker")
            environment = {**os.environ, "PATH": str(binary) + os.pathsep + os.environ["PATH"]}

            def make(*arguments):
                return subprocess.run(["make", *arguments], cwd=root, env=environment,
                                      text=True, capture_output=True)

            self.assertEqual(make("help").returncode, 0)
            missing = make("run")
            self.assertNotEqual(missing.returncode, 0)
            self.assertIn("cp .env.example .env", missing.stdout)
            self.assertFalse((root / "calls.jsonl").exists())
            (root / ".env").write_text("PORT=8049\nDATABASE_PORT=55449\nGEMINI_API_KEY=test-only-key\n"
                                       "DATABASE_PASSWORD=test-only-runtime\n")
            first = make("ingest")
            self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
            settings = (root / ".env").read_bytes()
            self.assertEqual((root / ".env").stat().st_mode & 0o777, 0o600)
            second = make("run", "PORT=8050")
            self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
            self.assertIn("http://127.0.0.1:8050", second.stdout)
            self.assertEqual(settings, (root / ".env").read_bytes())
            self.assertEqual(make("stop").returncode, 0)
            calls = [json.loads(line) for line in (root / "calls.jsonl").read_text().splitlines()]
            commands = [call["command"] for call in calls]
            compose = ["docker", "compose", "--env-file", ".env", "-p", "quantic-rag-local",
                       "-f", "compose.local.yaml"]
            preparation = [compose + ["up", "-d", "--wait", "postgres"],
                           compose + ["run", "--rm", "-T", "--no-deps", "database_bootstrap"],
                           ["python", "-m", "quantic.migrate"]]
            self.assertEqual(commands, [["python3.13", "-m", "venv", ".venv"],
                ["python", "-m", "pip", "install", "-r", "requirements.txt"],
                *preparation, ["python", "-m", "quantic.ingest"], *preparation,
                ["uvicorn", "quantic.web:app", "--host", "127.0.0.1", "--port", "8050", "--no-proxy-headers"],
                compose + ["stop", "postgres"]])
            for call in calls:
                self.assertEqual(call["env"], {"APP_ENV": "local", "DATABASE_HOST": "127.0.0.1",
                    "DATABASE_PORT": "55449", "DATABASE_PASSWORD": "test-only-runtime", "GEMINI_API_KEY": "test-only-key"})


if __name__ == "__main__":
    unittest.main()
