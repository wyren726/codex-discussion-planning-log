# Hook registration

The skill works without hooks as a first-turn fallback. For automatic
initialization and compaction recovery, merge the following handler groups
into the `hooks` object of `~/.claude/settings.json` (user scope) or a
project's `.claude/settings.json`. Merge with existing groups instead of
replacing the file.

```json
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "startup|resume|clear|compact",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"$HOME/.claude/skills/discussion-planning-log/scripts/planning_log_hook.py\"",
            "timeout": 10
          }
        ]
      }
    ],
    "UserPromptSubmit": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"$HOME/.claude/skills/discussion-planning-log/scripts/planning_log_hook.py\"",
            "timeout": 10
          }
        ]
      }
    ],
    "SessionEnd": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"$HOME/.claude/skills/discussion-planning-log/scripts/planning_log_hook.py\"",
            "timeout": 3
          }
        ]
      }
    ]
  }
}
```

Claude Code delivers one JSON event object on standard input with the fields
`session_id`, `transcript_path`, `cwd`, `hook_event_name`, and for
`SessionStart` a `source` of `startup`, `resume`, `clear`, or `compact`. The
script writes only the JSON output required by that event:
`hookSpecificOutput.additionalContext` for `SessionStart` and
`UserPromptSubmit`, and nothing for `SessionEnd`.

The `Stop` handler is intentionally absent. The script supports it (it reads
the last assistant message from `transcript_path` to check the reply footer),
but it is not registered by default because forced continuations disrupt the
normal reply flow. To enable it later, add a `Stop` group that invokes the
same script; keep `stop_hook_active` handling so it stops after one
continuation.
