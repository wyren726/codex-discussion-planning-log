#!/usr/bin/env python3
"""Claude Code lifecycle hook for a per-session discussion planning log."""

from __future__ import annotations

import json
import os
import re
import sys
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Iterator


ROOT = Path(os.environ.get("DISCUSSION_PLANNING_ROOT", "/var/tmp/claude-planning"))
if "DISCUSSION_PLANNING_REGISTRY" in os.environ:
    REGISTRY = Path(os.environ["DISCUSSION_PLANNING_REGISTRY"])
elif "DISCUSSION_PLANNING_ROOT" in os.environ:
    REGISTRY = ROOT / "session-locations.json"
else:
    REGISTRY = Path.home() / ".claude" / "discussion-planning-locations.json"
LOCK = REGISTRY.with_suffix(REGISTRY.suffix + ".lock")


def timestamp() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def safe_session_id(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", value).strip("-.")
    return cleaned or "unknown-session"


def default_log_path(session_id: str) -> Path:
    return ROOT / safe_session_id(session_id) / "discussion-log.md"


@contextmanager
def registry_lock() -> Iterator[None]:
    REGISTRY.parent.mkdir(parents=True, exist_ok=True)
    try:
        import fcntl

        with LOCK.open("a+", encoding="utf-8") as handle:
            os.chmod(LOCK, 0o600)
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            yield
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
    except ImportError:
        yield


def read_registry() -> dict[str, str]:
    try:
        value = json.loads(REGISTRY.read_text(encoding="utf-8")) if REGISTRY.exists() else {}
    except (OSError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, dict) else {}


def write_registry(value: dict[str, str]) -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    temporary = REGISTRY.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.chmod(temporary, 0o600)
    temporary.replace(REGISTRY)


def current_log_path(session_id: str) -> Path:
    with registry_lock():
        mapped = read_registry().get(session_id)
    return Path(mapped) if mapped else default_log_path(session_id)


def remember_log_path(session_id: str, path: Path) -> None:
    with registry_lock():
        registry = read_registry()
        registry[session_id] = str(path)
        write_registry(registry)


def make_template(session_id: str, path: Path, source: str | None, workspace: str | None) -> str:
    source_text = source or "unknown"
    workspace_text = workspace or "unknown"
    created = timestamp()
    return f"""# Discussion Planning Log

- Session ID: `{session_id}`
- Created: {created}
- Log path: `{path}`
- Overall status: `in_progress`
- Workspace: `{workspace_text}`

## Task State

- State: `casual`
- Summary status: `not_due`
- Archive status: `not_due`
- Last transition: {created} — `new` → `casual`

## Global Progress

- Current stage: session initialized
- Completed: none recorded
- In discussion: none recorded
- Blocked: none recorded
- Next step: capture the first substantive question

## Main Questions

No questions recorded yet.

## Divergence Branches

No divergence branches recorded yet.

## Event Log

- {created} — `SessionStart` source=`{source_text}`
"""


def ensure_log(
    session_id: str,
    path: Path,
    source: str | None = None,
    workspace: str | None = None,
) -> None:
    parent_existed = path.parent.exists()
    path.parent.mkdir(parents=True, exist_ok=True)
    if not parent_existed or path.parent.parent == ROOT:
        try:
            os.chmod(path.parent, 0o700)
        except PermissionError:
            pass
    if not path.exists() or path.stat().st_size == 0:
        path.write_text(make_template(session_id, path, source, workspace), encoding="utf-8")
    os.chmod(path, 0o600)


def append_event(path: Path, message: str) -> None:
    with path.open("a", encoding="utf-8") as handle:
        handle.write(f"\n- {timestamp()} — {message}\n")


def progress_snapshot(path: Path) -> str:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return "- Current stage: log unavailable"

    result: list[str] = []
    in_task_state = False
    inside = False
    for line in lines:
        if line == "## Task State":
            in_task_state = True
            continue
        if in_task_state and line.startswith("## "):
            in_task_state = False
        if in_task_state and line.startswith(
            ("- State:", "- Summary status:", "- Archive status:", "- Last transition:")
        ):
            result.append(line)
        if line == "## Global Progress":
            inside = True
            continue
        if inside and line.startswith("## "):
            break
        if inside and line.startswith(
            ("- Current stage:", "- Completed:", "- In discussion:", "- Blocked:", "- Next step:")
        ):
            result.append(line)
    return "\n".join(result) or "- Current stage: not yet summarized"


def read_event() -> dict:
    try:
        value = json.loads(sys.stdin.read() or "{}")
    except json.JSONDecodeError:
        return {}
    return value if isinstance(value, dict) else {}


def last_assistant_text(transcript_path: str) -> str:
    """Read the last non-empty assistant text block from a Claude transcript."""
    if not transcript_path:
        return ""
    path = Path(transcript_path)
    if not path.exists():
        return ""
    text = ""
    try:
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(record, dict) or record.get("type") != "assistant":
                    continue
                message = record.get("message")
                if not isinstance(message, dict):
                    continue
                content = message.get("content")
                if not isinstance(content, list):
                    continue
                block = "\n".join(
                    item.get("text", "")
                    for item in content
                    if isinstance(item, dict) and item.get("type") == "text"
                ).strip()
                if block:
                    text = block
    except OSError:
        return ""
    return text


def emit_context(event_name: str, context: str) -> None:
    print(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": event_name,
                    "additionalContext": context,
                }
            },
            ensure_ascii=False,
        )
    )


def main() -> int:
    event = read_event()
    event_name = str(event.get("hook_event_name") or "")
    session_id = str(event.get("session_id") or "")
    if not session_id:
        return 0

    path = current_log_path(session_id)

    if event_name == "SessionStart":
        was_initialized = path.exists() and path.stat().st_size > 0
        ensure_log(
            session_id,
            path,
            str(event.get("source") or "unknown"),
            str(event.get("cwd") or "unknown"),
        )
        if was_initialized:
            append_event(path, f"`SessionStart` source=`{event.get('source') or 'unknown'}`")
        remember_log_path(session_id, path)
        emit_context(
            event_name,
            "Discussion planning log is active. "
            f"Log path: {path}. "
            "Update questions, statuses, conclusions, divergence branches, and global progress before replying. "
            "End the reply with the path and a concise progress report.\n\n"
            "Current planning snapshot:\n" + progress_snapshot(path),
        )
        return 0

    if event_name == "UserPromptSubmit":
        ensure_log(session_id, path, workspace=str(event.get("cwd") or "unknown"))
        remember_log_path(session_id, path)
        emit_context(
            event_name,
            f"Planning log: {path}\n"
            "Before responding, write any changed question, status, decision, divergence, blocker, or next step. "
            "Preserve parent-child relations for divergence branches. "
            "When the next step is concrete and authorized, continue it or monitor it instead of asking for routine confirmation. "
            "Ask only when progress requires user input, approval, credentials, a scope decision, an irreversible action, or a real blocker.\n\n"
            "Current planning snapshot:\n" + progress_snapshot(path),
        )
        return 0

    if event_name == "Stop":
        ensure_log(session_id, path)
        if event.get("stop_hook_active"):
            print("{}")
            return 0
        message = str(event.get("last_assistant_message") or "")
        if not message:
            message = last_assistant_text(str(event.get("transcript_path") or ""))
        if "规划日志：" not in message or "当前进度：" not in message:
            print(
                json.dumps(
                    {
                        "decision": "block",
                        "reason": f"在回复末尾补充：规划日志：{path}；当前进度：简短概括当前问题和下一步。",
                    },
                    ensure_ascii=False,
                )
            )
        else:
            print("{}")
        return 0

    if event_name == "SessionEnd":
        if path.exists():
            append_event(path, f"`SessionEnd` reason=`{event.get('reason') or 'unknown'}`")
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
