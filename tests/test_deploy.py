import json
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


if __name__ == "__main__":
    unittest.main()
