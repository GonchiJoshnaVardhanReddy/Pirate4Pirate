# Offline Cybersecurity Assistant RAG Design

## Problem and Goal
Small businesses need a local cybersecurity assistant that can analyze logs and explain threats in plain language without cloud dependencies.  
This design implements a deterministic, tree-structured RAG pipeline that routes logs by attack keyword and retrieves explanation + remediation from local JSON knowledge.

## Scope
- In scope:
  - Deterministic attack router
  - Local knowledge retrieval
  - Offline CLI main pipeline demo with sample logs
  - Missing-entry graceful handling
  - Target directory alignment:
    - `router/attack_router.py`
    - `rag_engine/retrieve_attack_info.py`
    - `scripts/log_parser.py`
    - `scripts/ip_blocker.py`
    - `scripts/monitor.py`
    - `scripts/api_server.py`
    - `scripts/chatbot_interface.py`
  - Remove legacy `Dataset/router` and `Dataset/rag_engine` modules
- Out of scope (for this phase):
  - Vector databases
  - Cloud APIs
  - GPU-heavy model pipelines

## Architecture
### 1) Router Layer (`router/attack_router.py`)
- Detects attack category from log text using keyword/regex map:
  - `dos`, `ddos`, `portscan` -> `network_attacks`
  - `ssh`, `ftp` -> `authentication`
  - `sql`, `xss`, `brute` -> `web_attacks`
  - `botnet`, `heartbleed` -> `malware`
- Returns:
  - `category` folder name
  - canonical keyword match
  - `unknown` when no deterministic match exists

### 2) Retrieval Layer (`rag_engine/retrieve_attack_info.py`)
- Loads local knowledge file:
  - `datasets/knowledge/attack_knowledge.json`
- Matches canonical attack keyword against title/content fields.
- Returns normalized response with:
  - `scenario_description`
  - `impact`
  - `solution`
  - `detection_method`
- If missing:
  - returns safe fallback explanation + generic containment advice
  - never crashes caller

### 3) Orchestration Layer (`main.py`)
- Accepts input log string and demo sample logs.
- Pipeline:
  1. detect attack category
  2. select dataset branch
  3. retrieve knowledge
  4. output plain-language guidance
- Prints clear sections:
  - Attack category detected
  - Explanation
  - Impact
  - Solution
  - Detection method

### 4) Integration Modules (`scripts/`)
- `log_parser.py`: read line-based logs and normalize entries
- `ip_blocker.py`: build Windows/Linux block command adapters (safe no-op mode by default)
- `monitor.py`: local real-time monitoring loop skeleton
- `api_server.py`: local REST endpoint skeleton for dashboard
- `chatbot_interface.py`: local CLI chatbot using same router+retriever

## Data Flow
`log input -> deterministic keyword/regex detection -> category folder route -> knowledge lookup -> explanation + remediation -> dashboard/chatbot output`

## Error Handling
- Missing knowledge file -> user-friendly fallback response
- JSON decode errors -> fallback response with diagnostics-safe message
- Unknown attack -> category `unknown` + generic mitigation guidance
- Empty log line -> ignore or return "no actionable signal" response

## Determinism and Offline Constraints
- No embeddings, no ANN index, no vector DB
- No cloud dependencies
- Rule-based routing only
- Low-memory processing suitable for ~8GB RAM laptops

## Windows Compatibility
- Use `pathlib` for all file paths
- Keep command adapters explicit for Windows firewall and Linux iptables
- Avoid shell-specific assumptions in core modules

## Testing and Demo Strategy
- `main.py` includes example logs:
  - SQL injection attempt
  - brute-force login attempt
  - port scan
  - unknown benign/unclear line
- Validate:
  - expected category resolution
  - expected knowledge retrieval or graceful fallback
  - readable plain-language output formatting

## Implementation Notes
- Keep modules small and single-purpose.
- Use relative imports within package layout.
- Preserve existing dataset JSON files; exclude large CSV behavior remains unchanged.
