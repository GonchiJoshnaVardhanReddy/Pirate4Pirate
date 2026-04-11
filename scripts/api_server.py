import json
import os
import sys
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

try:
    from main import analyze_log
except ModuleNotFoundError:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from main import analyze_log


def analyze_payload(payload):
    return analyze_log(payload["log"])


alerts = []
FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:3000")


class LocalAPIRequestHandler(BaseHTTPRequestHandler):
    def _set_cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", FRONTEND_ORIGIN)
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-API-Key")

    def _send_json(self, status_code, payload):
        response = json.dumps(payload).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(response)))
        self._set_cors_headers()
        self.end_headers()
        self.wfile.write(response)

    def _discard_request_body(self):
        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except (TypeError, ValueError):
            return
        if content_length > 0:
            self.rfile.read(content_length)

    def _read_json_body(self):
        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except (TypeError, ValueError):
            raise ValueError("Invalid Content-Length")
        if content_length < 0:
            raise ValueError("Invalid Content-Length")

        raw_body = self.rfile.read(content_length)

        try:
            decoded_body = raw_body.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError("Request body must be UTF-8 encoded") from exc

        try:
            payload = json.loads(decoded_body) if decoded_body else {}
        except json.JSONDecodeError as exc:
            raise ValueError("Invalid JSON") from exc
        if not isinstance(payload, dict):
            raise ValueError("Payload must be a JSON object")
        return payload

    def do_POST(self):
        if self.path not in {"/analyze", "/alerts"}:
            self._discard_request_body()
            self._send_json(404, {"error": "Not found"})
            return

        try:
            payload = self._read_json_body()
            if self.path == "/alerts":
                alerts.append(payload)
                self._send_json(200, {"status": "received"})
                return
            result = analyze_payload(payload)
            self._send_json(200, result)
        except ValueError as exc:
            self._send_json(400, {"error": str(exc)})
        except (KeyError, TypeError):
            self._send_json(400, {"error": "Payload must include 'log'"})

    def do_GET(self):
        parsed_url = urlparse(self.path)

        if parsed_url.path == "/alerts":
            self._send_json(200, alerts)
            return
        if parsed_url.path == "/api/alerts":
            query = parse_qs(parsed_url.query)
            try:
                limit = int(query.get("limit", [len(alerts)])[0])
                offset = int(query.get("offset", [0])[0])
            except ValueError:
                limit = len(alerts)
                offset = 0
            self._send_json(200, alerts[offset : offset + limit])
            return
        self._send_json(404, {"error": "Not found"})

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Content-Length", "0")
        self._set_cors_headers()
        self.end_headers()

    def log_message(self, format, *args):
        return


def run_server(host="127.0.0.1", port=8000):
    server = HTTPServer((host, port), LocalAPIRequestHandler)
    try:
        server.serve_forever()
    finally:
        server.server_close()


if __name__ == "__main__":
    run_server()
