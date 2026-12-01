# Task lifecycle, summaries, and archives

Use this state machine to decide whether the response is ordinary progress or a
terminal task summary.

```text
casual → scoping → in_progress → completed
                    │             └→ awaiting_user
                    └→ blocked  → completed or awaiting_user
```

The arrows are guidance, not a requirement that every state appear. A task can
move from `scoping` to `awaiting_user`, or reopen from `completed` when the user
reports a regression.

## State meanings

- `casual` covers greetings, short factual replies, and conversation without a
  deliverable.
- `scoping` covers requirements clarification and option selection before work
  begins.
- `in_progress` means the agent is actively changing, testing, or producing a
  deliverable.
- `awaiting_user` means the next useful action depends on user information,
  approval, a choice, or an external state change.
- `completed` means the requested deliverable exists and has been verified, or
  the user explicitly confirms that the result is acceptable.
- `blocked` means the same blocker has prevented useful progress across the
  required diagnostic attempts and the user accepts that work cannot continue.

## Full summary trigger

Emit the full task summary only when one of these conditions holds:

1. A substantive task has reached `completed` with actual success evidence.
2. The user confirms that the result is successful or accepts an unresolved
   limitation.
3. A multi-round diagnosis has reached its final evidence and confirmation
   conditions.
4. The user explicitly asks for a summary, retrospective, or recap.

Do not emit the full summary for greetings, clarification, capability tests,
tool-call progress, intermediate findings, or a request waiting on the user.

## Multi-round diagnosis

For a task that went through multiple rounds of diagnosis, configuration
changes, verification, rollback, or plan switches, an intermediate round is
not final completion. Until final verification exists, report only the current
progress, evidence, failure cause, and next step, and do not repeat a "task
fully solved" summary.

Emit one full summary only after all of the following hold:

1. The current attempt has actual success evidence, or it is explicitly
   confirmed that the problem cannot be solved further.
2. The user was asked explicitly whether this attempt succeeded.
3. The user confirmed success, or accepted the "cannot be solved" conclusion.
4. The user was asked explicitly whether a full retrospective is needed and
   answered yes.

The full summary must cover the whole task, not only the last step: problem
background, initial symptoms, key evidence, every attempt, every failure and
its cause, the final solution, the final verification result, and remaining
limitations.

Each round must separately state: the evidence observed at the time, the
judgment or hypothesis formed from it, the concrete action taken, the reason
for choosing it and the expected verification target, the actual result, the
failure mode or side effects, and how that result affects the next judgment.
Do not reduce a round to "tried A, B, C", and do not backfill a later
conclusion into what was known at the time.

## Full summary structure

The full summary uses the user's established structure.

```markdown
生效了，好。问题到这儿完整解决了——🎉🎉🎉～

**根因**：一句准确说明导致问题的原因

**方案**：简洁说明做了什么修复

**附带发现**：只写工具输出或对话中实际讨论过的相关发现

要不要我把这次任务归档成笔记存到 `06 任务/10 agent tasks/` 下？（会附上当前 session ID）
```

Omit `附带发现` when there is nothing relevant. Append `🎉🎉🎉～` to the fixed
opening line only after the full summary confirms a successful resolution;
use only this celebration emoji and do not mix in others. Do not use
celebratory conclusions or emoji for unfinished, failed, or unverified work.

## Archive response

The archive question is part of the terminal response. Ask it once after the
full summary. If the user agrees, resolve the archive directory from the
session workspace as `<workspace>/06 任务/10 agent tasks/`. If the directory is
not known or the user specifies another location, use the user's path.

Run:

```bash
python3 scripts/archive_task.py \
  --log /absolute/path/to/discussion-log.md \
  --title "短任务标题" \
  --status completed \
  --destination-root "/absolute/path/to/06 任务/10 agent tasks" \
  --session-id "<session-id>" <<'SUMMARY'
<the full terminal summary>
SUMMARY
```

The script creates a new Markdown note and refuses to overwrite an existing
file. After a successful archive, update `Archive status` to `archived` and
report the note path once. If the user declines, set it to `declined`. If the
user wants to wait, set it to `deferred`.
