---
name: discussion-planning-log
description: >-
  Maintain a per-session discussion planning log with questions, decisions,
  divergence branches, global progress, path migration, and temporary-log
  cleanup. Use for sessions that should preserve a visible planning state
  across turns or after context compaction.
---

# Discussion Planning Log

Maintain a human-readable Markdown planning log for the active Claude Code
session. The log is a working state file, not a transcript. Keep it concise
enough to read at a glance while preserving the decisions and branches that
explain the current plan.

## Activation and storage

- When the lifecycle hook is active, use the log path it injects as context.
  Do not derive a second path from memory.
- Without a lifecycle hook, initialize the log during the first assistant turn
  before substantive work with
  `python3 scripts/planning_log_ctl.py init auto`, which resolves the session
  ID from the newest active transcript. Treat this as a fallback because a
  skill alone cannot guarantee pre-turn execution.
- The default path is `/var/tmp/claude-planning/<session-id>/discussion-log.md`.
  Create the directory with mode `700` and the file with mode `600`.
- Keep a session-to-path registry at
  `~/.claude/discussion-planning-locations.json` so a user-requested move
  continues to work after `SessionStart`, `UserPromptSubmit`, or compaction.
- Use the bundled `scripts/planning_log_ctl.py` for initialization, moving, and
  deletion. Never overwrite an existing destination silently.

Read [references/log-format.md](references/log-format.md) when creating or
repairing the document structure. Read
[references/hook-registration.md](references/hook-registration.md) only when
installing or reviewing lifecycle hook configuration.
Read [references/task-lifecycle.md](references/task-lifecycle.md) when deciding
whether to emit a full task summary or archive a completed task.

## Session lifecycle

The hook handles mechanical lifecycle work.

- `SessionStart` on `startup`, `resume`, `clear`, or `compact` creates or
  reopens the log and injects a compact progress snapshot.
- `UserPromptSubmit` injects the current path and snapshot before each user
  turn. It does not replace the agent's responsibility to write decisions.
- `SessionEnd` appends a lifecycle event. It does not delete a log.
- The `Stop` hook is supported by the script but not registered by default. If
  enabled later, it checks the last assistant message in the transcript for
  the reply footer and must stop after one continuation by honoring
  `stop_hook_active`.

If a hook fails, continue the user task and repair the log with the control
script. Do not claim that a hook is active merely because its script exists.

## Autonomous continuation

Treat `Global Progress → Next step` as an executable plan. When it is concrete
and already authorized, continue it in the active turn instead of asking whether
to proceed.

- `continue` means perform the next safe action immediately.
- `monitor` means check the started process or condition until its completion
  condition, a reasonable polling limit, or a real blocker is reached.
- `awaiting_user` means the next useful action depends on missing information,
  explicit approval, credentials, a scope choice, an irreversible action, or an
  external side effect beyond current authorization.
- `blocked` means a technical dependency prevents useful progress after the
  available diagnostic steps have been attempted.

Before changing a task to `awaiting_user`, complete any safe diagnostic,
verification, or cleanup step that can advance it. Record the concrete next
action, continuation condition, and stop reason in the log when they change.
Hooks provide lifecycle context and do not create background execution after a
reply has ended. Long-running work must either be monitored during the active
turn or record the condition for the next authorized check.

## Turn protocol

Before composing each reply:

1. Read the current log or the compact snapshot supplied by the hook.
2. Identify changes in questions, statuses, conclusions, branches, blockers,
   or the next step.
3. Write those changes to the log before replying. Do not batch important
   decisions for a later turn.
4. Update `Global Progress` whenever the active question, overall stage,
   completion, blocker, or next step changes.
5. End the reply with the path and a short current-progress report.

When a turn has no planning change, do not invent an event. Keep the footer and
report that the planning state is unchanged.

## Task completion and archiving

Treat task completion as a state transition, not as a property of every reply.
Use `casual`, `scoping`, `in_progress`, `awaiting_user`, `completed`, and
`blocked` for the task state. Keep the state in the log and update it when the
conversation changes phase.

- Casual conversation, clarification, capability tests, and progress updates
  do not trigger a full summary.
- Emit the full summary only when a substantive task reaches `completed`, when
  the user accepts a `blocked` conclusion, or when the user explicitly asks
  for a summary or retrospective.
- For multi-round diagnosis, require the evidence and user confirmation rules
  in [references/task-lifecycle.md](references/task-lifecycle.md) before
  treating the task as terminal.
- After a terminal summary, ask whether to archive the task. Do not ask about
  archiving on ordinary replies or while the task is still active.
- Archive only after the user confirms. Use
  `scripts/archive_task.py` and include the session ID, summary, source log
  path, task state, and a copy of the planning log snapshot.
- If the user declines or defers archiving, record that response in the log and
  continue reporting the current log path.

## Question and divergence model

Use stable identifiers for the life of the session.

- Main questions use `Q1`, `Q2`, and so on.
- A divergence branch uses `D1`, `D2`, and so on. It is a first-class child
  question, not a note attached only to the parent.
- Every item records its status, parent, initial question, discussion summary,
  candidate options when relevant, conclusion, open issues, and last update.
- A divergence item also records its trigger, why the discussion diverged,
  the divergence path, and the condition for returning to the parent.
- Preserve the parent's current status when creating a branch. Mark the branch
  as `open` or `discussing` until it has its own conclusion.
- When a branch is resolved, record the conclusion and update the parent's
  `Return-to-parent status`.

Use only these item statuses unless the user asks for another vocabulary.

`open`, `discussing`, `decided`, `deferred`, `blocked`, `reopened`

Do not mark a question `decided` when the conversation only produced a
candidate. Record the candidate and keep the question `discussing`.

## Path changes and cleanup

If the user names a new file or directory, move the current log with the
control script, update the path field inside the document, update the registry,
and use the new path immediately. Do not copy and leave two active logs.

When the task reaches a genuine solution or a stable handoff, check whether
the active log is still under `/var/tmp/claude-planning`. If it is, ask whether
to delete this session's temporary log, move it to a specified location, or
keep it temporarily. Do not delete it without the user's choice. Only delete
the current session's default temporary directory.

## Reply footer

Use this compact footer on every active-session reply.

```text
规划日志：<current path>
当前进度：<stage, completed items, active items, and blockers>
下一步：<one concrete next step>
```

Keep the footer factual. If the state is unchanged, say so briefly.
