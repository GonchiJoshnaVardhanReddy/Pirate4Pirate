import unittest
from unittest.mock import call, patch

from scripts.monitor import analyze_log_event, monitor_loop


class TestMonitor(unittest.TestCase):
    @patch("scripts.monitor.analyze_log", return_value={"category": "web_attacks"})
    def test_analyze_log_event_delegates_to_main_analyze_log(self, mock_analyze_log):
        result = analyze_log_event("SQL injection attempt detected")
        self.assertEqual(result, {"category": "web_attacks"})
        mock_analyze_log.assert_called_once_with("SQL injection attempt detected")

    @patch("scripts.monitor.time.sleep")
    @patch("scripts.monitor.analyze_log_event")
    def test_monitor_loop_yields_analyzed_events_with_interval(self, mock_analyze_event, mock_sleep):
        mock_analyze_event.side_effect = [{"id": 1}, {"id": 2}]

        result = list(monitor_loop(["log-1", "log-2"], interval_seconds=0.25))

        self.assertEqual(result, [{"id": 1}, {"id": 2}])
        mock_analyze_event.assert_has_calls([call("log-1"), call("log-2")])
        self.assertEqual(mock_sleep.call_count, 2)
        mock_sleep.assert_has_calls([call(0.25), call(0.25)])


if __name__ == "__main__":
    unittest.main()
