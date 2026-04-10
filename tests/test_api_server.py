import http.client
import json
import socket
import threading
import time
import unittest
from http.server import HTTPServer
from unittest.mock import patch

from scripts.api_server import LocalAPIRequestHandler, analyze_payload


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


if __name__ == "__main__":
    unittest.main()
