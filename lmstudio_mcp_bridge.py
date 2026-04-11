from __future__ import annotations

import json
import os
from typing import Any

import requests

MCP_BASE_URL = os.getenv("MCP_BASE_URL", "http://localhost:8001")
LM_STUDIO_CHAT_URL = os.getenv("LM_STUDIO_CHAT_URL", "http://localhost:1234/v1/chat/completions")
LM_STUDIO_MODEL = os.getenv("LM_STUDIO_MODEL", "local-model")
REQUEST_TIMEOUT_SECONDS = float(os.getenv("BRIDGE_REQUEST_TIMEOUT_SECONDS", "20"))


def _fetch_mcp_tools() -> dict[str, str]:
    response = requests.get(f"{MCP_BASE_URL}/mcp/tools", timeout=REQUEST_TIMEOUT_SECONDS)
    response.raise_for_status()
    payload = response.json()
    tools = payload.get("tools", [])
    descriptions = payload.get("descriptions", {})

    if not isinstance(tools, list):
        raise RuntimeError("MCP /mcp/tools response is invalid: 'tools' must be a list.")

    tool_map: dict[str, str] = {}
    for tool_name in tools:
        if not isinstance(tool_name, str):
            continue
        description = descriptions.get(tool_name, f"MCP tool {tool_name}")
        tool_map[tool_name] = str(description)
    return tool_map


def _tool_parameters_schema(tool_name: str) -> dict[str, Any]:
    if tool_name == "analyze_log":
        return {
            "type": "object",
            "properties": {
                "log_text": {"type": "string", "description": "Raw security log line to analyze."}
            },
            "required": ["log_text"],
            "additionalProperties": False,
        }
    if tool_name == "block_ip":
        return {
            "type": "object",
            "properties": {
                "ip": {"type": "string", "description": "IPv4 or IPv6 address to block."},
                "severity": {"type": "string", "description": "Severity label such as HIGH or CRITICAL."},
                "dry_run": {"type": "boolean", "description": "Optional dry-run mode without execution."},
            },
            "required": ["ip"],
            "additionalProperties": False,
        }
    if tool_name == "send_alert":
        return {
            "type": "object",
            "properties": {
                "alert_data": {"type": "object", "description": "Structured alert payload."}
            },
            "required": ["alert_data"],
            "additionalProperties": True,
        }
    return {
        "type": "object",
        "properties": {},
        "additionalProperties": True,
    }


def _to_openai_tool_schema(tool_descriptions: dict[str, str]) -> list[dict[str, Any]]:
    tools = []
    for name, description in tool_descriptions.items():
        tools.append(
            {
                "type": "function",
                "function": {
                    "name": name,
                    "description": description,
                    "parameters": _tool_parameters_schema(name),
                },
            }
        )
    return tools


def _lmstudio_chat_completion(
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]],
    model_name: str,
) -> dict[str, Any]:
    payload = {
        "model": model_name,
        "messages": messages,
        "tools": tools,
        "tool_choice": "auto",
        "temperature": 0,
    }
    response = requests.post(LM_STUDIO_CHAT_URL, json=payload, timeout=REQUEST_TIMEOUT_SECONDS)
    response.raise_for_status()
    parsed = response.json()
    choices = parsed.get("choices", [])
    if not choices:
        raise RuntimeError("LM Studio returned no choices.")
    message = choices[0].get("message")
    if not isinstance(message, dict):
        raise RuntimeError("LM Studio returned an invalid message payload.")
    return message


def _safe_json_loads(raw_arguments: Any) -> dict[str, Any]:
    if isinstance(raw_arguments, dict):
        return raw_arguments
    if isinstance(raw_arguments, str):
        text = raw_arguments.strip()
        if not text:
            return {}
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            return {}
        return parsed if isinstance(parsed, dict) else {}
    return {}


def _call_mcp_tool(tool_name: str, args: dict[str, Any]) -> dict[str, Any]:
    payload = {
        "tool": tool_name,
        "args": args,
        "arguments": args,
    }
    response = requests.post(
        f"{MCP_BASE_URL}/mcp/call",
        json=payload,
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    body = response.json()
    if isinstance(body, dict) and "result" in body and isinstance(body["result"], dict):
        return body["result"]
    return body if isinstance(body, dict) else {"raw_result": body}


def run_llm_security_analysis(log_text: str) -> dict[str, Any]:
    if not str(log_text or "").strip():
        raise ValueError("log_text must not be empty.")

    tool_descriptions = _fetch_mcp_tools()
    openai_tools = _to_openai_tool_schema(tool_descriptions)

    messages: list[dict[str, Any]] = [
        {
            "role": "system",
            "content": (
                "You are an offline cybersecurity analyst. Use MCP tools to analyze logs, block malicious IPs "
                "for HIGH/CRITICAL threats, and send dashboard alerts. Then provide a concise final summary."
            ),
        },
        {
            "role": "user",
            "content": (
                "Analyze this security log and respond with the final decision.\n\n"
                f"Log: {log_text}"
            ),
        },
    ]

    analyze_result: dict[str, Any] | None = None
    final_model_response = ""

    for _ in range(8):
        assistant_message = _lmstudio_chat_completion(messages=messages, tools=openai_tools, model_name=LM_STUDIO_MODEL)
        tool_calls = assistant_message.get("tool_calls", [])

        if tool_calls:
            messages.append(
                {
                    "role": "assistant",
                    "content": assistant_message.get("content"),
                    "tool_calls": tool_calls,
                }
            )
            for tool_call in tool_calls:
                function_payload = tool_call.get("function", {}) if isinstance(tool_call, dict) else {}
                tool_name = str(function_payload.get("name", "")).strip()
                args = _safe_json_loads(function_payload.get("arguments"))
                if not tool_name:
                    continue
                tool_result = _call_mcp_tool(tool_name, args)
                if tool_name == "analyze_log":
                    analyze_result = tool_result

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.get("id", ""),
                        "name": tool_name,
                        "content": json.dumps(tool_result),
                    }
                )
            continue

        final_model_response = str(assistant_message.get("content", "") or "").strip()
        messages.append({"role": "assistant", "content": final_model_response})
        break
    else:
        raise RuntimeError("Exceeded maximum LM Studio tool-calling rounds without a final response.")

    if analyze_result is None:
        analyze_result = _call_mcp_tool("analyze_log", {"log_text": log_text})

    structured_output = {
        "category": analyze_result.get("category", "unknown"),
        "severity": analyze_result.get("severity", "LOW"),
        "ip": analyze_result.get("ip"),
        "explanation": analyze_result.get("explanation", ""),
        "solution": analyze_result.get("solution", ""),
    }

    print(f"category: {structured_output['category']}")
    print(f"severity: {structured_output['severity']}")
    print(f"ip: {structured_output['ip']}")
    print(f"explanation: {structured_output['explanation']}")
    print(f"solution: {structured_output['solution']}")

    if final_model_response:
        print(f"llm_response: {final_model_response}")

    return {
        **structured_output,
        "final_response": final_model_response,
    }


if __name__ == "__main__":
    sample = "Multiple SSH login failures from 10.10.2.41"
    run_llm_security_analysis(sample)
