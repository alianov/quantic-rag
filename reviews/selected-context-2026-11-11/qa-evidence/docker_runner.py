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
path = "quantic/agent.py"
expected = hashlib.sha256((root / path).read_bytes()).hexdigest()
logdir = Path(os.environ["QUANTIC_QA_LOG_DIR"])
logdir.mkdir(parents=True, exist_ok=True)
run_id = uuid.uuid4().hex
name = "quantic-selected-context-qa-" + run_id[:12]
script = r'''
import hashlib, json, pathlib, sys, unittest
path, expected, mode = sys.argv[1:]
assert hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest() == expected, "mounted source hash differs"
loader = unittest.TestLoader()
suite = loader.discover("tests", pattern="test_agent.py")
def flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item
alltests = list(flatten(suite))
workflow = "test_request_draft_check_receives_profile_balance_and_unsent_draft_results"
if mode == "advertisement":
    tests = [t for t in alltests if workflow in t.id()]
    tests += [t for t in flatten(loader.discover("tests", pattern="test_vertex.py")) if "test_native_selected_employee_tools" in t.id()]
elif mode == "identity":
    selectors = [workflow, "test_every_employee_tool_requires_matching_selected_employee", "test_tool_employee_cannot_override_selected_employee"]
    tests = [t for t in alltests if any(selector in t.id() for selector in selectors)]
else:
    selectors = [workflow, "test_parallel_request_cannot_execute_more_than_eight", "test_repeated_round_trips_share_the_total_tool_limit", "test_timeout_cancels_tool_and_does_not_start_followup", "test_format_repair_uses_the_original_overall_deadline", "test_one_format_repair_publishes_only_validated_answer_and_reserves_once", "test_external_cancellation_propagates_instead_of_returning_an_answer"]
    tests = [t for t in alltests if any(selector in t.id() for selector in selectors)]
    tests += [t for t in flatten(loader.discover("tests", pattern="test_usage.py")) if ".UsageGateTests." in t.id()]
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
