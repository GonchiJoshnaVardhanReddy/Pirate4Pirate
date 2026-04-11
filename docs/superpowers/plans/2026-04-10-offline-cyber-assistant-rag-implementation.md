# Offline Cybersecurity Assistant RAG Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a fully offline, deterministic tree-RAG cybersecurity assistant that routes attack logs by keyword, retrieves plain-language explanations/remediation from local knowledge, and exposes CLI/API/chat integration points.

**Architecture:** Keep the core pipeline small and deterministic: `router` classifies attack category from regex/keywords, `rag_engine` resolves knowledge from local JSON, and `main.py` orchestrates user-facing advice output. Integration modules in `scripts/` reuse the same core logic so monitoring, API, and chatbot behavior remain consistent.

**Tech Stack:** Python 3.10+, standard library (`re`, `json`, `pathlib`, `http.server`, `subprocess`, `unittest`), local JSON/CSV files.

---

## File Structure and Responsibilities

- `rag-system/router/attack_router.py` — deterministic keyword/regex routing to category folders.
- `rag-system/rag_engine/retrieve_attack_info.py` — local JSON knowledge lookup and fallback response.
- `rag-system/main.py` — pipeline entrypoint, sample logs, readable advice output.
- `rag-system/scripts/log_parser.py` — parse raw logs into normalized records.
- `rag-system/scripts/ip_blocker.py` — Windows/Linux firewall command builders and safe executors.
- `rag-system/scripts/monitor.py` — polling loop and event analysis hook.
- `rag-system/scripts/api_server.py` — local REST endpoint for dashboard integration.
- `rag-system/scripts/chatbot_interface.py` — offline CLI chatbot wrapper over pipeline.
- `rag-system/tests/test_*.py` — unit tests for every module.
- `rag-system/README.md` — local run/test usage updates.
- Remove: `rag-system/Dataset/router/attack_router.py`, `rag-system/Dataset/rag_engine/retrieve_attack_info.py`.

### Task 1: Build deterministic attack router

**Files:**
- Create: `rag-system/router/__init__.py`
- Create: `rag-system/router/attack_router.py`
- Test: `rag-system/tests/test_attack_router.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from router.attack_router import route_attack


class TestAttackRouter(unittest.TestCase):
    def test_route_attack_categories(self):
        self.assertEqual(route_attack("SQL injection attempt detected"), "web_attacks")
        self.assertEqual(route_attack("SSH brute login attempt from 10.0.0.8"), "authentication")
        self.assertEqual(route_attack("portscan sweep from unknown host"), "network_attacks")
        self.assertEqual(route_attack("botnet command-and-control beacon observed"), "malware")
        self.assertEqual(route_attack("harmless service startup log"), "unknown")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests/test_attack_router.py -v`  
Expected: FAIL with import/module errors.

- [ ] **Step 3: Write minimal implementation**

```python
import re

ATTACK_PATTERNS = {
    r"\bddos\b|\bdos\b|\bportscan\b": "network_attacks",
    r"\bssh\b|\bftp\b": "authentication",
    r"\bsql\b|\bxss\b|\bbrute\b": "web_attacks",
    r"\bbotnet\b|\bheartbleed\b": "malware",
}


def route_attack(log_text: str) -> str:
    text = (log_text or "").lower()
    for pattern, category in ATTACK_PATTERNS.items():
        if re.search(pattern, text):
            return category
    return "unknown"
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest tests/test_attack_router.py -v`  
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add router/__init__.py router/attack_router.py tests/test_attack_router.py
git commit -m "feat(router): add deterministic attack category routing"
```

### Task 2: Build knowledge retrieval engine with graceful fallback

**Files:**
- Create: `rag-system/rag_engine/__init__.py`
- Create: `rag-system/rag_engine/retrieve_attack_info.py`
- Test: `rag-system/tests/test_retrieve_attack_info.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from rag_engine.retrieve_attack_info import retrieve_attack_info


class TestRetrieveAttackInfo(unittest.TestCase):
    def test_retrieve_attack_info_known_and_unknown(self):
        known = retrieve_attack_info("SQL injection attempt detected from IP 192.168.1.10")
        self.assertTrue(known["scenario_description"])
        self.assertTrue(known["impact"])
        self.assertTrue(known["solution"])
        self.assertTrue(known["detection_method"])

        unknown = retrieve_attack_info("printer toner low warning")
        self.assertIn("No exact knowledge entry", unknown["scenario_description"])
        self.assertTrue(unknown["impact"])
        self.assertTrue(unknown["solution"])
        self.assertTrue(unknown["detection_method"])
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests/test_retrieve_attack_info.py -v`  
Expected: FAIL with import/module errors.

- [ ] **Step 3: Write minimal implementation**

```python
import json
from pathlib import Path

KNOWLEDGE_PATH = Path(__file__).resolve().parents[1] / "datasets" / "knowledge" / "attack_knowledge.json"
KEYWORDS = ["dos", "ddos", "portscan", "ssh", "ftp", "sql", "xss", "brute", "botnet", "heartbleed"]


def _fallback():
    return {
        "scenario_description": "No exact knowledge entry found for this log yet.",
        "impact": "Potential security risk should be reviewed by an administrator.",
        "solution": "Inspect related logs, isolate suspicious hosts, and apply security updates.",
        "detection_method": "Correlate firewall, auth, and web logs for repeated suspicious indicators.",
    }


def retrieve_attack_info(log_text: str):
    text = (log_text or "").lower()
    try:
        with KNOWLEDGE_PATH.open("r", encoding="utf-8") as f:
            entries = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return _fallback()

    for keyword in KEYWORDS:
        if keyword in text:
            for entry in entries:
                title = str(entry.get("title", "")).lower()
                attack_type = str(entry.get("attack_type", "")).lower()
                if keyword in title or keyword in attack_type:
                    return {
                        "scenario_description": entry.get("scenario_description", _fallback()["scenario_description"]),
                        "impact": entry.get("impact", _fallback()["impact"]),
                        "solution": entry.get("solution", _fallback()["solution"]),
                        "detection_method": entry.get("detection_method", _fallback()["detection_method"]),
                    }
    return _fallback()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest tests/test_retrieve_attack_info.py -v`  
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add rag_engine/__init__.py rag_engine/retrieve_attack_info.py tests/test_retrieve_attack_info.py
git commit -m "feat(rag_engine): add offline knowledge retrieval with fallback"
```

### Task 3: Implement main pipeline with readable advice output

**Files:**
- Modify: `rag-system/main.py`
- Test: `rag-system/tests/test_main_pipeline.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from main import analyze_log


class TestMainPipeline(unittest.TestCase):
    def test_analyze_log_output_structure(self):
        result = analyze_log("SQL injection attempt detected from IP 192.168.1.10")
        self.assertEqual(result["category"], "web_attacks")
        self.assertIn("scenario_description", result)
        self.assertIn("impact", result)
        self.assertIn("solution", result)
        self.assertIn("detection_method", result)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests/test_main_pipeline.py -v`  
Expected: FAIL because `analyze_log` does not exist.

- [ ] **Step 3: Write minimal implementation**

```python
from router.attack_router import route_attack
from rag_engine.retrieve_attack_info import retrieve_attack_info

EXAMPLE_LOGS = [
    "SQL injection attempt detected from IP 192.168.1.10",
    "Multiple brute login attempts over SSH from 10.10.2.41",
    "Portscan detected against internal subnet",
    "Normal backup completed successfully",
]


def analyze_log(log_text: str):
    category = route_attack(log_text)
    info = retrieve_attack_info(log_text)
    return {"category": category, **info}


def print_advice(log_text: str):
    result = analyze_log(log_text)
    print(f"Attack category detected: {result['category']}\n")
    print("Explanation:")
    print(result["scenario_description"])
    print("\nImpact:")
    print(result["impact"])
    print("\nSolution:")
    print(result["solution"])
    print("\nDetection Method:")
    print(result["detection_method"])


if __name__ == "__main__":
    for item in EXAMPLE_LOGS:
        print(f"\nLog: {item}")
        print_advice(item)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest tests/test_main_pipeline.py -v`  
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add main.py tests/test_main_pipeline.py
git commit -m "feat(main): add offline analysis pipeline and demo logs"
```

### Task 4: Add log parser for server log ingestion

**Files:**
- Create: `rag-system/scripts/__init__.py`
- Create: `rag-system/scripts/log_parser.py`
- Test: `rag-system/tests/test_log_parser.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from scripts.log_parser import parse_log_lines


class TestLogParser(unittest.TestCase):
    def test_parse_log_lines_filters_empty(self):
        rows = parse_log_lines(["SQL injection detected", "", "   ", "SSH brute force attempt"])
        self.assertEqual(
            rows,
            [{"raw": "SQL injection detected"}, {"raw": "SSH brute force attempt"}],
        )
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests/test_log_parser.py -v`  
Expected: FAIL with missing module/function.

- [ ] **Step 3: Write minimal implementation**

```python
from pathlib import Path


def parse_log_lines(lines):
    parsed = []
    for line in lines:
        text = str(line).strip()
        if text:
            parsed.append({"raw": text})
    return parsed


def parse_log_file(path: str):
    file_path = Path(path)
    with file_path.open("r", encoding="utf-8") as f:
        return parse_log_lines(f.readlines())
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest tests/test_log_parser.py -v`  
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add scripts/__init__.py scripts/log_parser.py tests/test_log_parser.py
git commit -m "feat(scripts): add offline log parser utilities"
```

### Task 5: Add cross-platform IP blocker adapter

**Files:**
- Create: `rag-system/scripts/ip_blocker.py`
- Test: `rag-system/tests/test_ip_blocker.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from scripts.ip_blocker import build_block_command


class TestIpBlocker(unittest.TestCase):
    def test_build_block_command_windows_and_linux(self):
        self.assertIn("netsh", build_block_command("1.2.3.4", platform_name="windows"))
        self.assertIn("iptables", build_block_command("1.2.3.4", platform_name="linux"))
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests/test_ip_blocker.py -v`  
Expected: FAIL with missing module/function.

- [ ] **Step 3: Write minimal implementation**

```python
import platform
import subprocess


def build_block_command(ip: str, platform_name: str | None = None) -> str:
    name = (platform_name or platform.system()).lower()
    if "windows" in name:
        return f'netsh advfirewall firewall add rule name="ROBIN Block {ip}" dir=in action=block remoteip={ip}'
    return f"iptables -A INPUT -s {ip} -j DROP"


def block_ip(ip: str, dry_run: bool = True):
    command = build_block_command(ip)
    if dry_run:
        return {"executed": False, "command": command}
    completed = subprocess.run(command, shell=True, capture_output=True, text=True)
    return {"executed": True, "command": command, "returncode": completed.returncode, "stderr": completed.stderr}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest tests/test_ip_blocker.py -v`  
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add scripts/ip_blocker.py tests/test_ip_blocker.py
git commit -m "feat(scripts): add windows/linux IP block command adapter"
```

### Task 6: Add real-time monitoring loop skeleton

**Files:**
- Create: `rag-system/scripts/monitor.py`
- Test: `rag-system/tests/test_monitor.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from scripts.monitor import analyze_log_event


class TestMonitor(unittest.TestCase):
    def test_analyze_log_event_uses_pipeline(self):
        result = analyze_log_event("xss payload observed in request")
        self.assertEqual(result["category"], "web_attacks")
        self.assertIn("solution", result)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests/test_monitor.py -v`  
Expected: FAIL with missing module/function.

- [ ] **Step 3: Write minimal implementation**

```python
import time
from main import analyze_log


def analyze_log_event(log_line: str):
    return analyze_log(log_line)


def monitor_loop(iterable_logs, interval_seconds: float = 1.0):
    for item in iterable_logs:
        yield analyze_log_event(item)
        time.sleep(interval_seconds)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest tests/test_monitor.py -v`  
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add scripts/monitor.py tests/test_monitor.py
git commit -m "feat(scripts): add real-time monitor loop skeleton"
```

### Task 7: Add local REST API endpoint for dashboard integration

**Files:**
- Create: `rag-system/scripts/api_server.py`
- Test: `rag-system/tests/test_api_server.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from scripts.api_server import analyze_payload


class TestApiServer(unittest.TestCase):
    def test_analyze_payload_contract(self):
        output = analyze_payload({"log": "Heartbleed TLS anomaly detected"})
        self.assertEqual(output["category"], "malware")
        self.assertIn("scenario_description", output)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests/test_api_server.py -v`  
Expected: FAIL with missing module/function.

- [ ] **Step 3: Write minimal implementation**

```python
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from main import analyze_log


def analyze_payload(payload: dict):
    log_text = str(payload.get("log", ""))
    return analyze_log(log_text)


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/analyze":
            self.send_response(404)
            self.end_headers()
            return
        body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
        payload = json.loads(body or b"{}")
        result = analyze_payload(payload)
        response = json.dumps(result).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()
        self.wfile.write(response)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest tests/test_api_server.py -v`  
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add scripts/api_server.py tests/test_api_server.py
git commit -m "feat(api): add local analyze endpoint contract"
```

### Task 8: Add offline chatbot interface and remove legacy router/retriever locations

**Files:**
- Create: `rag-system/scripts/chatbot_interface.py`
- Delete: `rag-system/Dataset/router/attack_router.py`
- Delete: `rag-system/Dataset/rag_engine/retrieve_attack_info.py`
- Modify: `rag-system/README.md`
- Test: `rag-system/tests/test_chatbot_interface.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from scripts.chatbot_interface import build_chat_response


class TestChatbotInterface(unittest.TestCase):
    def test_build_chat_response_has_plain_language_sections(self):
        text = build_chat_response("Potential SQL injection in /login endpoint")
        self.assertIn("Attack category detected:", text)
        self.assertIn("Explanation:", text)
        self.assertIn("Solution:", text)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests/test_chatbot_interface.py -v`  
Expected: FAIL with missing module/function.

- [ ] **Step 3: Write minimal implementation**

```python
from main import analyze_log


def build_chat_response(log_text: str) -> str:
    result = analyze_log(log_text)
    return (
        f"Attack category detected: {result['category']}\n\n"
        f"Explanation:\n{result['scenario_description']}\n\n"
        f"Impact:\n{result['impact']}\n\n"
        f"Solution:\n{result['solution']}\n\n"
        f"Detection Method:\n{result['detection_method']}"
    )


def run_chat():
    while True:
        user_input = input("log> ").strip()
        if user_input.lower() in {"exit", "quit"}:
            break
        print(build_chat_response(user_input))
```

- [ ] **Step 4: Run full test suite and verify it passes**

Run: `python -m unittest discover -s tests -v`  
Expected: PASS for all created unit tests.

- [ ] **Step 5: Commit**

```bash
git add scripts/chatbot_interface.py README.md tests/test_chatbot_interface.py Dataset/router/attack_router.py Dataset/rag_engine/retrieve_attack_info.py
git commit -m "feat(chatbot): add offline chat interface and retire legacy routing modules"
```

## Spec Coverage Check
- Deterministic routing keywords/folders: Task 1
- Knowledge lookup fields (`scenario_description`, `impact`, `solution`, `detection_method`): Task 2
- Main execution flow and example logs: Task 3
- Missing-entry graceful handling: Tasks 2 and 3
- Log parser, IP blocker, monitoring loop, REST API, chatbot components: Tasks 4-8
- Windows compatibility and offline constraints: Tasks 5 and 7 (command/server adapters), all tasks use stdlib only
- Legacy path realignment to requested structure: Task 8
