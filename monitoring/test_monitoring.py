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
