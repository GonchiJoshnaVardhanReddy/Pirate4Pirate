from __future__ import annotations

import argparse
import collections
import http.client
import json
import time
from pathlib import Path


def tail_lines(file_path: Path, count: int) -> list[str]:
    with file_path.open("r", encoding="utf-8", errors="replace") as handle:
        return [line.rstrip("\n") for line in collections.deque(handle, maxlen=count)]


def post_log(host: str, port: int, log_line: str, timeout: float = 5.0) -> dict:
    payload = json.dumps({"log": log_line}).encode("utf-8")
    connection = http.client.HTTPConnection(host, port, timeout=timeout)
    try:
        connection.request(
            "POST",
            "/log",
            body=payload,
            headers={"Content-Type": "application/json", "Content-Length": str(len(payload))},
        )
        response = connection.getresponse()
        body = response.read().decode("utf-8", errors="replace")
        return {"status": response.status, "body": body}
    finally:
        connection.close()


def send_loop(log_path: Path, host: str, port: int, line_count: int, interval_seconds: float) -> None:
    print(f"Sending last {line_count} lines from {log_path} to http://{host}:{port}/log every {interval_seconds}s")
    while True:
        if not log_path.exists():
            print(f"[warn] log file not found: {log_path}")
            time.sleep(interval_seconds)
            continue

        lines = tail_lines(log_path, line_count)
        for line in lines:
            if not line.strip():
                continue
            try:
                result = post_log(host, port, line)
                print(f"[sent] status={result['status']} log={line}")
            except OSError as exc:
                print(f"[error] failed to post log: {exc}")

        time.sleep(interval_seconds)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Send VM logs to local MCP server over HTTP.")
    parser.add_argument("--host-ip", default="HOST_MACHINE_IP", help="Host machine IP address running mcp_server.py")
    parser.add_argument("--port", default=8001, type=int, help="MCP server port")
    parser.add_argument("--log-path", default="/var/log/auth.log", help="Source log file path")
    parser.add_argument("--lines", default=5, type=int, help="Number of lines to send each interval")
    parser.add_argument("--interval", default=10.0, type=float, help="Send interval in seconds")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    log_path = Path(args.log_path)
    send_loop(
        log_path=log_path,
        host=args.host_ip,
        port=args.port,
        line_count=max(1, args.lines),
        interval_seconds=max(1.0, args.interval),
    )


if __name__ == "__main__":
    main()
