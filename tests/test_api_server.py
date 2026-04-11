import http.client
import json
import socket
import threading
import time
import unittest
from http.server import HTTPServer
from unittest.mock import patch

from scripts.api_server import LocalAPIRequestHandler, alerts, analyze_payload


class TestAPIServerHelpers(unittest.TestCase):
    @patch("scripts.api_server.analyze_log", return_value={"category": "malware"})
    def test_analyze_payload_returns_main_analysis(self, mock_analyze_log):
        payload = {"log": "botnet beaconing activity"}
        result = analyze_payload(payload)
        self.assertEqual(result, {"category": "malware"})
        mock_analyze_log.assert_called_once_with("botnet beaconing activity")

    def test_analyze_payload_requires_log_key(self):
        with self.assertRaises(KeyError):
            analyze_payload({})


class TestLocalAPIRequestHandler(unittest.TestCase):
    def setUp(self):
        alerts.clear()
        self.server = HTTPServer(("127.0.0.1", 0), LocalAPIRequestHandler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.port = self.server.server_port
        self._wait_for_server_start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)

    def _post(self, path, body, content_type="application/json"):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        connection.request(
            "POST",
            path,
            body=body,
            headers={"Content-Type": content_type, "Content-Length": str(len(body))},
        )
        response = connection.getresponse()
        response_body = response.read().decode("utf-8")
        connection.close()
        return response, response_body

    def _wait_for_server_start(self):
        for _ in range(20):
            try:
                with socket.create_connection(("127.0.0.1", self.port), timeout=0.1):
                    return
            except OSError:
                time.sleep(0.05)
        raise RuntimeError("Local API test server did not start in time")

    def _get(self, path):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        connection.request("GET", path)
        response = connection.getresponse()
        response_body = response.read().decode("utf-8")
        connection.close()
        return response, response_body

    def _options(self, path, headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        connection.request("OPTIONS", path, headers=headers or {})
        response = connection.getresponse()
        response_body = response.read().decode("utf-8", errors="replace")
        response_headers = dict(response.getheaders())
        status = response.status
        connection.close()
        return status, response_headers, response_body

    def _post_raw(self, raw_request):
        with socket.create_connection(("127.0.0.1", self.port), timeout=5) as connection:
            connection.sendall(raw_request)
            connection.shutdown(socket.SHUT_WR)
            chunks = []
            while True:
                chunk = connection.recv(4096)
                if not chunk:
                    break
                chunks.append(chunk)
        return b"".join(chunks).decode("utf-8", errors="replace")

    def test_post_analyze_returns_json_response(self):
        payload = json.dumps({"log": "SQL injection attempt detected from IP 192.168.1.10"})
        response, response_body = self._post("/analyze", payload.encode("utf-8"))

        self.assertEqual(response.status, 200)
        parsed = json.loads(response_body)
        self.assertIn("category", parsed)
        self.assertIn("scenario_description", parsed)

    def test_post_unknown_endpoint_returns_not_found(self):
        response, _ = self._post("/unknown", b"{}")
        self.assertEqual(response.status, 404)

    def test_post_invalid_json_returns_bad_request(self):
        response, _ = self._post("/analyze", b"{invalid-json")
        self.assertEqual(response.status, 400)

    def test_post_non_utf8_body_returns_bad_request(self):
        response, response_body = self._post("/analyze", b"\xff\xfe")
        self.assertEqual(response.status, 400)
        self.assertEqual(
            json.loads(response_body), {"error": "Request body must be UTF-8 encoded"}
        )

    def test_post_non_numeric_content_length_returns_bad_request(self):
        raw_request = (
            f"POST /analyze HTTP/1.1\r\n"
            f"Host: 127.0.0.1:{self.port}\r\n"
            "Content-Type: application/json\r\n"
            "Content-Length: abc\r\n"
            "Connection: close\r\n"
            "\r\n"
            "{}"
        ).encode("utf-8")

        raw_response = self._post_raw(raw_request)
        status_line, body = raw_response.split("\r\n\r\n", maxsplit=1)

        self.assertIn("400 Bad Request", status_line)
        self.assertEqual(json.loads(body), {"error": "Invalid Content-Length"})

    def test_post_alerts_and_get_alerts_round_trip(self):
        alert = {
            "title": "Security Incident Detected",
            "description": "Repeated SSH login failures detected.",
            "severity": "HIGH",
            "category": "authentication",
            "source_ip": "10.10.2.41",
            "blocked": True,
            "recommended_action": "Use fail2ban and SSH key auth",
            "timestamp": "2026-04-10T18:39:00Z",
        }
        post_response, post_body = self._post("/alerts", json.dumps(alert).encode("utf-8"))
        self.assertEqual(post_response.status, 200)
        self.assertEqual(json.loads(post_body), {"status": "received"})

        get_response, get_body = self._get("/alerts")
        self.assertEqual(get_response.status, 200)
        parsed = json.loads(get_body)
        self.assertEqual(parsed, [alert])

    def test_get_api_alerts_alias_returns_same_alert_list(self):
        alert = {
            "title": "Security Incident Detected",
            "description": "Portscan activity detected.",
            "severity": "MEDIUM",
            "category": "network_attacks",
            "source_ip": "10.10.2.99",
            "blocked": False,
            "recommended_action": "Restrict exposed ports and review firewall rules",
            "timestamp": "2026-04-10T23:08:50Z",
        }
        post_response, _ = self._post("/alerts", json.dumps(alert).encode("utf-8"))
        self.assertEqual(post_response.status, 200)

        direct_response, direct_body = self._get("/alerts")
        alias_response, alias_body = self._get("/api/alerts")

        self.assertEqual(direct_response.status, 200)
        self.assertEqual(alias_response.status, 200)
        self.assertEqual(json.loads(alias_body), json.loads(direct_body))

    def test_get_api_alerts_supports_limit_and_offset(self):
        alerts_payload = [
            {
                "title": "A1",
                "description": "d1",
                "severity": "LOW",
                "category": "unknown",
                "source_ip": "10.0.0.1",
                "blocked": False,
                "recommended_action": "monitor",
                "timestamp": "2026-04-10T23:08:50Z",
            },
            {
                "title": "A2",
                "description": "d2",
                "severity": "MEDIUM",
                "category": "network_attacks",
                "source_ip": "10.0.0.2",
                "blocked": False,
                "recommended_action": "review firewall",
                "timestamp": "2026-04-10T23:08:51Z",
            },
            {
                "title": "A3",
                "description": "d3",
                "severity": "HIGH",
                "category": "authentication",
                "source_ip": "10.0.0.3",
                "blocked": True,
                "recommended_action": "rotate credentials",
                "timestamp": "2026-04-10T23:08:52Z",
            },
        ]
        for item in alerts_payload:
            post_response, _ = self._post("/alerts", json.dumps(item).encode("utf-8"))
            self.assertEqual(post_response.status, 200)

        response, body = self._get("/api/alerts?limit=2&offset=1")
        self.assertEqual(response.status, 200)
        self.assertEqual(json.loads(body), alerts_payload[1:3])

    def test_get_api_alerts_invalid_pagination_falls_back_to_full_list(self):
        alert = {
            "title": "A1",
            "description": "d1",
            "severity": "LOW",
            "category": "unknown",
            "source_ip": "10.0.0.1",
            "blocked": False,
            "recommended_action": "monitor",
            "timestamp": "2026-04-10T23:08:50Z",
        }
        post_response, _ = self._post("/alerts", json.dumps(alert).encode("utf-8"))
        self.assertEqual(post_response.status, 200)

        response, body = self._get("/api/alerts?limit=abc&offset=xyz")
        self.assertEqual(response.status, 200)
        self.assertEqual(json.loads(body), [alert])

    def test_options_preflight_for_api_alerts_returns_cors_headers(self):
        status, headers, _body = self._options(
            "/api/alerts?limit=200&offset=0",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "x-api-key,content-type",
            },
        )
        self.assertEqual(status, 204)
        self.assertEqual(headers.get("Access-Control-Allow-Origin"), "http://localhost:3000")
        self.assertIn("GET", headers.get("Access-Control-Allow-Methods", ""))
        self.assertIn("X-API-Key", headers.get("Access-Control-Allow-Headers", ""))


if __name__ == "__main__":
    unittest.main()
