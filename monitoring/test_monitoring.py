import unittest
from unittest.mock import patch

import check_monitoring as monitor


class MonitoringTests(unittest.TestCase):
    @patch.object(monitor, "sleep")
    @patch.object(monitor, "check", side_effect=[ConnectionResetError(), RuntimeError(), None])
    def test_transient_startup(self, check, sleep):
        monitor.wait_for_monitoring()
        self.assertEqual(check.call_count, 3)
        self.assertEqual(sleep.call_count, 2)

    @patch.object(monitor, "sleep")
    @patch.object(monitor, "check", side_effect=RuntimeError("missing series"))
    def test_missing_series_still_fails(self, check, sleep):
        with self.assertRaisesRegex(RuntimeError, "missing series"):
            monitor.wait_for_monitoring(attempts=2)
        self.assertEqual(check.call_count, 2)
        self.assertEqual(sleep.call_count, 1)


class ReadinessTests(unittest.TestCase):
    def test_scrape_age_and_job(self):
        from datetime import UTC, datetime, timedelta

        now = datetime.now(UTC)
        target = {"labels": {"job": monitor.JOB, "instance": "api"}, "health": "up",
                  "lastScrape": now.isoformat()}
        payload = {"status": "success", "data": {"activeTargets": [target]}}
        self.assertEqual(monitor.ready_instances(payload, now), {"api"})
        for delta in (-16, 61):
            with self.assertRaisesRegex(RuntimeError, "stale"):
                monitor.ready_instances(payload, now + timedelta(seconds=delta))
        target["health"] = "down"
        with self.assertRaisesRegex(RuntimeError, "down"):
            monitor.ready_instances(payload, now)
        target["labels"]["job"] = "unrelated"
        with self.assertRaisesRegex(RuntimeError, "missing"):
            monitor.ready_instances(payload, now)

    def test_rules_must_be_loaded_and_evaluated(self):
        rules = [{"name": name, "health": "ok"} for name in monitor.ALERTS]
        payload = {"status": "success", "data": {"groups": [{"rules": rules}]}}
        monitor.check_rules(payload)
        rules[0]["health"] = "unknown"
        with self.assertRaisesRegex(RuntimeError, "evaluated"):
            monitor.check_rules(payload)
        rules.pop(0)
        with self.assertRaisesRegex(RuntimeError, "Missing"):
            monitor.check_rules(payload)

    def test_series_requires_current_instance_and_valid_count(self):
        sample = {"metric": {"job": monitor.JOB, "instance": "api"}, "value": [1, "0"]}
        payload = {"status": "success", "data": {"resultType": "vector", "result": [sample]}}
        monitor.check_series(payload, "count", {"api"})
        with self.assertRaisesRegex(RuntimeError, "Missing"):
            monitor.check_series(payload, "count", {"api", "other"})
        for value in ("NaN", "Inf", "-1", "not-a-number", None):
            sample["value"] = [1, value]
            with self.assertRaises(RuntimeError):
                monitor.check_series(payload, "count", {"api"})
        sample["metric"]["job"] = "unrelated"
        with self.assertRaisesRegex(RuntimeError, "Missing"):
            monitor.check_series(payload, "count", {"api"})
