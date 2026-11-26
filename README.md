# Codex Discussion Planning Log

`discussion-planning-log` keeps a visible planning state for a Codex session.
It records main questions, divergence branches, statuses, conclusions, global
progress, terminal summaries, and confirmed task archives.

## What it does

- Creates `/var/tmp/codex-planning/<session-id>/discussion-log.md` at session start.
- Restores the same log after resume, clear, fork, or context compaction.
- Injects a compact progress snapshot before each user turn.
- Records divergence as first-class child questions with parent links.
- Emits full task summaries only at terminal states or on an explicit summary request.
- Asks about archiving only after a terminal summary.
- Archives confirmed tasks as Markdown notes under `06 任务/10 agent tasks/`.
- Supports moving the active log to a user-selected path without losing session mapping.

## Install

```bash
git clone https://github.com/wyren726/codex-discussion-planning-log.git \
  "${CODEX_HOME:-$HOME/.codex}/skills/discussion-planning-log"
```

The skill can work as a first-turn fallback by itself. For automatic session
initialization and compaction recovery, register the lifecycle handlers from
[`references/hook-registration.md`](references/hook-registration.md) in the
user's existing `hooks.json`.

The default configuration uses `SessionStart`, `UserPromptSubmit`, and
`SessionEnd`. The optional `Stop` hook is intentionally separate because it
can request an extra continuation when a reply is missing its planning footer.

## Files

- [`SKILL.md`](SKILL.md) contains the workflow rules.
- [`references/log-format.md`](references/log-format.md) defines the Markdown structure.
- [`references/task-lifecycle.md`](references/task-lifecycle.md) defines task states, summary triggers, and archive behavior.
- [`references/hook-registration.md`](references/hook-registration.md) shows hook registration.
- [`scripts/planning_log_hook.py`](scripts/planning_log_hook.py) handles lifecycle events.
- [`scripts/planning_log_ctl.py`](scripts/planning_log_ctl.py) moves and cleans temporary logs.
- [`scripts/archive_task.py`](scripts/archive_task.py) writes a confirmed terminal task archive.

## Local validation

```bash
python3 /path/to/skill-creator/scripts/quick_validate.py .
python3 -m py_compile scripts/*.py
```

The scripts use only the Python standard library.
