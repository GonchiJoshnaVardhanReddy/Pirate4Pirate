import unittest
from unittest.mock import patch

from tools.analyze_log_tool import analyze_log


class TestAnalyzeLogTool(unittest.TestCase):
    @patch("tools.analyze_log_tool.retrieve_attack_info")
    @patch("tools.analyze_log_tool.route_attack")
    def test_analyze_log_returns_expected_shape_and_ip(self, mock_route, mock_retrieve):
        mock_route.return_value = "authentication"
        mock_retrieve.return_value = {
            "scenario_description": "SSH brute force explanation",
            "impact": "Unauthorized access risk",
            "solution": "Use keys and fail2ban",
            "detection_method": "Watch auth.log failures",
        }

        result = analyze_log("Multiple brute login attempts over SSH from 10.10.2.41")

        self.assertEqual(result["category"], "authentication")
        self.assertEqual(result["severity"], "HIGH")
        self.assertEqual(result["ip"], "10.10.2.41")
        self.assertEqual(result["explanation"], "SSH brute force explanation")
        self.assertEqual(result["impact"], "Unauthorized access risk")
        self.assertEqual(result["solution"], "Use keys and fail2ban")
        self.assertEqual(result["detection_method"], "Watch auth.log failures")

    @patch("tools.analyze_log_tool.retrieve_attack_info")
    @patch("tools.analyze_log_tool.route_attack")
    def test_analyze_log_without_ip_sets_none(self, mock_route, mock_retrieve):
        mock_route.return_value = "unknown"
        mock_retrieve.return_value = {
            "scenario_description": "No exact knowledge entry found for this log yet.",
            "impact": "Potential security impact requires administrator review.",
            "solution": "Inspect related logs, isolate suspicious systems, and apply security updates.",
            "detection_method": "Correlate logs",
        }

        result = analyze_log("normal backup completed")
        self.assertEqual(result["severity"], "LOW")
        self.assertIsNone(result["ip"])

    @patch("tools.analyze_log_tool.print")
    @patch("tools.analyze_log_tool.retrieve_attack_info")
    @patch("tools.analyze_log_tool.route_attack")
    def test_analyze_log_empty_input_returns_unknown_shape(
        self, mock_route, mock_retrieve, mock_print
    ):
        result = analyze_log("")

        self.assertEqual(
            result,
            {
                "category": "unknown",
                "severity": "LOW",
                "ip": None,
                "explanation": "Empty log received",
                "solution": "",
                "detection_method": "",
            },
        )
        mock_route.assert_not_called()
        mock_retrieve.assert_not_called()
        mock_print.assert_called_once_with("DEBUG ANALYZE INPUT:", "")

    @patch("tools.analyze_log_tool.retrieve_attack_info")
    @patch("tools.analyze_log_tool.route_attack")
    def test_analyze_log_falls_back_to_unknown_category(self, mock_route, mock_retrieve):
        mock_route.return_value = ""
        mock_retrieve.return_value = {
            "scenario_description": "Port scan was detected.",
            "solution": "Close unused ports.",
            "detection_method": "Watch sequential connection attempts.",
        }

        result = analyze_log("portscan detected against internal subnet")

        self.assertEqual(result["category"], "unknown")
        self.assertEqual(result["severity"], "LOW")
        self.assertEqual(result["explanation"], "Port scan was detected.")
        self.assertEqual(result["solution"], "Close unused ports.")
        self.assertEqual(
            result["detection_method"], "Watch sequential connection attempts."
        )


if __name__ == "__main__":
    unittest.main()
