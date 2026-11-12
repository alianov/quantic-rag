#!/usr/bin/env python3
"""Run one mutation candidate's linked tests in the pinned offline image."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import time
import uuid

root = Path.cwd()
mode = sys.argv[1]
path = "quantic/agent.py" if mode == "gap" else "quantic/web.py"
expected = hashlib.sha256((root / path).read_bytes()).hexdigest()
logdir = Path(os.environ["QUANTIC_QA_LOG_DIR"])
logdir.mkdir(parents=True, exist_ok=True)
run_id = uuid.uuid4().hex
name = "quantic-gap-stream-qa-" + run_id[:12]
script = r'''
import hashlib, json, pathlib, sys, unittest
path, expected, mode = sys.argv[1:]
assert hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest() == expected, "mounted source hash differs"
loader = unittest.TestLoader()
suite = loader.discover("tests", pattern="test_agent.py" if mode == "gap" else "test_web.py")
def flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item
alltests = list(flatten(suite))
if mode == "gap":
    tests = [t for t in alltests if "test_checked_claim" in t.id() or "test_missing_context" in t.id()]
    tests += [t for t in flatten(loader.discover("tests", pattern="test_vertex.py")) if "test_native_checker_schema" in t.id()]
else:
    tests = [t for t in alltests if "test_health_allows_readiness" not in t.id()]
if mode == "sse":
    tests.sort(key=lambda t: (0 if "test_stream_ack" in t.id() else 1 if "test_stream_errors" in t.id() else 3 if "test_identity_bound" in t.id() else 2, t.id()))
assert tests, "empty mutation test selection"
print(json.dumps({"source_sha256": expected, "test_ids": [t.id() for t in tests]}), flush=True)
result = unittest.TextTestRunner(verbosity=2, failfast=True).run(unittest.TestSuite(tests))
sys.exit(0 if result.wasSuccessful() else 1)
'''
command = ["docker", "run", "--rm", "--name", name, "--read-only", "--network", "none", "--cap-drop", "ALL", "--security-opt", "no-new-privileges:true", "--tmpfs", "/tmp:mode=1777,size=128m,exec", "-e", "PYTHONPATH=/workspace", "-v", str(root) + ":/workspace:ro", "-w", "/workspace", "quantic-rag-app:review", "python", "-c", script, path, expected, mode]
start = time.monotonic()
try:
    process = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=15)
    code, output = process.returncode, process.stdout
except subprocess.TimeoutExpired as error:
    subprocess.run(["docker", "rm", "-f", name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    code = 124
    output = "QA_RUNNER_WATCHDOG_NOT_A_KILL\n" + str(error.stdout or b"", "utf-8", errors="replace")
record = {"mode": mode, "source_file": path, "source_sha256": expected, "returncode": code, "elapsed_seconds": round(time.monotonic()-start, 3), "log": str(logdir / (run_id + ".log"))}
(logdir / (run_id + ".log")).write_text(output)
(logdir / (run_id + ".json")).write_text(json.dumps(record, indent=2) + "\n")
print(output, end="")
sys.exit(code)
