# 🛡️ R.O.B.I.N — Real-time Offline Breach Intelligence Network

**Tagline:** *AI-powered cyber defense for teams without a dedicated SOC.*

R.O.B.I.N is a hackathon-ready, offline-first cybersecurity assistant that turns raw security logs into clear, actionable incident guidance. It helps small businesses detect threats, understand risk in plain language, auto-block attacker IPs, and monitor everything from a clean dashboard.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Next.js](https://img.shields.io/badge/Next.js-14-black)
![Offline%20AI](https://img.shields.io/badge/Offline-AI-green)
![Cybersecurity](https://img.shields.io/badge/Domain-Cybersecurity-red)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## 1. 🚀 Project Title Section

**Project:** R.O.B.I.N — Real-time Offline Breach Intelligence Network  
**Category:** AI + Cybersecurity + Offline Edge Monitoring  
**Who it is for:** Hackathon judges, developers, cybersecurity beginners, and small business owners.

R.O.B.I.N combines local log analysis, deterministic threat routing, and offline AI explanations to reduce “time-to-understand” during incidents. Instead of forcing users through enterprise-grade complexity, it provides fast, readable insights and immediate containment options.

---

## 2. ⚠️ Problem Statement

Small businesses are increasingly targeted, but most do not have a full cybersecurity team. Enterprise security tools are often expensive, cloud-tied, and difficult for non-specialists to operate.

That creates a dangerous gap: attacks happen in real time, while response is delayed by tooling complexity, cost, and lack of expertise. Teams need something practical, affordable, and easy to understand.

---

## 3. ✅ Solution Overview

R.O.B.I.N is an **offline AI cybersecurity assistant** designed to close this gap. It:

- Monitors incoming logs
- Detects suspicious behavior patterns
- Explains threats in plain language
- Assigns severity levels
- Automatically blocks attacker IPs for high-risk events
- Sends structured alerts to a dashboard
- Runs locally without cloud dependency

The result is a privacy-first, low-cost defense workflow that is usable by both technical and non-technical operators.

---

## 4. 🔑 Key Features

- Offline LLM threat analysis (LM Studio / Ollama ready)
- Real-time log monitoring pipeline
- Automatic IP blocking for high-severity events
- Dashboard alert delivery and incident visibility
- Live Alerts page with near real-time updates
- IP block/unblock control panel
- Tree-structured RAG knowledge system (vectorless retrieval)
- Designed to run on low-resource hardware

---

## 5. 🏗️ System Architecture

R.O.B.I.N uses a layered local pipeline where each stage has one clear job.

```text
Attacker VM
   │
   ▼
Target VM Logs
   │
   ▼
Log Sender
   │
   ▼
MCP Server
   │
   ▼
RAG Engine
   │
   ▼
Severity Policy
   │
   ▼
IP Blocker
   │
   ▼
Alerts API
   │
   ▼
Dashboard UI
```

This architecture keeps threat detection local, deterministic, and explainable.

---

## 6. 🧰 Tech Stack

| Layer | Technologies |
|---|---|
| **Frontend** | Next.js, React, TailwindCSS |
| **Backend** | Python, **FastAPI** (detected in `backend/app/main.py`) |
| **AI Layer** | Local LLM via LM Studio or Ollama, tree-based RAG (vectorless retrieval) |
| **Security Engine** | Regex/keyword routing, rule-based severity engine, firewall automation scripts |
| **Infrastructure** | VirtualBox lab environment, Kali Linux attacker/target simulation setup |

---

## 7. 📁 Folder Structure

```text
R.O.B.I.N/
├── backend/                  # Core API service and backend security/business routes (FastAPI)
├── frontend/                 # Next.js dashboard UI (alerts, reports, live views, controls)
├── rag-system/               # Offline detection + MCP tools + local alert pipeline
│   ├── datasets/             # Knowledge data used by the RAG lookup layer
│   ├── decision_engine/      # Severity policy logic
│   ├── rag_engine/           # Attack retrieval and explanation engine
│   ├── scripts/              # API server, log sender, helpers, firewall automation
│   ├── tools/                # MCP-callable tools (analyze_log, block_ip, alert, unblock_ip)
│   ├── mcp_server.py         # MCP-compatible server entrypoint
│   └── lmstudio_mcp_bridge.py# LM Studio tool-calling bridge
└── docs/                     # Project notes and planning artifacts
```

---

## 8. 🔄 How It Works (Execution Flow)

1. Logs are collected from monitored systems.
2. Logs are parsed and routed by attack keywords/patterns.
3. The detection layer classifies the likely threat category.
4. The RAG engine matches log context to local cybersecurity knowledge.
5. A severity policy assigns risk level (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`).
6. A structured alert object is generated for the dashboard.
7. If severity is high enough, attacker IP blocking is triggered automatically.
8. The dashboard updates so operators can review, explain, and act.

This flow is intentionally simple and transparent so beginners can understand what is happening and why.

---

## 9. 🛠️ Installation Guide

### Prerequisites

| Requirement | Recommended Version |
|---|---|
| Python | 3.10+ |
| Node.js | 18+ |
| npm | 9+ |
| LM Studio (or Ollama) | Latest |
| VirtualBox (optional) | Latest stable |

### Backend Setup

```bash
cd backend
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
# source .venv/bin/activate
pip install -r requirements.txt
```

### Frontend Setup

```bash
cd frontend
npm install
```

### Run MCP Server (Detection + Tool Calling)

```bash
cd rag-system
python mcp_server.py
```

### Run Alerts API Server

```bash
cd rag-system
python -m scripts.api_server
```

### Run Dashboard

```bash
cd frontend
npm run dev
```

Optional backend API service:

```bash
cd backend
python -m app.main
```

---

## 10. 🎬 Demo Instructions

> Use only in an authorized lab environment.

1. Start services:
   - `python -m scripts.api_server`
   - `python mcp_server.py`
   - `npm run dev` (frontend)
2. From a VM or test host, run the log sender:
   - `python -m scripts.log_sender --host-ip <HOST_IP> --port 8001 --log-path /var/log/auth.log --lines 5 --interval 10`
3. Simulate an SSH brute-force style event in your lab.
4. Watch incoming alerts in:
   - Dashboard page
   - Live Alerts page
5. Open IP Block page and verify block action.
6. Trigger unblock action and confirm state update in UI.

---

## 11. 📣 Example Alert Output

```json
{
  "severity": "HIGH",
  "category": "authentication",
  "source_ip": "10.10.2.41",
  "blocked": true,
  "timestamp": "2026-04-11T03:00:00Z"
}
```

---

## 12. 🖼️ Screenshots (Placeholders)

### Dashboard View
<!-- Add screenshot here -->

### Live Alerts View
<!-- Add screenshot here -->

### IP Block Control Panel
<!-- Add screenshot here -->

---

## 13. 🔭 Future Improvements

- Email/SMS alert notifications
- Slack or Microsoft Teams integration
- Windows Defender / Sysmon log connectors
- Automatic patch and hardening suggestions
- Multi-host monitoring and tenancy support
- Model fine-tuning for domain-specific incident response

---

## 14. 🌍 Why This Project Matters

R.O.B.I.N helps democratize cybersecurity by giving smaller organizations practical defensive tooling they can actually deploy. Its offline-first design protects privacy and reduces cloud dependency, which is critical for regulated or bandwidth-constrained environments.

Most importantly, it lowers the skill barrier: users get understandable explanations and guided actions instead of raw technical noise. That makes cybersecurity response faster, cheaper, and more inclusive.

---

## 15. 📜 License

This project is released under the **MIT License** (placeholder).  
Add full license text in a `LICENSE` file before production release.

---

## 16. 👥 Contributors

- **Team Lead:** _[Name Placeholder]_
- **Backend/AI:** _[Name Placeholder]_
- **Frontend/UI:** _[Name Placeholder]_
- **Security Research:** _[Name Placeholder]_
