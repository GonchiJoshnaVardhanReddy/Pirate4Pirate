import http.client
import json
import socket
import threading
import time
import unittest
from http.server import HTTPServer
from unittest.mock import patch

from mcp_server import MCPRequestHandler, process_log_entry


class TestMCPServerPipeline(unittest.TestCase):
    @patch("mcp_server.send_alert")
    @patch("mcp_server.block_ip")
    @patch("mcp_server.analyze_log")
    def test_process_log_blocks_for_high_severity(self, mock_analyze, mock_block_ip, mock_send_alert):
        mock_analyze.return_value = {
            "category": "authentication",
            "severity": "HIGH",
            "ip": "10.10.2.41",
            "explanation": "SSH brute force explanation",
            "impact": "Unauthorized access risk",
            "solution": "Use keys",
            "detection_method": "Auth logs",
        }
        mock_block_ip.return_value = {"executed": True, "ip": "10.10.2.41", "severity": "HIGH"}
        mock_send_alert.return_value = {"status": "alert_sent"}

        result = process_log_entry("Multiple brute login attempts over SSH from 10.10.2.41")

        self.assertEqual(result["severity"], "HIGH")
        self.assertEqual(result["ip"], "10.10.2.41")
        self.assertTrue(result["blocked"])
        self.assertTrue(result["block_action"]["executed"])
        self.assertEqual(result["alert_status"]["status"], "alert_sent")
        sent_payload = mock_send_alert.call_args.args[0]
        self.assertEqual(sent_payload["category"], "authentication")
        self.assertEqual(sent_payload["ip"], "10.10.2.41")

    @patch("mcp_server.send_alert")
    @patch("mcp_server.block_ip")
    @patch("mcp_server.analyze_log")
    def test_process_log_skips_block_for_low_severity(self, mock_analyze, mock_block_ip, mock_send_alert):
        mock_analyze.return_value = {
            "category": "unknown",
            "severity": "LOW",
            "ip": None,
            "explanation": "fallback",
            "impact": "review",
            "solution": "inspect",
            "detection_method": "correlate",
        }
        mock_send_alert.return_value = {"status": "alert_sent"}

        result = process_log_entry("normal backup completed")
        self.assertEqual(result["severity"], "LOW")
        self.assertFalse(result["blocked"])
        self.assertEqual(result["block_action"]["status"], "skipped")
        mock_block_ip.assert_not_called()
        self.assertEqual(result["alert_status"]["status"], "alert_sent")
        sent_payload = mock_send_alert.call_args.args[0]
        self.assertEqual(sent_payload["category"], "unknown")
        self.assertIsNone(sent_payload["ip"])


class TestMCPRequestHandler(unittest.TestCase):
    def setUp(self):
        self.server = HTTPServer(("127.0.0.1", 0), MCPRequestHandler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.port = self.server.server_port
        self._wait_for_server_start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)

    def _wait_for_server_start(self):
        for _ in range(20):
            try:
                with socket.create_connection(("127.0.0.1", self.port), timeout=0.1):
                    return
            except OSError:
                time.sleep(0.05)
        raise RuntimeError("MCP test server did not start in time")

    def _post(self, path, body):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        encoded = json.dumps(body).encode("utf-8")
        connection.request(
            "POST",
            path,
            body=encoded,
            headers={"Content-Type": "application/json", "Content-Length": str(len(encoded))},
        )
        response = connection.getresponse()
        response_body = response.read().decode("utf-8")
        connection.close()
        return response, response_body

    def _get(self, path):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        connection.request("GET", path)
        response = connection.getresponse()
        response_body = response.read().decode("utf-8")
        connection.close()
        return response, response_body

    @patch("mcp_server.print")
    @patch("mcp_server.process_log_entry")
    def test_post_log_returns_pipeline_response(self, mock_process, mock_print):
        mock_process.return_value = {
            "category": "authentication",
            "severity": "HIGH",
            "ip": "10.10.2.41",
            "explanation": "SSH brute force explanation",
            "solution": "Disable password auth",
            "blocked": True,
            "block_action": {"status": "executed"},
            "alert_status": {"status": "alert_sent"},
        }
        response, body = self._post("/log", {"log": "ssh brute from 10.10.2.41"})
        self.assertEqual(response.status, 200)
        parsed = json.loads(body)
        self.assertEqual(parsed["severity"], "HIGH")
        self.assertEqual(parsed["ip"], "10.10.2.41")
        self.assertEqual(parsed["alert_status"]["status"], "alert_sent")
        mock_print.assert_any_call("DEBUG MCP RESULT:", mock_process.return_value)

    @patch("mcp_server.send_alert", return_value={"status": "alert_sent"})
    @patch("mcp_server.block_ip", return_value={"executed": True, "ip": "10.10.2.41", "severity": "HIGH"})
    @patch(
        "mcp_server.analyze_log",
        return_value={
            "category": "authentication",
            "severity": "HIGH",
            "ip": "10.10.2.41",
            "explanation": "SSH brute force explanation",
            "solution": "Disable password auth",
            "detection_method": "Auth logs",
        },
    )
    def test_post_mcp_call_analyze_log_blocks_and_sends_alert(
        self, _mock_analyze, _mock_block_ip, mock_send_alert
    ):
        response, body = self._post(
            "/mcp/call",
            {"tool": "analyze_log", "args": {"log_text": "ssh brute from 10.10.2.41"}},
        )
        self.assertEqual(response.status, 200)
        parsed = json.loads(body)
        self.assertEqual(parsed["tool"], "analyze_log")
        self.assertTrue(parsed["result"]["blocked"])
        self.assertEqual(parsed["result"]["alert_status"]["status"], "alert_sent")
        sent_payload = mock_send_alert.call_args.args[0]
        self.assertEqual(sent_payload["category"], "authentication")
        self.assertEqual(sent_payload["ip"], "10.10.2.41")

    @patch("mcp_server.unblock_ip", return_value={"status": "executed", "executed": True, "ip": "10.10.2.41"})
    def test_post_mcp_call_unblock_ip_executes_tool(self, mock_unblock):
        response, body = self._post(
            "/mcp/call",
            {"tool": "unblock_ip", "args": {"ip": "10.10.2.41"}},
        )
        self.assertEqual(response.status, 200)
        parsed = json.loads(body)
        self.assertEqual(parsed["tool"], "unblock_ip")
        self.assertTrue(parsed["result"]["executed"])
        self.assertEqual(parsed["result"]["ip"], "10.10.2.41")
        mock_unblock.assert_called_once_with(ip="10.10.2.41", dry_run=False)

    def test_get_tools_lists_mcp_tools(self):
        response, body = self._get("/mcp/tools")
        self.assertEqual(response.status, 200)
        parsed = json.loads(body)
        self.assertIn("analyze_log", parsed["tools"])
        self.assertIn("block_ip", parsed["tools"])
        self.assertIn("unblock_ip", parsed["tools"])
        self.assertIn("send_alert", parsed["tools"])


if __name__ == "__main__":
    unittest.main()
