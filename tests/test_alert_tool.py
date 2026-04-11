import unittest
from unittest.mock import patch

import requests

from tools.alert_tool import send_alert, test_alert


class TestAlertTool(unittest.TestCase):
    @patch("tools.alert_tool.requests.post")
    def test_send_alert_posts_payload(self, mock_post):
        response = mock_post.return_value
        response.raise_for_status.return_value = None
        payload = {
            "category": "authentication",
            "severity": "HIGH",
            "ip": "10.10.2.41",
            "blocked": True,
            "solution": "Use SSH key auth and fail2ban",
            "explanation": "Repeated SSH login failures indicate brute force activity.",
        }
        result = send_alert(payload, endpoint="http://localhost:8000/alerts")

        self.assertEqual(result["status"], "alert_sent")
        mock_post.assert_called_once()
        posted_payload = mock_post.call_args.kwargs["json"]
        self.assertEqual(posted_payload["title"], "Security Incident Detected")
        self.assertEqual(
            posted_payload["description"],
            "Repeated SSH login failures indicate brute force activity.",
        )
        self.assertEqual(posted_payload["severity"], "HIGH")
        self.assertEqual(posted_payload["category"], "authentication")
        self.assertEqual(posted_payload["source_ip"], "10.10.2.41")
        self.assertTrue(posted_payload["blocked"])
        self.assertEqual(
            posted_payload["recommended_action"], "Use SSH key auth and fail2ban"
        )
        self.assertIn("timestamp", posted_payload)

    @patch("tools.alert_tool.requests.post")
    def test_send_alert_does_not_inject_category_or_description_defaults(self, mock_post):
        response = mock_post.return_value
        response.raise_for_status.return_value = None
        result = send_alert({"severity": "LOW"}, endpoint="http://127.0.0.1:8000/alerts")

        self.assertEqual(result["status"], "alert_sent")
        posted_payload = mock_post.call_args.kwargs["json"]
        self.assertIsNone(posted_payload["category"])
        self.assertIsNone(posted_payload["description"])
        self.assertIsNone(posted_payload["source_ip"])

    @patch(
        "tools.alert_tool.requests.post",
        side_effect=requests.RequestException("connection refused"),
    )
    @patch("tools.alert_tool.print")
    def test_send_alert_returns_error_shape(self, mock_print, _mock_post):
        result = send_alert({"category": "unknown"}, endpoint="http://localhost:8000/alerts")
        self.assertEqual(result["status"], "alert_failed")
        self.assertIn("connection refused", result["error"])
        mock_print.assert_called_once()

    @patch("tools.alert_tool.send_alert", return_value={"status": "alert_sent"})
    def test_test_alert_helper(self, mock_send_alert):
        result = test_alert()
        self.assertEqual(result["status"], "alert_sent")
        mock_send_alert.assert_called_once()


if __name__ == "__main__":
    unittest.main()
