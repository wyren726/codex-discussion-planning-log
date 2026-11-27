# Planning log format

Use the following structure for `discussion-log.md`. Keep the global section
short because it is the part read most often. Keep full discussion details in
the individual question items and the event log.

```markdown
# Discussion Planning Log

- Session ID: `<session-id>`
- Created: `<local ISO timestamp>`
- Log path: `<absolute path>`
- Overall status: `in_progress`
- Workspace: `<session working directory>`

## Task State

- State: `casual|scoping|in_progress|awaiting_user|completed|blocked`
- Summary status: `not_due|due|emitted`
- Archive status: `not_due|pending|archived|declined|deferred`
- Last transition: `<timestamp>` — `<old state>` → `<new state>`

## Global Progress

- Current stage: `<stage>`
- Completed: `<items>`
- In discussion: `<items>`
- Blocked: `<items>`
- Next step: `<one concrete step>`
- Next action mode: `continue|monitor|awaiting_user`
- Continuation condition: `<condition that ends the next action or monitoring>`
- Stop reason: `<required only for awaiting_user or blocked>`

## Main Questions

### Q1. <question>

- Status: `open|discussing|decided|deferred|blocked|reopened`
- Parent: `root` or another question id
- Initial question: <the question as first raised>
- Discussion summary: <short chronological summary>
- Current options:
  - A: <option>
  - B: <option>
- Evidence: <evidence or constraints that affected the decision>
- Conclusion: <current conclusion, or `not decided`>
- Open issues: <remaining uncertainty>
- Next action: <the concrete action to continue or monitor>
- Continuation condition: <when the next action ends or returns to the parent>
- Stop reason: <why progress is waiting or blocked, when applicable>
- Last updated: <local ISO timestamp>

## Divergence Branches

### D1. From Q1: <divergent question>

- Parent question: `Q1`
- Trigger: <what caused the discussion to branch>
- Why diverged: <why this needed separate treatment>
- Divergence path: <what was discussed on the branch>
- Status: `open|discussing|decided|deferred|blocked|reopened`
- Discussion summary: <branch summary>
- Conclusion: <branch conclusion, or `not decided`>
- Return-to-parent status: <what this means for the parent>
- Last updated: <local ISO timestamp>

## Event Log

- <timestamp> — <state-changing event>
```

The event log is append-only. The question and global sections are current
snapshots and may be edited in place when a decision changes.
