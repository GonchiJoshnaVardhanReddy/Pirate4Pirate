# Offline Tree-RAG Cybersecurity Assistant

This project is an **offline, deterministic tree-RAG pipeline** for security log analysis.
It uses local keyword routing + local JSON knowledge lookup only.

**No cloud APIs, no embeddings service, and no vector database are required.**

## Run the main demo
```bash
python main.py
```

## Run tests (unittest discover)
```bash
python -m unittest discover -v
```

## Run the local API script
```bash
python -m scripts.api_server
```
Default endpoint:
- `POST http://127.0.0.1:8000/analyze`
- JSON body: `{"log": "SQL injection attempt detected"}`

## Run the offline chatbot script
```bash
python -m scripts.chatbot_interface
```
Type `exit` or `quit` to stop.

## Run the MCP-compatible cybersecurity server
```bash
python mcp_server.py
```
Default endpoint:
- `POST http://127.0.0.1:8001/log`
- JSON body: `{"log": "Multiple brute login attempts over SSH from 10.10.2.41"}`

MCP-style tool endpoints:
- `GET /mcp/tools` to list available tools
- `POST /mcp/call` with:
  - `{"tool": "analyze_log", "arguments": {"log_text": "..."}}`
  - `{"tool": "block_ip", "arguments": {"ip": "10.10.2.41", "severity": "HIGH"}}`
  - `{"tool": "send_alert", "arguments": {"alert_data": {...}}}`

Environment options:
- `MCP_SERVER_HOST` (default `0.0.0.0`)
- `MCP_SERVER_PORT` (default `8001`)
- `DASHBOARD_ALERT_ENDPOINT` (default `http://127.0.0.1:8000/alerts`)
- `MCP_BLOCK_DRY_RUN` (default `false`)

## VM log sender (Ubuntu/Kali)
```bash
python -m scripts.log_sender --host-ip HOST_MACHINE_IP --port 8001 --log-path /var/log/auth.log --lines 5 --interval 10
```
This script reads the last 5 lines from `auth.log` every 10 seconds and POSTs each line to `/log`.
