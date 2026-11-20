import json
import subprocess
import unittest
from unittest.mock import patch
from scripts import deploy


class DeploymentGateTests(unittest.TestCase):
    def test_requires_completed_success_for_exact_commit(self):
        revision = "a" * 40
        good = {"status": "completed", "conclusion": "success", "headSha": revision, "url": "https://github.com/alianov/quantic-rag/actions/runs/1"}
        with patch.object(deploy.subprocess, "check_output", return_value=json.dumps([good])) as call:
            self.assertEqual(deploy.require_ci(revision), good["url"])
            args = call.call_args.args[0]
            self.assertEqual(args[args.index("--commit") + 1], revision)
            self.assertEqual(args[args.index("--event") + 1], "push")
        bad_states = [[], [{**good, "status": "in_progress"}], [{**good, "conclusion": "failure"}], [{**good, "headSha": "b" * 40}]]
        for runs in bad_states:
            with self.subTest(runs=runs), patch.object(deploy.subprocess, "check_output", return_value=json.dumps(runs)):
                with self.assertRaises(SystemExit):
                    deploy.require_ci(revision)

    def test_updated_database_image_and_extension_are_applied_before_migrations(self):
        with patch("sys.argv", ["deploy.py", "--edge"]), \
                patch.object(deploy, "require_ci", return_value="https://ci.example/passed"), \
                patch.object(deploy.subprocess, "check_output", return_value="a" * 40), \
                patch.object(deploy.subprocess, "run") as run:
            deploy.main()
        commands = [call.args[0][-1] for call in run.call_args_list
                    if call.args[0][:3] == ["gcloud", "compute", "ssh"]]
        pull = next(i for i, command in enumerate(commands) if " --profile edge pull edge" in command)
        build = next(i for i, command in enumerate(commands) if " build --pull --no-cache postgres app" in command)
        scan = next(i for i, command in enumerate(commands) if "image --image-src docker --scanners vuln --severity CRITICAL --exit-code 1 quantic-rag-postgres:" in command)
        stop = next(i for i, command in enumerate(commands) if " stop app" in command)
        update = next(i for i, command in enumerate(commands) if " up -d --no-deps --wait postgres" in command)
        self.assertLess(pull, build)
        self.assertLess(build, scan)
        self.assertLess(scan, stop)
        self.assertLess(stop, update)
        rollout = commands[update]
        self.assertLess(rollout.index("database_bootstrap"), rollout.index("-T migrate"))
        self.assertLess(rollout.index("-T migrate"), rollout.index("-T ingest"))
        self.assertLess(rollout.index("-T ingest"), rollout.index("--wait app"))

    def test_critical_scan_failure_does_not_stop_the_live_app(self):
        def run(args, **kwargs):
            if args[:3] == ["gcloud", "compute", "ssh"] and "--severity CRITICAL --exit-code 1" in args[-1]:
                raise subprocess.CalledProcessError(1, args)

        with patch("sys.argv", ["deploy.py", "--edge"]), \
                patch.object(deploy, "require_ci", return_value="https://ci.example/passed"), \
                patch.object(deploy.subprocess, "check_output", return_value="a" * 40), \
                patch.object(deploy.subprocess, "run", side_effect=run) as calls:
            with self.assertRaises(subprocess.CalledProcessError):
                deploy.main()
        commands = [call.args[0][-1] for call in calls.call_args_list
                    if call.args[0][:3] == ["gcloud", "compute", "ssh"]]
        self.assertFalse(any(" stop app" in command for command in commands))


if __name__ == "__main__":
    unittest.main()
