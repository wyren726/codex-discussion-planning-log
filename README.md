# Discussion Planning Log

`discussion-planning-log` keeps a visible planning state for an agent session.
It records main questions, divergence branches, statuses, conclusions, global
progress, terminal summaries, and confirmed task archives. The repository
ships two harness adaptations that share the same log format and workflow:

- Repository root: the original **Codex** skill.
- [`claude/`](claude/): the **Claude Code** adaptation.

## What it does

- Creates `/var/tmp/codex-planning/<session-id>/discussion-log.md` on Codex
  and `/var/tmp/claude-planning/<session-id>/discussion-log.md` on Claude Code.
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

## Claude Code install

```bash
git clone https://github.com/wyren726/codex-discussion-planning-log.git
cp -R codex-discussion-planning-log/claude/ \
  "$HOME/.claude/skills/discussion-planning-log"
```

Differences from the Codex adaptation:

- Default log root is `/var/tmp/claude-planning`, and the session-to-path
  registry lives at `~/.claude/discussion-planning-locations.json`.
- Lifecycle handlers register in `~/.claude/settings.json` instead of
  `hooks.json`; see
  [`claude/references/hook-registration.md`](claude/references/hook-registration.md).
- The `Stop` handler reads the last assistant message from `transcript_path`
  because Claude Code does not pass `last_assistant_message`.
- `scripts/planning_log_ctl.py` accepts `auto` as the session ID and resolves
  it from the newest active transcript, which covers sessions without hooks.
- No `agents/openai.yaml`; Claude Code discovers the skill from `SKILL.md`.

## Files

- [`SKILL.md`](SKILL.md) contains the workflow rules.
- [`references/log-format.md`](references/log-format.md) defines the Markdown structure.
- [`references/task-lifecycle.md`](references/task-lifecycle.md) defines task states, summary triggers, and archive behavior.
- [`references/hook-registration.md`](references/hook-registration.md) shows hook registration.
- [`scripts/planning_log_hook.py`](scripts/planning_log_hook.py) handles lifecycle events.
- [`scripts/planning_log_ctl.py`](scripts/planning_log_ctl.py) moves and cleans temporary logs.
- [`scripts/archive_task.py`](scripts/archive_task.py) writes a confirmed terminal task archive.

### Claude Code adaptation

- [`claude/SKILL.md`](claude/SKILL.md) contains the same workflow rules adapted to Claude Code.
- [`claude/references/`](claude/references/) mirrors the references with Claude-specific hook registration.
- [`claude/scripts/`](claude/scripts/) mirrors the scripts with Claude paths and transcript-based `Stop` support.

## Local validation

```bash
python3 /path/to/skill-creator/scripts/quick_validate.py .
python3 -m py_compile scripts/*.py
```

The scripts use only the Python standard library.
