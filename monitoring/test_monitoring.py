import unittest
from unittest.mock import patch

import check_monitoring as monitor
import check_stability


class StabilityTests(unittest.TestCase):
    @patch.object(check_stability, "sleep")
    @patch.object(monitor, "check")
    @patch.object(check_stability, "build_opener")
    def test_failed_round_cannot_be_hidden_by_recovery(self, opener, check, sleep):
        response = opener.return_value.open.return_value.__enter__.return_value
        response.read.side_effect = [
            b'<div id="root">', b'{"status":"ok","database":"offline"}',
            b'<div id="root">', b'{"status":"ok","database":"connected"}',
        ]
        self.assertFalse(check_stability.run(2))
        self.assertEqual(check.call_count, 2)
        sleep.assert_called_once_with(30)

    @patch.object(monitor, "check")
    @patch.object(check_stability, "build_opener")
    def test_all_checks_required(self, opener, check):
        response = opener.return_value.open.return_value.__enter__.return_value
        response.read.side_effect = [b'<div id="root">', b'{"status":"ok","database":"connected"}']
        self.assertTrue(check_stability.run(1))
        check.assert_called_once()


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
        rules = [{"name": name, "health": "ok", "type": "alerting",
                  "lastEvaluation": monitor.datetime.now(monitor.UTC).isoformat()}
                 for name in monitor.ALERTS]
        payload = {"status": "success", "data": {"groups": [{"rules": rules}]}}
        monitor.check_rules(payload)
        rules[0]["health"] = "unknown"
        with self.assertRaisesRegex(RuntimeError, "evaluated"):
            monitor.check_rules(payload)
        rules.pop(0)
        with self.assertRaisesRegex(RuntimeError, "Missing"):
            monitor.check_rules(payload)

    def test_healthy_rules_need_recent_evaluation(self):
        from datetime import timedelta

        now = monitor.datetime.now(monitor.UTC)
        rules = [{"name": name, "health": "ok", "type": "alerting",
                  "lastEvaluation": now.isoformat()} for name in monitor.ALERTS]
        payload = {"status": "success", "data": {"groups": [{"rules": rules}]}}
        for offset in (-135, 15):
            monitor.check_rules(payload, now + timedelta(seconds=-offset))
        for offset in (-136, 16):
            with self.assertRaisesRegex(RuntimeError, "stale"):
                monitor.check_rules(payload, now + timedelta(seconds=-offset))
        for stamp in (None, "invalid", "2026-12-29T00:00:00"):
            rules[0]["lastEvaluation"] = stamp
            with self.assertRaisesRegex(RuntimeError, "timestamp"):
                monitor.check_rules(payload, now)
        del rules[0]["lastEvaluation"]
        with self.assertRaisesRegex(RuntimeError, "timestamp"):
            monitor.check_rules(payload, now)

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
