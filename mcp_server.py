from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any, Callable

from tools.alert_tool import send_alert
from tools.analyze_log_tool import analyze_log
from tools.block_ip_tool import block_ip
from tools.unblock_ip_tool import unblock_ip


def _parse_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


DEFAULT_HOST = os.getenv("MCP_SERVER_HOST", "0.0.0.0")
DEFAULT_PORT = int(os.getenv("MCP_SERVER_PORT", "8001"))
DASHBOARD_ALERT_ENDPOINT = os.getenv("DASHBOARD_ALERT_ENDPOINT", "http://localhost:8000/alerts")
BLOCK_DRY_RUN = _parse_bool(os.getenv("MCP_BLOCK_DRY_RUN"), default=False)
FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:3000")


ToolCallable = Callable[[dict[str, Any]], dict]


def _tool_analyze_log(arguments: dict[str, Any]) -> dict:
    log_text = str(arguments.get("log_text", ""))
    if not log_text.strip():
        raise ValueError("Tool 'analyze_log' requires non-empty 'log_text'.")
    return analyze_log(log_text)


def _tool_block_ip(arguments: dict[str, Any]) -> dict:
    ip = str(arguments.get("ip", "")).strip()
    if not ip:
        raise ValueError("Tool 'block_ip' requires 'ip'.")
    severity = str(arguments.get("severity", "HIGH"))
    dry_run = bool(arguments.get("dry_run", BLOCK_DRY_RUN))
    return block_ip(ip=ip, severity=severity, dry_run=dry_run)


def _tool_unblock_ip(arguments: dict[str, Any]) -> dict:
    ip = str(arguments.get("ip", "")).strip()
    if not ip:
        raise ValueError("Tool 'unblock_ip' requires 'ip'.")
    dry_run = bool(arguments.get("dry_run", BLOCK_DRY_RUN))
    return unblock_ip(ip=ip, dry_run=dry_run)


def _tool_send_alert(arguments: dict[str, Any]) -> dict:
    alert_data = arguments.get("alert_data")
    if not isinstance(alert_data, dict):
        raise ValueError("Tool 'send_alert' requires 'alert_data' object.")
    endpoint = arguments.get("endpoint")
    target_endpoint = str(endpoint) if endpoint else DASHBOARD_ALERT_ENDPOINT
    return send_alert(alert_data, endpoint=target_endpoint)


TOOL_REGISTRY: dict[str, ToolCallable] = {
    "analyze_log": _tool_analyze_log,
    "block_ip": _tool_block_ip,
    "unblock_ip": _tool_unblock_ip,
    "send_alert": _tool_send_alert,
}

TOOL_DESCRIPTIONS: dict[str, str] = {
    "analyze_log": "Analyze a log line with router + tree RAG and return category, severity, and guidance.",
    "block_ip": "Block an IP for HIGH/CRITICAL threats using scripts.ip_blocker.",
    "unblock_ip": "Remove a previously blocked IP using scripts.ip_blocker.",
    "send_alert": "Send alert payload to dashboard /alerts endpoint.",
}


def process_log_entry(log_text: str) -> dict:
    analyzed = analyze_log(log_text)
    severity = str(analyzed.get("severity")).upper()
    ip_address = analyzed.get("ip")
    blocked = False

    if severity in {"HIGH", "CRITICAL"} and ip_address:
        block_action = block_ip(ip=str(ip_address), severity=severity, dry_run=BLOCK_DRY_RUN)
        blocked = bool(block_action.get("executed", False))
    else:
        block_action = {
            "status": "skipped",
            "executed": False,
            "ip": ip_address,
            "severity": severity,
            "reason": "Severity below HIGH/CRITICAL threshold or IP was not found.",
        }

    result = {
        "category": analyzed.get("category"),
        "severity": severity,
        "ip": ip_address,
        "explanation": analyzed.get("explanation"),
        "solution": analyzed.get("solution"),
        "blocked": blocked,
    }
    result["block_action"] = block_action
    result["alert_status"] = send_alert(result)
    return result


class MCPRequestHandler(BaseHTTPRequestHandler):
    def _set_cors_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", FRONTEND_ORIGIN)
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-API-Key")

    def _send_json(self, status_code: int, payload: dict):
        response = json.dumps(payload).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(response)))
        self._set_cors_headers()
        self.end_headers()
        self.wfile.write(response)

    def _read_json_body(self) -> dict:
        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except (TypeError, ValueError):
            raise ValueError("Invalid Content-Length")
        if content_length < 0:
            raise ValueError("Invalid Content-Length")
        raw_body = self.rfile.read(content_length)
        try:
            decoded = raw_body.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError("Request body must be UTF-8 encoded") from exc
        try:
            payload = json.loads(decoded) if decoded else {}
        except json.JSONDecodeError as exc:
            raise ValueError("Invalid JSON") from exc
        if not isinstance(payload, dict):
            raise ValueError("Payload must be a JSON object")
        return payload

    def _handle_log(self):
        try:
            payload = self._read_json_body()
            log_text = str(payload.get("log", "")).strip()
            if not log_text:
                raise ValueError("Payload must include non-empty 'log'")
            result = process_log_entry(log_text)
            print("DEBUG MCP RESULT:", result)
        except ValueError as exc:
            self._send_json(400, {"error": str(exc)})
            return
        except Exception as exc:
            self._send_json(500, {"error": f"Failed to process log: {exc}"})
            return
        self._send_json(200, result)

    def _handle_mcp_call(self):
        try:
            payload = self._read_json_body()
            tool_name = str(payload.get("tool", "")).strip()
            arguments = payload.get("arguments", payload.get("args", {}))
            if not tool_name:
                raise ValueError("Payload must include 'tool'")
            if not isinstance(arguments, dict):
                raise ValueError("'arguments' must be an object")
            if tool_name not in TOOL_REGISTRY:
                raise ValueError(f"Unknown tool: {tool_name}")
            result = TOOL_REGISTRY[tool_name](arguments)
            if tool_name == "analyze_log":
                severity = str(result.get("severity", "LOW")).upper()
                ip_address = result.get("ip")
                blocked = False
                if severity in {"HIGH", "CRITICAL"} and ip_address:
                    block_action = block_ip(
                        ip=str(ip_address), severity=severity, dry_run=BLOCK_DRY_RUN
                    )
                    blocked = bool(block_action.get("executed", False))
                else:
                    block_action = {
                        "status": "skipped",
                        "executed": False,
                        "ip": ip_address,
                        "severity": severity,
                        "reason": "Severity below HIGH/CRITICAL threshold or IP was not found.",
                    }
                result["severity"] = severity
                result["blocked"] = blocked
                result["block_action"] = block_action
                result["alert_status"] = send_alert(result)
        except ValueError as exc:
            self._send_json(400, {"error": str(exc)})
            return
        except Exception as exc:
            self._send_json(500, {"error": f"Tool execution failed: {exc}"})
            return

        self._send_json(200, {"tool": tool_name, "result": result})

    def do_GET(self):
        if self.path == "/mcp/tools":
            self._send_json(
                200,
                {
                    "tools": list(TOOL_REGISTRY.keys()),
                    "descriptions": TOOL_DESCRIPTIONS,
                },
            )
            return
        self._send_json(404, {"error": "Not found"})

    def do_POST(self):
        if self.path == "/log":
            self._handle_log()
            return
        if self.path == "/mcp/call":
            self._handle_mcp_call()
            return
        self._send_json(404, {"error": "Not found"})

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Content-Length", "0")
        self._set_cors_headers()
        self.end_headers()

    def log_message(self, format: str, *args):
        return


def run_server(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT) -> None:
    server = HTTPServer((host, port), MCPRequestHandler)
    print(f"MCP server listening on http://{host}:{port}")
    try:
        server.serve_forever()
    finally:
        server.server_close()


if __name__ == "__main__":
    run_server()
