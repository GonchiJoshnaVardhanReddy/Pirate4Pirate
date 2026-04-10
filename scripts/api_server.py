import json
import sys
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer

try:
    from main import analyze_log
except ModuleNotFoundError:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from main import analyze_log


def analyze_payload(payload):
    return analyze_log(payload["log"])


class LocalAPIRequestHandler(BaseHTTPRequestHandler):
    def _send_json(self, status_code, payload):
        response = json.dumps(payload).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()
        self.wfile.write(response)

    def _discard_request_body(self):
        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except (TypeError, ValueError):
            return
        if content_length > 0:
            self.rfile.read(content_length)

    def do_POST(self):
        if self.path != "/analyze":
            self._discard_request_body()
            self._send_json(404, {"error": "Not found"})
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except (TypeError, ValueError):
            self._send_json(400, {"error": "Invalid Content-Length"})
            return

        if content_length < 0:
            self._send_json(400, {"error": "Invalid Content-Length"})
            return

        raw_body = self.rfile.read(content_length)

        try:
            decoded_body = raw_body.decode("utf-8")
        except UnicodeDecodeError:
            self._send_json(400, {"error": "Request body must be UTF-8 encoded"})
            return

        try:
            payload = json.loads(decoded_body)
            result = analyze_payload(payload)
        except json.JSONDecodeError:
            self._send_json(400, {"error": "Invalid JSON"})
            return
        except (KeyError, TypeError):
            self._send_json(400, {"error": "Payload must include 'log'"})
            return

        self._send_json(200, result)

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
