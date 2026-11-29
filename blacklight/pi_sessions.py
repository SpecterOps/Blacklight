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

import json
import re
from pathlib import Path
from typing import Any

from .common import iter_jsonl


# Pi 1.7.0 config.js: getAgentDir() / ENV_SESSION_DIR, resolved by normalizePath in utils/paths.js.
PI_AGENT_DIR_ENV = "PI_CODING_AGENT_DIR"
PI_SESSION_DIR_ENV = "PI_CODING_AGENT_SESSION_DIR"
_MAX_PI_SETTINGS_BYTES = 1024 * 1024
_WINDOWS_SHELL_DRIVE = re.compile(r"^/(?:mnt/|cygdrive/)?([a-z])(?:/(.*))?$", re.IGNORECASE | re.DOTALL)


def _percent_decode(text: str, windows: bool) -> str | None:
    """decodeURIComponent for a file URL path; None where fileURLToPath would throw."""
    out: list[str] = []
    data = bytearray()
    index = 0
    while index < len(text):
        if text[index] != "%":
            if data:
                return None
            out.append(text[index])
            index += 1
            continue
        pair = text[index + 1:index + 3]
        if len(pair) != 2 or any(c not in "0123456789abcdefABCDEF" for c in pair):
            return None
        data.append(int(pair, 16))
        index += 3
        try:
            decoded = data.decode("utf-8")
        except UnicodeDecodeError as exc:
            if exc.reason == "unexpected end of data" and len(data) < 4:
                continue
            return None
        if decoded in ("\0", "/") or (windows and decoded == "\\"):
            return None
        out.append(decoded)
        data.clear()
    return None if data else "".join(out)


def _file_url_to_path(rest: str, windows: bool) -> str | None:
    for stop in ("?", "#"):
        rest = rest.split(stop, 1)[0]
    host, slash, path = rest.partition("/")
    path = slash + path
    drive_in_host = len(host) == 2 and host[0].isascii() and host[0].isalpha() and host[1] in ":|"
    if drive_in_host:
        path, host = "/" + host + path, ""
    host = "".join(chr(ord(c) + 32) if "A" <= c <= "Z" else c for c in host)  # URL hosts are lowercased
    if host == "localhost":
        host = ""
    if host and not windows:
        return None
    if not path:
        path = "/"
    decoded = _percent_decode(path, windows)
    if decoded is None:
        return None
    if not windows:
        return decoded
    decoded = decoded.replace("/", "\\")
    if host:
        return "\\\\" + host + decoded
    if len(decoded) < 3 or not (decoded[1].isascii() and decoded[1].isalpha()) or decoded[2] not in ":|":
        return None
    return decoded[1] + ":" + decoded[3:]


def _is_absolute(path: str, windows: bool) -> bool:
    if not windows:
        return path.startswith("/")
    return path[:1] in ("\\", "/") or (
        len(path) >= 3 and path[0].isascii() and path[0].isalpha() and path[1] == ":" and path[2] in "\/")


def normalize_pi_env_root(value: str, home: str, *, windows: bool) -> str | None:
    """Resolve a Pi directory override as Pi does, or None if it needs Pi's working directory.

    Same rules as bl_normalize_pi_env_root(_w) in Scout: Windows shell drive paths,
    then "~", then file:// URLs. Relative results are not guessed.
    """
    if not value:
        return None
    result = value
    match = _WINDOWS_SHELL_DRIVE.match(value) if windows and "\\" not in value and not value.startswith("//") else None
    if match:
        result = match.group(1).upper() + ":\\" + (match.group(2) or "").replace("/", "\\")
    elif value[0] == "~" and (len(value) == 1 or value[1] == "/" or (windows and value[1] == "\\")):
        if not home:
            return None
        result = home
        if len(value) > 2:
            rest = value[2:].replace("/", "\\") if windows else value[2:]
            result += ("" if home[-1] in "/\\" else ("\\" if windows else "/")) + rest
    elif value.startswith("file://"):
        result = _file_url_to_path(value[7:], windows)
        if result is None:
            return None
    return result if _is_absolute(result, windows) else None


def pi_settings_session_dir(settings_path: Path) -> str | None:
    """Return the raw ``sessionDir`` string from a Pi settings.json, reading nothing else."""
    try:
        if settings_path.is_symlink() or not settings_path.is_file():
            return None
        with settings_path.open("rb") as stream:
            raw = stream.read(_MAX_PI_SETTINGS_BYTES + 1)
        if len(raw) > _MAX_PI_SETTINGS_BYTES:
            return None
        document = json.loads(raw.decode("utf-8-sig"))
    except (OSError, ValueError, UnicodeError):
        return None
    value = document.get("sessionDir") if isinstance(document, dict) else None
    return value if isinstance(value, str) and value else None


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
