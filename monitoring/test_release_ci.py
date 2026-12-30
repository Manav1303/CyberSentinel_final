"""Offline fixtures for the public release evidence check."""
import unittest
from unittest.mock import Mock

import check_release_ci as ci

SHA = "a" * 40
SUCCESS = {"status": "completed", "conclusion": "success"}


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.run_data = dict(SUCCESS, repository={"full_name": ci.REPO},
                             id=17, head_sha=SHA, event="push", head_branch="main",
                             path=".github/workflows/ci.yml", run_attempt=2)
        self.jobs = [
            dict(SUCCESS, name=name, run_id=17, run_attempt=2, head_sha=SHA,
                 steps=[dict(SUCCESS, name=step) for step in required])
            for name, required in ci.REQUIRED.items()
        ]
        self.results = {
            "/actions/runs/17": self.run_data,
            "/actions/runs/17/attempts/2/jobs?per_page=100": {
                "jobs": self.jobs, "total_count": len(self.jobs)},
            "/commits/main": {"sha": SHA},
        }

    def verify(self):
        return ci.verify(SHA, 17, self.results.__getitem__)

    def test_specific_attempt_with_optional_diagnostic_skipped(self):
        self.jobs[0]["steps"].append(dict(name="Diagnose", status="completed", conclusion="skipped"))
        self.assertEqual(self.verify(), 2)

    def test_wrong_inputs_before_any_request(self):
        read = Mock()
        for sha, number in ((SHA[:7], 17), (SHA, 0), ("main", 1)):
            with self.assertRaises(ValueError):
                ci.verify(sha, number, read)
        read.assert_not_called()

    def test_wrong_workflow_or_revision(self):
        for key, value in dict(repository={"full_name": "different/repo"}, id=18,
                               head_sha="b" * 40, head_branch="feature", event="pull_request",
                               path="other.yml", status="in_progress", conclusion="cancelled",
                               run_attempt=True).items():
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.results["/actions/runs/17"] = {**self.run_data, key: value}
                self.verify()

    def test_rejects_previous_attempt_and_stale_job(self):
        original = self.jobs[0]
        for key, value in dict(run_id=18, run_attempt=1, head_sha="b" * 40,
                               status="queued", conclusion="skipped").items():
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "job"):
                self.jobs[0] = {**original, key: value}
                self.verify()

    def test_skipped_or_duplicate_required_step(self):
        steps = self.jobs[1]["steps"]
        steps.append(steps[0])
        with self.assertRaisesRegex(ValueError, "step"):
            self.verify()
        steps.pop()
        steps[0]["conclusion"] = "skipped"
        with self.assertRaisesRegex(ValueError, "step"):
            self.verify()
        steps.pop(0)
        with self.assertRaisesRegex(ValueError, "step"):
            self.verify()

    def test_incomplete_job_list(self):
        self.jobs.pop()
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            self.verify()
        self.jobs.append(self.jobs[0])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.verify()

    def test_branch_advanced_after_a_green_run(self):
        self.results["/commits/main"]["sha"] = "b" * 40
        with self.assertRaisesRegex(ValueError, "published main"):
            self.verify()


if __name__ == "__main__":
    unittest.main()
