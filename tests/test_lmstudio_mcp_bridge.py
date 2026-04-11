import unittest
from unittest.mock import patch

from lmstudio_mcp_bridge import run_llm_security_analysis


class MockResponse:
    def __init__(self, payload, status_code=200):
        self._payload = payload
        self.status_code = status_code

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


class TestLMStudioMCPBridge(unittest.TestCase):
    @patch("lmstudio_mcp_bridge.requests.post")
    @patch("lmstudio_mcp_bridge.requests.get")
    def test_run_llm_security_analysis_tool_round_trip(self, mock_get, mock_post):
        mcp_tools_payload = {
            "tools": ["analyze_log", "block_ip", "send_alert"],
            "descriptions": {
                "analyze_log": "Analyze a log line",
                "block_ip": "Block an IP",
                "send_alert": "Send alert",
            },
        }
        mock_get.return_value = MockResponse(mcp_tools_payload)

        call_state = {"lm_calls": 0}
        mcp_call_payloads = []

        def post_side_effect(url, **kwargs):
            if url.endswith("/v1/chat/completions"):
                call_state["lm_calls"] += 1
                if call_state["lm_calls"] == 1:
                    return MockResponse(
                        {
                            "choices": [
                                {
                                    "message": {
                                        "role": "assistant",
                                        "content": None,
                                        "tool_calls": [
                                            {
                                                "id": "tool-call-1",
                                                "type": "function",
                                                "function": {
                                                    "name": "analyze_log",
                                                    "arguments": '{"log_text":"Multiple SSH login failures from 10.10.2.41"}',
                                                },
                                            }
                                        ],
                                    }
                                }
                            ]
                        }
                    )
                return MockResponse(
                    {
                        "choices": [
                            {
                                "message": {
                                    "role": "assistant",
                                    "content": "Attack detected: SSH brute force attack",
                                }
                            }
                        ]
                    }
                )

            if url.endswith("/mcp/call"):
                payload = kwargs.get("json", {})
                mcp_call_payloads.append(payload)
                return MockResponse(
                    {
                        "tool": "analyze_log",
                        "result": {
                            "category": "authentication",
                            "severity": "HIGH",
                            "ip": "10.10.2.41",
                            "explanation": "SSH brute force attack",
                            "impact": "Unauthorized server access",
                            "solution": "Enable fail2ban and SSH key authentication",
                            "detection_method": "Monitor repeated SSH failures",
                        },
                    }
                )

            raise AssertionError(f"Unexpected URL called: {url}")

        mock_post.side_effect = post_side_effect

        result = run_llm_security_analysis("Multiple SSH login failures from 10.10.2.41")

        self.assertEqual(result["category"], "authentication")
        self.assertEqual(result["severity"], "HIGH")
        self.assertEqual(result["ip"], "10.10.2.41")
        self.assertEqual(result["solution"], "Enable fail2ban and SSH key authentication")
        self.assertEqual(call_state["lm_calls"], 2)
        self.assertGreaterEqual(len(mcp_call_payloads), 1)
        self.assertIn("args", mcp_call_payloads[0])
        self.assertEqual(mcp_call_payloads[0]["tool"], "analyze_log")


if __name__ == "__main__":
    unittest.main()
