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
