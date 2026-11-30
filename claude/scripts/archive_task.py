#!/usr/bin/env python3
"""Archive a confirmed terminal task as a Markdown note."""

from __future__ import annotations

import argparse
import os
import re
import sys
from datetime import datetime
from pathlib import Path


def timestamp() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def safe_slug(title: str) -> str:
    value = re.sub(r"[^\w\u4e00-\u9fff.-]+", "-", title, flags=re.UNICODE).strip("-.")
    return value[:80] or "task-summary"


def workspace_from_log(log_path: Path) -> Path | None:
    try:
        lines = log_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    for line in lines:
        match = re.match(r"^- Workspace: `(.+)`$", line)
        if match and match.group(1) != "unknown":
            return Path(match.group(1)).expanduser()
    return None


def unique_destination(root: Path, title: str) -> Path:
    prefix = datetime.now().astimezone().strftime("%Y-%m-%d %H%M")
    slug = safe_slug(title)
    candidate = root / f"{prefix} {slug}.md"
    counter = 2
    while candidate.exists():
        candidate = root / f"{prefix} {slug} ({counter}).md"
        counter += 1
    return candidate


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--log", type=Path, required=True)
    parser.add_argument("--title", required=True)
    parser.add_argument("--status", choices=["completed", "blocked"], required=True)
    parser.add_argument("--session-id", required=True)
    parser.add_argument("--destination-root", type=Path)
    args = parser.parse_args()

    if not args.log.exists():
        raise SystemExit(f"planning log not found: {args.log}")

    summary = sys.stdin.read().strip()
    if not summary:
        raise SystemExit("summary text must be provided on stdin")

    destination_root = args.destination_root
    if destination_root is None:
        workspace = workspace_from_log(args.log)
        destination_root = (workspace or Path.cwd()) / "06 任务" / "10 agent tasks"
    destination_root = destination_root.expanduser().absolute()
    destination_root.mkdir(parents=True, exist_ok=True)
    destination = unique_destination(destination_root, args.title)

    log_text = args.log.read_text(encoding="utf-8").rstrip()
    note = f"""---
session_id: `{args.session_id}`
task_status: `{args.status}`
archived_at: `{timestamp()}`
source_log: `{args.log.absolute()}`
---

# {args.title}

{summary}

## Planning Log Snapshot

```markdown
{log_text}
```
"""
    temporary = destination.with_suffix(destination.suffix + ".tmp")
    temporary.write_text(note, encoding="utf-8")
    os.chmod(temporary, 0o600)
    temporary.replace(destination)
    print(destination)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
