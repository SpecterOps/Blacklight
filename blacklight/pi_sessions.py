"""Read Pi coding agent session trees.

Schema evidence: badlogic/pi-mono, packages/coding-agent/src/core/session-manager.ts
(``SessionHeader`` and ``SessionEntry``; current session format version 3) and
packages/ai/src/types.ts (``UserMessage``, ``AssistantMessage``, ``ToolResultMessage``).

A Pi session is one JSONL file. The first record is a ``{"type": "session"}``
header carrying the session id and working directory. Later records are tree
entries linked by ``id``/``parentId``. Every entry on every branch is reported,
so abandoned branches are still counted. Unknown entry and message types are
deliberately ignored.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .common import iter_jsonl


def is_pi_header(record: dict[str, Any]) -> bool:
    version = record.get("version")
    return (record.get("type") == "session"
            and isinstance(record.get("id"), str) and bool(record["id"])
            and isinstance(record.get("cwd"), str)
            and isinstance(record.get("timestamp"), str)
            and (version is None or (isinstance(version, int) and not isinstance(version, bool))))


def _fallback_session_id(path: Path) -> str:
    # Pi names session files "<timestamp>_<session id>.jsonl".
    stem = path.name.removesuffix(".jsonl")
    return stem.rsplit("_", 1)[-1] or stem


def _text_blocks(content: Any) -> list[str]:
    if isinstance(content, str):
        return [content]
    if not isinstance(content, list):
        return []
    return [
        block["text"] for block in content
        if isinstance(block, dict) and block.get("type") == "text" and isinstance(block.get("text"), str)
    ]


def _message_records(message: dict[str, Any]):
    role = message.get("role")
    content = message.get("content")
    if role == "user":
        for text in _text_blocks(content):
            yield "user", text
    elif role == "assistant":
        for text in _text_blocks(content):
            yield "assistant", text
        for block in content if isinstance(content, list) else []:
            if isinstance(block, dict) and block.get("type") == "toolCall":
                yield "tool", block.get("arguments", {})
    elif role == "toolResult":
        for text in _text_blocks(content):
            yield "tool", text
    elif role == "bashExecution":
        yield "tool", {"command": message.get("command", ""), "output": message.get("output", "")}
    elif role in {"system", "custom"}:
        texts = _text_blocks(content)
        # Pi system messages keep the prompt in named sections and often leave content empty.
        sections = message.get("sections") if role == "system" else None
        if isinstance(sections, dict):
            texts += [value for value in sections.values() if isinstance(value, str)]
        for text in texts:
            if text:
                yield "context", text
    elif role in {"branchSummary", "compactionSummary"} and isinstance(message.get("summary"), str):
        yield "context", message["summary"]


def iter_pi_records(path: Path):
    session_id = _fallback_session_id(path)
    for line, record, error in iter_jsonl(path):
        if error:
            yield line, record, error
            continue
        if not record:
            continue
        kind = record.get("type")
        base: dict[str, Any] = {"session_id": session_id}
        if isinstance(record.get("timestamp"), str):
            base["timestamp"] = record["timestamp"]
        if kind == "session" and is_pi_header(record):
            session_id = record["id"]
            yield line, {**base, "session_id": session_id, "role": "system", "cwd": record["cwd"]}, None
        elif kind == "session_info" and isinstance(record.get("name"), str) and record["name"]:
            yield line, {**base, "role": "system", "title": record["name"]}, None
        elif kind == "message" and isinstance(record.get("message"), dict):
            for role, content in _message_records(record["message"]):
                yield line, {**base, "role": role, "content": content}, None
        elif kind in {"compaction", "branch_summary"} and isinstance(record.get("summary"), str):
            yield line, {**base, "role": "context", "content": record["summary"]}, None
        elif kind == "custom_message":
            for text in _text_blocks(record.get("content")):
                yield line, {**base, "role": "context", "content": text}, None
