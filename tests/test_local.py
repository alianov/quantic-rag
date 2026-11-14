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
elif Path(sys.argv[0]).name == "mkcert":
    for flag in ("-cert-file", "-key-file"):
        Path(args[args.index(flag) + 1]).write_text("test-only-certificate")
''')
            runner.chmod(0o755)
            shutil.copy2(runner, binary / "docker")
            shutil.copy2(runner, binary / "mkcert")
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
                                       "DATABASE_PASSWORD=test-only-runtime\nLOCAL_TLS_DIR=${CURDIR}/tls\n")
            started = make("up")
            self.assertEqual(started.returncode, 0, started.stdout + started.stderr)
            first = make("ingest")
            self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
            settings = (root / ".env").read_bytes()
            self.assertEqual((root / ".env").stat().st_mode & 0o777, 0o600)
            second = make("run", "PORT=8050")
            self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
            self.assertIn("https://127.0.0.1:8050", second.stdout)
            self.assertEqual(settings, (root / ".env").read_bytes())
            self.assertEqual((root / "tls/localhost-key.pem").stat().st_mode & 0o777, 0o600)
            self.assertEqual(make("cert").returncode, 0, "Reuse the existing certificate pair")
            self.assertEqual(make("shell").returncode, 0)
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
                *preparation, *preparation, ["python", "-m", "quantic.ingest"], *preparation,
                ["mkcert", "-cert-file", str(root / "tls/localhost.pem"), "-key-file", str(root / "tls/localhost-key.pem"),
                 "localhost", "127.0.0.1", "::1"],
                ["uvicorn", "quantic.web:app", "--host", "127.0.0.1", "--port", "8050", "--no-proxy-headers",
                 "--ssl-keyfile", str(root / "tls/localhost-key.pem"), "--ssl-certfile", str(root / "tls/localhost.pem")],
                *preparation, compose + ["exec", "postgres", "psql", "-U", "quantic_runtime", "-d", "quantic_rag", "-P", "pager=off"],
                compose + ["stop", "postgres"]])
            for call in calls:
                self.assertEqual(call["env"], {"APP_ENV": "local", "DATABASE_HOST": "127.0.0.1",
                    "DATABASE_PORT": "55449", "DATABASE_PASSWORD": "test-only-runtime", "GEMINI_API_KEY": "test-only-key"})


if __name__ == "__main__":
    unittest.main()
