#!/usr/bin/env python3
"""Manage the current session planning log path and temporary cleanup."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
from pathlib import Path


ROOT = Path(os.environ.get("DISCUSSION_PLANNING_ROOT", "/var/tmp/claude-planning"))
if "DISCUSSION_PLANNING_REGISTRY" in os.environ:
    REGISTRY = Path(os.environ["DISCUSSION_PLANNING_REGISTRY"])
elif "DISCUSSION_PLANNING_ROOT" in os.environ:
    REGISTRY = ROOT / "session-locations.json"
else:
    REGISTRY = Path.home() / ".claude" / "discussion-planning-locations.json"


def safe_session_id(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", value).strip("-.")
    return cleaned or "unknown-session"


def auto_session_id() -> str:
    """Resolve the session ID from the most recently active Claude transcript."""
    projects = Path.home() / ".claude" / "projects"
    candidates: list[Path] = []
    if projects.exists():
        candidates = [p for p in projects.glob("*/*.jsonl") if p.is_file()]
    if not candidates:
        raise SystemExit("no Claude transcripts found; pass an explicit session ID")
    newest = max(candidates, key=lambda p: p.stat().st_mtime)
    return newest.stem


def resolve_session_id(value: str) -> str:
    return auto_session_id() if value == "auto" else value


def default_path(session_id: str) -> Path:
    return ROOT / safe_session_id(session_id) / "discussion-log.md"


def read_registry() -> dict[str, str]:
    try:
        value = json.loads(REGISTRY.read_text(encoding="utf-8")) if REGISTRY.exists() else {}
    except (OSError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, dict) else {}


def write_registry(value: dict[str, str]) -> None:
    REGISTRY.parent.mkdir(parents=True, exist_ok=True)
    temporary = REGISTRY.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.chmod(temporary, 0o600)
    temporary.replace(REGISTRY)


def current_path(session_id: str) -> Path:
    return Path(read_registry().get(session_id, str(default_path(session_id))))


def update_header(path: Path, new_path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    replacement = f"- Log path: `{new_path}`"
    updated, count = re.subn(r"^- Log path: `.*`$", replacement, text, count=1, flags=re.MULTILINE)
    if count == 0:
        updated = replacement + "\n" + text
    path.write_text(updated, encoding="utf-8")
    os.chmod(path, 0o600)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["init", "show", "move", "delete"])
    parser.add_argument("session_id", help="session ID, or 'auto' to resolve from the newest transcript")
    parser.add_argument("--destination", type=Path)
    args = parser.parse_args()

    session_id = resolve_session_id(args.session_id)
    registry = read_registry()
    current = current_path(session_id)

    if args.command == "show":
        print(current)
        return 0

    if args.command == "init":
        current.parent.mkdir(parents=True, exist_ok=True)
        current.touch(exist_ok=True)
        os.chmod(current.parent, 0o700)
        os.chmod(current, 0o600)
        registry[session_id] = str(current)
        write_registry(registry)
        print(current)
        return 0

    if args.command == "move":
        if args.destination is None:
            parser.error("move requires --destination")
        destination = args.destination
        if destination.suffix != ".md":
            destination = destination / "discussion-log.md"
        if not current.exists():
            raise SystemExit(f"log not found: {current}")
        if destination.exists():
            raise SystemExit(f"destination exists: {destination}")
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(current), str(destination))
        update_header(destination, destination)
        registry[session_id] = str(destination)
        write_registry(registry)
        print(destination)
        return 0

    if args.command == "delete":
        default_dir = (ROOT / safe_session_id(session_id)).resolve()
        current_resolved = current.resolve()
        if current_resolved.parent != default_dir:
            raise SystemExit("refusing to delete a log that was moved out of the default temporary directory")
        if current.exists():
            current.unlink()
        if default_dir.exists():
            default_dir.rmdir()
        registry.pop(session_id, None)
        write_registry(registry)
        print(f"deleted {default_dir}")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
